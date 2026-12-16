import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import wave
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from studio.api.cli import main
from studio.backends.ffmpeg import media
from studio.engines.voice.synthesis.qwen import QwenVoice
from studio.engines.post_production.motion_graphics.attention import DURATION, positions
from studio.engines.post_production.motion_graphics import explainer as graphics
from studio.pipelines.end_to_end.explainer import TimedScene, _frames
from studio.production.episode import load_episode


ROOT = Path(__file__).resolve().parents[2]


def episode_fixture(path, course, scenes):
    path.write_text(json.dumps({
        "version": 1, "course": course, "id": "test-episode",
        "title": "Test episode", "sources": [], "scenes": scenes,
    }))
    return path


class AttentionExerciseTests(unittest.TestCase):
    def test_four_blue_crossings_and_one_diamond(self):
        sides = {}
        crossings = []
        for frame in range(DURATION * 24):
            for token in positions(frame / 24):
                if not (token.shape.startswith("circle-") or token.shape == "diamond"):
                    continue
                side = token.x > 0.5
                if token.shape in sides and sides[token.shape] != side:
                    crossings.append(token.shape)
                sides[token.shape] = side
        self.assertEqual(crossings, ["circle-0", "circle-1", "circle-2", "diamond", "circle-3"])


class QwenVoiceTests(unittest.TestCase):
    def test_voice_sample_selects_female_style_and_writes_wav(self):
        import wave

        @contextmanager
        def fake_open(voice, work):
            self.assertIn("female voice", voice.instruction)

            class Session:
                def synthesize(self, text, scratch, sample_rate):
                    assert text == "A circle keeps its radius."
                    assert sample_rate == 48000
                    return bytes(48000 * 2)

            yield Session()

        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "voice.wav"
            with (patch.object(QwenVoice, "open", fake_open), redirect_stdout(io.StringIO())):
                code = main(["voice-sample", "A circle keeps its radius.", "--tts", "qwen",
                             "--qwen-voice", "female", "--output", str(target)])
            self.assertEqual(code, 0)
            with wave.open(str(target)) as wav:
                self.assertEqual((wav.getframerate(), wav.getnframes()), (48000, 48000))
            manifest = json.loads(target.with_suffix(".json").read_text())
            self.assertEqual(manifest["status"], "provisional_unreviewed")
            self.assertIsNone(manifest["seed"])
            self.assertEqual(manifest["samples"], 48000)

    def test_seeded_voice_sample_records_generation(self):
        @contextmanager
        def fake_open(_voice, _work):
            class Session:
                runtime = {"device": "cpu"}

                def generate(self, _text, target, *, seed):
                    self_seed = seed
                    with wave.open(str(target), "wb") as wav:
                        wav.setparams((1, 3, 24000, 0, "NONE", "not compressed"))
                        wav.writeframes(b"\0\0\0" * 2400)
                    return {"seed_seen": self_seed}

            yield Session()

        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "seeded.wav"
            with patch.object(QwenVoice, "open", fake_open), redirect_stdout(io.StringIO()):
                code = main(["voice-sample", "A test take.", "--seed", "42", "--output", str(target)])
            self.assertEqual(code, 0)
            manifest = json.loads(target.with_suffix(".json").read_text())
            self.assertEqual(manifest["seed"], 42)
            self.assertEqual(manifest["generation"]["seed_seen"], 42)
            self.assertEqual(manifest["sample_rate"], 48000)
            self.assertEqual(manifest["samples"], 4800)


