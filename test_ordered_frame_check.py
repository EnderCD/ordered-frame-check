import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("ordered_frame_check.py")


class FrameCheckTests(unittest.TestCase):
    def run_frames(self, names, *args):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)
            for name in names:
                if name.endswith("/"):
                    (target / name).mkdir()
                else:
                    (target / name).touch()
            return subprocess.run(
                [sys.executable, str(SCRIPT), folder, "--prefix", "shot_", *args],
                text=True, capture_output=True, check=False,
            )

    def test_complete(self):
        result = self.run_frames(["shot_09.png", "shot_10.PNG", "shot_11.png"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("3 frames (9-11)", result.stdout)

    def test_huge_gap_stays_compact(self):
        result = self.run_frames(["shot_0.png", "shot_999999999999999999.png"])
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout.strip(), "MISSING 1-999999999999999998")

    def test_duplicate_padding_variants(self):
        result = self.run_frames(["shot_01.png", "shot_1.PNG"])
        self.assertEqual(result.returncode, 1)
        self.assertIn('DUPLICATE 1: ["shot_01.png", "shot_1.PNG"]', result.stdout)

    def test_explicit_bounds_find_missing_edges_and_extra(self):
        result = self.run_frames(["shot_0.png", "shot_2.png", "shot_3.png"],
                                 "--start", "1", "--end", "4")
        self.assertEqual(result.returncode, 1)
        self.assertIn("MISSING 1\nMISSING 4\n", result.stdout)
        self.assertIn("OUT OF RANGE 0", result.stdout)

    def test_other_extensions_and_nonmatching_names(self):
        result = self.run_frames(["shot_01.jpg", "shot_02.JPG", "shot_99.png",
                                  "shot_50.jpg/", "shot_3-upscaled.jpg", "Shot_4.jpg"],
                                 "--ext", ".JpG")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("2 frames (1-2)", result.stdout)

    def test_empty_with_and_without_bound(self):
        result = self.run_frames([])
        self.assertEqual(result.returncode, 1)
        self.assertIn("No matching frames", result.stderr)
        result = self.run_frames([], "--start", "11", "--end", "14")
        self.assertEqual(result.returncode, 1)
        self.assertIn("MISSING 11-14", result.stdout)

    def test_bad_bounds(self):
        self.assertEqual(self.run_frames([], "--start", "1").returncode, 2)
        self.assertEqual(self.run_frames([], "--start", "2", "--end", "1").returncode, 2)

    def test_unreadable_directory_and_oversize_number(self):
        self.assertEqual(self.run_frames(["shot_1000000000000000000.png"]).returncode, 2)
        with tempfile.TemporaryDirectory() as folder:
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(Path(folder) / "not-a-directory"),
                 "--prefix", "shot_"], text=True, capture_output=True, check=False,
            )
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
