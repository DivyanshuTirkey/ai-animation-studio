"""Build an unapproved, data-bound PAM-001 embedding-lookup scene proof."""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
import wave
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from pathlib import Path

_source_root = Path(__file__).resolve().parents[3]
if (_source_root / "scripts/research/prepare_pam_001_hyperframes.py").is_file():
    sys.path.insert(0, str(_source_root))

from scripts.research.prepare_pam_001_hyperframes import prepare
from scripts.research.render_pam_001_lookup_preview import binding
from studio.foundation.assets import digest
from studio.foundation.storage import write_json_atomic
from studio.foundation.time import ProjectClock


NAR004 = ("The model uses that integer to select a row from its embedding matrix. "
          "In this particular model, each row contains five hundred and seventy-six "
          "learned numerical values. Together, those values form an input embedding vector.")
DURATION_SECONDS = 20
CLOCK = ProjectClock(Fraction(24, 1), 48_000)
CAPTION_BREAKS = (5, 13, 19, 24, 27, 31, 35)


def _word_key(word: str) -> str:
    return word.strip(".,?!:;\"'“”").casefold()


def _frame(seconds: float) -> int:
    if not isinstance(seconds, (int, float)) or isinstance(seconds, bool) or seconds < 0:
        raise ValueError("alignment time must be nonnegative")
    sample = int((Decimal(str(seconds)) * CLOCK.sample_rate).to_integral_value(rounding=ROUND_HALF_UP))
    return CLOCK.sample_to_frame(sample)


def _words(audio: Path, alignment: Path, audio_seconds: float) -> list[dict]:
    data = json.loads(alignment.read_text(encoding="utf-8"))
    if data.get("aligner") != "whisperx" or data.get("audio_sha256") != digest(audio):
        raise ValueError("alignment does not match the exact narration WAV")
    words = data.get("words")
    if not isinstance(words, list) or len(words) != len(NAR004.split()):
        raise ValueError("aligned word count differs from NAR-004")
    expected = [_word_key(word) for word in NAR004.split()]
    if [_word_key(row.get("word", "")) for row in words] != expected:
        raise ValueError("aligned words differ from NAR-004")
    previous = 0.0
    for row in words:
        start, end = row.get("start"), row.get("end")
        if (not isinstance(start, (int, float)) or not isinstance(end, (int, float)) or
                not math.isfinite(start) or not math.isfinite(end) or
                start < previous or end <= start or end > audio_seconds + 0.05):
            raise ValueError("missing, overlapping, or invalid word timestamp")
        previous = end
    return words


def _find(words: list[dict], token: str, after: int = -1) -> tuple[int, dict]:
    for index in range(after + 1, len(words)):
        if _word_key(words[index]["word"]) == token:
            return index, words[index]
    raise ValueError(f"missing aligned anchor: {token}")


