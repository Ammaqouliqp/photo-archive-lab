# Photo Archive Lab

A privacy-focused desktop and command-line utility for inspecting local image archives, identifying exact duplicates and reporting file metadata. Built with Python, Pillow and PyQt6.

[![Tests](https://github.com/Ammaqouliqp/photo-archive-lab/actions/workflows/tests.yml/badge.svg)](https://github.com/Ammaqouliqp/photo-archive-lab/actions/workflows/tests.yml)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue)
![Read only](https://img.shields.io/badge/Archive-read--only-green)

## Features

| Area | Capability |
| --- | --- |
| Inventory | Recursive image scanning, file size, dimensions, format counts |
| Duplicates | Streaming SHA-256 hashes, exact-byte duplicate groups |
| Integrity | Basic Pillow image verification and unreadable-file reporting |
| Desktop | Background scan, progress, sortable results and filters |
| Reporting | JSON summary via CLI, private CSV with relative paths and hashes |
| Data protection | No deletion, moving, uploads or identity recognition |

## Quick start

Python 3.10–3.12 recommended.

```bash
git clone https://github.com/Ammaqouliqp/photo-archive-lab.git
cd photo-archive-lab
python -m venv .venv
# Activate your virtual environment.
python -m pip install -r requirements-gui.txt
python dashboard.py
```

Choose an authorized local directory, scan, and filter results. CSV export creates a new file outside the selected archive and refuses to overwrite an existing report.

For CLI-only usage:

```bash
python -m pip install -r requirements.txt
python main.py /path/to/archive
python main.py /path/to/archive --csv report.csv
```

Save the report outside the scanned directory.

## Reproducible demonstration

```bash
python examples/create_demo.py demo-archive
python main.py demo-archive --csv demo-report.csv
```

The generator creates eight image candidates: five distinct geometric illustrations, two exact copies and one intentionally invalid image. It refuses to overwrite an existing directory. Expected counts: 8 candidates, 2 duplicate groups, 2 extra copies, 1 unreadable image. No personal photographs are included. Open the same folder in the dashboard to explore the results.

## Architecture

```mermaid
flowchart TD
    Input[Explicit local directory] --> Walk[Recursive file inventory]
    Walk --> Hash[Streaming SHA-256]
    Walk --> Verify[Pillow verification]
    Hash --> Summary[Exact duplicate groups]
    Verify --> Summary
    Summary --> GUI[Background Qt dashboard]
    Summary --> CLI[JSON summary]
    Summary --> CSV[Private CSV report]
```

- archive_core.py: inspection, recursive scan and aggregation.
- main.py: CLI and exclusive CSV export.
- dashboard.py: asynchronous desktop interface.
- examples/: generated synthetic archive and actual UI screenshot capture.
- tests/: regression tests using temporary folders and synthetic images.

## Privacy and limitations

All scanning is local and read-only with respect to the archive. No private images, historical matching reports, trained weights or private Git history are included. There is no facial identity matching or automatic deletion. Exact-byte duplicates are not perceptual duplicates. Logical duplicate bytes are not guaranteed recoverable disk space. Basic verification is not a full decode of every animation frame. Symlinks within the archive are skipped; do not modify the archive concurrently. Reports may contain sensitive filenames and hashes; keep them private. If directories cannot be accessed, results are incomplete. Large collections may consume memory for the inventory and display.

## Testing

```bash
python -m unittest discover -s tests -v
```

CI runs on Python 3.10 and 3.12 with Qt offscreen. The [Actions page](https://github.com/Ammaqouliqp/photo-archive-lab/actions) includes a dashboard screenshot artifact generated using only synthetic files. Manual desktop appearance validation is still required.

## Source availability

Public portfolio edition. No new source-code license is granted. Third-party dependencies retain their respective licenses.
