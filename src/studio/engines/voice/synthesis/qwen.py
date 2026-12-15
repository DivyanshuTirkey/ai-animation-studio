"""Persistent local Qwen3-TTS worker for voice design and production narration."""

import json
import queue
import subprocess
import threading
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from studio.backends.ffmpeg.media import MediaError, _run


STYLES = {
    "male": (
        "An original adult male voice, warm midrange, thoughtful and curious. "
        "Speak like a patient teacher talking to one person. Use natural breaths, "
        "small pauses before each discovery, and varied but restrained emphasis. "
        "Conversational pace, never an announcer cadence."
    ),
    "female": (
        "An original adult female voice, warm midrange, thoughtful and curious. "
        "Speak like a patient teacher talking to one person. Use natural breaths, "
        "small pauses before each discovery, and varied but restrained emphasis. "
        "Conversational pace, never an announcer cadence."
    ),
}


def _messages(stream, inbox: queue.Queue[str]) -> None:
    for line in stream:
        if line.startswith("AISTUDIO:"):
            inbox.put(line[len("AISTUDIO:"):])


def _await(inbox: queue.Queue[str], process: subprocess.Popen, log: Path, timeout: float) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            return json.loads(inbox.get(timeout=1))
        except queue.Empty:
            if process.poll() is not None:
                detail = log.read_text(errors="replace")[-1200:].strip()
                raise MediaError(f"Qwen voice worker exited: {detail or 'no log output'}")
    raise MediaError(f"Qwen voice worker timed out after {timeout:.0f} seconds")


@dataclass(frozen=True)
class QwenVoice:
    python: Path
    model: Path
    instruction: str = STYLES["male"]
    device: str = "cpu"
    reference: Path | None = None
    transcript: str | None = None

    def validate(self) -> None:
        if not self.python.is_file():
            raise MediaError(f"Qwen Python executable does not exist: {self.python}")
        for filename in ("config.json", "model.safetensors", "speech_tokenizer/model.safetensors"):
            if not (self.model / filename).is_file():
                raise MediaError(f"Qwen model is missing {filename}: {self.model}")
        if self.reference:
            if not self.reference.is_file():
                raise MediaError(f"Qwen reference WAV does not exist: {self.reference}")
            if not self.transcript or not self.transcript.strip():
                raise MediaError("Qwen Base needs the exact transcript of the reference WAV")
        elif self.transcript is not None:
            raise MediaError("Qwen reference transcript requires a reference WAV")
        elif not self.instruction.strip():
            raise MediaError("Qwen voice instruction must not be empty")
        if self.device not in ("cpu", "cuda"):
            raise MediaError(f"Unsupported Qwen device: {self.device}")

    @contextmanager
    def open(self, work: Path) -> Iterator["QwenSession"]:
        self.validate()
        worker = Path(__file__).with_name("qwen_worker.py")
        log_path = work / "qwen-worker.log"
        command = [str(self.python.absolute()), str(worker), str(self.model.resolve()), self.device]
        if self.reference:
            command.extend([str(self.reference.resolve()), self.transcript])
        with log_path.open("w", encoding="utf-8") as log:
            try:
                process = subprocess.Popen(
                    command,
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log,
                    text=True, bufsize=1,
                )
            except OSError as error:
                raise MediaError(f"Qwen voice worker could not start: {error}") from error
            inbox: queue.Queue[str] = queue.Queue()
            reader = threading.Thread(target=_messages, args=(process.stdout, inbox), daemon=True)
            reader.start()
            try:
                ready = _await(inbox, process, log_path, 600)
                if ready.get("status") != "ready":
                    raise MediaError(f"Qwen voice worker did not become ready: {ready}")
                yield QwenSession(self, process, inbox, log_path, ready)
            finally:
                if process.stdin and not process.stdin.closed:
                    try:
                        process.stdin.close()
                    except BrokenPipeError:
                        pass
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()


@dataclass(frozen=True)
class QwenSession:
    voice: QwenVoice
    process: subprocess.Popen
    inbox: queue.Queue[str]
    log: Path
    runtime: dict

    def synthesize(self, text: str, work: Path, sample_rate: int,
                   direction: str = "") -> bytes:
        target = work / f"qwen-{uuid.uuid4().hex}.wav"
        self.generate(text, target, direction=direction)
        pcm = _run("ffmpeg", "-v", "error", "-i", str(target), "-ac", "1", "-ar",
                   str(sample_rate), "-f", "s16le", "pipe:1")
        if not pcm or len(pcm) % 2:
            raise MediaError("Qwen produced invalid or empty narration audio")
        return pcm

    def generate(self, text: str, target: Path, *, direction: str = "", seed: int | None = None,
                 instruction: str | None = None) -> dict:
        request = {"text": text, "output": str(target)}
        if not self.voice.reference:
            request["instruction"] = instruction or (
                self.voice.instruction + (" " + direction if direction else "")
            )
        if seed is not None:
            request["seed"] = seed
        try:
            self.process.stdin.write(json.dumps(request, ensure_ascii=False) + "\n")
            self.process.stdin.flush()
        except (OSError, ValueError) as error:
            raise MediaError(f"Qwen voice worker could not accept narration: {error}") from error
        result = _await(self.inbox, self.process, self.log, 600)
        if result.get("status") != "ok" or not target.is_file():
            raise MediaError(f"Qwen synthesis failed: {result.get('error', result)}")
        return result
