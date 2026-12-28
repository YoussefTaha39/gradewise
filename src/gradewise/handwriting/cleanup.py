"""Straighten the photo and even out the light.

Input:  photo file
Output: cleaned photo, as an RGB array, and how it was turned

The photo must be taken from above. Turning it by a small angle is corrected, but the slanted view
from the side is not.
"""

import math
from pathlib import Path
from typing import BinaryIO, NamedTuple

import cv2
import numpy as np
from PIL import Image, ImageOps

from gradewise.handwriting.quality import to_gray

MAX_SIDE = 3000
MAX_ANGLE = 15
MIN_ANGLE = 0.3  # smaller angles do not disturb the reading


class Cleaned(NamedTuple):
    """A cleaned photo that remembers where the edges of the original photo were."""

    image: np.ndarray
    angle: float
    size_before: tuple[int, int]  # height and width

    def height_before(self, x: float, y: float) -> float:
        """Return how far down a point was in the original photo."""
        height, width = self.image.shape[:2]
        turned = math.radians(self.angle)
        across, down = x - width / 2, y - height / 2
        return math.sin(turned) * across + math.cos(turned) * down + self.size_before[0] / 2


def load_photo(source: str | Path | BinaryIO) -> np.ndarray:
    """Open a photo the way it was held, because phones store the rotation separately."""
    with Image.open(source) as image:
        photo = ImageOps.exif_transpose(image).convert("RGB")
    photo.thumbnail((MAX_SIDE, MAX_SIDE))
    return np.asarray(photo)


def turn(image: np.ndarray, angle: float) -> np.ndarray:
    """Rotate around the center and make the picture larger, so that no corner is lost."""
    height, width = image.shape[:2]
    matrix = cv2.getRotationMatrix2D((width / 2, height / 2), angle, 1)
    cos, sin = abs(matrix[0, 0]), abs(matrix[0, 1])
    new_width, new_height = round(width * cos + height * sin), round(width * sin + height * cos)
    matrix[0, 2] += (new_width - width) / 2
    matrix[1, 2] += (new_height - height) / 2
    paper = np.median(image.reshape(-1, image.shape[2] if image.ndim == 3 else 1), axis=0)
    return cv2.warpAffine(
        image,
        matrix,
        (new_width, new_height),
        flags=cv2.INTER_CUBIC,
        borderValue=[float(value) for value in paper],
    )


def find_angle(photo: np.ndarray) -> float:
    """Return the angle that makes the lines level.

    When the lines are level, rows full of ink and empty rows follow each other suddenly. We try
    every angle and keep the one with the strongest changes from row to row.
    """
    width = 800
    gray = to_gray(photo)
    height = max(1, round(gray.shape[0] * width / gray.shape[1]))
    small = cv2.resize(gray, (width, height), interpolation=cv2.INTER_AREA)
    ink = cv2.subtract(cv2.medianBlur(small, 31), small)  # darker than the paper around it
    ink = np.where(ink > 12, 255, 0).astype(np.uint8)

    def contrast(angle: float) -> float:
        matrix = cv2.getRotationMatrix2D((width / 2, height / 2), angle, 1)
        rows = cv2.warpAffine(ink, matrix, (width, height)).sum(axis=1, dtype=np.float64)
        return float((np.diff(rows) ** 2).sum())

    rough = max(np.arange(-MAX_ANGLE, MAX_ANGLE + 1), key=contrast)
    best = max(np.arange(rough - 1, rough + 1.01, 0.1), key=contrast)
    is_clear = contrast(best) > 1.05 * contrast(0)
    return round(float(best), 1) if is_clear and abs(best) >= MIN_ANGLE else 0.0


def even_light(photo: np.ndarray) -> np.ndarray:
    """Remove shadows: divide every pixel by the brightness of the paper around it."""
    gray = to_gray(photo)
    size = max(15, round(max(gray.shape) / 40)) | 1
    paper = cv2.dilate(gray, np.ones((size, size), np.uint8))  # hides the thin pen strokes
    paper = cv2.GaussianBlur(paper, (0, 0), size / 2)
    flat = cv2.divide(gray, np.maximum(paper, 1), scale=245)
    return cv2.cvtColor(flat, cv2.COLOR_GRAY2RGB)


def clean_photo(photo: np.ndarray, straighten: bool = True, light: bool = False) -> Cleaned:
    """Straighten the photo and even out the light, if asked."""
    angle = find_angle(photo) if straighten else 0.0
    size = photo.shape[:2]
    if light:  # before turning, so that the added corners do not look like shadows
        photo = even_light(photo)
    return Cleaned(turn(photo, angle) if angle else photo, angle, size)
