"""A simulated patio, for trying everything without a robot."""

from __future__ import annotations

import math

import cv2
import numpy as np

from .config import RobotConfig
from .job import Job, Status

LOOKS = {"concrete": (165, 75, 7.0, 6), "charcoal": (85, 160, 6.0, 5), "stone": (150, 80, 9.0, 11), "clay": (120, 60, 7.0, 8)}   # paver, joint, grain, patches


def _cloud(rng, size, n=1024):
    """Soft random patches that repeat without a seam."""
    pad = 100
    a = np.pad(rng.normal(0, 1, (n, n)).astype(np.float32), pad, mode="wrap")
    a = cv2.GaussianBlur(a, (0, 0), size)[pad:-pad, pad:-pad]
    return a / a.std()


class Floor:
    """Pavers with mossy joints. x is the robot's right at the start, y is ahead."""

    def __init__(self, along=300.0, across=300.0, gap=8.0, look="concrete", seed=1, leaf=0.0, lippage=()):
        self.along, self.across, self.gap, self.seed = along, across, gap, seed
        self.tile, self.line, self.speck, self.vein = LOOKS[look]
        rng = np.random.default_rng(seed)
        self.tex = self.speck * _cloud(rng, 1.5) + self.vein * _cloud(rng, 25)
        self.leaf_map = None
        if leaf:
            f = _cloud(rng, 9)
            self.leaf_map = f > np.quantile(f, 1 - leaf)
        self.lippage = lippage                 # (x, y) of weeds and stones that jam the brush
        self.cell, self.low = 2.0, (-400.0, -400.0)
        self.clean = np.zeros((2200, 2200), np.float32)      # 0 is dirty, 1 is scrubbed

    def joint_at(self, x, y):
        a = np.abs((x + self.across / 2) % self.across - self.across / 2)
        b = np.abs((y + self.along / 2) % self.along - self.along / 2)
        return (a < self.gap / 2) | (b < self.gap / 2)

    def look(self, x, y):
        tone = self.tile + self.tex[(y * 1.5).astype(int) % 1024, (x * 1.5).astype(int) % 1024]
        g = self.joint_at(x, y)
        i, j = ((y - self.low[1]) / self.cell).astype(int), ((x - self.low[0]) / self.cell).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < 2200) & (j < 2200)
        c = np.where(ok, self.clean[np.clip(i, 0, 2199), np.clip(j, 0, 2199)], 0)
        fresh = self.line + 0.45 * (self.tile - self.line)     # a brushed joint is nearer to the paver's color, but still in shadow
        tone = np.where(g, self.line + (fresh - self.line) * c + 0.5 * self.tex[(y * 3).astype(int) % 1024, (x * 3).astype(int) % 1024], tone)
        if self.leaf_map is not None:
            tone = np.where(self.leaf_map[(y * 1.3).astype(int) % 1024, (x * 1.3).astype(int) % 1024], 60 + 0.5 * self.tile, tone)
        return tone

    def scrub(self, x, y, heading, wide, amount):
        """The brush touches a patch about 12 mm wide and 30 mm long."""
        u, v = np.meshgrid(np.arange(-wide / 2, wide / 2 + 0.1, 1.5), np.arange(-15, 15.1, 1.5))
        px, py = x + u * math.cos(heading) - v * math.sin(heading), y + u * math.sin(heading) + v * math.cos(heading)
        i, j = ((py - self.low[1]) / self.cell).astype(int).ravel(), ((px - self.low[0]) / self.cell).astype(int).ravel()
        ok = (i >= 0) & (j >= 0) & (i < 2200) & (j < 2200)
        at = np.unique(np.stack([i[ok], j[ok]]), axis=1)
        self.clean[at[0], at[1]] = np.minimum(1, self.clean[at[0], at[1]] + amount)

    def scrubbed(self, points) -> float:
        """How much of the joints at these places was touched."""
        p = np.array(points)
        i, j = ((p[:, 1] - self.low[1]) / self.cell).astype(int), ((p[:, 0] - self.low[0]) / self.cell).astype(int)
        return float((self.clean[i, j] > 0.05).mean())