def _srt_time(frame: int) -> str:
    milliseconds = round(frame * 1000 / 24)
    hours, milliseconds = divmod(milliseconds, 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    seconds, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{milliseconds:03}"


def _captions(words: list[dict]) -> str:
    # Reviewed NAR-004 phrase groups prevent a lone "matrix" caption and keep
    # "select a row" together. These indices apply only to the locked text above.
    groups, start = [], 0
    for end in CAPTION_BREAKS:
        groups.append(words[start:end])
        start = end
    entries = []
    for index, group in enumerate(groups, 1):
        start = _frame(group[0]["start"])
        end = max(start + 1, _frame(group[-1]["end"]))
        entries.append(f"{index}\n{_srt_time(start)} --> {_srt_time(end)}\n"
                       f"{' '.join(word['word'] for word in group)}\n")
    return "\n".join(entries)


def compile_scene04(trace_dir: Path, audio: Path, alignment: Path, work: Path) -> dict:
    """Validate source and narration, then resolve both picture cues to one clock."""
    trace_dir, audio, alignment, work = (path.resolve() for path in
                                         (trace_dir, audio, alignment, work))
    scene = binding(trace_dir)
    with wave.open(str(audio), "rb") as wav:
        if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (48_000, 1, 2):
            raise ValueError("NAR-004 must be mono PCM16 at 48 kHz")
        if wav.getnframes() > CLOCK.frame_to_sample(DURATION_SECONDS * 24):
            raise ValueError("NAR-004 is longer than the scene")
        samples = wav.getnframes()
    voice_manifest_path = audio.with_suffix(".json")
    voice_generation = None
    if voice_manifest_path.is_file():
        voice_generation = json.loads(voice_manifest_path.read_text(encoding="utf-8"))
        if (voice_generation.get("wav_sha256") != digest(audio) or
                voice_generation.get("text") != NAR004 or
                voice_generation.get("sample_rate") != 48_000 or
                voice_generation.get("status") != "provisional_unreviewed"):
            raise ValueError("voice generation manifest does not match the exact NAR-004 WAV")
    words = _words(audio, alignment, samples / CLOCK.sample_rate)
    select_index, _ = _find(words, "select")
    row_index, row = _find(words, "row", select_index)
    _, numerical = _find(words, "numerical", row_index)
    _, vector = _find(words, "vector", row_index)
    row_frame, numerical_frame = _frame(row["start"]), _frame(numerical["start"])
    if not 36 <= row_frame < numerical_frame < _frame(vector["start"]):
        raise ValueError("narration anchors do not support the lookup reveal")
    timing = {"context": 0.2, "input": 0.4, "tokens": 0.55, "selected": 1.2,
              "id": 1.0, "table": 1.4,
              "row": float(CLOCK.seconds_at_frame(row_frame)),
              "vector": float(CLOCK.seconds_at_frame(numerical_frame))}
    work.mkdir(parents=True, exist_ok=True)
    composition = prepare(trace_dir, work / "composition", duration=DURATION_SECONDS,
                          timing=timing)
    (work / "captions.srt").write_text(_captions(words), encoding="utf-8")
    plan = {
        "schema_version": 1, "episode_id": "PAM-001", "scene_id": "PAM-001-SC-004",
        "status": "engineering_prototype_unreviewed", "duration_frames": 480,
        "fps": 24, "sample_rate": 48_000, "narration_samples": samples,
        "narration_sha256": digest(audio), "alignment_sha256": digest(alignment),
        "voice_generation": ({"manifest_sha256": digest(voice_manifest_path),
                              "seed": voice_generation.get("seed"),
                              "model_weight_sha256": voice_generation.get("model_weight_sha256"),
                              "approval": voice_generation.get("approval")}
                             if voice_generation else None),
        "trace_sha256": scene["trace_sha256"],
        "validation_report_sha256": scene["validation_report_sha256"],
        "selected_token_id": scene["selected_token_id"],
        "events": [
            {"id": "EVT-004", "action": "select_embedding_row", "frame": row_frame,
             "sample": CLOCK.frame_to_sample(row_frame), "spoken_anchor": "row"},
            {"id": "EVT-005", "action": "reveal_measured_values", "frame": numerical_frame,
             "sample": CLOCK.frame_to_sample(numerical_frame), "spoken_anchor": "numerical"},
        ],
        "composition": composition,
        "limitations": ["Provisional, unapproved Qwen voice.",
                        *([] if voice_generation else ["Voice generation settings were not recorded."]),
                        "Fallback fonts and unapproved brand treatment.",
                        "No sound effects or music; analytical silence is intentional.",
                        "Scientific, creative, rights, and owner reviews remain open."],
    }
    write_json_atomic(work / "plan.json", plan)
    return plan


def _command(argv: list[str], cwd: Path, environment: dict | None = None) -> str:
    result = subprocess.run(argv, cwd=cwd, env=environment, text=True,
                            capture_output=True, timeout=600, check=False)
    if result.returncode:
        raise RuntimeError(f"{argv[0]} failed: {(result.stderr or result.stdout)[-1200:]}")
    return result.stdout + result.stderr


def _frame_region(video: Path, frame: int, region: tuple[int, int, int, int]) -> bytes:
    x, y, width, height = region
    filter_graph = (f"select=eq(n\\,{frame}),crop={width}:{height}:{x}:{y},format=rgb24")
    result = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", filter_graph,
                             "-frames:v", "1", "-f", "rawvideo", "pipe:1"],
                            capture_output=True, timeout=30, check=True)
    if len(result.stdout) != width * height * 3:
        raise ValueError(f"could not decode visual event frame {frame}")
    return result.stdout


