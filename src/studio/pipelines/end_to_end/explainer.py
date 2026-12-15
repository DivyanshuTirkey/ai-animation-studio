"""Build a narrated episode once, then deliver it in the requested formats."""

import hashlib
import json
import math
import tempfile
import uuid
import wave
from contextlib import nullcontext
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from PIL import Image

from studio.backends.alignment import whisperx_worker
from studio.backends.ffmpeg import media
from studio.engines.post_production.motion_graphics import explainer as graphics
from studio.production.episode import Episode, Scene, load_episode
from studio.engines.voice.synthesis.qwen import QwenSession, QwenVoice
from studio.foundation.time import ProjectClock


FPS = 24
SAMPLE_RATE = 48_000
SAMPLES_PER_FRAME = ProjectClock(FPS, SAMPLE_RATE).frame_to_sample(1)
PRESETS = {"preview": (1280, 720), "final": (1920, 1080)}
FORMATS = ("landscape", "vertical")
RENDER_SCALE = 2


@dataclass(frozen=True)
class Caption:
    start: int
    end: int
    text: str


@dataclass(frozen=True)
class TimedScene:
    scene: Scene
    start: int
    end: int
    captions: tuple[Caption, ...]


def _frame_silence(frames: int) -> bytes:
    return bytes(frames * SAMPLES_PER_FRAME * 2)


