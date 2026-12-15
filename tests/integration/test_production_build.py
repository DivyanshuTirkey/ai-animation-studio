import hashlib
import io
import json
import tempfile
import unittest
import wave
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from studio.api.cli import main
from studio.backends.ffmpeg.media import _run


class DraftBuildTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.spec = self.root / "episode.json"
        self.config = self.root / "config.json"
        self.config.write_text(json.dumps({"production": {"width": 480, "height": 270,
                                    "fps": "30000/1001", "audio_sample_rate": 48000}}))
        wav = self.root / "click.wav"
        with wave.open(str(wav), "wb") as audio:
            audio.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
            audio.writeframes(b"\x00\x20" * 128)
        self.data = {
            "version": 2, "id": "01-test", "course": "test", "title": "Test",
            "script": [{"id": "line", "narration": ["Begin."]}],
            "shots": [
                {"id": "a", "renderer": "title", "heading": "First", "seconds": 2,
                 "script_id": "line"},
                {"id": "b", "renderer": "text", "heading": "Next", "seconds": 1, "event_id": "tap"},
            ],
            "timeline": ["a", "b"],
            "assets": [{"id": "click", "source": "test", "path": wav.name, "rights_status": "pending",
                        "sha256": hashlib.sha256(wav.read_bytes()).hexdigest()}],
            "cues": [{"id": "one", "event_id": "tap", "asset_id": "click"}],
        }

    def cli(self, action, *options, error=None):
        self.spec.write_text(json.dumps(self.data))
        args = [action, str(self.spec), "--config", str(self.config), *options]
        if action in ("build", "inspect"):
            args.extend(["--output", str(self.root / "builds")])
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(args)
        self.assertEqual(code, int(error is not None), err.getvalue())
        if error:
            self.assertIn(error, err.getvalue())
        else:
            return json.loads(out.getvalue())

    def test_compile_build_and_selective_rebuild(self):
        self.assertTrue(self.cli("validate")["valid"])
        plan = self.cli("compile")
        self.assertEqual(plan["jobs"][-1]["job_id"], "verify")
        self.assertFalse((self.root / "builds").exists())
        first = self.cli("build")
        root = Path(first["root"])
        jobs = first["build"]["jobs"]
        self.assertEqual(self.cli("inspect")["build"]["id"], first["build"]["id"])
        timeline = json.loads((root / jobs["timeline"]["directory"] / "timeline.json").read_text())
        self.assertEqual(timeline["cues"][0]["sample"], 96096)
        self.assertEqual(timeline["shots"][1]["start"], 60)
        with wave.open(str(root / jobs["mix"]["directory"] / "mix.wav"), "rb") as audio:
            self.assertEqual(audio.getnframes(), 144144)
            audio.setpos(96095)
            self.assertEqual(audio.readframes(2), b"\0\0\0\x20")
        probe = json.loads(_run("ffprobe", "-v", "error", "-show_streams", "-of", "json",
                                first["episode.mp4"]))["streams"][0]
        self.assertEqual(probe["color_space"], "bt709")
        self.assertEqual(probe["avg_frame_rate"], "30000/1001")
        self.data["shots"][1]["heading"] = "Changed"
        self.cli("build", "--resume", error="no matching build")
        second = self.cli("build", "--changed-only")
        updated = second["build"]["jobs"]
        self.assertEqual({k for k, v in updated.items() if v["state"] == "completed"},
                         {"picture-b", "edit", "verify"})
        self.assertNotEqual(Path(first["episode.mp4"]).read_bytes(), Path(second["episode.mp4"]).read_bytes())
        Path(second["episode.mp4"]).write_bytes(b"broken")
        recovered = self.cli("build", "--resume")
        self.assertEqual(recovered["build"]["jobs"]["edit"]["state"], "completed")
        self.assertEqual(Path(recovered["episode.mp4"]).read_bytes()[:4],
                         Path(first["episode.mp4"]).read_bytes()[:4])
        (self.root / "click.wav").unlink()
        self.assertEqual(self.cli("inspect")["build"]["id"], recovered["build"]["id"])
        self.cli("build", "--changed-only", error="click.wav")

    def test_invalid_contracts_fail_before_build(self):
        self.data["shots"][1]["script_id"] = "missing"
        self.cli("build", error="script reference")
        del self.data["shots"][1]["script_id"]
        self.data["timeline"] = ["a", "a"]
        self.cli("build", error="timeline")
        self.data["timeline"] = ["a", "b"]
        self.data["cues"][0]["event_id"] = "absent"
        self.cli("build", error="unknown event")
        self.data["assets"][0]["sha256"] = "0" * 64
        self.cli("build", error="checksum mismatch")
        self.assertFalse((self.root / "builds").exists())
