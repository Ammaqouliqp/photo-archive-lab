import os
import tempfile
import unittest
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PIL import Image
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from dashboard import ArchiveWindow


class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_scan_and_filter(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            Image.new("RGB", (12, 12)).save(root / "one.png")
            (root / "two.png").write_bytes((root / "one.png").read_bytes())
            (root / "bad.png").write_bytes(b"invalid")
            window = ArchiveWindow()
            try:
                window.path.setText(directory)
                window.start_scan()
                for _ in range(300):
                    if not window.running:
                        break
                    QTest.qWait(10)
                self.assertFalse(window.running)
                self.assertEqual(window.table.rowCount(), 3)
                window.mode.setCurrentIndex(1)
                self.assertEqual(window.table.rowCount(), 2)
                window.mode.setCurrentIndex(2)
                self.assertEqual(window.table.rowCount(), 1)
                self.assertTrue(window.export.isEnabled())
                window.path.setText(str(root / "other"))
                self.assertFalse(window.export.isEnabled())
            finally:
                window.pool.waitForDone(3000)
                QApplication.processEvents()
                window.close()
