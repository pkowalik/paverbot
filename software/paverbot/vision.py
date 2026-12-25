"""Find joints in the camera's view of the paving.

The picture shows a strip of paving: its top is ahead of the robot and its right
is the robot's right. A line is a narrow, straight band that is darker or
lighter than the paver on both sides of it."""

from __future__ import annotations

import math
from dataclasses import dataclass

import cv2
import numpy as np

from .config import RobotConfig


@dataclass
class Line:
    at: float            # mm from the middle of the picture: right for a line ahead, forward for a crossing
    angle: float         # radians, positive when its far end leans left
    contrast: float      # brightness steps. Negative is darker than the paver
    score: float         # how far it stands out from the paver's own pattern


def _flatten(gray, cfg):
    """Even out the light, and paint over blobs that are too wide to be a joint, such as pale leaves."""
    k = cfg.px_per_mm
    disk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (round(17 * k) | 1,) * 2)
    mid = float(np.median(gray))
    leaf = cv2.morphologyEx(gray, cv2.MORPH_OPEN, disk) > mid + 28
    if leaf.any():
        leaf = cv2.dilate(leaf.astype(np.uint8), np.ones((round(2 * k) | 1,) * 2, np.uint8)) > 0
        if leaf.mean() < 0.6:
            gray = np.where(leaf, np.uint8(np.median(gray[~leaf])), gray)
    g = gray.astype(np.float32)
    small = cv2.resize(g, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    soft = cv2.resize(cv2.GaussianBlur(small, (0, 0), 3.5 * k), (g.shape[1], g.shape[0]))
    g = g * (120.0 / np.maximum(soft, 8))
    return cv2.GaussianBlur(np.clip(g, 0, 255), (0, 0), 0.35 * k)


def _best(img, k, dark, widths, angles, skip=11.0):
    """Lean the picture by each angle and add up its columns. A straight band then piles up in one place."""
    h, w = img.shape
    best = None
    for a in angles:
        M = np.float32([[1, math.tan(a), -math.tan(a) * (h - 1) / 2], [0, 1, 0]])
        lean = cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        # The middle value in each block of rows, then across the blocks, shrugs off leaf and specks
        rows = np.array([r.mean(0) for r in np.array_split(lean, 8)])
        col = np.sort(rows, 0)[2:-2].mean(0)
        c = np.concatenate([[0.0], np.cumsum(col)])
        for wide in widths:
            n, side, gap = max(2, round(wide * k)), round(7 * k), max(1, round(0.8 * k))
            i = np.arange(side + gap, w - n - side - gap)
            mid = (c[i + n] - c[i]) / n
            left = (c[i - gap] - c[i - gap - side]) / side
            right = (c[i + n + gap + side] - c[i + n + gap]) / side
            # It must differ from the paver on both sides, and the same way
            lo, hi = np.minimum(mid - left, mid - right), np.maximum(mid - left, mid - right)
            step = np.where(lo > 0, lo, np.where(hi < 0, hi, 0.0))
            if dark is not None:
                step = np.where(np.sign(step) == (-1 if dark else 1), step, 0.0)
            if not len(step):
                continue
            j = int(np.abs(step).argmax())
            strength = abs(step[j]) * math.sqrt(min(n / k, 4.0))
            if best is None or strength > best[0]:
                far = np.abs(i - i[j]) > skip * k
                rest = np.abs(step[far]).max() if far.any() else 0.0
                near = max(0, j - n), min(len(step), j + n + 1)
                weight = np.clip(np.abs(step[near[0]:near[1]]) - 0.6 * abs(step[j]), 0, None)
                at = float((i[near[0]:near[1]] * weight).sum() / max(weight.sum(), 1e-6)) + (n - 1) / 2
                # How many of the blocks show the line by themselves? Two blobs of leaf fill only a few
                m = int(i[j])
                own = np.stack([rows[:, m:m + n].mean(1) - rows[:, m - gap - side:m - gap].mean(1),
                                rows[:, m:m + n].mean(1) - rows[:, m + n + gap:m + n + gap + side].mean(1)])
                cover = float((own * np.sign(step[j]) > 0.4 * abs(step[j])).all(0).mean())
                best = (strength, at, a, float(step[j]), abs(step[j]) / (rest + 1.2), cover)
    return best


def find_line(gray, cfg: RobotConfig, dark=None, near=None) -> Line | None:
    """The joint that runs ahead. `near` is (offset, angle) where it's expected."""
    img, k = _flatten(gray, cfg), cfg.px_per_mm
    x0 = 0
    angles = np.radians(np.arange(-12, 12.1, 2.0))
    if near is not None:
        half = 22 * k
        mid = img.shape[1] / 2 + near[0] * k
        a, b = int(max(0, min(mid - half, img.shape[1] - 2 * half))), int(min(img.shape[1], max(mid + half, 2 * half)))
        img, x0 = img[:, a:b], a
        angles = near[1] + np.radians(np.arange(-5, 5.1, 1.0))
    widths = (3.5, 6.0, 9.0, 12.0)
    top = _best(img, k, dark, widths, angles)
    if top is None:
        return None
    top = _best(img, k, dark, widths, top[2] + np.radians((-0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75))) or top
    # With no idea where the line should be, ask for a clearer one
    if abs(top[3]) < (5 if near else 11) or top[4] < (1.5 if near else 2.0) or top[5] < 0.5:
        return None
    return Line((top[1] + x0 - (gray.shape[1] - 1) / 2) / k + cfg.camera_right, top[2], top[3], top[4])


def find_crossing(gray, cfg: RobotConfig, angle: float, dark=None) -> Line | None:
    """A joint that crosses the one ahead at a right angle."""
    img, k = _flatten(gray, cfg), cfg.px_per_mm
    turned = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)            # ahead is now to the right
    # Leave out the sides, where the light falls off
    n = turned.shape[0] // 10
    top = _best(turned[n:-n], k, dark, (3.5, 6.0, 9.0, 12.0), angle + np.radians((-2.0, -1.0, 0.0, 1.0, 2.0)))
    if top is None or abs(top[3]) < 5 or top[4] < 1.5 or top[5] < 0.7:
        return None
    return Line((top[1] - (turned.shape[1] - 1) / 2) / k, top[2], top[3], top[4])


def prepare(photo, cfg: RobotConfig):
    """Cut and shrink a photo to the part and size that the software works with."""
    g = photo if photo.ndim == 2 else cv2.cvtColor(photo, cv2.COLOR_BGR2GRAY)
    if cfg.camera_flip:
        g = cv2.rotate(g, cv2.ROTATE_180)
    want = round(cfg.view_width * cfg.px_per_mm)
    if g.shape[1] > want + 2:                 # the simulator's photos are the right size already
        g = cv2.resize(g, None, fx=cfg.photo_scale, fy=cfg.photo_scale, interpolation=cv2.INTER_AREA)
    h, w = g.shape
    cw, ch = min(w, round(cfg.view_width * cfg.px_per_mm)), min(h, round(cfg.view_depth * cfg.px_per_mm))
    return g[(h - ch) // 2:(h + ch) // 2, (w - cw) // 2:(w + cw) // 2]
