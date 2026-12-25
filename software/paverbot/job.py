"""Follow the grid of joints: brush, turn at crossings, go on to the next line."""

from __future__ import annotations

import math
import threading
import time
from dataclasses import dataclass, field

from .config import RobotConfig
from .vision import find_crossing, find_line, prepare

STEP = 0.1


class Trouble(RuntimeError):
    """Something that needs a person."""


@dataclass
class Status:
    left: float = 0.0        # mm rolled since power-up
    right: float = 0.0
    heading: float = 0.0     # radians, positive to the left
    power: bool = True
    tipped: bool = False
    stalled: bool = False
    bumped: bool = False
    drop: bool = False       # no ground under a front sensor, or it can't tell
    jammed: bool = False     # the brush took too much current, so the motor board stopped and lifted it
    amps: float = 0.0


@dataclass
class Leg:
    kind: str                # "scrub", "cross" or "turn"
    length: float = 0.0      # mm, or radians for a turn
    pitch: float = 0.0       # mm between the crossings along this leg
    first: float = 0.0       # where the first crossing is expected
    passes: int = 1
    line: int = 0


def plan(along_mm: float, across_mm: float, along: int, across: int, passes: int = 2, both: bool = False,
         side: str = "right") -> list[Leg]:
    """Scrub `across + 1` lines, each `along` pavers long. The robot starts with its
    axle over a crossing at one corner, facing along the first line."""
    for v in (along_mm, across_mm):
        if not 90 <= v <= 1300:
            raise ValueError("Pavers must be from 90 to 1300 mm. Measure from the middle of one line to the middle of the next")
    if not (1 <= along <= 60 and 0 <= across <= 60 and 1 <= passes <= 6):
        raise ValueError("Give 1 to 60 pavers along, 0 to 60 across, and 1 to 6 passes")
    if along * along_mm < 250:
        raise ValueError("Each line must be at least 250 mm long")
    legs, turn = [], -math.pi / 2 if side == "right" else math.pi / 2

    def sweep(pitch, count, step, lines, turn, n):
        for i in range(lines):
            legs.append(Leg("scrub", pitch * count, pitch, pitch, passes, n + i + 1))
            if i < lines - 1:
                legs.append(Leg("turn", turn))
                legs.append(Leg("cross", step, step, step, 1, n + i + 1))
                legs.append(Leg("turn", turn))
                turn = -turn
        return turn

    sweep(along_mm, along, across_mm, across + 1, turn, 0)
    if both and across:
        if across * across_mm < 250:
            raise ValueError("The area is too narrow to scrub both ways")
        # The robot stands at a far corner. Face back across the area, then sweep the other lines
        came_forward = across % 2 == 0
        legs.append(Leg("turn", -turn if came_forward else turn))
        sweep(across_mm, across, along_mm, along + 1, -turn if came_forward else turn, across + 1)
    return legs


