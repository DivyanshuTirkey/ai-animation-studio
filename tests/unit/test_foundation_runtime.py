import json
import hashlib
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

from studio.api.cli import main
from studio.foundation.configuration import load_profile
from studio.foundation.assets import AssetRecord
from studio.foundation.colour_management import ColourProfile, HD_VIDEO
from studio.foundation.contracts import ArtifactRef
from studio.foundation.compute import _version
from studio.foundation.diagnostics import Diagnostic, DiagnosticReport
from studio.foundation.events import EventAnchor, EventIndex
from studio.foundation.graphs import topological_order
from studio.foundation.ir import JobSpec, ProductionIR
from studio.foundation.storage import write_json_atomic
from studio.foundation.time import ProjectClock


ROOT = Path(__file__).resolve().parents[2]


class ClockTests(unittest.TestCase):
    def test_many_short_shots_share_absolute_frame_boundaries(self):
        clock = ProjectClock(Fraction(30000, 1001), 48000)
        self.assertEqual(sum(clock.duration_frames(i, 1) for i in range(1001)), 30000)

    def test_rational_clock_uses_absolute_boundaries_without_drift(self):
        clock = ProjectClock(Fraction(30000, 1001), 48000)
        for frame in (0, 1, 30, 1000, 100000):
            expected = (frame * 48000 * 1001 * 2 + 30000) // (2 * 30000)
            self.assertEqual(clock.frame_to_sample(frame), expected)
            self.assertEqual(clock.sample_to_frame(expected), frame)

    def test_project_clock_rejects_invalid_inputs(self):
        with self.assertRaises(ValueError):
            ProjectClock(0, 48000)
        with self.assertRaises(ValueError):
            ProjectClock(24, 0)
        with self.assertRaises(ValueError):
            ProjectClock(24, 48000).frame_to_sample(-1)
        with self.assertRaises(ValueError):
            ProjectClock(24, 48000).scene_frame(1, 2)


class ConfigurationTests(unittest.TestCase):
    def test_loads_config_and_applies_validated_override(self):
        profile = load_profile(ROOT / "configs/studio.json", overrides={"fps": "30000/1001"})
        self.assertEqual((profile.width, profile.height), (1920, 1080))
        self.assertEqual(profile.clock.fps, Fraction(30000, 1001))
        self.assertEqual(profile.clock.frame_to_sample(120), 192192)

    def test_rejects_invalid_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text('{"production":{"width":true,"height":1080,"fps":24,"audio_sample_rate":48000}}')
            with self.assertRaisesRegex(ValueError, "width"):
                load_profile(path)
        with self.assertRaisesRegex(ValueError, "unsupported"):
            load_profile(ROOT / "configs/studio.json", overrides={"unknown": 1})


class ReportTests(unittest.TestCase):
    def test_atomic_write_preserves_existing_report_on_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            path.write_text('{"old":true}')
            with self.assertRaises(TypeError):
                write_json_atomic(path, {"bad": {1}})
            self.assertEqual(json.loads(path.read_text()), {"old": True})
            self.assertEqual([p.name for p in path.parent.iterdir()], ["report.json"])

    def test_doctor_reports_missing_tools_and_writes_json(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "doctor.json"
            with patch("studio.foundation.compute.shutil.which", return_value=None):
                self.assertEqual(main(["doctor", "--config", str(ROOT / "configs/studio.json"),
                                       "--output", str(target)]), 0)
            data = json.loads(target.read_text())
            self.assertEqual(data["production"]["fps"], "24")
            self.assertFalse(data["tools"]["ffmpeg"]["available"])
            self.assertFalse(data["gpu_compute_verified"])

    def test_missing_executable_has_reason(self):
        with patch("studio.foundation.compute.shutil.which", return_value=None):
            self.assertEqual(_version("missing"), {
                "available": False, "reason": "executable not found",
            })

    def test_doctor_reports_missing_ffmpeg_features(self):
        from studio.foundation.compute import _ffmpeg_features
        with patch("studio.foundation.compute.shutil.which", return_value=None):
            self.assertEqual(_ffmpeg_features(), {
                "libx264": False, "aac": False, "flite": False,
            })


class ProductionReferenceTests(unittest.TestCase):
    def test_artifact_and_event_references(self):
        self.assertEqual(ArtifactRef("shot-one", 2).revision, 2)
        events = EventIndex([EventAnchor("phone-highlight", 120)])
        self.assertEqual(events.frame("phone-highlight"), 120)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            EventIndex([EventAnchor("same-event", 1), EventAnchor("same-event", 2)])
        with self.assertRaisesRegex(ValueError, "unknown"):
            events.frame("missing-event")
        with self.assertRaises(ValueError):
            ArtifactRef("Shot One", 1)

    def test_job_order_is_stable_and_rejects_invalid_graphs(self):
        jobs = {"edit": {"picture", "audio"}, "audio": set(), "picture": set()}
        self.assertEqual(topological_order(jobs), ("audio", "picture", "edit"))
        with self.assertRaisesRegex(ValueError, "unknown dependency"):
            topological_order({"edit": {"missing"}})
        with self.assertRaisesRegex(ValueError, "cycle"):
            topological_order({"a": {"b"}, "b": {"a"}})

    def test_job_ir_orders_inputs_and_rejects_cycles(self):
        source = ArtifactRef("episode-one", 1)
        jobs = ProductionIR(1, (
            JobSpec("edit", "composite", ("picture",), (source,)),
            JobSpec("picture", "render", (), (source,)),
        ))
        self.assertEqual([job.job_id for job in jobs.ordered_jobs()], ["picture", "edit"])
        with self.assertRaisesRegex(ValueError, "cycle"):
            ProductionIR(1, (
                JobSpec("a", "render", ("b",), ()),
                JobSpec("b", "render", ("a",), ()),
            ))

    def test_asset_integrity_and_rights_status(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "asset.bin"
            path.write_bytes(b"asset")
            digest = hashlib.sha256(b"asset").hexdigest()
            asset = AssetRecord("asset-one", path, digest, "original studio work", "pending")
            self.assertTrue(asset.verify())
            path.write_bytes(b"changed")
            self.assertFalse(asset.verify())
            with self.assertRaisesRegex(ValueError, "rights status"):
                AssetRecord("asset-one", path, digest, "original studio work", "unknown")

    def test_diagnostics_and_color_metadata(self):
        report = DiagnosticReport()
        report.add(Diagnostic("missing-asset", "error", "Asset is unavailable", "asset-one"))
        self.assertTrue(report.has_errors)
        self.assertEqual(report.to_dict()["findings"][0]["artifact_id"], "asset-one")
        self.assertEqual(HD_VIDEO.matrix, "bt709")
        with self.assertRaisesRegex(ValueError, "primaries"):
            ColourProfile("unknown", "bt709", "bt709")


if __name__ == "__main__":
    unittest.main()
