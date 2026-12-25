"""The real motor board and camera."""

from __future__ import annotations

import math
import threading
import time

from .config import RobotConfig
from .job import Status


class PicoLink:
    def __init__(self, cfg: RobotConfig):
        import serial
        self.cfg, self._lock = cfg, threading.Lock()
        self.ser = serial.Serial(cfg.port, 115200, timeout=0.3)
        time.sleep(0.2)
        hello = self._ask("V")
        if not hello.startswith("PAVERBOT"):
            raise RuntimeError(f"Unexpected reply from the motor board: {hello!r}")

    def _ask(self, line: str) -> str:
        with self._lock:
            self.ser.reset_input_buffer()
            self.ser.write((line + "\n").encode())
            reply = self.ser.readline().decode(errors="replace").strip()
        if not reply:
            raise TimeoutError("No reply from the motor board")
        if reply.startswith("ERR"):
            raise RuntimeError(f"The motor board refused {line!r}: {reply}")
        return reply

    def drive(self, left: float, right: float) -> None:
        k, c = self.cfg.counts_per_mm, self.cfg
        l, r = round(left * k), round(right * k)
        self._ask(f"D {-l if c.invert_left else l} {-r if c.invert_right else r}")

    def scrub(self, on: bool) -> None:
        self._ask(f"B {int(on)}")

    def slide(self, mm: float) -> None:
        c = self.cfg
        mm = max(-c.slide_reach, min(c.slide_reach, mm + c.slide_trim))
        self._ask(f"S {round(10 * (-mm if c.slide_flip else mm))}")

    def clear(self) -> None:
        self._ask("C")

    def status(self) -> Status:
        p = [int(v) for v in self._ask("Q").split()[1:11]]
        k, c = self.cfg.counts_per_mm, self.cfg
        l, r = p[0] / k, p[1] / k
        return Status(-l if c.invert_left else l, -r if c.invert_right else r, math.radians(p[7] / 100),
                      bool(p[2]), bool(p[3]), bool(p[4]), bool(p[8]), bool(p[9]), bool(p[5]), p[6] / 1000)

    def close(self) -> None:
        for line in ("B 0", "D 0 0"):
            try:
                self._ask(line)
            except (RuntimeError, TimeoutError):
                pass
        self.ser.close()


class Camera:
    def __init__(self, cfg: RobotConfig):
        from picamera2 import Picamera2
        self.cam = Picamera2()
        self.cam.configure(self.cam.create_video_configuration(main={"size": (768, 432), "format": "YUV420"}, buffer_count=2))
        self.cam.start()
        # The ground is 103 mm away. Daylight changes, so the exposure adjusts itself, but stays short enough not to blur
        self.cam.set_controls({"AfMode": 0, "LensPosition": 9.7, "AeEnable": True, "FrameDurationLimits": (33333, 33333), "AeExposureMode": 1})
        time.sleep(0.5)

    def photo(self):
        return self.cam.capture_array("main")[:432, :768]          # brightness only

    def close(self):
        self.cam.stop()
