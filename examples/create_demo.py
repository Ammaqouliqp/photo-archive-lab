"""Create a new synthetic image archive; no photographs or personal data."""
import argparse
from pathlib import Path
import shutil
from PIL import Image, ImageDraw


def create_demo(root):
    root = Path(root)
    root.mkdir(parents=False, exist_ok=False)
    try:
        (root / "copies").mkdir()
        (root / "collection").mkdir()
        patterns = [
            ("geometry.png", (640, 400), "#243342", "#85c7bd"),
            ("landscape.png", (800, 450), "#22394c", "#e7b675"),
            ("study.png", (480, 480), "#483b57", "#b9a2d6"),
            ("collection/grid.png", (600, 400), "#334238", "#b9d6a0"),
            ("collection/poster.png", (480, 640), "#4f3838", "#e9c4a0"),
        ]
        for name, size, background, accent in patterns:
            image = Image.new("RGB", size, background)
            draw = ImageDraw.Draw(image)
            w, h = size
            draw.rectangle((w//8, h//8, w*7//8, h*7//8), outline=accent, width=5)
            draw.ellipse((w//3, h//4, w*2//3, h*3//4), fill=accent)
            image.save(root / name)
        shutil.copyfile(root / "geometry.png", root / "copies" / "geometry-copy.png")
        shutil.copyfile(root / "landscape.png", root / "copies" / "landscape-copy.png")
        (root / "collection" / "invalid.png").write_bytes(b"synthetic invalid image fixture\n")
    except BaseException:
        shutil.rmtree(root)
        raise
    return root


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", default="demo-archive")
    args = parser.parse_args()
    try:
        print("Created:", create_demo(args.directory))
    except OSError as error:
        parser.exit(1, f"Error: {error}\n")
