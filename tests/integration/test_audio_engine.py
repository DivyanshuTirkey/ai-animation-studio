import json
import shutil
import subprocess
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

import numpy as np

from production.experiments.audio_explainer_fixture.build import spot
from studio.engines.audio import assets
from studio.engines.audio.mastering.delivery import master, mux
from studio.engines.audio.mixing.timeline import frame_sample, resolve
from studio.engines.audio.procedural import RATE, synthesize


class ProceduralTests(unittest.TestCase):
    def test_repeatable_faded_transient(self):
        click = synthesize("digital_click", 42)
        self.assertEqual(click.shape, (5280,))
        self.assertTrue(np.all(np.isfinite(click)))
        self.assertEqual((click[0], click[-1]), (0, 0))
        np.testing.assert_array_equal(click, synthesize("digital_click", 42))
        self.assertFalse(np.array_equal(click, synthesize("digital_click", 43)))

    def test_absolute_rational_sample_rounding(self):
        fps = Fraction(30_000, 1001)
        self.assertEqual([frame_sample(i, fps) for i in (1, 2, 3, 30)], [1602, 3203, 4805, 48048])
        self.assertEqual(frame_sample(120, Fraction(24)), 240_000)

    def test_spotting_shares_a_speech_anchor_for_picture_cut_and_sound(self):
        spoken = "You tap a button. Somewhere on the other side, a phone lights up. " \
                 "But behind that simple moment, your message becomes digital information. " \
                 "Cables beneath the ocean. How does it all work? This is The Grand How. Everything has a how."
        with tempfile.TemporaryDirectory() as folder:
            wav = Path(folder) / "voice.wav"
            wav.write_bytes(b"reference fixture")
            words = Path(folder) / "words.json"
            assets.write_json(words, {
                "audio": wav.name, "audio_sha256": assets.digest(wav), "time_unit": "seconds",
                "words": [{"word": word, "start": index * 0.25} for index, word in enumerate(spoken.split())],
            })
            plan = spot(wav, words, 15)
            cue = plan["events"]["scene_sweep"]
            packet = next(shot for shot in plan["shots"] if shot["id"] == "packet")
            self.assertEqual(packet["start_frame"], cue["frame"])
            self.assertEqual(cue["sample"], cue["frame"] * 2000)
            wav.write_bytes(b"different take")
            with self.assertRaisesRegex(ValueError, "different narration revision"):
                spot(wav, words, 15)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg tools required")
class AudioIntegrationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name)
        self.library = self.work / "library"
        self.cue_sheet = self.work / "cue.json"
        self.narration = 0.10 * np.sin(2 * np.pi * 331 * np.arange(RATE * 4) / RATE)
        assets.write_wav(self.work / "voice.wav", self.narration)
        self.record = assets.generate("digital_click", 42, self.library)
        self.sheet = {
            "schema_version": 1, "episode_id": "fixture", "sample_rate_hz": RATE,
            "fps": {"num": 24, "den": 1}, "duration_frames": 96,
            "narration": {"path": "voice.wav", "rights": {"status": "pending"}, "quality": {"status": "pending"}},
            "cues": [{"id": "tap", "event_id": "phone", "asset_id": "digital_click-42-v1",
                      "bus": "sfx", "start_frame": 12, "pan": 1, "gain_db": -6}],
        }
        self.save_sheet()

    def save_sheet(self):
        self.cue_sheet.write_text(json.dumps(self.sheet))

    def test_placement_equal_power_and_lock(self):
        buses, locked, _ = resolve(self.cue_sheet, self.library, "draft")
        self.assertEqual({value.shape for value in buses.values()}, {(192_000, 2)})
        cue = locked["cues"][0]
        self.assertEqual((cue["start_sample"], cue["end_sample"]), (24_000, 29_280))
        self.assertTrue(np.all(buses["sfx"][:24_000] == 0))
        self.assertLess(np.max(np.abs(buses["sfx"][:, 0])), 1e-16)
        self.assertGreater(np.max(np.abs(buses["sfx"][:, 1])), 0.01)
        self.assertEqual(float(buses["sfx"][29_280, 1]), 0)
        np.testing.assert_allclose(buses["narration"][:, 0], self.narration / np.sqrt(2), atol=2e-7)

    def test_approval_and_integrity_gate(self):
        with self.assertRaisesRegex(ValueError, "pending rights"):
            resolve(self.cue_sheet, self.library, "publish")
        self.sheet["narration"].update(
            sha256=assets.digest(self.work / "voice.wav"),
            rights={"status": "approved", "license_evidence": "Original test tone"},
            quality={"status": "approved", "reviewer": "test fixture"},
        )
        self.save_sheet()
        with self.assertRaisesRegex(ValueError, "pending quality"):
            resolve(self.cue_sheet, self.library, "publish")
        assets.approve("digital_click-42-v1", self.library, "test fixture")
        _, path = assets.resolve("digital_click-42-v1", self.library, "publish")
        path.write_bytes(b"corrupt")
        with self.assertRaisesRegex(ValueError, "corrupt audio"):
            resolve(self.cue_sheet, self.library, "publish")

    def test_rejects_invalid_offset_and_duplicate_event(self):
        self.sheet["cues"][0]["source_offset_samples"] = 5280
        self.save_sheet()
        with self.assertRaisesRegex(ValueError, "placement bounds"):
            resolve(self.cue_sheet, self.library, "draft")
        self.sheet["cues"][0]["source_offset_samples"] = 0
        self.sheet["cues"].append({**self.sheet["cues"][0], "id": "tap2"})
        self.save_sheet()
        with self.assertRaisesRegex(ValueError, "Duplicate event"):
            resolve(self.cue_sheet, self.library, "draft")

    def test_master_and_mux_exact_duration(self):
        buses, locked, _ = resolve(self.cue_sheet, self.library, "draft")
        source = self.work / "premaster.wav"
        target = self.work / "master.wav"
        assets.write_wav(source, sum(buses.values()), "pcm_f32le")
        qc = master(source, target, locked["duration_samples"])
        self.assertEqual(qc["duration_samples"], RATE * 4)
        self.assertAlmostEqual(qc["integrated_lufs"], -14, delta=1)
        self.assertLessEqual(qc["true_peak_dbtp"], -1)
        picture = self.work / "picture.mp4"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=blue:s=160x90:r=24:d=4",
             "-c:v", "libx264", str(picture)], check=True,
        )
        report = mux(picture, target, self.work / "preview.mp4", locked)
        self.assertAlmostEqual(report["audio_duration_seconds"], 4, delta=1 / 24)
        self.assertLessEqual(report["true_peak_dbtp"], -1)

    def test_silence_cannot_use_infinite_loudness_inputs(self):
        source = self.work / "silent.wav"
        assets.write_wav(source, np.zeros((RATE * 2, 2)))
        with self.assertRaisesRegex(ValueError, "cannot be measured"):
            master(source, self.work / "master.wav", RATE * 2)
