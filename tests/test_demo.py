import tempfile
import unittest
from pathlib import Path
from archive_core import scan, summarize
from examples.create_demo import create_demo


class DemoTests(unittest.TestCase):
    def test_synthetic_archive(self):
        with tempfile.TemporaryDirectory() as directory:
            root = create_demo(Path(directory) / "demo")
            photos, errors = scan(root)
            stats, _ = summarize(photos)
            self.assertEqual(errors, [])
            self.assertEqual(stats["count"], 8)
            self.assertEqual(stats["duplicate_groups"], 2)
            self.assertEqual(stats["duplicate_copies"], 2)
            self.assertEqual(stats["invalid"], 1)
            before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
            with self.assertRaises(FileExistsError):
                create_demo(root)
            self.assertEqual({p: p.read_bytes() for p in root.rglob("*") if p.is_file()}, before)
