"""Robot settings, saved in robot.json. Distances are in mm."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path


@dataclass
class RobotConfig:
    port: str = "/dev/serial0"

    wheel_diameter: float = 120.0
    track: float = 258.8
    skid: float = 1.35             # four wheels scrub sideways in a turn, so they must roll further
    counts_per_turn: float = 103 * 11
    invert_left: bool = False
    invert_right: bool = True

    # Everything is measured forward from the middle of the four wheels
    brush_ahead: float = 0.0        # the brush sits in the middle of the wheels
    camera_ahead: float = 139.0
    camera_right: float = 0.0
    px_per_mm: float = 2.5         # in the picture that the software works with
    photo_scale: float = 0.6       # shrinks the camera's photo to that. `paverbot calibrate` sets it
    camera_flip: bool = False      # turn the picture half a turn
    view_width: float = 130.0      # what the software uses of the picture
    view_depth: float = 64.0

    scrub_speed: float = 70.0      # mm/s
    travel_speed: float = 110.0
    turn_speed: float = 0.6        # radians/s
    slide_reach: float = 9.0      # mm the brush can move to each side
    slide_flip: bool = False
    slide_trim: float = 0.0        # mm, added to every side move

    @property
    def counts_per_mm(self) -> float:
        return self.counts_per_turn / (3.141592653589793 * self.wheel_diameter)

    @classmethod
    def load(cls, path) -> "RobotConfig":
        path = Path(path)
        if not path.exists():
            return cls()
        data = json.loads(path.read_text())
        extra = set(data) - {f.name for f in fields(cls)}
        if extra:
            raise ValueError(f"Unknown settings in {path}: {', '.join(sorted(extra))}")
        return cls(**data)

    def save(self, path) -> None:
        Path(path).write_text(json.dumps(asdict(self), indent=2) + "\n")