def _make_timeline(episode: Episode, audio_path: Path, work: Path,
                   voice: QwenSession | None = None) -> list[TimedScene]:
    timeline = []
    start = 0
    with wave.open(str(audio_path), "wb") as narration:
        narration.setparams((1, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
        for scene in episode.scenes:
            cursor = 0
            captions = []
            if scene.narration:
                cursor = 6
                narration.writeframesraw(_frame_silence(cursor))
            for text in scene.narration:
                if isinstance(voice, QwenSession):
                    pcm = voice.synthesize(text, work, SAMPLE_RATE, scene.voice_direction)
                else:
                    pcm = media.synthesize(text, work, SAMPLE_RATE)
                speech_frames = math.ceil(len(pcm) / (2 * SAMPLES_PER_FRAME))
                captions.append(Caption(start + cursor, start + cursor + speech_frames, text))
                narration.writeframesraw(pcm)
                narration.writeframesraw(bytes(speech_frames * SAMPLES_PER_FRAME * 2 - len(pcm)))
                narration.writeframesraw(_frame_silence(4))
                cursor += speech_frames + 4

            target = scene.seconds * FPS
            if scene.renderer.startswith("attention-") and cursor > target:
                raise ValueError(f"Narration does not fit in the {scene.seconds}-second scene {scene.heading!r}")
            duration = max(target, cursor + (6 if captions else 0))
            if scene.renderer.startswith("attention-"):
                duration = target
            narration.writeframesraw(_frame_silence(duration - cursor))
            end = start + duration
            timeline.append(TimedScene(scene, start, end, tuple(captions)))
            start = end
    return timeline


def _timestamp(frame: int) -> str:
    seconds, milliseconds = divmod(round(frame * 1000 / FPS), 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}"


def _write_captions(timeline: list[TimedScene], path: Path) -> None:
    captions = [cue for shot in timeline for cue in shot.captions]
    path.write_text("".join(
        f"{index}\n{_timestamp(cue.start)} --> {_timestamp(cue.end)}\n{cue.text}\n\n"
        for index, cue in enumerate(captions, 1)
    ), encoding="utf-8")


def _master_and_align(source: Path, stage: Path, timeline: list[TimedScene],
                      whisperx_python: Path) -> Path:
    audio = stage / "narration.wav"
    sample_count = timeline[-1].end * SAMPLES_PER_FRAME
    # Keep picture and caption offsets on the same sample clock after filtering.
    filters = (
        "highpass=f=75,acompressor=threshold=0.125:ratio=2:attack=12:release=100,"
        "loudnorm=I=-16:TP=-1.5:LRA=7,"
        f"aresample={SAMPLE_RATE},apad,atrim=end_sample={sample_count}"
    )
    media._run("ffmpeg", "-v", "error", "-i", str(source),
               "-af", filters, "-c:a", "pcm_s16le", str(audio))
    cues = source.parent / "alignment-cues.json"
    cues.write_text(json.dumps([
        {"start": cue.start / FPS, "end": cue.end / FPS, "text": cue.text}
        for shot in timeline for cue in shot.captions
    ], ensure_ascii=False), encoding="utf-8")
    try:
        media._run(str(whisperx_python.absolute()), whisperx_worker.__file__,
                   str(audio), str(cues), str(stage / "words.json"))
    except media.MediaError as error:
        raise media.MediaError(f"Word alignment failed: {str(error)[-1800:]}") from error
    return audio


def _frames(episode: Episode, timeline: list[TimedScene], size: tuple[int, int]) -> Iterator[bytes]:
    render_size = tuple(dimension * RENDER_SCALE for dimension in size)
    for shot in timeline:
        base = graphics.background(render_size, episode, shot.scene)
        animated = shot.scene.renderer.startswith(("attention-", "unit-circle-"))
        rendered = None
        last_caption = ""
        for frame in range(shot.start, shot.end):
            caption = next((cue.text for cue in shot.captions if cue.start <= frame < cue.end), "")
            if animated or rendered is None or caption != last_caption:
                seconds = (frame - shot.start) / FPS
                if shot.scene.renderer.startswith("unit-circle-"):
                    seconds *= shot.scene.seconds * FPS / (shot.end - shot.start)
                high_resolution = graphics.render_frame(base, shot.scene, seconds, caption)
                rendered = Image.frombytes("RGB", render_size, high_resolution).resize(
                    size, Image.Resampling.LANCZOS
                ).tobytes()
                last_caption = caption
            yield rendered


def _checksum(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def render_episode(spec: Path, output: Path, preset: str, video_format: str,
                   voice: QwenVoice | None = None, *,
                   whisperx_python: Path | None = None) -> Path:
    episode = load_episode(spec)
    graphics.validate_scenes(episode)
    media.check_dependencies(require_flite=voice is None)
    if voice:
        voice.validate()
    production_voice = bool(voice and voice.reference)
    if production_voice:
        whisperx_python = whisperx_python or Path("cache/venvs/whisperx/bin/python")
        if not whisperx_python.is_file():
            raise media.MediaError(f"WhisperX Python executable does not exist: {whisperx_python}")
        try:
            media._run(str(whisperx_python.absolute()), "-c", "from importlib.metadata import version; version('whisperx')")
        except media.MediaError as error:
            raise media.MediaError(f"Install WhisperX into {whisperx_python} before rendering with Qwen Base") from error
    width, height = PRESETS[preset]
    formats = FORMATS if video_format == "both" else (video_format,)
    parent = output.resolve() / episode.course / episode.episode_id / preset
    parent.mkdir(parents=True, exist_ok=True)
    build_id = uuid.uuid4().hex[:12]
    final = parent / build_id

    with tempfile.TemporaryDirectory(prefix=f".building-{build_id}-", dir=parent) as staging:
        stage = Path(staging)
        with tempfile.TemporaryDirectory(prefix="audio-", dir=stage) as working:
            work = Path(working)
            audio = work / "narration.wav"
            with voice.open(work) if voice else nullcontext() as session:
                timeline = _make_timeline(episode, audio, work, session)
            if production_voice:
                audio = _master_and_align(audio, stage, timeline, whisperx_python)
            _write_captions(timeline, stage / "captions.srt")
            frame_count = timeline[-1].end
            outputs = {}
            for orientation in formats:
                size = (height, width) if orientation == "vertical" else (width, height)
                target = stage / f"{orientation}.mp4"
                media.encode_frames(_frames(episode, timeline, size), size, FPS, audio, target)
                media.verify_video(target, size, FPS, frame_count, SAMPLE_RATE)
                outputs[orientation] = {"file": target.name, "size": size, "sha256": _checksum(target)}

        fonts = {}
        for role in ("regular", "bold"):
            file = graphics.font_file(role == "bold")
            fonts[role] = {"name": Path(file).name, "sha256": _checksum(Path(file))} if file else {"name": "Pillow default"}
        manifest = {
            "version": 1, "course": episode.course, "episode": episode.episode_id,
            "title": episode.title, "preset": preset, "fps": FPS, "frames": frame_count,
            "duration_seconds": frame_count / FPS, "audio_sample_rate": SAMPLE_RATE,
            "voice": (
                {"engine": "qwen3-tts-base", "model_sha256": _checksum(voice.model / "model.safetensors"),
                 "device": voice.device, "reference_sha256": _checksum(voice.reference),
                 "reference_transcript": voice.transcript}
                if production_voice else
                {"engine": "qwen3-tts-voice-design", "model_sha256": _checksum(voice.model / "model.safetensors"),
                 "device": voice.device, "instruction": voice.instruction}
                if isinstance(voice, QwenVoice) else
                {"engine": "flite", "speaker": "slt"}
            ),
            "fonts": fonts, "episode_sha256": episode.source_sha256,
            "sources": episode.sources, "outputs": outputs,
            "captions": {"file": "captions.srt", "sha256": _checksum(stage / "captions.srt")},
            "scenes": [
                {"renderer": shot.scene.renderer, "start_frame": shot.start, "end_frame": shot.end}
                for shot in timeline
            ],
        }
        if production_voice:
            manifest["narration"] = {"file": "narration.wav", "sha256": _checksum(stage / "narration.wav")}
            manifest["words"] = {"file": "words.json", "sha256": _checksum(stage / "words.json")}
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        stage.rename(final)
    return final
