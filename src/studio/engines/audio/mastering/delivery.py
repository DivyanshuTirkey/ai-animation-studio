"""Measured stereo mastering and picture-preserving delivery."""

import json
import math
import re
import subprocess
from fractions import Fraction

import numpy as np

from studio.backends.ffmpeg.media import MediaError, _run
from studio.engines.audio import assets
from studio.engines.audio.mixing.timeline import frame_sample, number
from studio.engines.audio.procedural import RATE


def _measure(path, filters):
    process = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-i", str(path), "-map", "0:a:0",
         "-af", filters, "-f", "null", "-"], capture_output=True, text=True,
    )
    if process.returncode:
        raise MediaError(f"FFmpeg loudness analysis failed: {process.stderr[-1400:]}")
    reports = re.findall(r"\{\s*\"input_i\"\s*:.*?\}", process.stderr, re.DOTALL)
    if not reports:
        raise MediaError("FFmpeg produced no loudnorm measurement")
    return json.loads(reports[-1])


def _options(target, ceiling):
    return f"loudnorm=I={target}:TP={ceiling}:LRA=11:print_format=json"


def _levels(path, target, ceiling):
    measured = _measure(path, _options(target, ceiling))
    return {"integrated_lufs": float(measured["input_i"]), "true_peak_dbtp": float(measured["input_tp"])}


def master(source, target, count, loudness=-14, ceiling=-1.2):
    first = _measure(source, _options(loudness, ceiling))
    if not all(math.isfinite(float(first[key])) for key in
               ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")):
        raise ValueError("Programme loudness cannot be measured. Check silence, level and duration.")
    filters = ":".join([_options(loudness, ceiling), "linear=true"] + [
        f"measured_{name}={first[key]}" for name, key in (
            ("I", "input_i"), ("TP", "input_tp"), ("LRA", "input_lra"), ("thresh", "input_thresh"),
        )
    ] + [f"offset={first['target_offset']}"])
    process = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-n", "-i", str(source), "-af",
         f"{filters},aresample={RATE},apad,atrim=end_sample={count}", "-c:a", "pcm_s24le", str(target)],
        capture_output=True, text=True,
    )
    if process.returncode:
        raise MediaError(f"FFmpeg mastering failed: {process.stderr[-1400:]}")
    reports = re.findall(r"\{\s*\"input_i\"\s*:.*?\}", process.stderr, re.DOTALL)
    if not reports:
        raise MediaError("FFmpeg produced no mastering report")
    second = json.loads(reports[-1])
    audio, stream = assets.read_audio(target)
    clipped = int(np.count_nonzero(np.abs(audio) >= 1))
    if len(audio) != count or stream["codec_name"] != "pcm_s24le" or stream["channels"] != 2 \
            or int(stream["sample_rate"]) != RATE or clipped:
        raise ValueError("Master failed WAV format, duration or clipping checks")
    levels = _levels(target, loudness, ceiling)
    if abs(levels["integrated_lufs"] - loudness) > 1 or levels["true_peak_dbtp"] > -1:
        raise ValueError(f"Master failed loudness or peak tolerance: {levels}")
    return {**levels, "sample_rate_hz": RATE, "duration_samples": count,
            "clipped_samples": clipped, "nonfinite_samples": 0, "normalization": second["normalization_type"],
            "normalization_input": first, "target_lufs": loudness, "limiter_target_dbtp": ceiling}


def mux(picture, audio, target, locked):
    fps = Fraction(locked["fps"]["num"], locked["fps"]["den"])
    frames = locked["duration_frames"]
    video = [stream for stream in assets.probe(picture) if stream["codec_type"] == "video"]
    if len(video) != 1:
        raise ValueError("Picture must have exactly one video stream")
    stream = video[0]
    expected = frames / float(fps)
    tolerance = 1 / float(fps)
    if (stream.get("nb_frames") != str(frames) or Fraction(stream["avg_frame_rate"]) != fps
            or abs(float(stream.get("duration", "0")) - expected) > tolerance
            or abs(float(stream.get("start_time", "0"))) > 1 / RATE):
        raise ValueError("Picture frame rate, start or frame count disagrees with the cue sheet")
    if frame_sample(frames, fps) != locked["duration_samples"]:
        raise ValueError("Invalid mix timing")
    _run("ffmpeg", "-v", "error", "-nostdin", "-n", "-i", str(picture), "-i", str(audio),
         "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-profile:a", "aac_low",
         "-b:a", "320k", "-movflags", "+faststart", str(target))
    result = {item["codec_type"]: item for item in assets.probe(target)}
    encoded = result["audio"]
    if (encoded["channels"] != 2 or int(encoded["sample_rate"]) != RATE or encoded["codec_name"] != "aac"
            or abs(float(encoded.get("start_time", "0"))) > tolerance
            or abs(float(encoded["duration"]) - expected) > tolerance
            or abs(float(result["video"]["duration"]) - expected) > tolerance
            or result["video"].get("nb_frames") != str(frames)):
        raise ValueError("Mux duration, format or start time failed QC")
    _run("ffmpeg", "-v", "error", "-xerror", "-i", str(target), "-f", "null", "-")
    levels = _levels(target, -14, -1)
    return {**levels, "video_stream_copied": True, "audio_duration_seconds": float(encoded["duration"]),
            "frame_tolerance_seconds": tolerance}
