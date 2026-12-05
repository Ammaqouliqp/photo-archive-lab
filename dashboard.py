"""Local read-only photo archive dashboard."""
import sys
from pathlib import Path

from PyQt6.QtCore import QObject, QRunnable, QThreadPool, pyqtSignal, Qt
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                            QLineEdit, QPushButton, QFileDialog, QTableWidget, QTableWidgetItem,
                            QHeaderView, QAbstractItemView, QComboBox)
from archive_core import scan, summarize
from main import export_report


class Signals(QObject):
    done = pyqtSignal(object, object, str)
    progress = pyqtSignal(int)


class ScanTask(QRunnable):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.signals = Signals()

    def run(self):
        try:
            photos, errors = scan(self.path, self.signals.progress.emit)
            self.signals.done.emit(photos, errors, "")
        except Exception as error:
            self.signals.done.emit([], [], str(error))


class ArchiveWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Photo Archive Lab")
        self.resize(960, 680)
        self.photos = []
        self.root = None
        self.running = False
        self.pool = QThreadPool(self)
        self.setStyleSheet("""
            QWidget { background:#18212b;color:#e8eef5;font-size:14px; }
            QLineEdit,QComboBox,QTableWidget {background:#253444;border:1px solid #53677d;padding:7px;border-radius:6px;}
            QPushButton {background:#30465b;border:1px solid #607c95;border-radius:7px;padding:10px;}
            QPushButton:disabled {color:#a0a9b5;background:#252e38;}
            QHeaderView::section {background:#30465b;color:#e8eef5;padding:6px;}
        """)
        layout = QVBoxLayout(self)
        title = QLabel("Photo Archive Lab")
        font = title.font(); font.setPointSize(24); font.setBold(True); title.setFont(font)
        layout.addWidget(title)
        layout.addWidget(QLabel("Inspect image files and exact duplicates. Nothing is moved or uploaded."))
        row = QHBoxLayout()
        self.path = QLineEdit()
        self.path.setPlaceholderText("Choose an archive directory")
        self.path.setAccessibleName("Archive folder")
        self.browse = QPushButton("Browse")
        self.browse.clicked.connect(self.choose)
        self.start = QPushButton("Scan archive")
        self.start.clicked.connect(self.start_scan)
        row.addWidget(self.path, 1); row.addWidget(self.browse); row.addWidget(self.start)
        layout.addLayout(row)
        self.stats = QLabel("No scan yet")
        self.stats.setTextFormat(Qt.TextFormat.PlainText)
        self.stats.setWordWrap(True)
        layout.addWidget(self.stats)
        self.mode = QComboBox()
        self.mode.addItems(["All photos", "Exact duplicates", "Unreadable images"])
        self.mode.currentIndexChanged.connect(self.render)
        layout.addWidget(self.mode)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Relative path", "Bytes", "Dimensions", "Duplicate group", "Issue"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.setSortingEnabled(True)
        layout.addWidget(self.table, 1)
        self.export = QPushButton("Export private CSV report")
        self.export.setEnabled(False)
        self.export.clicked.connect(self.save)
        layout.addWidget(self.export)
        self.status = QLabel("Ready")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.path.textChanged.connect(self.invalidate)

    def invalidate(self, *_):
        self.photos = []
        self.root = None
        self.export.setEnabled(False)
        self.stats.setText("No scan yet")
        self.render()

    def choose(self):
        path = QFileDialog.getExistingDirectory(self, "Choose photo archive", self.path.text())
        if path:
            self.path.setText(path)

    def start_scan(self):
        if self.running or not self.path.text().strip():
            return
        self.invalidate()
        self.running = True
        self.start.setEnabled(False); self.browse.setEnabled(False); self.path.setEnabled(False)
        self.status.setText("Scanning…")
        self.task = ScanTask(self.path.text())
        self.task.signals.progress.connect(self.show_progress)
        self.task.signals.done.connect(self.finished)
        self.pool.start(self.task)

    def show_progress(self, count):
        if self.running:
            self.status.setText(f"Scanned {count} images…")

    def finished(self, photos, errors, error):
        self.running = False
        self.start.setEnabled(True); self.browse.setEnabled(True); self.path.setEnabled(True)
        if error:
            self.status.setText(error)
            return
        self.root = Path(self.path.text()).resolve()
        self.photos = photos
        stats, _ = summarize(photos)
        self.stats.setText(f"{stats['count']} photos  |  {stats['duplicate_groups']} duplicate groups  |  "
                           f"{stats['duplicate_copies']} extra copies  |  {stats['invalid']} unreadable  |  "
                           f"{stats['bytes']/1048576:.1f} MiB total")
        self.status.setText(f"Scan complete. {len(errors)} unreadable directories; no files modified.")
        self.export.setEnabled(True)
        self.render()

    def render(self, *_):
        _, duplicates = summarize(self.photos)
        group_ids = {p.path: str(i) for i, group in enumerate(duplicates, 1) for p in group}
        rows = [p for p in self.photos if self.mode.currentIndex() == 0 or
                (self.mode.currentIndex() == 1 and p.path in group_ids) or
                (self.mode.currentIndex() == 2 and p.error)]
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(rows))
        for r, photo in enumerate(rows):
            values = [photo.path, photo.size, f"{photo.width} × {photo.height}" if photo.width else "",
                      group_ids.get(photo.path, ""), photo.error or ""]
            for c, value in enumerate(values):
                item = QTableWidgetItem()
                item.setData(Qt.ItemDataRole.DisplayRole, value)
                self.table.setItem(r, c, item)
        self.table.setSortingEnabled(True)

    def save(self):
        if self.root is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "New private report", "archive-report.csv", "CSV files (*.csv)")
        if path:
            try:
                export_report(path, self.photos, self.root)
                self.status.setText("Private report saved; keep it local.")
            except (OSError, ValueError) as error:
                self.status.setText(str(error))

    def closeEvent(self, event):
        if self.running:
            self.status.setText("Scan in progress; close after it finishes.")
            event.ignore()
        else:
            super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ArchiveWindow()
    window.show()
    sys.exit(app.exec())
