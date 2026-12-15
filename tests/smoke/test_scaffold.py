import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import bootstrap


class ScaffoldTests(unittest.TestCase):

    def test_python_packages_exist(self):

        for relative in bootstrap.package_paths():

            package = ROOT / "src/studio" / relative

            with self.subTest(package=str(relative)):
                self.assertTrue(package.is_dir())
                self.assertTrue(
                    (package / "__init__.py").is_file()
                )

    def test_python_packages_are_importable(self):

        for relative in bootstrap.package_paths():

            name = ".".join(
                ["studio", *relative.parts]
            )

            with self.subTest(package=name):
                self.assertIsNotNone(
                    importlib.import_module(name)
                )

    def test_content_directories_exist(self):

        for relative in bootstrap.tracked_paths():

            with self.subTest(directory=str(relative)):
                self.assertTrue(
                    (ROOT / relative).is_dir()
                )

    def test_scaffold_creates_local_directories(self):

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bootstrap.scaffold(root)

            for relative in bootstrap.LOCAL_DIRECTORIES:

                with self.subTest(directory=relative):
                    self.assertTrue(
                        (root / relative).is_dir()
                    )

    def test_production_configuration(self):

        path = ROOT / "configs/studio.json"

        config = json.loads(
            path.read_text(encoding="utf-8")
        )

        production = config["production"]

        self.assertEqual(production["width"], 1920)
        self.assertEqual(production["height"], 1080)
        self.assertEqual(production["fps"], 24)
        self.assertEqual(
            production["audio_sample_rate"],
            48000
        )

    def test_bootstrap_preserves_existing_files(self):

        with tempfile.TemporaryDirectory() as directory:

            root = Path(directory)

            bootstrap.scaffold(root)

            readme = root / "README.md"

            readme.write_text(
                "My existing project documentation",
                encoding="utf-8"
            )

            bootstrap.scaffold(root)

            self.assertEqual(
                readme.read_text(encoding="utf-8"),
                "My existing project documentation"
            )


if __name__ == "__main__":
    unittest.main()
