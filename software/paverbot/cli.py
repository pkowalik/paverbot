"""Command line: `paverbot <command>`."""

from __future__ import annotations

import argparse
import re
import socket
import sys
import threading
import time

from . import __version__
from .config import RobotConfig
from .job import Job, Trouble, plan


def length(text: str) -> float:
    """12in, 305, 305mm or 30cm, in mm."""
    m = re.fullmatch(r"\s*([\d.]+)\s*(mm|cm|in|ft)?\s*", text)
    if not m:
        raise ValueError(f"Give a length like 12in or 305mm, not {text!r}")
    return float(m[1]) * {"mm": 1, None: 1, "cm": 10, "in": 25.4, "ft": 304.8}[m[2]]


def _legs(a):
    legs = plan(length(a.paver_length), length(a.paver_width or a.paver_length), a.along, a.across, a.passes, a.both, a.side)
    n = max(x.line for x in legs)
    metres = sum(x.length * x.passes for x in legs if x.kind == "scrub") / 1000
    print(f"{n} line{'s' if n > 1 else ''}, {a.passes} passes each: about {metres / 0.07 / 60 * 1.3:.0f} min.")
    return legs


def _serve(job, a, close, host="0.0.0.0", shown=None):
    from .web import serve
    server, key = serve(job, host, a.port)
    threading.Thread(target=job.run, daemon=True).start()
    print(f"Open this on your phone:\n\n    http://{shown or socket.gethostname() + '.local'}:{a.port}/#{key}\n\nPress Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        job.running = False
        if job.state != "finished":
            job.stop("Closed")
        for c in close:
            c.close()


def cmd_scrub(a, cfg):
    from .hardware import Camera, PicoLink
    legs = _legs(a)
    print("Dry and swept? Every edge and step blocked with a fixed board? People and pets 10 ft away? Robot over the first crossing, with the joint under its middle?")
    link, cam = PicoLink(cfg), Camera(cfg)
    _serve(Job(cfg, legs, link, cam), a, [link, cam])


def _world(a, cfg):
    from .sim import Floor, World
    f = Floor(length(a.paver_length), length(a.paver_width or a.paver_length), look=a.look, seed=a.seed, leaf=0.02)
    return f, World(cfg, f, a.seed)


def cmd_simulate(a, cfg):
    from .sim import joint_points, run
    legs = _legs(a)
    f, w = _world(a, cfg)
    job = run(Job(cfg, legs, w, w, clock=lambda: w.now), w)
    if job.state != "finished":
        raise Trouble(job.message)
    pts = joint_points(f.along, f.across, a.along, a.across, both=a.both)
    print(f"Finished in {w.now / 60:.0f} min of robot time. The brush touched {f.scrubbed(pts):.0%} of the joints.")
    print("This is a simulation. It can't tell how much moss would really come out.")


def cmd_demo(a, cfg):
    f, w = _world(a, cfg)
    job = Job(cfg, _legs(a), w, w, clock=lambda: w.now)
    step = job.step
    job.step = lambda: (w.tick(), step())
    _serve(job, a, [], "127.0.0.1", "localhost")


def cmd_bench(a, cfg):
    from .hardware import PicoLink
    link = PicoLink(cfg)
    try:
        input("Robot on two blocks, with nothing under its wheels or brush, hands and hair away? Press Enter. Both wheels turn forward ")
        link.clear()
        s0 = link.status()
        for _ in range(40):
            link.drive(50, 50)
            time.sleep(0.1)
        link.drive(0, 0)
        s = link.status()
        print(f"Left rolled {s.left - s0.left:+.0f} mm and right {s.right - s0.right:+.0f} mm. Both should be near +190.")
        input("Press Enter. The brush slides right, then left, then to the middle ")
        for mm in (8, -8, 0):
            link.slide(mm)
            time.sleep(1.2)
        input("Press Enter. The brush comes down and spins for 10 seconds. Press the red button before it ends ")
        link.clear()
        link.scrub(True)
        for _ in range(100):
            link.drive(0, 0)
            s = link.status()
            print(f"\rbrush {s.amps:.2f} A  power {'on ' if s.power else 'OFF'}  {'JAMMED' if s.jammed else ''}   ", end="")
            time.sleep(0.1)
        for what, name, word in (("Press one end of the bumper", "bumped", "BUMP"), ("Press the other end", "bumped", "BUMP"),
                                 ("Uncover one drop sensor, with nothing below it", "drop", "DROP"), ("Now the other one", "drop", "DROP"),
                                 ("Tip up the back by about 10 degrees", "tipped", "TILT"), ("Now the front", "tipped", "TILT"),
                                 ("Now one side", "tipped", "TILT"), ("Now the other side", "tipped", "TILT")):
            input(f"\n{what}, then press Enter ")
            print("  noticed" if getattr(link.status(), name) else f"  NOT NOTICED. Don't use the robot until {word} works")
        print("\nIt should draw well under 0.5 A in the air. After the red button, nothing may move again by itself.")
    finally:
        link.close()


def cmd_look(a, cfg):
    import cv2

    from .hardware import Camera
    from .vision import find_crossing, find_line, prepare
    cam = Camera(cfg)
    try:
        img = prepare(cam.photo(), cfg)
        cv2.imwrite(a.photo, img)
        q = find_line(img, cfg)
        print(f"Saved {a.photo}. " + (f"Line {q.at:+.1f} mm to the right, {'lighter' if q.contrast > 0 else 'darker'} than the paver."
                                      if q else "No line found."))
        if q and (x := find_crossing(img, cfg, q.angle, q.contrast < 0)):
            print(f"Crossing {x.at:+.1f} mm ahead of the middle.")
    finally:
        cam.close()


def cmd_calibrate(a, cfg):
    """Two pencil marks a known distance apart set the scale."""
    import cv2

    from .hardware import Camera
    cam = Camera(cfg)
    try:
        cv2.imwrite(a.photo, cam.photo())
    finally:
        cam.close()
    print(f"Saved {a.photo}. It must show a ruler lying across the ground under the camera. Open it in an image program.")
    p = [float(v) for v in input("Columns (x) of two marks 100 mm apart, like 82 690: ").split()]
    k = abs(p[1] - p[0]) / 100
    if not 2 < k < 12:
        raise ValueError(f"{k:.2f} pixels per mm can't be right. Check the numbers")
    cfg.photo_scale = round(cfg.px_per_mm / k, 5)
    cfg.save(a.config)
    print(f"{k:.2f} pixels per mm. Saved to {a.config}")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="paverbot", description="Follow paver joints and brush the moss out.")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--config", default="robot.json")
    p.add_argument("--port", type=int, default=8080)
    sub = p.add_subparsers(dest="command", required=True)

    def add(name, fn, text, floor=False, sim=False):
        s = sub.add_parser(name, help=text, description=text)
        s.set_defaults(fn=fn)
        if floor:
            s.add_argument("--paver-length", default="12in", help="middle of one line to the middle of the next, along the first line")
            s.add_argument("--paver-width", help="the same, across. Leave it out for square pavers")
            s.add_argument("--along", type=int, default=4, help="pavers along each joint")
            s.add_argument("--across", type=int, default=2, help="pavers across. 0 brushes one joint")
            s.add_argument("--passes", type=int, default=2)
            s.add_argument("--both", action="store_true", help="then brush the joints that cross them")
            s.add_argument("--side", choices=["left", "right"], default="right", help="where the other lines are, seen from the start")
        if sim:
            s.add_argument("--look", choices=["concrete", "charcoal", "stone", "clay"], default="concrete")
            s.add_argument("--seed", type=int, default=1)
        return s
    add("brush", cmd_scrub, "brush a patio", True)
    add("simulate", cmd_simulate, "brush a made-up patio", True, True)
    add("demo", cmd_demo, "try the phone page with a simulated robot", True, True)
    add("bench", cmd_bench, "test the wheels, brush and every stop, on two blocks")
    s = add("look", cmd_look, "take one photo and say what the robot sees")
    s.add_argument("--photo", default="look.png")
    s = add("calibrate", cmd_calibrate, "set the camera's scale with a ruler")
    s.add_argument("--photo", default="ruler.png")
    a = p.parse_args(argv)
    try:
        a.fn(a, RobotConfig.load(a.config))
    except (ValueError, RuntimeError, OSError, TimeoutError) as e:
        print(f"paverbot: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
