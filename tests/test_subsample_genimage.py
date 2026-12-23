import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "subsample_genimage.py"


def create_source(root: Path):
    for split, count in (("train", 4), ("val", 3)):
        for label in ("ai", "nature"):
            folder = root / split / label
            folder.mkdir(parents=True)
            for index in range(count):
                (folder / f"{index}.png").write_bytes(f"dummy image {index}".encode())


def sha256(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_sampler(src: Path, dst: Path, train=2, val=1):
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--src",
            str(src),
            "--dst",
            str(dst),
            "--train",
            str(train),
            "--val",
            str(val),
            "--seed",
            "42",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


class TestGenImageSubsampler(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.temp_path = Path(self.temporary_directory.name)

    def tearDown(self):
        self.temporary_directory.cleanup()

    def test_copies_reproducible_subset_without_changing_originals(self):
        src = self.temp_path / "source"
        create_source(src)
        original_hashes = {
            path.relative_to(src): sha256(path) for path in src.rglob("*.png")
        }

        first, second = self.temp_path / "first", self.temp_path / "second"
        result = run_sampler(src, first)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(run_sampler(src, second).returncode, 0)

        for split, expected in (("train", 2), ("val", 1)):
            for label in ("ai", "nature"):
                first_files = sorted(
                    path.relative_to(first / split / label)
                    for path in (first / split / label).rglob("*.png")
                )
                second_files = sorted(
                    path.relative_to(second / split / label)
                    for path in (second / split / label).rglob("*.png")
                )
                self.assertEqual(len(first_files), expected)
                self.assertEqual(first_files, second_files)

        self.assertEqual(
            {
                path.relative_to(src): sha256(path) for path in src.rglob("*.png")
            },
            original_hashes,
        )

    def test_reports_missing_class_folder(self):
        src = self.temp_path / "source"
        create_source(src)
        missing_folder = src / "val" / "nature"
        for path in missing_folder.iterdir():
            path.unlink()
        missing_folder.rmdir()

        result = run_sampler(src, self.temp_path / "output")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"required folder not found: {missing_folder}", result.stderr)

    def test_fails_when_requested_count_is_unavailable(self):
        src = self.temp_path / "source"
        create_source(src)

        result = run_sampler(src, self.temp_path / "output", train=5)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("4 supported images; 5 required", result.stderr)
        self.assertFalse((self.temp_path / "output").exists())
