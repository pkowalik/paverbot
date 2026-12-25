# PaverBot motor board. Copy this file to a Raspberry Pi Pico 2 W running
# MicroPython and name it main.py, and copy vl53l0x_nb.py beside it. It listens to the Raspberry Pi on GP13 and
# answers on GP12.
#
#   V                  version
#   D <left> <right>   wheel speeds in encoder counts per second
#   B <0 or 1>         brush off and up, or down and on
#   S <tenths of mm>   move the brush sideways
#   C                  clear a fault, once it's gone
#   Q                  left and right counts, power, tipped, stalled, jammed,
#                      brush milliamps, heading (0.01 degree), bumped, drop
#
# Everything stops by itself if no D arrives for half a second. After any fault
# it stays stopped until a C, so nothing restarts when somebody lets go of the
# red button.

import json
import math
import select
import struct
import time
from machine import ADC, I2C, PWM, UART, WDT, Pin

from vl53l0x_nb import VL53L0X

SETTINGS = {"side_centre_us": 1500, "side_us_per_deg": 10.0, "flip_side": False,
            "lift_up_us": 2350, "lift_down_us": 650, "flip_brush": False}
FREE = 82 * 103 * 0.75 / 60 * 11      # counts/s of a free wheel motor on 9 V
WHEEL_STALL = 1.8                     # amps for the two stalled motors of one side on 9 V
BUDGET = 1.2                          # amps for all four. The power bank gives 3 A for everything
RAMP = 900                            # counts/s gained per second
TIMEOUT = 500                         # ms without a D before stopping
# The brush driver's limit resistor is changed so that it can't give more than about 1 A
BRUSH_AMPS = 0.85                     # more than this for BRUSH_FOR seconds is a jam
BRUSH_FOR = 0.8
BRUSH_FREE = 247 / 60 * 480           # encoder counts/s with nothing touching it
BRUSH_SLOW = 0.3                      # of that. Slower than this is as good as stuck
BRUSH_STUCK = 0.4                     # seconds
TIP_DEG = 9.0                         # somebody is lifting an edge to look under it, or it's on a slope
DROP_MM = 75                          # flat ground is about 51 mm below the sensors

STANDBY = Pin(8, Pin.OUT, value=0)
STOP = ADC(26)                        # sees motor power through a 20k/10k divider
BUMPER = Pin(11, Pin.IN, Pin.PULL_UP)  # switches in a closed chain to GND, so a broken wire reads as a bump
LED = Pin("LED", Pin.OUT, value=0)


def load():
    s = dict(SETTINGS)
    try:
        with open("settings.json") as f:
            s.update(json.load(f))
    except (OSError, ValueError):
        pass
    return s


class Counter:
    def __init__(self, a, b):
        self.count = 0
        self.b = Pin(b, Pin.IN, Pin.PULL_UP)
        a = Pin(a, Pin.IN, Pin.PULL_UP)
        a.irq(self.tick, Pin.IRQ_RISING, hard=True)

    def tick(self, _):
        if self.b.value():
            self.count -= 1
        else:
            self.count += 1


class Wheel(Counter):
    def __init__(self, pwm, in1, in2, a, b):
        super().__init__(a, b)
        self.pwm = PWM(Pin(pwm))
        self.pwm.freq(20000)
        self.in1, self.in2 = Pin(in1, Pin.OUT, value=0), Pin(in2, Pin.OUT, value=0)
        self.seen = 0
        self.speed = self.aim = self.push = self.duty = self.stuck = 0.0

    def halt(self):
        self.aim = self.push = self.duty = self.stuck = 0.0

    def plan(self, target, dt):
        now = self.count
        self.speed += 0.4 * ((now - self.seen) / dt - self.speed)
        self.seen = now
        step = RAMP * dt
        self.aim += max(-step, min(step, target - self.aim))
        if target == 0 and abs(self.aim) < 1:
            self.halt()
            return
        miss = (self.aim - self.speed) / FREE
        self.push = max(-0.5, min(0.5, self.push + 3.0 * miss * dt))
        self.duty = max(-1.0, min(1.0, self.aim / FREE + 1.2 * miss + self.push))
        self.stuck = self.stuck + dt if abs(self.duty) > 0.4 and abs(self.speed) < 0.03 * FREE else 0.0

    def amps(self):
        return max(0.0, abs(self.duty) * WHEEL_STALL * (abs(self.duty) - abs(self.speed) / FREE))

    def apply(self, scale):
        d = self.duty * scale
        self.in1.value(1 if d > 0 else 0)
        self.in2.value(1 if d < 0 else 0)
        self.pwm.duty_u16(int(abs(d) * 65535))


