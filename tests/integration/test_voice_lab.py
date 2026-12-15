import json
import tempfile
import unittest
import wave
from pathlib import Path

from studio.backends.ffmpeg.media import MediaError
from studio.engines.voice import lab
from studio.engines.voice.synthesis.qwen import QwenVoice


class VoiceLabTests(unittest.TestCase):
    def test_missing_checkpoint_fails_with_the_model_path(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)
            with self.assertRaisesRegex(MediaError, str(path / "model.safetensors")):
                lab._checkpoint(path, "base")

    def test_reference_requires_exact_transcript(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)
            for name in ("config.json", "model.safetensors", "speech_tokenizer/model.safetensors", "reference.wav"):
                target = path / name
                target.parent.mkdir(exist_ok=True)
                target.touch()
            voice = QwenVoice(Path(__file__), path, reference=path / "reference.wav")
            with self.assertRaisesRegex(MediaError, "exact transcript"):
                voice.validate()

    def test_retake_uses_a_new_seed_and_keeps_native_audio(self):
        seeds = []

        class Session:
            def generate(self, text, target, *, seed, instruction):
                seeds.append(seed)
                if len(seeds) == 1:
                    raise MediaError("empty audio")
                with wave.open(str(target), "wb") as wav:
                    wav.setparams((1, 3, 24_000, 0, "NONE", "not compressed"))
                    wav.writeframes(bytes(720))
                return {"sample_rate": 24_000, "samples": 240, "seconds": .02}

        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "reference.wav"
            take = lab._take(Session(), "Text", target, 9)
            self.assertEqual(seeds, [9, 10])
            self.assertEqual(take["earlier_failures"], ["empty audio"])
            self.assertEqual(take["real_time_factor"], 2)
            with wave.open(str(target)) as wav:
                self.assertEqual((wav.getframerate(), wav.getsampwidth()), (24_000, 3))

    def test_approval_rejects_a_changed_reference(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder = root / "candidate-01"
            folder.mkdir()
            (folder / "reference.wav").write_bytes(b"changed")
            (folder / "design.json").write_text(json.dumps({"audio": {"sha256": "original"}}))
            (folder / "comparison.json").write_text(json.dumps({"reference_sha256": "original"}))
            with self.assertRaisesRegex(MediaError, "reference differs"):
                lab.approve(root, root / "library", folder.name)
            self.assertFalse((root / "library").exists())
