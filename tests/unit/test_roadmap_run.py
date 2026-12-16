"""Evidence reuse and failure isolation in the cross-phase runner."""

import tempfile
import unittest
from pathlib import Path

from studio.production.roadmap import Step, run_all


class RoadmapRunTest(unittest.TestCase):
    def test_reuse_checks_inputs_and_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.txt"
            first = root / "first.txt"
            second = root / "second.txt"
            source.write_text("a")
            calls = []

            def first_action():
                calls.append("first")
                first.write_text(source.read_text())

            def second_action():
                calls.append("second")
                second.write_text(first.read_text().upper())

            # Intentionally reversed: execution must follow dependencies.
            steps = [Step("second", ("02",), ("first",), (first,), (second,), second_action),
                     Step("first", ("01",), (), (source,), (first,), first_action)]
            result = run_all(root, root / "run", root / "model", steps_override=steps)
            self.assertEqual([result["steps"][key]["status"] for key in ("first", "second")],
                             ["completed", "completed"])
            self.assertEqual(second.read_text(), "A")
            result = run_all(root, root / "run", root / "model", resume=True,
                             steps_override=steps)
            self.assertEqual(calls, ["first", "second"])
            self.assertEqual(result["steps"]["second"]["status"], "reused")
            source.write_text("b")
            run_all(root, root / "run", root / "model", resume=True, steps_override=steps)
            self.assertEqual(calls, ["first", "second", "first", "second"])
            self.assertEqual(second.read_text(), "B")
            second.write_text("corrupt")
            run_all(root, root / "run", root / "model", resume=True, steps_override=steps)
            self.assertEqual(calls[-1], "second")
            self.assertEqual(second.read_text(), "B")

    def test_failure_blocks_descendant_but_not_independent_work(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "independent.txt"

            def fail():
                raise RuntimeError("source unavailable")

            steps = [Step("failed", ("05",), (), (), (root / "failed.txt",), fail),
                     Step("downstream", ("05",), ("failed",), (),
                          (root / "downstream.txt",), lambda: None),
                     Step("independent", ("18",), (), (), (output,),
                          lambda: output.write_text("measured"))]
            result = run_all(root, root / "run", root / "model", steps_override=steps)
            self.assertEqual(result["steps"]["failed"]["status"], "failed")
            self.assertEqual(result["steps"]["downstream"]["status"], "blocked")
            self.assertEqual(result["steps"]["independent"]["status"], "completed")
            self.assertEqual(len(result["phases"]), 19)
            self.assertTrue(all(phase["status"] == "open" for phase in result["phases"].values()))


if __name__ == "__main__":
    unittest.main()
