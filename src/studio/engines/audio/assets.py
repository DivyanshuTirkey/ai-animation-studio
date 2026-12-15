"""Local WAV storage, technical metadata and independent asset approvals."""

import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from studio.backends.ffmpeg.media import MediaError, _run
from studio.engines.audio.procedural import PRESETS, RATE, VERSION, synthesize


SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
STATUSES = {"pending", "approved", "rejected"}


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"Cannot read {path}: {error}") from error


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def probe(path):
    return json.loads(_run("ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)))["streams"]


def read_audio(path):
    streams = [stream for stream in probe(path) if stream["codec_type"] == "audio"]
    if len(streams) != 1 or streams[0]["channels"] not in (1, 2):
        raise ValueError(f"Expected one mono or stereo audio stream in {path}")
    stream = streams[0]
    raw = _run("ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-map", "0:a:0",
               "-ar", str(RATE), "-f", "f32le", "pipe:1")
    data = np.frombuffer(raw, dtype="<f4").reshape(-1, stream["channels"])
    if not data.size or not np.isfinite(data).all():
        raise ValueError(f"Audio is empty or contains non-finite samples: {path}")
    return data, stream


def write_wav(path, samples, codec="pcm_s24le"):
    if samples.ndim == 1:
        samples = samples[:, None]
    if not samples.size or not np.isfinite(samples).all():
        raise ValueError(f"Audio is empty or contains non-finite samples: {path}")
    if codec != "pcm_f32le" and np.max(np.abs(samples)) >= 1:
        raise ValueError(f"Audio would clip during PCM export: {path}")
    process = subprocess.run(
        ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "f32le", "-ar", str(RATE),
         "-ac", str(samples.shape[1]), "-i", "pipe:0", "-c:a", codec, str(path)],
        input=samples.astype("<f4", copy=False).tobytes(), capture_output=True,
    )
    if process.returncode:
        raise MediaError(process.stderr.decode(errors="replace"))


def identifier(value, label):
    if not isinstance(value, str) or not SLUG.fullmatch(value):
        raise ValueError(f"{label} must contain only letters, numbers, underscores and hyphens")
    return value


def check_review(record, label, mode):
    for field, evidence in (("rights", "license_evidence"), ("quality", "reviewer")):
        decision = record.get(field)
        if not isinstance(decision, dict) or decision.get("status") not in STATUSES:
            raise ValueError(f"{label} requires a valid {field} status")
        status = decision["status"]
        if status == "rejected" or (mode == "publish" and status != "approved"):
            raise ValueError(f"{label} has {status} {field} and cannot be used in {mode} mode")
        if status == "approved" and not str(decision.get(evidence) or "").strip():
            raise ValueError(f"{label} requires {field}.{evidence} for approval")
    if not isinstance(record["rights"].get("attribution", ""), str):
        raise ValueError(f"{label} attribution must be text")


def ingest(path, metadata, library):
    if not isinstance(metadata, dict):
        raise ValueError("Asset metadata must be an object")
    asset_id = identifier(metadata.get("asset_id"), "asset_id")
    if metadata.get("kind") not in {"sfx", "music", "ambience"}:
        raise ValueError(f"Invalid asset kind for {asset_id}")
    if not isinstance(metadata.get("source"), dict) or not metadata["source"].get("type"):
        raise ValueError(f"Missing source provenance for {asset_id}")
    if not isinstance(metadata.get("tags", []), list) or not all(
        isinstance(tag, str) for tag in metadata.get("tags", [])
    ):
        raise ValueError("Asset tags must be a list of strings")
    check_review(metadata, asset_id, "draft")
    if path.suffix.lower() != ".wav":
        raise ValueError("Ingest expects a WAV source")
    records = library / "records"
    records.mkdir(parents=True, exist_ok=True)
    target = records / f"{asset_id}.json"
    with tempfile.TemporaryDirectory(dir=library) as temporary:
        stage = Path(temporary)
        wav = stage / "source.wav"
        shutil.copyfile(path, wav)
        audio, stream = read_audio(wav)
        sha = digest(wav)
        media = library / "objects" / f"{sha}.wav"
        media.parent.mkdir(exist_ok=True)
        try:
            media.hardlink_to(wav)
        except FileExistsError:
            if digest(media) != sha:
                raise ValueError(f"Corrupt stored object {media}")
        record = {**metadata, "schema_version": 1, "path": f"objects/{sha}.wav", "sha256": sha,
                  "sample_rate_hz": int(stream["sample_rate"]), "channels": stream["channels"],
                  "duration_samples": len(audio), "duration_sample_rate_hz": RATE}
        if target.exists():
            if read_json(target) != record:
                raise ValueError(f"Asset ID {asset_id} already exists. Use a new revision.")
            return target
        source = stage / "record.json"
        write_json(source, record)
        target.hardlink_to(source)
    return target


def generate(preset, seed, library):
    if preset not in PRESETS or type(seed) is not int or not 0 <= seed < 2**64:
        raise ValueError("Choose a procedural preset and a nonnegative 64-bit seed")
    kind, _ = PRESETS[preset]
    asset_id = f"{preset}-{seed}-v1"
    existing = library / "records" / f"{asset_id}.json"
    if existing.is_file():
        record = read_json(existing)
        expected = {"type": "procedural", "algorithm": VERSION, "preset": preset, "seed": seed}
        if record.get("source") != expected:
            raise ValueError(f"Source changed for {asset_id}. Use a new asset revision.")
        resolve(asset_id, library, "draft")
        return existing
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / "source.wav"
        write_wav(path, synthesize(preset, seed))
        return ingest(path, {
            "asset_id": asset_id, "kind": kind, "tags": preset.split("_"),
            "source": {"type": "procedural", "algorithm": VERSION, "preset": preset, "seed": seed},
            "rights": {"status": "approved", "license_evidence": "Original synthesis in studio/engines/audio/procedural.py"},
            "quality": {"status": "pending", "notes": "Requires listening review"},
        }, library)


def resolve(asset_id, library, mode):
    record = read_json(library / "records" / f"{identifier(asset_id, 'asset_id')}.json")
    if record.get("schema_version") != 1 or record.get("asset_id") != asset_id:
        raise ValueError(f"Invalid asset record for {asset_id}")
    check_review(record, asset_id, mode)
    sha = record.get("sha256", "")
    if not isinstance(sha, str) or not re.fullmatch("[a-f0-9]{64}", sha):
        raise ValueError(f"Invalid asset hash for {asset_id}")
    path = library / "objects" / f"{sha}.wav"
    if not path.is_file() or digest(path) != sha:
        raise ValueError(f"Missing or corrupt audio for {asset_id}")
    return record, path


def approve(asset_id, library, reviewer, license_evidence=None, attribution=""):
    record, _ = resolve(asset_id, library, "draft")
    record["quality"] = {"status": "approved", "reviewer": reviewer}
    if license_evidence:
        from datetime import date

        record["rights"] = {"status": "approved", "license_evidence": license_evidence,
                            "reviewed_on": date.today().isoformat(), "attribution": attribution}
    check_review(record, asset_id, "draft")
    target = library / "records" / f"{asset_id}.json"
    with tempfile.TemporaryDirectory(dir=target.parent) as work:
        staged = Path(work) / "record.json"
        write_json(staged, record)
        staged.replace(target)
    return target
