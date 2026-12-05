"""Capture the actual Qt dashboard using only generated synthetic files."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from dashboard import ArchiveWindow
from examples.create_demo import create_demo


def main():
    app = QApplication([])
    with tempfile.TemporaryDirectory() as directory:
        root = create_demo(Path(directory) / "demo-archive")
        window = ArchiveWindow()
        window.resize(1150, 720)
        window.show()
        window.path.setText(str(root))
        window.start_scan()
        for _ in range(500):
            if not window.running:
                break
            QTest.qWait(10)
        if window.running or window.table.rowCount() != 8:
            window.pool.waitForDone()
            raise RuntimeError("Demo scan did not complete successfully")
        window.path.setReadOnly(True)
        # The temporary path is a synthetic CI location, not a user's archive.
        app.processEvents()
        output = Path("screenshots")
        output.mkdir(exist_ok=True)
        if not window.grab().save(str(output / "photo-archive-lab.png")):
            raise RuntimeError("Unable to capture preview")
        window.close()


if __name__ == "__main__":
    main()