class World:
    """The robot, seen by the software as a motor board and a camera."""

    def __init__(self, cfg: RobotConfig, floor: Floor, seed=1, start=(3.0, -2.0, 0.03), slip=0.04, shade=None):
        self.cfg, self.floor, self.rng = cfg, floor, np.random.default_rng(seed)
        self.x, self.y, self.h = start         # mm, mm, radians to the left of straight ahead
        self.now, self.cmd, self.v, self.heard = 0.0, (0.0, 0.0), [0.0, 0.0], -9.0
        self.rolled, self.gyro, self.slip = [0.0, 0.0], self.h, slip
        self.want_brush = self.brush = self.jammed = False
        self.side = self.side_want = self.jam_for = 0.0
        self.flags, self.trail = {}, []
        k = cfg.px_per_mm
        n, m = round(cfg.view_width * k), round(cfg.view_depth * k)
        self.u, self.w = np.meshgrid((np.arange(n) - (n - 1) / 2) / k, ((m - 1) / 2 - np.arange(m)) / k)
        self.light = 1.0 - 0.25 * (self.u / 64) ** 2
        self.shade = shade                     # the edge of a shadow across the patio, or None

    # the motor board
    def drive(self, l, r):
        self.cmd, self.heard = (l, r), self.now

    def scrub(self, on):
        self.want_brush = on

    def slide(self, mm):
        self.side_want = mm

    def clear(self):
        self.jammed = False

    def status(self):
        amps = 0.0 if not self.brush else 0.45 + 0.05 * self.rng.random()
        return Status(self.rolled[0], self.rolled[1], self.gyro, jammed=self.jammed, amps=amps, **self.flags)

    def ahead(self, f, r=0.0):
        return self.x - f * math.sin(self.h) + r * math.cos(self.h), self.y + f * math.cos(self.h) + r * math.sin(self.h)

    def tick(self, dt=0.1):
        self.now += dt
        want = self.cmd if self.now - self.heard < 0.5 and not self.flags and not self.jammed else (0.0, 0.0)
        for i in (0, 1):
            self.v[i] += max(-400 * dt, min(400 * dt, want[i] - self.v[i]))
            self.rolled[i] += self.v[i] * dt
        slip = self.slip * (1 + 0.5 * self.rng.normal()) if self.brush else 0.3 * self.slip
        f = (self.v[0] + self.v[1]) / 2 * (1 - min(1.0, max(0.0, slip))) * dt
        t = (self.v[1] - self.v[0]) / self.cfg.track * 0.70 * dt + (self.rng.normal(0, 0.002) if self.brush else 0)
        if abs(t) > 0.02 and abs(f) < 1:       # a skidding turn shifts it a little
            self.x += self.rng.normal(0.15, 0.5) * 1.2
            self.y += self.rng.normal(0, 0.5) * 1.2
        self.x -= f * math.sin(self.h + t / 2)
        self.y += f * math.cos(self.h + t / 2)
        self.h += t
        self.gyro += t * 1.003 + self.rng.normal(0, 0.0002)
        self.side += max(-4.0, min(4.0, self.side_want - self.side))
        self.brush = self.want_brush and not self.jammed
        bx, by = self.ahead(self.cfg.brush_ahead, self.side)
        if self.brush:
            self.floor.scrub(bx, by, self.h, 12.0, 0.25)
            for q in self.floor.lippage:
                if math.hypot(bx - q[0], by - q[1]) < 12:
                    self.jammed, self.brush = True, False
        self.trail.append((self.now, self.x, self.y, self.h, bx, by, self.brush))

    # the camera
    def photo(self):
        c = self.cfg
        f, r = self.w + c.camera_ahead, self.u
        x = self.x - f * math.sin(self.h) + r * math.cos(self.h)
        y = self.y + f * math.cos(self.h) + r * math.sin(self.h)
        light = self.light if self.shade is None else self.light * np.where(x + 0.6 * y > self.shade, 1.0, 0.62)
        img = self.floor.look(x, y) * light + self.rng.normal(0, 3, x.shape)
        return cv2.GaussianBlur(np.clip(img, 0, 255).astype(np.uint8), (3, 3), 0.7)


def run(job: Job, world: World, limit=7200.0, watch=None) -> Job:
    """Run a whole job as fast as the computer can."""
    job.start()
    while job.state == "working" and world.now < limit:
        world.tick()
        job.step()
        if watch:
            watch(world, job)
    return job


def joint_points(along_mm, across_mm, along, across, brush_ahead=0.0, both=False):
    """Places on the joints that a job should reach."""
    pts = []
    for i in range(across + 1):
        up = i % 2 == 0
        for v in np.arange(brush_ahead + 15, along * along_mm - 15, 10):
            pts.append((i * across_mm, v if up else along * along_mm - v))
    if both:
        for j in range(along + 1):
            for v in np.arange(brush_ahead + 15, across * across_mm - brush_ahead - 15, 10):
                pts.append((v, j * along_mm))
    return pts
