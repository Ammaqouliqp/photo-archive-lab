"""Read-only photo archive inspector. No images are moved or uploaded."""
import argparse
import csv
import json
from pathlib import Path

from archive_core import scan, summarize


def export_report(path, photos, root):
    path = Path(path).expanduser().resolve()
    root = Path(root).expanduser().resolve()
    if path.suffix.lower() != ".csv":
        raise ValueError("Report must use a .csv extension")
    if path.is_relative_to(root):
        raise ValueError("Save the report outside the scanned archive")
    def safe(value):
        if isinstance(value, str) and (value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n"))):
            return "'" + value
        return value
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["path", "bytes", "sha256", "width", "height", "error"])
        for photo in photos:
            writer.writerow([safe(v) for v in (photo.path, photo.size, photo.digest, photo.width, photo.height, photo.error)])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Local archive directory to inspect")
    parser.add_argument("--csv", type=Path, help="Create a new private report outside the archive")
    args = parser.parse_args(argv)
    try:
        photos, errors = scan(args.folder)
        stats, _ = summarize(photos)
        print(json.dumps({**stats, "unreadable_directories": len(errors)}, indent=2))
        if args.csv:
            export_report(args.csv, photos, args.folder)
        if errors:
            print("Warning: some directories could not be scanned; report is incomplete.")
        return 1 if errors else 0
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
