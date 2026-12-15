"""Align known English narration to its mastered WAV in a separate Python environment."""

import hashlib
import json
import sys
from importlib.metadata import version
from pathlib import Path


def main():
    import whisperx

    audio_path, cues_path, output_path = map(Path, sys.argv[1:])
    cues = json.loads(cues_path.read_text(encoding="utf-8"))
    words = []
    if cues:
        device = "cpu"
        audio = whisperx.load_audio(str(audio_path))
        model, metadata = whisperx.load_align_model(language_code="en", device=device)
        result = whisperx.align(cues, model, metadata, audio, device)
        for word in result["word_segments"]:
            words.append({
                "word": word["word"],
                "start": word.get("start"),
                "end": word.get("end"),
            })
        if not any(word["start"] is not None and word["end"] is not None for word in words):
            raise RuntimeError("WhisperX could not align any narration words")
    with audio_path.open("rb") as stream:
        audio_sha256 = hashlib.file_digest(stream, "sha256").hexdigest()
    output_path.write_text(json.dumps({
        "version": 1, "audio": audio_path.name, "time_unit": "seconds",
        "audio_sha256": audio_sha256,
        "aligner": "whisperx", "aligner_version": version("whisperx"), "words": words,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
