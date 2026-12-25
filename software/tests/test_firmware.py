"""Run the Pico's program against pretend motors and sensors."""

import sys
import time
import types
from pathlib import Path

import pytest

CODE = Path(__file__).parents[2] / "firmware/main.py"


@pytest.fixture
def board(monkeypatch):
    now = [0.0]

    class Pin:
        OUT = IN = PULL_UP = IRQ_RISING = 1
        level = {}

        def __init__(self, n, *a, value=None):
            self.n = n
            if value is not None:
                self.level[n] = value

        def value(self, v=None):
            if v is None:
                return self.level.get(self.n, 0)
            self.level[self.n] = v

        def irq(self, *a, **k):
            pass

    class PWM:
        duty = {}

        def __init__(self, pin):
            self.n = pin.n

        def freq(self, f):
            pass

        def duty_u16(self, v):
            assert 0 <= v <= 65535 and isinstance(v, int)
            self.duty[self.n] = v

    class ADC:
        volts = 60000

        def __init__(self, n):
            pass

        def read_u16(self):
            return ADC.volts

    Pin.level, PWM.duty = {}, {}
    monkeypatch.setitem(sys.modules, "vl53l0x_nb", types.SimpleNamespace(VL53L0X=None))
    monkeypatch.setitem(sys.modules, "machine", types.SimpleNamespace(Pin=Pin, PWM=PWM, ADC=ADC, I2C=None, WDT=None, UART=None))
    clock = types.SimpleNamespace(ticks_ms=lambda: int(now[0] * 1000), ticks_us=lambda: int(now[0] * 1e6), ticks_diff=lambda a, b: a - b)
    monkeypatch.setitem(sys.modules, "time", clock)
    space = {"__name__": "board"}
    exec(CODE.read_text(), space)
    monkeypatch.setitem(sys.modules, "time", time)
    sensors = types.SimpleNamespace(heading=0.0, tilt=1.0, misses=0, amps=0.2, update=lambda dt, still: None)
    drops = types.SimpleNamespace(gone=False, drop=lambda: drops.gone)
    b = space["Board"](sensors, drops, dict(space["SETTINGS"]))
    names = {b.left: (5, 6, 7), b.right: (2, 3, 4)}

    def loop(seconds, *cmds, held=False, brush_held=False):
        for _ in range(int(seconds / 0.02)):
            for c in cmds:
                assert b.handle(c).startswith("OK")
            now[0] += 0.02
            for w, pins in names.items():
                sign = Pin.level.get(pins[1], 0) - Pin.level.get(pins[2], 0)
                want = 0 if held else sign * PWM.duty.get(pins[0], 0) / 65535 * space["FREE"] * 0.85
                w.real = getattr(w, "real", 0.0) + (want - getattr(w, "real", 0.0)) * 0.2
                w.count += round(w.real * 0.02)
            if not brush_held:
                b.spin.count += int(PWM.duty[9] / 65535 * 36)
            b.control(0.02)

    def off():
        return PWM.duty[2] == PWM.duty[5] == PWM.duty[9] == PWM.duty[10] == 0
    return types.SimpleNamespace(b=b, loop=loop, off=off, adc=ADC, sensors=sensors, duty=PWM.duty, drops=drops, pins=Pin.level, space=space)


GO = ("D 300 300", "B 1")


def test_does_nothing_until_it_is_cleared(board):
    board.loop(1, *GO)
    assert board.off()
    board.b.handle("C")
    board.loop(1, *GO)
    assert not board.off() and board.duty[9] > 60000


def test_stops_when_the_raspberry_pi_goes_quiet(board):
    board.b.handle("C")
    board.loop(1, *GO)
    board.loop(0.6)
    assert board.off()
    board.loop(1, *GO)
    assert board.off()


FAULTS = {"button": lambda s, on: setattr(s.adc, "volts", 200 if on else 60000),
          "tilt": lambda s, on: setattr(s.sensors, "tilt", 10.0 if on else 1.0),
          "bumper": lambda s, on: s.pins.update({11: int(on)}),
          "drop": lambda s, on: setattr(s.drops, "gone", on),
          "no sensors": lambda s, on: setattr(s.sensors, "misses", 9 if on else 0)}


@pytest.mark.parametrize("name", FAULTS)
def test_never_restarts_by_itself(board, name):
    board.b.handle("C")
    board.loop(1, *GO)
    FAULTS[name](board, True)
    board.loop(0.04, *GO)
    assert board.off()
    FAULTS[name](board, False)
    board.loop(1, *GO)
    assert board.off()
    board.b.handle("C")
    board.loop(1, *GO)
    assert not board.off()


def test_a_dragging_brush_stops_and_lifts(board):
    board.b.handle("C")
    board.loop(1.5, *GO)
    board.sensors.amps = 0.9
    board.loop(1.2, *GO)
    assert board.duty[9] == 0 and board.b.jammed and board.b.lift.want == board.b.s["lift_up_us"]
    assert board.b.handle("Q").split()[6] == "1"


def test_a_stuck_brush_stops_even_at_low_current(board):
    board.b.handle("C")
    board.loop(1.5, *GO, brush_held=True)
    assert board.duty[9] == 0 and board.b.jammed


def test_stuck_wheels(board):
    board.b.handle("C")
    board.loop(2.5, "D 500 500", held=True)
    assert board.off() and board.b.stalled


def test_side_servo_and_bad_commands(board):
    h = board.b.handle
    assert h("S 90") == "OK" and board.b.side.want > 1500
    assert h("S 100").startswith("ERR") and h("D 99999 0").startswith("ERR") and h("X").startswith("ERR")
    assert h("V") == "PAVERBOT 1" and len(h("Q").split()) == 11


def test_a_drop_sensor_that_goes_quiet_or_blind_reads_as_a_drop(board, monkeypatch):
    space = board.space
    now = [0]
    monkeypatch.setattr(space["time"], "ticks_ms", lambda: now[0])
    d = space["Drops"].__new__(space["Drops"])

    class Eye:
        range_started, mm = True, 51

        def reading_available(self):
            return self.mm is not None

        def get_range_value(self):
            return self.mm
    a, b = Eye(), Eye()
    d.sensors, d.mm, d.when = [a, b], [999.0, 999.0], [0, 0]
    assert not d.drop()
    b.mm = 0
    assert d.drop()
    b.mm = 90
    assert d.drop()
    b.mm = 51
    assert not d.drop()
    a.mm = None
    now[0] = 400
    assert d.drop()
