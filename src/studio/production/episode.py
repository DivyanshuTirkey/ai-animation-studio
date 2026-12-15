"""Load a versioned episode authored as data and rendered by studio code."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from studio.foundation.assets import AssetRecord
from studio.foundation.contracts import stable_id


@dataclass(frozen=True)
class Scene:
    renderer: str
    seconds: int
    heading: str
    detail: str
    narration: tuple[str, ...]
    voice_direction: str = ""
    shot_id: str = ""
    event_id: str = ""
    script_id: str = ""


@dataclass(frozen=True)
class Cue:
    cue_id: str
    event_id: str
    asset_id: str


@dataclass(frozen=True)
class Episode:
    course: str
    episode_id: str
    title: str
    sources: tuple[str, ...]
    scenes: tuple[Scene, ...]
    source_sha256: str
    revision: int = 1
    assets: tuple[AssetRecord, ...] = ()
    cues: tuple[Cue, ...] = ()


def _required_text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be nonempty text")
    return value.strip()


def _slug(value: object, name: str) -> str:
    try:
        return stable_id(value)
    except ValueError as error:
        raise ValueError(f"{name}: {error}") from error


def _records(data, key, fields):
    entries = data.get(key, [])
    if not isinstance(entries, list):
        raise ValueError(f"{key} must be a list")
    result = {}
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"id", *fields}:
            raise ValueError(f"{key} entries require id and {', '.join(sorted(fields))}")
        key_id = _slug(entry["id"], key)
        if key_id in result:
            raise ValueError(f"duplicate {key} ID: {key_id}")
        result[key_id] = entry
    return result


def _text_list(value: object, name: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise ValueError(f"{name} must be a list of text strings")
    return tuple(_required_text(item, name) for item in value)


def load_episode(path: Path) -> Episode:
    source = path.read_bytes()
    data = json.loads(source)
    if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] not in (1, 2):
        raise ValueError("episode version must be 1 or 2")
    legacy = data["version"] == 1
    revision = data.get("revision", 1)
    if type(revision) is not int or revision < 1:
        raise ValueError("revision must be a positive integer")
    if legacy and set(data).intersection({"shots", "timeline", "script", "assets", "cues"}):
        raise ValueError("production contracts require episode version 2")
    if not legacy:
        extra = set(data) - {"version", "revision", "course", "id", "title", "sources",
                             "shots", "timeline", "script", "assets", "cues"}
        if extra:
            raise ValueError(f"unsupported episode fields: {sorted(extra)}")
    scripts = {key: _text_list(row["narration"], key) for key, row in
               _records(data, "script", {"narration"}).items()}
    assets = {}
    for key, row in _records(data, "assets", {"path", "sha256", "source", "rights_status"}).items():
        asset = AssetRecord(key, path.parent / _required_text(row["path"], "asset path"),
                            _required_text(row["sha256"], "asset hash"),
                            _required_text(row["source"], "asset source"),
                            _required_text(row["rights_status"], "rights status"))
        if asset.rights_status == "rejected" or asset.path.suffix.lower() != ".wav":
            raise ValueError(f"unsupported or rejected WAV asset: {key}")
        if not asset.verify():
            raise ValueError(f"asset checksum mismatch: {key}")
        assets[key] = asset
    scenes = data.get("scenes" if legacy else "shots")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("episode needs at least one scene")

    parsed_scenes = {}
    events = set()
    for index, scene in enumerate(scenes, 1):
        label = f"scene {index}"
        if not isinstance(scene, dict):
            raise ValueError(f"{label} must be an object")
        if not legacy:
            extra = set(scene) - {"id", "renderer", "seconds", "heading", "detail", "voice_direction",
                                  "script_id", "event_id", "narration"}
            if extra:
                raise ValueError(f"unsupported {label} fields: {sorted(extra)}")
        shot_id = _slug(scene.get("id", f"shot-{index}" if legacy else None), "shot ID")
        event_id = _slug(scene.get("event_id", shot_id), "event ID")
        if shot_id in parsed_scenes or event_id in events:
            raise ValueError(f"duplicate shot or event ID at {shot_id}")
        events.add(event_id)
        script_id = ""
        narration = _text_list(scene.get("narration", []), f"{label} narration")
        if "script_id" in scene:
            script_id = _slug(scene["script_id"], "script ID")
            if script_id not in scripts or "narration" in scene:
                raise ValueError(f"unknown or ambiguous script reference: {script_id}")
            narration = scripts[script_id]
        seconds = scene.get("seconds")
        if type(seconds) is not int or seconds < 1:
            raise ValueError(f"{label} seconds must be a positive integer")
        detail = scene.get("detail", "")
        if not isinstance(detail, str):
            raise ValueError(f"{label} detail must be text")
        voice_direction = scene.get("voice_direction", "")
        if not isinstance(voice_direction, str):
            raise ValueError(f"{label} voice_direction must be text")
        parsed_scenes[shot_id] = Scene(
            renderer=_required_text(scene.get("renderer"), f"{label} renderer"),
            seconds=seconds,
            heading=_required_text(scene.get("heading"), f"{label} heading"),
            detail=detail.strip(),
            narration=narration, shot_id=shot_id, event_id=event_id, script_id=script_id,
            voice_direction=voice_direction.strip(),
        )

    order = _text_list(data.get("timeline", list(parsed_scenes)), "timeline")
    if len(order) != len(parsed_scenes) or set(order) != set(parsed_scenes):
        raise ValueError("timeline must reference each shot exactly once")
    cues = []
    for key, row in _records(data, "cues", {"asset_id", "event_id"}).items():
        event = _slug(row["event_id"], "cue event")
        asset = _slug(row["asset_id"], "cue asset")
        if event not in events or asset not in assets:
            raise ValueError(f"unknown event or asset in cue: {key}")
        cues.append(Cue(key, event, asset))

    return Episode(
        course=_slug(data.get("course"), "course"),
        episode_id=_slug(data.get("id"), "episode id"),
        title=_required_text(data.get("title"), "title"),
        sources=_text_list(data.get("sources", []), "sources"),
        scenes=tuple(parsed_scenes[key] for key in order),
        revision=revision, assets=tuple(assets.values()), cues=tuple(cues),
        source_sha256=hashlib.sha256(source).hexdigest(),
    )
