"""Read-only local photo inventory and exact duplicate review."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import os

EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".gif"}


@dataclass(frozen=True)
class Photo:
    path: str
    size: int
    digest: str
    width: int | None
    height: int | None
    error: str | None


def inspect_photo(path, root):
    from PIL import Image, UnidentifiedImageError
    relative = path.relative_to(root).as_posix()
    size = 0
    digest = ""
    try:
        if path.is_symlink() or not path.is_file():
            raise ValueError("Not a regular photo")
        before = path.stat()
        size = before.st_size
        checksum = sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                checksum.update(block)
        digest = checksum.hexdigest()
        with Image.open(path) as image:
            width, height = image.size
            image.verify()
        after = path.stat()
        if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino):
            raise ValueError("File changed during scan")
        return Photo(relative, size, digest, width, height, None)
    except (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombError, SyntaxError) as error:
        return Photo(relative, size, "", None, None, type(error).__name__)


def scan(root, progress=None):
    root = Path(root).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Choose an existing directory")
    photos, errors = [], []

    def on_error(error):
        errors.append(str(error))

    for directory, folders, filenames in os.walk(root, followlinks=False, onerror=on_error):
        folders[:] = sorted(f for f in folders if not (Path(directory) / f).is_symlink())
        for name in sorted(filenames):
            path = Path(directory) / name
            if path.suffix.lower() not in EXTENSIONS or path.is_symlink():
                continue
            photos.append(inspect_photo(path, root))
            if progress:
                progress(len(photos))
    return photos, errors


def summarize(photos):
    groups = defaultdict(list)
    for photo in photos:
        if photo.digest and photo.error is None:
            groups[photo.digest].append(photo)
    duplicates = sorted((sorted(items, key=lambda x: x.path) for items in groups.values() if len(items) > 1),
                        key=lambda items: items[0].path)
    return {
        "count": len(photos),
        "bytes": sum(p.size for p in photos),
        "invalid": sum(p.error is not None for p in photos),
        "duplicate_groups": len(duplicates),
        "duplicate_copies": sum(len(g)-1 for g in duplicates),
        "duplicate_bytes": sum(sum(p.size for p in g[1:]) for g in duplicates),
        "formats": dict(Counter(Path(p.path).suffix.lower() for p in photos)),
    }, duplicates
