"""Find text lines and sort them from top to bottom.

Input:  cleaned photo
Output: ordered boxes, one for each line, and the line images

docTR finds single words. Joining them into lines is our own code.
"""

from typing import NamedTuple

import numpy as np

from gradewise.handwriting.cleanup import Cleaned

EDGE = 0.01  # part of the height; closer to the edge means that the word may be cut off


class Box(NamedTuple):
    """A rectangle in pixels."""

    left: int
    top: int
    right: int
    bottom: int

    @property
    def height(self) -> int:
        return self.bottom - self.top


def shared_height(first: Box, second: Box) -> float:
    """Return how much of the lower box lies at the same height as the other one, from 0 to 1."""
    shared = min(first.bottom, second.bottom) - max(first.top, second.top)
    return max(0, shared) / max(1, min(first.height, second.height))


def around(boxes: list[Box]) -> Box:
    """Return the box that contains all the boxes."""
    lefts, tops, rights, bottoms = zip(*boxes, strict=True)
    return Box(min(lefts), min(tops), max(rights), max(bottoms))


def join_words(words: list[Box]) -> list[Box]:
    """Join words into lines and sort the lines from top to bottom.

    We go from left to right and compare each word with the last word of every line, not with the
    whole line. This way, a line may slowly climb or fall.
    """
    lines: list[list[Box]] = []
    for word in sorted(words):
        best = max(lines, key=lambda line: shared_height(line[-1], word), default=None)
        if best is not None and shared_height(best[-1], word) >= 0.5:
            best.append(word)
        else:
            lines.append([word])
    return sorted((around(line) for line in lines), key=lambda box: box.top + box.bottom)


def leave_out_cut(words: list[Box], cleaned: Cleaned) -> tuple[list[Box], int]:
    """Leave out words that the top or bottom edge of the photo cuts off, and count them.

    They usually belong to the text above or below. If nothing else is left, they stay. After
    straightening, the old edges lie inside the picture, so we compare with the original photo.
    """
    height = cleaned.size_before[0]
    whole = []
    for word in words:
        middle = (word.left + word.right) / 2
        top = cleaned.height_before(middle, word.top)
        bottom = cleaned.height_before(middle, word.bottom)
        if top > EDGE * height and bottom < height - EDGE * height:
            whole.append(word)
    return (whole, len(words) - len(whole)) if whole else (words, 0)


def cut_out(photo: np.ndarray, box: Box) -> np.ndarray:
    """Return the line image with a small margin, so that no tall letter is cut."""
    margin = round(0.15 * box.height)
    height, width = photo.shape[:2]
    return photo[
        max(0, box.top - margin) : min(height, box.bottom + margin),
        max(0, box.left - margin) : min(width, box.right + margin),
    ]


class LineFinder:
    """Holds the docTR word detector, so that it is loaded only once."""

    def __init__(self, detector):
        self.detector = detector

    @classmethod
    def load(cls, name: str) -> "LineFinder":
        import torch
        from doctr.models import detection_predictor

        detector = detection_predictor(name, pretrained=True)
        return cls(detector.cuda() if torch.cuda.is_available() else detector)

    def find_words(self, photo: np.ndarray) -> list[Box]:
        """docTR gives positions from 0 to 1. We turn them into pixels."""
        height, width = photo.shape[:2]
        found = self.detector([photo])[0]
        table = found["words"] if isinstance(found, dict) else found
        boxes = [
            Box(round(x1 * width), round(y1 * height), round(x2 * width), round(y2 * height))
            for x1, y1, x2, y2 in np.clip(np.asarray(table)[:, :4], 0, 1)
        ]
        return [box for box in boxes if box.right > box.left and box.bottom > box.top]

    def find(self, cleaned: Cleaned) -> tuple[list[Box], int]:
        """Return the lines in reading order, and how many cut-off words were left out."""
        words, cut = leave_out_cut(self.find_words(cleaned.image), cleaned)
        return join_words(words), cut