def _visual_event_change(video: Path, frame: int,
                         region: tuple[int, int, int, int], minimum: float) -> float:
    before = _frame_region(video, frame - 1, region)
    after = _frame_region(video, frame + 8, region)
    change = sum(abs(a - b) for a, b in zip(before, after)) / len(before)
    if change < minimum:
        raise ValueError(f"visual action at frame {frame} was not observed in the rendered picture")
    return round(change, 3)


def build_scene04(trace_dir: Path, audio: Path, alignment: Path, work: Path,
                  renderer: Path, output: Path) -> dict:
    trace_dir, audio, alignment, work, renderer, output = (path.resolve() for path in
                                                           (trace_dir, audio, alignment, work,
                                                            renderer, output))
    plan = compile_scene04(trace_dir, audio, alignment, work)
    if not renderer.is_file():
        raise FileNotFoundError(f"HyperFrames CLI missing: {renderer}")
    browser = shutil.which("google-chrome") or shutil.which("chromium")
    environment = {**os.environ, "HYPERFRAMES_NO_TELEMETRY": "1",
                   "XDG_CACHE_HOME": str((work / "xdg-cache").resolve())}
    if browser:
        environment["PUPPETEER_EXECUTABLE_PATH"] = browser
    composition = work / "composition"
    _command([str(renderer), "check", str(composition)], work, environment)
    picture = work / "picture.mp4"
    _command([str(renderer), "render", str(composition), "--fps", "24", "--workers", "1",
              "--no-browser-gpu", "--output", str(picture)], work, environment)
    master = work / "narration-master.wav"
    _command(["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(audio),
              "-af", "highpass=f=75,acompressor=threshold=0.125:ratio=2:attack=12:release=100,"
              "loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000,apad,atrim=end_sample=960000",
              "-ac", "1", "-c:a", "pcm_s16le", str(master)], work)
    volume_report = _command(["ffmpeg", "-hide_banner", "-nostats", "-i", str(master),
                              "-af", "volumedetect", "-f", "null", "-"], work)
    peak_match = re.search(r"max_volume:\s*([-\d.]+) dB", volume_report)
    if not peak_match or float(peak_match.group(1)) >= 0:
        raise ValueError("narration master has clipping or no measurable peak")
    master_peak_dbfs = float(peak_match.group(1))
    output.parent.mkdir(parents=True, exist_ok=True)
    _command(["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(picture),
              "-i", str(master), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
              "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(output)], work)
    probe = json.loads(_command(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                                 "-of", "json", str(output)], work))
    video = next(row for row in probe["streams"] if row["codec_type"] == "video")
    sound = next(row for row in probe["streams"] if row["codec_type"] == "audio")
    if (video["width"], video["height"], video["r_frame_rate"],
            int(video["nb_frames"]), int(sound["sample_rate"])) != (1920, 1080, "24/1", 480, 48_000):
        raise ValueError("Scene 04 output violates the picture or audio contract")
    if abs(float(probe["format"]["duration"]) - DURATION_SECONDS) > 1 / 24:
        raise ValueError("Scene 04 output duration differs by more than one frame")
    _command(["ffmpeg", "-v", "error", "-i", str(output), "-f", "null", "-"], work)
    visual_checks = [
        {"event_id": plan["events"][0]["id"], "mean_rgb_change":
         _visual_event_change(picture, plan["events"][0]["frame"],
                              (1290, 555, 500, 100), 20.0)},
        {"event_id": plan["events"][1]["id"], "mean_rgb_change":
         _visual_event_change(picture, plan["events"][1]["frame"],
                              (420, 900, 1100, 128), 3.0)},
    ]
    result = {**plan, "status": "rendered_unreviewed", "media_sha256": digest(output),
              "picture_sha256": digest(picture), "narration_master_sha256": digest(master),
              "narration_master_peak_dbfs": master_peak_dbfs,
              "caption_sha256": digest(work / "captions.srt"), "media": str(output.resolve()),
              "probe": {"video_frames": 480, "width": 1920, "height": 1080,
                        "fps": "24/1", "audio_sample_rate": 48_000,
                        "duration_seconds": float(probe["format"]["duration"])},
              "visual_event_checks": visual_checks}
    write_json_atomic(work / "result.json", result)
    return result