@unittest.skipUnless(importlib.util.find_spec("PIL"), "video integration tests require Pillow")
class ExplainerBuildTests(unittest.TestCase):
    def test_export_frames_are_supersampled(self):
        episode = load_episode(self.math_spec)
        scene = episode.scenes[0]
        size = (1280, 720)
        exported = next(_frames(episode, [TimedScene(scene, 0, 1, ())], size))
        direct = graphics.render_frame(graphics.background(size, episode, scene), scene, 0, "")
        self.assertEqual(len(exported), size[0] * size[1] * 3)
        self.assertNotEqual(exported, direct)

    def test_unit_circle_moves_in_both_formats(self):
        episode = load_episode(self.math_spec)
        graphics.validate_scenes(episode)
        for size in ((1280, 720), (720, 1280)):
            for scene in episode.scenes:
                base = graphics.background(size, episode, scene)
                early = graphics.render_frame(base, scene, 0.5, "")
                late = graphics.render_frame(base, scene, scene.seconds * 0.8, "")
                self.assertEqual(len(early), size[0] * size[1] * 3)
                self.assertNotEqual(early, late, scene.renderer)

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(temporary.name)
        self.output = self.workspace / "out"
        self.spec = episode_fixture(self.workspace / "attention.json", "psychology", [
            {"renderer": "title", "seconds": 7, "heading": "Count crossings",
             "detail": "Count blue circles.", "narration": ["Count crossings in both directions."]},
            {"renderer": "attention-puzzle", "seconds": 8, "heading": "Count"},
            {"renderer": "text", "seconds": 5, "heading": "Four",
             "narration": ["There were four blue crossings."]},
            {"renderer": "attention-replay", "seconds": 8, "heading": "Replay"},
            {"renderer": "text", "seconds": 11, "heading": "Inattentional blindness",
             "narration": ["This is inattentional blindness."]},
        ])
        self.math_spec = episode_fixture(self.workspace / "math.json", "mathematics", [
            {"renderer": renderer, "seconds": seconds, "heading": "Unit circle"}
            for renderer, seconds in (
                ("unit-circle-point", 9), ("unit-circle-shadows", 12),
                ("unit-circle-squares", 12), ("unit-circle-identity", 12))
        ])

    def run_cli(self, spec):
        return subprocess.run(
            [sys.executable, "-m", "studio.api.cli", "render", str(spec),
             "--preset", "preview", "--format", "both", "--output", str(self.output)],
            cwd=ROOT, env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
            capture_output=True, text=True, check=False,
        )

    def test_preview_in_both_formats(self):
        try:
            media.check_dependencies()
        except media.MediaError as error:
            self.skipTest(str(error))
        result = self.run_cli(self.spec)
        self.assertEqual(result.returncode, 0, result.stderr)
        build = Path(result.stdout.strip())
        manifest = json.loads((build / "manifest.json").read_text())
        self.assertEqual(manifest["fps"], 24)
        self.assertGreaterEqual(manifest["duration_seconds"], 35)
        self.assertLessEqual(manifest["duration_seconds"], 45)
        self.assertEqual(manifest["outputs"]["landscape"]["size"], [1280, 720])
        self.assertEqual(manifest["outputs"]["vertical"]["size"], [720, 1280])
        self.assertEqual({path.name for path in build.iterdir()}, {
            "landscape.mp4", "vertical.mp4", "captions.srt", "manifest.json",
        })
        captions = (build / "captions.srt").read_text()
        self.assertLess(captions.index("Count crossings"), captions.index("four blue crossings"))
        self.assertIn("inattentional blindness", captions)
        for orientation in ("landscape", "vertical"):
            path = build / f"{orientation}.mp4"
            size = tuple(manifest["outputs"][orientation]["size"])
            media.verify_video(path, size, 24, manifest["frames"], 48000)

    def test_bad_scene_stops_without_a_build(self):
        data = json.loads(self.spec.read_text())
        data["scenes"][1]["seconds"] = 5
        spec = self.workspace / "bad-scene.json"
        spec.write_text(json.dumps(data))
        result = self.run_cli(spec)
        self.assertEqual(result.returncode, 1)
        self.assertIn("scene 2 must be 8 seconds", result.stderr)
        self.assertFalse(self.output.exists())

    def test_missing_encoder_stops_without_a_build(self):
        stderr = io.StringIO()
        with (patch.object(media.shutil, "which", return_value="ffmpeg"),
              patch.object(media, "_run", side_effect=[b" .. flite |->A", b" A..... aac"]),
              redirect_stderr(stderr)):
            code = main(["render", str(self.spec), "--output", str(self.output)])
        self.assertEqual(code, 1)
        self.assertIn("FFmpeg is missing encoders: libx264", stderr.getvalue())
        self.assertFalse(self.output.exists())