class Sensors:
    IMU, METER = 0x6A, 0x40

    def __init__(self, i2c):
        self.i2c = i2c
        if i2c.readfrom_mem(self.IMU, 0x0F, 1)[0] != 0x6C:
            raise OSError("motion sensor not found")
        i2c.writeto_mem(self.IMU, 0x12, b"\x44")
        i2c.writeto_mem(self.IMU, 0x10, b"\x40")
        i2c.writeto_mem(self.IMU, 0x11, b"\x40")
        # INA219 with a 0.1 ohm resistor: 320 mV range, averaging 8 readings
        i2c.writeto_mem(self.METER, 0x00, struct.pack(">H", 0x3DDF))
        self.heading = self.bias = self.tilt = self.amps = 0.0
        self.up = [0.0, 0.0, 1.0]
        self.misses = 0

    def update(self, dt, still):
        try:
            d = struct.unpack("<6h", self.i2c.readfrom_mem(self.IMU, 0x22, 12))
            self.amps = abs(struct.unpack(">h", self.i2c.readfrom_mem(self.METER, 0x01, 2))[0]) * 0.00001 / 0.1
        except OSError:
            self.misses += 1
            return
        self.misses = 0
        rate = d[2] * 0.00875
        if still:
            self.bias += 0.02 * (rate - self.bias)
        else:
            self.heading += (rate - self.bias) * dt
        for i in range(3):
            self.up[i] += 0.1 * (d[3 + i] * 0.000061 - self.up[i])
        x, y, z = self.up
        self.tilt = math.degrees(math.atan2(math.sqrt(x * x + y * y), z))


class Drops:
    """Two VL53L0X sensors that look at the ground ahead of the front wheels.
    One that stops answering counts as a drop, and so does one that's blinded by the sun."""
    STALE = 250

    def __init__(self, i2c):
        left, right = Pin(27, Pin.OUT, value=0), Pin(22, Pin.OUT, value=0)
        time.sleep_ms(10)
        right.value(1)                           # both wake up at the same address, so move one first
        time.sleep_ms(10)
        i2c.writeto_mem(0x29, 0x8A, bytes([0x30]))
        self.pins = left, right
        right = VL53L0X(i2c, 0x30, 0.1)
        left.value(1)
        time.sleep_ms(10)
        self.sensors = [VL53L0X(i2c, 0x29, 0.1), right]
        self.mm = [999.0, 999.0]
        self.when = [time.ticks_ms()] * 2

    def drop(self):
        now = time.ticks_ms()
        for n, s in enumerate(self.sensors):
            try:
                if not s.range_started:
                    s.start_range_request()
                elif s.reading_available():
                    self.mm[n], self.when[n] = float(s.get_range_value() or 999), now
            except (OSError, RuntimeError, TypeError):
                pass
            if time.ticks_diff(now, self.when[n]) > self.STALE:
                self.mm[n] = 999.0
        return max(self.mm) > DROP_MM


class Servo:
    def __init__(self, pin, us):
        self.pwm = PWM(Pin(pin))
        self.pwm.freq(50)
        self.at = self.want = float(us)
        self.write()

    def write(self):
        self.pwm.duty_u16(int(self.at * 65535 / 20000))

    def move(self, dt, rate=1600.0):
        """Ease toward the target, so that the brush doesn't drop."""
        step = rate * dt
        self.at += max(-step, min(step, self.want - self.at))
        self.write()


