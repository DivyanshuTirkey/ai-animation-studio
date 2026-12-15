"""Load and validate local studio settings without mutating the source file."""

import json
from dataclasses import dataclass
from pathlib import Path

from studio.foundation.time import ProjectClock


@dataclass(frozen=True)
class ProductionProfile:
    width: int
    height: int
    clock: ProjectClock


def load_profile(path: Path, *, overrides: dict | None = None,
                 preset: str = "final") -> ProductionProfile:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("studio settings must be an object")
    production = data.get("production")
    if not isinstance(production, dict):
        raise ValueError("production must be an object")
    settings = dict(production)
    if preset != "final":
        if preset not in ("preview", "proxy") or not isinstance(data.get(preset, {}), dict):
            raise ValueError(f"invalid preset: {preset}")
        dimensions = data.get(preset, {})
        for key in ("width", "height"):
            if key in dimensions:
                settings[key] = dimensions[key]
    for key, value in (overrides or {}).items():
        if key not in ("width", "height", "fps", "audio_sample_rate"):
            raise ValueError(f"unsupported production override: {key}")
        settings[key] = value
    for key in ("width", "height", "audio_sample_rate"):
        if type(settings.get(key)) is not int or settings[key] <= 0:
            raise ValueError(f"{key} must be a positive integer")
    fps = settings.get("fps")
    if type(fps) not in (int, str):
        raise ValueError("fps must be an integer or rational string")
    return ProductionProfile(
        width=settings["width"],
        height=settings["height"],
        clock=ProjectClock(fps, settings["audio_sample_rate"]),
    )
