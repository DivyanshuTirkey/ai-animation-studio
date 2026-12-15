"""Cue validation and sample-accurate mixing for the four soundtrack buses."""

import math
import random
from fractions import Fraction

import numpy as np
from scipy.signal import lfilter

from studio.engines.audio import assets
from studio.engines.audio.procedural import RATE, edges
from studio.foundation.time import ProjectClock


BUSES = ("narration", "music", "sfx", "ambience")


def integer(value, label, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{label} must be an integer >= {minimum}")
    return value


def number(value, label, low, high):
    if type(value) not in (float, int) or not low <= value <= high:
        raise ValueError(f"{label} must be a number from {low} to {high}")
    return value


def frame_sample(frame, fps):
    return ProjectClock(Fraction(fps), RATE).frame_to_sample(frame)


def _flag(spec, key, default=False):
    value = spec.get(key, default)
    if type(value) is not bool:
        raise ValueError(f"{key} must be true or false")
    return value


def _stereo(audio, pan):
    if audio.shape[1] == 2:
        if pan:
            raise ValueError("Stereo audio preserves its source balance. Remove its pan setting.")
        return audio
    angle = (pan + 1) * math.pi / 4
    return audio * np.array((math.cos(angle), math.sin(angle)), dtype=np.float32)


def _read_words(spec, parent, count, audio_sha256):
    if "words" not in spec:
        return
    if not isinstance(spec["words"], str):
        raise ValueError("Narration words must point to a words.json file")
    data = assets.read_json(parent / spec["words"])
    if data.get("time_unit") != "seconds" or not isinstance(data.get("words"), list):
        raise ValueError("Expected existing words.json timestamps in seconds")
    if "audio_sha256" in data and data["audio_sha256"] != audio_sha256:
        raise ValueError("Narration word timestamps belong to a different WAV revision")
    for word in data["words"]:
        start, end = word.get("start"), word.get("end")
        if start is None and end is None:
            continue
        maximum = count / RATE
        number(start, "word start", 0, maximum)
        number(end, "word end", start, maximum)


def _pick(cue):
    if "variants" not in cue:
        return cue.get("asset_id")
    choices = cue["variants"]
    if not isinstance(choices, list) or not choices or "asset_id" in cue:
        raise ValueError("Provide asset_id or a nonempty variants list")
    choices = [assets.identifier(choice, "variant ID") for choice in choices]
    return random.Random(integer(cue.get("variant_seed"), "variant_seed")).choice(choices)


def _place(cue, audio, fps, frames, program_length):
    start = frame_sample(integer(cue.get("start_frame"), "start_frame"), fps)
    end = (frame_sample(integer(cue["end_frame"], "end_frame", 1), fps)
           if "end_frame" in cue else program_length)
    offset = integer(cue.get("source_offset_samples", 0), "source offset")
    if start >= end or end > program_length or offset >= len(audio):
        raise ValueError(f"Invalid placement bounds for {cue['id']} within {frames} frames")
    sample_window = end - start
    audio = audio[offset:]
    if _flag(cue, "loop"):
        crossfade = integer(cue.get("loop_crossfade_ms"), "loop_crossfade_ms", 1) * 48
        if crossfade * 2 >= len(audio):
            raise ValueError(f"Loop crossfade too long for {cue['id']}")
        if len(audio) < sample_window:
            step = len(audio) - crossfade
            tiled = np.empty((sample_window, audio.shape[1]), dtype=np.float32)
            tiled[:len(audio)] = audio
            theta = np.linspace(0, math.pi / 2, crossfade, dtype=np.float32)[:, None]
            for start_loop in range(step, sample_window - crossfade, step):
                overlap = tiled[start_loop:start_loop + crossfade]
                overlap[:] = overlap * np.cos(theta) + audio[:crossfade] * np.sin(theta)
                tail = tiled[start_loop + crossfade:start_loop + len(audio)]
                tail[:] = audio[crossfade:crossfade + len(tail)]
            audio = tiled
    count = min(len(audio), sample_window)
    fade_in = integer(cue.get("fade_in_ms", 0), "fade_in_ms") * 48
    fade_out = integer(cue.get("fade_out_ms", 0), "fade_out_ms") * 48
    if fade_in + fade_out > count:
        raise ValueError(f"Fades exceed the audible region for {cue['id']}")
    if count < len(audio) and not fade_out:
        fade_out = min(240, count - fade_in)
    pan = number(cue.get("pan", 0), "pan", -1, 1)
    gain = number(cue.get("gain_db", 0), "gain_db", -96, 12)
    samples = _stereo(edges(audio[:count], fade_in, fade_out), pan) * 10 ** (gain / 20)
    return start, samples, {"start_sample": start, "end_sample": start + count,
                            "region_end_sample": end, "fade_in_samples": fade_in,
                            "fade_out_samples": fade_out}


def _duck(narration, spec):
    depth = number(spec.get("depth_db", 6), "duck depth", 0, 15)
    attack = number(spec.get("attack_ms", 45), "duck attack", 1, 1000)
    release = number(spec.get("release_ms", 360), "duck release", 1, 2000)
    # Use 10 ms RMS blocks for the speech envelope, followed by sample interpolation.
    stride = RATE // 100
    positions = np.arange(0, len(narration), stride)
    counts = np.minimum(stride, len(narration) - positions)
    rms = np.sqrt(np.add.reduceat(np.mean(narration**2, axis=1), positions) / counts)
    active = np.clip((rms - 0.005) / 0.020, 0, 1)
    # Attack responds to new speech, then a slower filter lets support audio return.
    attack_alpha = -math.expm1(-10 / attack)
    release_alpha = -math.expm1(-10 / release)
    envelope = lfilter([attack_alpha], [1, attack_alpha - 1], active)
    for i in range(1, len(envelope)):
        envelope[i] = max(envelope[i], envelope[i - 1] * (1 - release_alpha))
    sample_env = np.interp(np.arange(len(narration)), positions, envelope)
    return (10 ** (-sample_env * depth / 20)).astype(np.float32)[:, None]


def resolve(sheet_path, library, mode):
    spec = assets.read_json(sheet_path)
    if not isinstance(spec, dict) or spec.get("schema_version") != 1 or spec.get("sample_rate_hz") != RATE:
        raise ValueError("Expected cue sheet schema 1 at 48000 Hz")
    episode = assets.identifier(spec.get("episode_id"), "episode_id")
    values = spec.get("fps")
    if not isinstance(values, dict):
        raise ValueError("fps requires integer num and den")
    fps = Fraction(integer(values.get("num"), "fps.num", 1), integer(values.get("den"), "fps.den", 1))
    frames = integer(spec.get("duration_frames"), "duration_frames", 1)
    count = frame_sample(frames, fps)
    if count < 1:
        raise ValueError("Picture timeline is shorter than one audio sample")
    narrator = spec.get("narration")
    if not isinstance(narrator, dict) or not isinstance(narrator.get("path"), str):
        raise ValueError("Narration requires a WAV path and review metadata")
    assets.check_review(narrator, "Narration", mode)
    parent = sheet_path.resolve().parent
    path = parent / narrator["path"]
    if path.suffix.lower() != ".wav":
        raise ValueError("Narration must be a WAV file")
    speech, _ = assets.read_audio(path)
    source_sha = assets.digest(path)
    if mode == "publish" and narrator.get("sha256") != source_sha:
        raise ValueError("Publish narration must match the SHA-256 in the cue sheet")
    _read_words(narrator, parent, len(speech), source_sha)
    offset = integer(narrator.get("start_sample", 0), "narration start")
    if offset + len(speech) > count:
        raise ValueError("Narration ends after picture. Extend picture or revise the cue sheet.")
    buses = {bus: np.zeros((count, 2), dtype=np.float32) for bus in BUSES}
    gain = number(narrator.get("gain_db", 0), "narration gain_db", -96, 12)
    buses["narration"][offset:offset + len(speech)] = _stereo(speech, 0) * 10 ** (gain / 20)
    cues = spec.get("cues")
    if not isinstance(cues, list):
        raise ValueError("cues must be a list")
    used, events, records, locked, cache = set(), set(), {}, [], {}
    for cue in cues:
        if not isinstance(cue, dict):
            raise ValueError("Each cue must be an object")
        cue_id = assets.identifier(cue.get("id"), "cue ID")
        if cue_id in used:
            raise ValueError(f"Duplicate cue {cue_id}")
        used.add(cue_id)
        if "event_id" in cue:
            event = assets.identifier(cue["event_id"], "event ID")
            if event in events:
                raise ValueError(f"Duplicate event {event}")
            events.add(event)
        bus = cue.get("bus")
        if bus not in BUSES[1:]:
            raise ValueError(f"Invalid bus for {cue_id}")
        asset_id = assets.identifier(_pick(cue), "asset ID")
        if asset_id not in cache:
            record, source = assets.resolve(asset_id, library, mode)
            audio, _ = assets.read_audio(source)
            if len(audio) != record.get("duration_samples"):
                raise ValueError(f"Stored sample count differs for {asset_id}")
            records[asset_id], cache[asset_id] = record, audio
        if records[asset_id]["kind"] != bus:
            raise ValueError(f"{asset_id} cannot be placed on the {bus} bus")
        start, samples, timing = _place(cue, cache[asset_id], fps, frames, count)
        buses[bus][start:start + len(samples)] += samples
        locked.append({**cue, "asset_id": asset_id, "sha256": records[asset_id]["sha256"], **timing})
    ducking = spec.get("ducking", {})
    if not isinstance(ducking, dict):
        raise ValueError("ducking must be an object")
    envelope = _duck(buses["narration"], ducking)
    for bus in ("music", "ambience"):
        buses[bus] *= envelope
    return buses, {
        **spec, "mode": mode, "episode_id": episode, "duration_samples": count,
        "narration": {**narrator, "path": str(path), "sha256": source_sha, "start_sample": offset,
                      "end_sample": offset + len(speech)},
        "cues": sorted(locked, key=lambda cue: (cue["start_sample"], cue["id"])),
    }, records
