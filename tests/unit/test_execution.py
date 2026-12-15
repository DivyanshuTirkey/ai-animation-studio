import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from studio.api.cli import main
from studio.foundation.ir import JobSpec, ProductionIR
from studio.production.scheduler.executor import execute, latest


class ExecutionTests(unittest.TestCase):
    def test_retry_resume_and_interruption(self):
        graph = ProductionIR(1, (JobSpec("a", "test", (), ()), JobSpec("b", "test", ("a",), ())))
        plan = {"keys": {"a": "source", "b": "output"}}
        calls = []

        def run(job, stage, inputs):
            calls.append(job.job_id)
            if job.job_id == "b":
                self.assertEqual((inputs["a"] / "artifact").read_text(), "a")
                if len(calls) <= 3:
                    raise OSError("test failure")
            (stage / "artifact").write_text(job.job_id)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(ValueError, "test failure"):
                execute(root, graph, plan, run, retries=1)
            failed = latest(root)
            self.assertEqual(failed["state"], "failed")
            self.assertEqual(failed["jobs"]["b"]["attempts"], 2)
            result = execute(root, graph, plan, run, resume=True)
            self.assertEqual(result["previous"], failed["id"])
            self.assertEqual(calls, ["a", "b", "b", "b"])
            self.assertEqual(result["jobs"]["a"]["state"], "cached")
            self.assertEqual(result["approval"], "pending")
            self.assertEqual(result["state"], "completed")

            def interrupt(job, stage, inputs):
                if job.job_id == "b":
                    raise KeyboardInterrupt()
                run(job, stage, inputs)

            with self.assertRaises(KeyboardInterrupt):
                execute(root, graph, plan, interrupt)
            self.assertEqual(latest(root)["state"], "failed")
            recovered = execute(root, graph, plan, run, resume=True)
            self.assertEqual(recovered["jobs"]["a"]["state"], "cached")
            self.assertEqual(recovered["jobs"]["b"]["state"], "completed")

    def test_strict_doctor_exits_nonzero_only_for_requested_failures(self):
        with patch("studio.foundation.compute.shutil.which", return_value=None), redirect_stdout(io.StringIO()):
            self.assertEqual(main(["doctor", "--strict"]), 1)
            self.assertEqual(main(["doctor", "--strict", "--require", "audio"]), 1)
            self.assertEqual(main(["doctor"]), 0)
