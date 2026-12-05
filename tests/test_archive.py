import csv
import shutil
import tempfile
import unittest
from pathlib import Path
from PIL import Image

from archive_core import scan, summarize
from main import export_report


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.root = self.base / "photos"
        self.root.mkdir()
        (self.root / "sub").mkdir()
        Image.new("RGB", (20, 30), "red").save(self.root / "a.png")
        shutil.copyfile(self.root / "a.png", self.root / "sub" / "b.PNG")
        Image.new("RGB", (10, 10), "blue").save(self.root / "c.jpg")
        (self.root / "bad.png").write_bytes(b"bad")
        (self.root / "notes.txt").write_text("not a photo")

    def tearDown(self):
        self.temp.cleanup()

    def test_inventory_and_duplicates(self):
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        photos, errors = scan(self.root)
        self.assertEqual(errors, [])
        stats, groups = summarize(photos)
        self.assertEqual(stats["count"], 4)
        self.assertEqual(stats["invalid"], 1)
        self.assertEqual(stats["duplicate_groups"], 1)
        self.assertEqual(stats["duplicate_copies"], 1)
        self.assertEqual(stats["duplicate_bytes"], (self.root / "a.png").stat().st_size)
        self.assertEqual([p.path for p in groups[0]], ["a.png", "sub/b.PNG"])
        self.assertEqual({p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}, before)

    def test_dimensions(self):
        photos, _ = scan(self.root)
        image = next(p for p in photos if p.path == "a.png")
        self.assertEqual((image.width, image.height), (20, 30))

    def test_symlink_skipped(self):
        try:
            (self.root / "alias.png").symlink_to(self.root / "a.png")
            (self.root / "alias-folder").symlink_to(self.root / "sub", target_is_directory=True)
        except OSError:
            self.skipTest("Symlinks not available")
        self.assertEqual(len(scan(self.root)[0]), 4)

    def test_empty_and_invalid_directory(self):
        empty = self.base / "empty"
        empty.mkdir()
        self.assertEqual(summarize(scan(empty)[0])[0]["count"], 0)
        with self.assertRaises(ValueError):
            scan(self.root / "a.png")

    def test_report_no_overwrite_and_private_path(self):
        shutil.copyfile(self.root / "a.png", self.root / "=formula.png")
        photos, _ = scan(self.root)
        target = self.base / "report.csv"
        export_report(target, photos, self.root)
        with target.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 5)
        self.assertIn("'=formula.png", [r["path"] for r in rows])
        with self.assertRaises(FileExistsError):
            export_report(target, photos, self.root)
        with self.assertRaises(ValueError):
            export_report(self.root / "report.csv", photos, self.root)
        with self.assertRaises(ValueError):
            export_report(self.base / "report.txt", photos, self.root)

    def test_progress(self):
        seen = []
        scan(self.root, seen.append)
        self.assertEqual(seen, [1, 2, 3, 4])
