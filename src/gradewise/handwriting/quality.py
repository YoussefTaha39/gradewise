"""Reject photos that are blurred, dark or too small.

Input:  photo, as an RGB array
Output: a message for the teacher, or an empty text when the photo is fine

The limits were set by measuring our own test photos and blurred copies of them. See step 12.
"""

import cv2
import numpy as np

COMPARE_WIDTH = 1600  # sharpness is measured at one size, so that every camera is treated alike
MIN_LONG_SIDE = 1000
MIN_SHARPNESS = 15.0
MIN_BRIGHTNESS = 80

PROBLEMS = {
    "small": "The photo is too small. Send the original photo, not a screenshot or a preview.",
    "dark": "The photo is too dark. Take it again with more light.",
    "blurred": "The photo is blurred, or the writing is very faint. Hold the camera still and retry.",
    "empty": "No writing was found. Type the answer, or take a new photo.",
}


def to_gray(photo: np.ndarray) -> np.ndarray:
    return photo if photo.ndim == 2 else cv2.cvtColor(photo, cv2.COLOR_RGB2GRAY)


def sharpness(photo: np.ndarray) -> float:
    """Measure how sudden the strongest edges are. Pen strokes have sudden edges in a sharp photo.

    Only the strongest 0.5% count, so the result does not depend much on the amount of writing.
    """
    gray = to_gray(photo)
    height = max(1, round(gray.shape[0] * COMPARE_WIDTH / gray.shape[1]))
    small = cv2.resize(gray, (COMPARE_WIDTH, height), interpolation=cv2.INTER_AREA)
    return float(np.percentile(np.abs(cv2.Laplacian(small, cv2.CV_64F)), 99.5))


def find_problem(photo: np.ndarray) -> str:
    """Return what is wrong with the photo and what to do about it."""
    if max(photo.shape[:2]) < MIN_LONG_SIDE:
        return PROBLEMS["small"]
    if np.median(to_gray(photo)) < MIN_BRIGHTNESS:
        return PROBLEMS["dark"]
    if sharpness(photo) < MIN_SHARPNESS:
        return PROBLEMS["blurred"]
    return ""
