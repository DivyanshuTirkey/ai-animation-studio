"""Load a versioned episode authored as data and rendered by studio code."""

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Scene:
    renderer: str
    seconds: int
    heading: str
    detail: str
    narration: tuple[str, ...]
    voice_direction: str = ""


@dataclass(frozen=True)
class Episode:
    course: str
    episode_id: str
    title: str
    sources: tuple[str, ...]
    scenes: tuple[Scene, ...]
    source_sha256: str


def _required_text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be nonempty text")
    return value.strip()


def _slug(value: object, name: str) -> str:
    value = _required_text(value, name)
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value):
        raise ValueError(f"{name} must contain lowercase words or numbers separated by hyphens")
    return value


def _text_list(value: object, name: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise ValueError(f"{name} must be a list of text strings")
    return tuple(_required_text(item, name) for item in value)


def load_episode(path: Path) -> Episode:
    source = path.read_bytes()
    data = json.loads(source)
    if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1:
        raise ValueError("episode version must be 1")
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("episode needs at least one scene")

    parsed_scenes = []
    for index, scene in enumerate(scenes, 1):
        label = f"scene {index}"
        if not isinstance(scene, dict):
            raise ValueError(f"{label} must be an object")
        seconds = scene.get("seconds")
        if type(seconds) is not int or seconds < 1:
            raise ValueError(f"{label} seconds must be a positive integer")
        detail = scene.get("detail", "")
        if not isinstance(detail, str):
            raise ValueError(f"{label} detail must be text")
        voice_direction = scene.get("voice_direction", "")
        if not isinstance(voice_direction, str):
            raise ValueError(f"{label} voice_direction must be text")
        parsed_scenes.append(Scene(
            renderer=_required_text(scene.get("renderer"), f"{label} renderer"),
            seconds=seconds,
            heading=_required_text(scene.get("heading"), f"{label} heading"),
            detail=detail.strip(),
            narration=_text_list(scene.get("narration", []), f"{label} narration"),
            voice_direction=voice_direction.strip(),
        ))

    return Episode(
        course=_slug(data.get("course"), "course"),
        episode_id=_slug(data.get("id"), "episode id"),
        title=_required_text(data.get("title"), "title"),
        sources=_text_list(data.get("sources", []), "sources"),
        scenes=tuple(parsed_scenes),
        source_sha256=hashlib.sha256(source).hexdigest(),
    )