class Board:
    def __init__(self, sensors, drops, settings):
        self.sensors, self.drops, self.s = sensors, drops, settings
        self.right, self.left = Wheel(2, 3, 4, 16, 17), Wheel(5, 6, 7, 18, 19)
        self.spin = Counter(20, 21)
        self.in1, self.in2 = PWM(Pin(9)), PWM(Pin(10))
        for p in (self.in1, self.in2):
            p.freq(20000)
            p.duty_u16(0)
        self.side = Servo(14, settings["side_centre_us"])
        self.lift = Servo(15, settings["lift_up_us"])
        self.target = [0, 0]
        self.brush = False
        self.duty = self.rate = 0.0
        self.high = self.dead = 0.0
        self.last_spin = 0
        self.heard = time.ticks_ms()
        self.latched = True                 # wait for a C before the first move
        self.stalled = self.jammed = False
        self.power = self.tipped = self.bumped = self.drop = 0

    def brush_off(self):
        self.brush = False
        self.duty = self.high = self.dead = self.rate = 0.0
        self.in1.duty_u16(0)
        self.in2.duty_u16(0)
        self.lift.want = float(self.s["lift_up_us"])

    def control(self, dt):
        idle = self.target[0] == self.target[1] == 0 and not self.brush
        self.sensors.update(dt, idle and self.left.count == self.left.seen and self.right.count == self.right.seen)
        self.power = int(STOP.read_u16() > 30000)
        self.tipped = int(self.sensors.tilt > TIP_DEG or self.sensors.misses > 5)
        self.bumped, self.drop = int(BUMPER.value()), int(self.drops.drop())
        if self.left.stuck > 0.6 or self.right.stuck > 0.6:
            self.stalled = True
        late = time.ticks_diff(time.ticks_ms(), self.heard) > TIMEOUT
        if not self.power or self.tipped or self.bumped or self.drop or self.stalled or late:
            if not idle:
                self.latched = True
            self.target[0] = self.target[1] = 0
            self.left.halt()
            self.right.halt()
            self.brush_off()
        if self.brush:
            self.run_brush(dt)
        if self.jammed:
            self.target[0] = self.target[1] = 0
        for w, t in ((self.left, self.target[0]), (self.right, self.target[1])):
            w.plan(t, dt)
        total = self.left.amps() + self.right.amps()
        scale = (BUDGET / total) ** 0.5 if total > BUDGET else 1.0
        moving = bool(self.left.duty or self.right.duty)
        STANDBY.value(1 if moving else 0)
        LED.value(1 if moving or self.brush else 0)
        self.left.apply(scale)
        self.right.apply(scale)
        self.side.move(dt)
        self.lift.move(dt)

    def run_brush(self, dt):
        self.duty = min(1.0, self.duty + 2.0 * dt)          # start gently
        d = int(self.duty * 65535)
        a, b = (self.in2, self.in1) if self.s["flip_brush"] else (self.in1, self.in2)
        a.duty_u16(d)
        b.duty_u16(0)
        turned = abs(self.spin.count - self.last_spin)
        self.last_spin = self.spin.count
        full = self.duty > 0.7
        self.rate += min(1.0, 8 * dt) * (turned / dt - self.rate)
        self.high = self.high + dt if full and self.sensors.amps > BRUSH_AMPS else 0.0
        self.dead = self.dead + dt if self.duty > 0.6 and self.rate < BRUSH_SLOW * BRUSH_FREE * self.duty else 0.0
        if self.high > BRUSH_FOR or self.dead > BRUSH_STUCK:
            self.brush_off()
            self.jammed = True

    def handle(self, line):
        part = line.split()
        if not part:
            return None
        cmd = part[0].upper()
        if cmd == "V":
            return "PAVERBOT 1"
        if cmd == "D":
            l, r = int(part[1]), int(part[2])
            if max(abs(l), abs(r)) > FREE:
                return "ERR too fast"
            self.heard = time.ticks_ms()
            if self.latched:
                return "OK held"
            self.target[0], self.target[1] = l, r
            return "OK"
        if cmd == "B":
            if part[1] == "0":
                self.brush_off()
            elif self.latched or self.jammed:
                return "OK held"
            elif not self.brush:
                self.brush, self.last_spin = True, self.spin.count
                self.lift.want = float(self.s["lift_down_us"])
            return "OK"
        if cmd == "S":
            mm = int(part[1]) / 10
            if abs(mm) > 9.5:
                return "ERR too far"
            deg = math.degrees(math.asin(mm / 12.0)) * (-1 if self.s["flip_side"] else 1)
            self.side.want = self.s["side_centre_us"] + deg * self.s["side_us_per_deg"]
            return "OK"
        if cmd == "C":
            self.latched = self.stalled = self.jammed = False
            self.heard = time.ticks_ms()
            return "OK"
        if cmd == "Q":
            return "Q %d %d %d %d %d %d %d %d %d %d" % (
                self.left.count, self.right.count, self.power, self.tipped, self.stalled, self.jammed,
                int(self.sensors.amps * 1000), int(self.sensors.heading * 100), self.bumped, self.drop)
        return "ERR unknown command"


def main():
    uart = UART(0, 115200, tx=Pin(12), rx=Pin(13), timeout=20)
    i2c = I2C(0, sda=Pin(0), scl=Pin(1), freq=400000)
    board = Board(Sensors(i2c), Drops(i2c), load())
    poll = select.poll()
    poll.register(uart, select.POLLIN)
    dog = WDT(timeout=1000)              # if this program hangs, restart with the motors off
    last = time.ticks_us()
    while True:
        dog.feed()
        if poll.poll(5):
            try:
                reply = board.handle(uart.readline().decode().strip())
            except (ValueError, IndexError, AttributeError, UnicodeError):
                reply = "ERR bad command"
            if reply:
                uart.write(reply + "\n")
        now = time.ticks_us()
        dt = time.ticks_diff(now, last) / 1000000
        if dt >= 0.02:
            last = now
            board.control(dt)


if __name__ == "__main__":
    main()
