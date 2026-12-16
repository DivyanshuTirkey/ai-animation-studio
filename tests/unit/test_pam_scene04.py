"""Narration-led lookup timing and provenance guards."""

import json
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from studio.foundation.assets import digest
from studio.production.pam_scene04 import NAR004, _frame, compile_scene04


class Scene04TimingTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.audio = self.root / "narration.wav"
        with wave.open(str(self.audio), "wb") as wav:
            wav.setparams((1, 2, 48_000, 0, "NONE", "not compressed"))
            wav.writeframes(b"\0\0" * (48_000 * 16))
        self.alignment = self.root / "words.json"
        self.words = [{"word": word, "start": round(0.1 + i * 0.4, 3),
                       "end": round(0.38 + i * 0.4, 3)}
                      for i, word in enumerate(NAR004.split())]
        self.write_alignment()

    def write_alignment(self, digest_override=None):
        self.alignment.write_text(json.dumps({"aligner": "whisperx", "audio_sha256":
                                             digest_override or digest(self.audio),
                                             "words": self.words}))

    def compile(self):
        scene = {"trace_sha256": "measured", "validation_report_sha256": "validated",
                 "selected_token_id": 5290}
        with patch("studio.production.pam_scene04.binding", return_value=scene), \
             patch("studio.production.pam_scene04.prepare", return_value={"frames": 480}) as prepare:
            plan = compile_scene04(self.root, self.audio, self.alignment, self.root / "work")
        return plan, prepare

    def test_events_share_frame_and_sample_clock(self):
        plan, prepare = self.compile()
        row = next(i for i, word in enumerate(self.words) if word["word"] == "row")
        numerical = next(i for i, word in enumerate(self.words) if word["word"] == "numerical")
        self.assertEqual([event["frame"] for event in plan["events"]],
                         [_frame(self.words[row]["start"]), _frame(self.words[numerical]["start"])])
        self.assertEqual([event["sample"] for event in plan["events"]],
                         [event["frame"] * 2000 for event in plan["events"]])
        self.assertEqual(prepare.call_args.kwargs["duration"], 20)
        self.assertEqual(prepare.call_args.kwargs["timing"]["row"],
                         plan["events"][0]["frame"] / 24)
        captions = (self.root / "work" / "captions.srt").read_text()
        self.assertIn("to select a row from its embedding matrix.", captions)
        self.assertNotIn("\nmatrix.\n", captions)
        self.assertEqual(plan["status"], "engineering_prototype_unreviewed")

    def test_rejects_stale_audio_and_missing_word_timing(self):
        self.write_alignment("0" * 64)
        with self.assertRaisesRegex(ValueError, "exact narration WAV"):
            self.compile()
        self.words[8]["start"] = None
        self.write_alignment()
        with self.assertRaisesRegex(ValueError, "word timestamp"):
            self.compile()
        self.words[8]["start"] = float("nan")
        self.write_alignment()
        with self.assertRaisesRegex(ValueError, "word timestamp"):
            self.compile()

    def test_rejects_mismatched_voice_generation_record(self):
        self.audio.with_suffix(".json").write_text(json.dumps({
            "status": "provisional_unreviewed", "wav_sha256": "0" * 64,
            "text": NAR004, "sample_rate": 48000,
        }))
        with self.assertRaisesRegex(ValueError, "voice generation manifest"):
            self.compile()


if __name__ == "__main__":
    unittest.main()
