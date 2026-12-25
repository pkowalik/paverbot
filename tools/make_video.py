"""Make the demo video from a simulated job.

    pip install ./software cairocffi     (ffmpeg must be installed too)
    python tools/make_video.py docs/simulation.mp4
"""

import math
import subprocess
import sys

import cairocffi as cairo
import cv2
import numpy as np

from paverbot.config import RobotConfig
from paverbot.job import Job, plan
from paverbot.sim import Floor, World, run

W, H, FPS = 1280, 720, 30
INK, GRAY, PAPER, TEAL = (0.09, 0.19, 0.18), (0.36, 0.46, 0.45), (0.945, 0.96, 0.957), (0.17, 0.42, 0.27)
ALONG, ACROSS, PITCH = 4, 2, 300
K = 0.40
X, Y = lambda x: 215 + x * K, lambda y: 640 - (y + 60) * K


def main(out):
    cfg = RobotConfig()
    floor = Floor(PITCH, PITCH, gap=9.0, seed=4, leaf=0.02)
    w = World(cfg, floor, 4)
    job = Job(cfg, plan(PITCH, PITCH, ALONG, ACROSS, 1), w, w, clock=lambda: w.now)
    log = []

    def watch(w, j):
        log.append((w.x, w.y, w.h, w.brush, w.side, j.view.copy() if j.view is not None and len(log) % 3 == 0 else None,
                    j.report(), w.now, w.trail[-1][4:6]))
    run(job, w, watch=watch)
    assert job.state == "finished", job.message

    # The floor as drawn, dirty and clean
    gx, gy = np.meshgrid((np.arange(660) - 215) / K, (640 - np.arange(H)) / K - 60)
    look = floor.tile + 1.5 * floor.tex[(gy * 1.5).astype(int) % 1024, (gx * 1.5).astype(int) % 1024]
    base = np.stack([look * 0.88, look * 0.96, look], -1)
    a, b = np.abs((gx + PITCH / 2) % PITCH - PITCH / 2), np.abs((gy + PITCH / 2) % PITCH - PITCH / 2)
    joint = np.clip((10 - np.minimum(a, b)) / 2.5, 0, 1)[..., None]
    dirty = base * (1 - joint) + joint * np.array([52, 104, 78])
    clean = base * (1 - joint) + joint * np.array([130, 160, 178])
    done = np.zeros((H, 660), np.float32)
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surf)

    def text(x, y, s, size, color=INK, bold=False):
        c.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
        c.set_font_size(size)
        c.set_source_rgb(*color)
        c.move_to(x, y)
        c.show_text(s)

    def paste(img, x, y):
        im = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
        s = cairo.ImageSurface.create_for_data(bytearray(im.tobytes()), cairo.FORMAT_RGB24, im.shape[1], im.shape[0], im.shape[1] * 4)
        c.set_source_surface(s, x, y)
        c.paint()

    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    lead, body, tail = 45, 30 * 32, 100
    upto, view = 0, np.zeros((160, 325), np.uint8)
    for f in range(lead + body + tail):
        i = max(0, min(len(log) - 1, round((f - lead) / body * (len(log) - 1))))
        for q in log[upto:i + 1]:
            if q[3]:
                cv2.circle(done, (round(X(q[8][0])), round(Y(q[8][1]))), 7, 1.0, -1)
            if q[5] is not None:
                view = q[5]
        upto = i + 1
        x, y, h, brush, side, _, r, now, _ = log[i]
        m = cv2.GaussianBlur(done, (5, 5), 0)[..., None]
        c.set_source_rgb(*PAPER)
        c.paint()
        paste(np.clip(dirty * (1 - m) + clean * m, 0, 255).astype(np.uint8), 0, 0)
        if f < lead + body:
            c.save()
            c.translate(X(x), Y(y))
            c.rotate(-h)
            c.scale(K, K)
            for sx in (-1, 1):
                for sy in (-80, 80):
                    c.rectangle(sx * 129 - 22, sy - 60, 45, 120)
                    c.set_source_rgb(0.15, 0.17, 0.17)
                    c.fill()
            c.rectangle(-156, -200, 312, 22)
            c.set_source_rgb(0.2, 0.22, 0.21)
            c.fill()
            c.rectangle(-70, -190, 140, 90)
            c.set_source_rgba(*TEAL, 0.85)
            c.fill()
            c.rectangle(-104, -100, 208, 240)
            c.set_source_rgba(0.9, 0.87, 0.8, 0.75)
            c.fill_preserve()
            c.set_source_rgb(*TEAL)
            c.set_line_width(7)
            c.stroke()
            c.rectangle(side - 7, -50, 14, 100)
            c.set_source_rgb(*((0.9, 0.42, 0.1) if brush else (0.6, 0.65, 0.65)))
            c.fill()
            c.arc(-60, 105, 17, 0, 7)
            c.set_source_rgb(0.8, 0.16, 0.12)
            c.fill()
            c.restore()
        L = 720
        text(L, 98, "PaverBot", 54, bold=True)
        text(L, 136, "A 3D-printed robot that follows", 24, GRAY)
        text(L, 166, "the joints in a patio and brushes", 24, GRAY)
        text(L, 196, "out the moss", 24, GRAY)
        end = f >= lead + body
        say = "Ready" if f < lead else "Finished" if end else f"Brushing joint {r['line']} of {r['lines']}" if brush else "Moving along"
        text(L, 254, say, 34, TEAL, True)
        c.set_source_rgb(0.83, 0.88, 0.87)
        c.rectangle(L, 272, 500, 12)
        c.fill()
        c.set_source_rgb(*TEAL)
        c.rectangle(L, 272, 500 * (1 if end else 0 if f < lead else r["done"]), 12)
        c.fill()
        text(L, 326, "What its camera sees", 21, GRAY)
        paste(cv2.cvtColor(cv2.resize(view, (350, 172), interpolation=cv2.INTER_CUBIC), cv2.COLOR_GRAY2BGR), L, 342)
        text(L, 556, f"{int(now // 60)}:{int(now % 60):02d} of robot time, sped up here", 21, GRAY)
        text(L, 612, "SIMULATION. No robot has been built yet, and nobody", 19, (0.75, 0.16, 0.16), True)
        text(L, 638, "knows how much real moss it gets out.", 19, (0.75, 0.16, 0.16), True)
        surf.flush()
        ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close()
    if ff.wait():
        sys.exit("ffmpeg failed")
    print(f"Saved {out}")


if __name__ == "__main__":
    main(sys.argv[1])