@dataclass
class Job:
    cfg: RobotConfig
    legs: list
    link: object
    camera: object
    clock: object = time.monotonic
    state: str = "ready"           # ready, working, paused, stopped, finished
    message: str = ""
    index: int = 0
    done_mm: float = 0.0
    seen: list = field(default_factory=list)

    def __post_init__(self):
        self.lock = threading.RLock()
        self.total_mm = sum(x.length * x.passes for x in self.legs if x.kind == "scrub")
        self.d = self.psi = 0.0            # mm right of the line, and radians turned left of it
        self.var = 100.0
        self.s = 0.0                       # mm along the leg
        self.dark = None
        self.last = None
        self.blind = 0.0                   # mm driven without seeing the line
        self.since = 60.0                  # mm driven since a crossing was seen
        self.crossed = 0.0                 # the last crossing that was seen, mm along the leg
        self.passes = 0
        self.tries, self.jam_at, self.rest = 0, -1e9, 0.0
        self.brush = False
        self.slide = 0.0
        self.view = None
        self.turned, self.psi0 = 0.0, None

    # ---- what the page can do

    def start(self):
        with self.lock:
            if self.state == "working":
                return
            if self.state == "finished":
                raise ValueError("This job is finished. Start a new one")
            st = self.link.status()
            self._check(st)
            self.link.clear()
            self.last = st
            if self.state != "paused":
                self._look_for_line()
            self.state, self.message, self.tries, self.rest = "working", "", 0, self.clock() + 0.5

    def pause(self):
        with self.lock:
            if self.state == "working":
                self._still()
                self.state, self.message = "paused", "Paused"

    def stop(self, why="You pressed stop"):
        with self.lock:
            try:
                self._still()
            finally:
                if self.state != "finished":
                    self.state, self.message = "stopped", why

    def _still(self):
        self.brush = False
        self.link.drive(0.0, 0.0)
        self.link.scrub(False)

    # ---- seeing

    def _look_for_line(self):
        found = []
        for _ in range(5):
            q = find_line(prepare(self.camera.photo(), self.cfg), self.cfg, self.dark)
            if q:
                found.append(q)
        if len(found) < 3:
            raise Trouble("I can't see a joint under the camera. Put me straight over one, and sweep away leaves")
        found.sort(key=lambda q: q.at)
        q = found[len(found) // 2]
        if abs(q.at) > 25 or abs(q.angle) > math.radians(14):
            raise Trouble("I'm not straight over the line. Move me so that it runs under my middle")
        self.dark = q.contrast < 0
        self.psi = -q.angle
        self.d = -(q.at - self.cfg.camera_ahead * self.psi)
        self.var, self.blind = 4.0, 0.0

    def _see(self, moved: float):
        """Correct the position from the picture."""
        c = self.cfg
        img = prepare(self.camera.photo(), c)
        self.view = img
        expect = (-self.d + c.camera_ahead * self.psi, -self.psi)
        self.var += 0.02 * abs(moved) + 0.01
        self.since += abs(moved)
        q = find_line(img, c, self.dark, expect)
        leg = self.legs[self.index]
        cross = find_crossing(img, c, -self.psi, self.dark)
        if q and abs(q.at - expect[0]) < 9:
            gain = self.var / (self.var + 1.5)
            self.psi += 0.35 * gain * max(-0.12, min(0.12, -q.angle - self.psi))
            seen_d = -(q.at - c.camera_ahead * self.psi)
            self.d += gain * (seen_d - self.d)
            self.var *= 1 - gain
            self.blind = 0.0
        else:
            self.blind += abs(moved)
        if cross and leg.pitch:
            at = self.s + c.camera_ahead + cross.at
            n = round((at - leg.first) / leg.pitch)
            mark = leg.first + n * leg.pitch
            # The longer since the last one, the more the wheels may have slipped. A leaf can look like a crossing too
            if abs(at - mark) < min(12.0 + 0.16 * self.since, 0.3 * leg.pitch):
                self.s += 0.4 * (mark - at)
                self.since *= 0.6
                self.crossed = max(self.crossed, mark) if self.going > 0 else min(self.crossed, mark)
        if self.blind > 70:
            raise Trouble("I've lost the joint. Sweep away leaves, then put me back over it")

    # ---- moving

    def _check(self, st):
        for name, bad, why in (("power", False, "The red button is pressed"), ("bumped", True, "I touched something in front"),
                               ("drop", True, "I can't feel the ground in front. It may be an edge, or strong sun on a sensor"),
                               ("tipped", True, "I'm tilted"),
                               ("stalled", True, "The wheels are stuck, or an encoder came off")):
            if getattr(st, name) == bad:
                raise Trouble(why)

    def step(self):
        """One turn of the loop, ten times a second."""
        with self.lock:
            if self.state != "working":
                return
            try:
                self._step()
            except (Trouble, OSError, RuntimeError, TimeoutError, ValueError) as e:
                try:
                    self.stop(str(e))
                except (OSError, RuntimeError, TimeoutError):
                    self.state, self.message = "stopped", f"{e}. The motor board isn't answering. Press the red button"

    going = 1

    def _step(self):
        st = self.link.status()
        self._check(st)
        fwd = (st.left - self.last.left + st.right - self.last.right) / 2
        turn = (st.heading - self.last.heading + math.pi) % (2 * math.pi) - math.pi
        self.last = st
        self.s += fwd * math.cos(self.psi)
        self.d -= fwd * math.sin(self.psi)
        self.psi += turn
        leg = self.legs[self.index]
        if leg.kind == "turn":
            return self._turn(leg, turn)
        self._see(fwd)
        if st.jammed:
            return self._jam()
        if self.clock() < self.rest:
            self.link.drive(0.0, 0.0)
            return
        self._follow(leg)

    def _jam(self):
        self.brush = False
        self.link.drive(0.0, 0.0)
        self.link.clear()
        self.tries = self.tries + 1 if abs(self.s - self.jam_at) < 60 else 1
        self.jam_at = self.s
        if self.tries > 3:
            raise Trouble("The brush keeps jamming here. Pull out the weed or stone, or set the brush higher")
        self.rest = self.clock() + 1.5
        self.message = "The brush jammed. Trying again"

    def _follow(self, leg):
        c = self.cfg
        end = leg.length if self.going > 0 else 0.0
        left = (end - self.s) * self.going
        brush_at = self.s + c.brush_ahead
        scrub = leg.kind == "scrub" and self.passes < leg.passes and brush_at < leg.length + 2 and abs(self.d) < 25
        if scrub != self.brush:
            self.brush = scrub
            self.link.scrub(scrub)
            self.rest = self.clock() + (1.0 if scrub else 0.4)
        if self.brush and self.message.startswith("The brush jammed") and abs(self.s - self.jam_at) > 60:
            self.message = ""
        if left < 1.0:
            return self._end_of_leg(leg)
        # The wheels say that a crossing should have come by now. If it hasn't, they're slipping
        look = self.s + c.camera_ahead
        gap = look - self.crossed if self.going > 0 else self.crossed - look
        # One crossing may hide under a leaf
        if gap > max(leg.pitch + 60, min(2 * leg.pitch + 40, 700)):
            raise Trouble("I'm not getting along as far as my wheels say. They may be slipping on moss")
        v = min(c.scrub_speed if self.brush else c.travel_speed, max(12.0, 1.5 * left)) * self.going
        aim = max(-0.25, min(0.25, self.d / 160)) * self.going
        w = max(-0.5, min(0.5, 1.6 * (aim - self.psi))) * min(1.0, abs(v) / 40)
        half = w * c.track * c.skid / 2
        self.link.drive(v - half, v + half)
        want = max(-c.slide_reach, min(c.slide_reach, -self.d + c.brush_ahead * self.psi))
        self.slide += max(-3.0, min(3.0, want - self.slide))
        self.link.slide(self.slide)
        if self.brush:
            self.done_mm += abs(v) * STEP

    def _end_of_leg(self, leg):
        self.link.drive(0.0, 0.0)
        self.passes += 1
        self.rest = self.clock() + 0.4
        if self.passes < leg.passes or self.going < 0:
            self.going = -self.going            # come back over the same line. It must finish at the far end
            self.crossed = self.s + self.cfg.camera_ahead
            return
        self._next()

    def _next(self):
        self.index += 1
        self.passes, self.going = 0, 1
        self.turned, self.psi0 = 0.0, None
        if self.brush:
            self.brush = False
            self.link.scrub(False)
        if self.index == len(self.legs):
            self._still()
            self.state, self.message = "finished", "Finished"

    def _turn(self, leg, turn):
        self.link.slide(0.0)
        if self.clock() < self.rest:
            return
        self.turned += turn
        want = leg.length - self.psi_at_turn() - self.turned
        if abs(want) < 0.015:
            self.link.drive(0.0, 0.0)
            # Swap the lines: what was left along the old line is now the offset from the new one
            over, off = self.s - self.end_of_last(), self.d
            sign = 1 if leg.length > 0 else -1
            self.d, self.s = sign * over, -sign * off
            self.psi = -want
            self.crossed, self.blind, self.var, self.since = 0.0, 0.0, 9.0, 60.0
            self._next()
            self.rest = self.clock() + 0.5
            self._settle()
            return
        w = max(-self.cfg.turn_speed, min(self.cfg.turn_speed, 2.5 * want))
        w = math.copysign(max(0.12, abs(w)), w)
        half = w * self.cfg.track * self.cfg.skid / 2
        self.link.drive(-half, half)

    def psi_at_turn(self):
        """How far off the old line's direction the robot was when it began to turn."""
        if self.psi0 is None:
            self.psi0 = self.psi - self.turned
        return self.psi0

    def end_of_last(self):
        return self.legs[self.index - 1].length

    def _settle(self):
        """After a turn, look for the new line with an open mind."""
        found = [q for q in (find_line(prepare(self.camera.photo(), self.cfg), self.cfg, self.dark,
                                       (-self.d + self.cfg.camera_ahead * self.psi, -self.psi)) for _ in range(3)) if q]
        if not found:
            raise Trouble("I can't see the next joint. Is the paver size right?")
        # Turning on four wheels drags them sideways, so take the new place from what it sees
        q = sorted(found, key=lambda q: q.at)[len(found) // 2]
        self.psi = -q.angle
        self.d = -(q.at - self.cfg.camera_ahead * self.psi)
        self.var = 4.0

    def run(self):
        self.running = True
        while self.running:
            t = time.monotonic()
            self.step()
            time.sleep(max(0.0, STEP - (time.monotonic() - t)))

    def report(self) -> dict:
        with self.lock:
            leg = self.legs[min(self.index, len(self.legs) - 1)]
            return {"state": self.state, "message": self.message, "line": leg.line,
                    "lines": max(x.line for x in self.legs), "done": min(1.0, self.done_mm / max(1.0, self.total_mm)),
                    "brush": self.brush, "amps": round(self.last.amps, 2) if self.last else 0.0,
                    "off": round(self.d, 1), "kind": leg.kind}
