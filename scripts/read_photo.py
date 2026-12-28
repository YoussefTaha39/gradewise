"""Command line script that reads one photo of a handwritten answer.

Read a photo:              python scripts/read_photo.py photo.jpg
Save a picture per stage:  python scripts/read_photo.py photo.jpg --stages
Read a rejected photo:     python scripts/read_photo.py photo.jpg --anyway

The stages are saved in data/processed/photo_stages. Git ignores that folder, because photos of
handwriting are private.
"""

import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from gradewise.handwriting.cleanup import load_photo
from gradewise.handwriting.lines import cut_out
from gradewise.handwriting.reader import PhotoReader, PhotoText

STAGES = Path(__file__).resolve().parents[1] / "data/processed/photo_stages"


def save_stages(photo: np.ndarray, cleaned: np.ndarray, result: PhotoText, name: str) -> Path:
    """Save the photo as it was, cleaned, with its lines marked, and each line alone."""
    folder = STAGES / name
    folder.mkdir(parents=True, exist_ok=True)
    marked = cleaned.copy()
    for number, line in enumerate(result.lines, start=1):
        box = line.box
        cv2.rectangle(marked, (box.left, box.top), (box.right, box.bottom), (192, 31, 63), 4)
        Image.fromarray(cut_out(cleaned, box)).save(folder / f"4_line_{number}.png")
    for file, image in {"1_photo": photo, "2_cleaned": cleaned, "3_lines": marked}.items():
        Image.fromarray(image).save(folder / f"{file}.png")
    return folder


def main() -> None:
    parser = argparse.ArgumentParser(description="Read a photo of a handwritten answer.")
    parser.add_argument("photo", type=Path)
    parser.add_argument("--stages", action="store_true", help="save a picture of every stage")
    parser.add_argument("--anyway", action="store_true", help="skip the quality check")
    options = parser.parse_args()
    if not options.photo.exists():
        parser.error(f"there is no file {options.photo}")

    photo = load_photo(options.photo)
    reader = PhotoReader()
    result = reader.read(photo, check_quality=not options.anyway)
    if result.problem:
        print("Not read:", result.problem)
        return
    print(f"Turned by: {reader.clean(photo).angle} degrees\n")
    for line in result.lines:
        print(f"{line.confidence:4.0%}  {'check' if line.uncertain else '     '}  {line.text}")
    if result.note:
        print(f"\nNote: {result.note}")
    if options.stages:
        print(
            "\nStages saved in",
            save_stages(photo, reader.clean(photo).image, result, options.photo.stem),
        )


if __name__ == "__main__":
    main()
