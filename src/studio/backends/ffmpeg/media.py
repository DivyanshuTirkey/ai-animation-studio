"""Local speech and media adapters for the episode pipeline."""

import json
import shutil
import subprocess
from fractions import Fraction
from pathlib import Path
from typing import Iterable

from studio.foundation.colour_management import HD_VIDEO


class MediaError(RuntimeError):
    pass


def _run(program: str, *args: str, cwd: Path | None = None) -> bytes:
    result = subprocess.run(
        [program, *args], cwd=cwd, capture_output=True, check=False,
    )
    if result.returncode:
        detail = result.stderr.decode(errors="replace").strip()
        raise MediaError(f"{program} failed ({result.returncode}): {detail}")
    return result.stdout


def check_dependencies(require_flite: bool = True) -> None:
    for program in ("ffmpeg", "ffprobe"):
        if not shutil.which(program):
            raise MediaError(f"{program} was not found on PATH")
    filters = _run("ffmpeg", "-hide_banner", "-filters").decode()
    encoders = _run("ffmpeg", "-hide_banner", "-encoders").decode()
    if require_flite and not any("flite" in line.split()[:3] for line in filters.splitlines()):
        raise MediaError("FFmpeg was built without the Flite speech filter (libflite)")
    available = {parts[1] for line in encoders.splitlines() if len(parts := line.split()) > 1}
    missing = {"libx264", "aac"} - available
    if missing:
        raise MediaError(f"FFmpeg is missing encoders: {', '.join(sorted(missing))}")


def synthesize(text: str, work: Path, sample_rate: int) -> bytes:
    script = work / "flite-input.txt"
    script.write_text(text, encoding="utf-8")
    pcm = _run(
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i",
        f"flite=textfile={script.name}:voice=slt", "-ar", str(sample_rate),
        "-ac", "1", "-f", "s16le", "pipe:1", cwd=work,
    )
    if not pcm or len(pcm) % 2:
        raise MediaError("Flite produced invalid or empty narration audio")
    return pcm


def encode_frames(
    frames: Iterable[bytes], size: tuple[int, int], fps: int | Fraction, audio: Path | None, target: Path,
) -> None:
    width, height = size
    log = target.with_suffix(".log")
    with log.open("w+b") as errors, subprocess.Popen(
        ["ffmpeg", "-v", "error", "-nostdin", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-video_size", f"{width}x{height}", "-framerate", str(fps), "-i", "pipe:0",
         *(["-i", str(audio), "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac",
            "-b:a", "128k"] if audio else ["-an"]),
         "-vf", f"scale=out_color_matrix={HD_VIDEO.matrix}:out_range=tv",
         "-color_primaries", HD_VIDEO.primaries, "-color_trc", HD_VIDEO.transfer,
         "-colorspace", HD_VIDEO.matrix, "-color_range", "tv", "-c:v", "libx264",
         "-threads", "4", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-video_track_timescale", str(fps.numerator), "-movflags", "+faststart", str(target)],
        stdin=subprocess.PIPE, stderr=errors,
    ) as encoder:
        assert encoder.stdin is not None
        try:
            with encoder.stdin:
                for frame in frames:
                    encoder.stdin.write(frame)
        except BrokenPipeError:
            pass  # FFmpeg's log below contains the encoder error.
        except BaseException:
            encoder.kill()
            raise
        if encoder.wait():
            errors.seek(0)
            detail = errors.read().decode(errors="replace").strip()
            raise MediaError(f"Could not encode {target.name}: {detail}")
    log.unlink()


def verify_video(path: Path, size: tuple[int, int], fps: int | Fraction, frames: int, rate: int) -> None:
    data = json.loads(_run(
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path),
    ))
    streams = data.get("streams", [])
    if len(streams) != 2:
        raise MediaError(f"Expected one video and one audio stream in {path.name}")
    video, audio = streams
    duration = frames / fps
    if (
        video.get("codec_name") != "h264"
        or (video["width"], video["height"]) != size
        or Fraction(video["avg_frame_rate"]) != fps
        or int(video["nb_frames"]) != frames
        or video.get("pix_fmt") != "yuv420p"
        or abs(float(video["duration"]) - duration) > 1 / fps
        or audio.get("codec_name") != "aac"
        or int(audio["sample_rate"]) != rate
        or abs(float(audio["duration"]) - duration) > 1 / fps
    ):
        raise MediaError(f"Unexpected media streams in {path.name}")
    _run("ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-f", "null", "-")
