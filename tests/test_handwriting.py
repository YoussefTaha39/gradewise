"""Reading photos, tested with drawn pages and stand-ins for docTR and TrOCR."""

import io

import cv2
import numpy as np
import pytest
from PIL import Image

from gradewise.config import load_settings
from gradewise.handwriting.cleanup import (
    Cleaned,
    clean_photo,
    even_light,
    find_angle,
    load_photo,
    turn,
)
from gradewise.handwriting.lines import Box, LineFinder, cut_out, join_words, leave_out_cut
from gradewise.handwriting.quality import find_problem
from gradewise.handwriting.reader import PhotoReader

SETTINGS = load_settings("handwriting_reader")


@pytest.fixture
def page():
    """A light page with three written lines."""
    image = np.full((900, 1600, 3), 215, np.uint8)
    for row, text in enumerate(["the motor will not work", "because the circuit", "is broken"]):
        cv2.putText(
            image, text, (150, 250 + 200 * row), cv2.FONT_HERSHEY_SIMPLEX, 2.5, (60,) * 3, 5
        )
    return image


# Quality


def test_a_clear_photo_is_accepted(page):
    assert find_problem(page) == ""


@pytest.mark.parametrize(
    ("change", "word"),
    [
        (lambda page: cv2.GaussianBlur(page, (0, 0), 6), "blurred"),
        (lambda page: (page * 0.25).astype(np.uint8), "dark"),
        (lambda page: cv2.resize(page, (640, 360)), "small"),
        (lambda page: np.full_like(page, 215), "faint"),
    ],
)
def test_bad_photos_are_rejected_with_a_reason(page, change, word):
    assert word in find_problem(change(page))


# Clean-up


@pytest.mark.parametrize("angle", [-12, -5, 4, 10])
def test_a_turned_photo_is_straightened(page, angle):
    assert find_angle(turn(page, angle)) == pytest.approx(-angle, abs=0.5)
    assert abs(find_angle(clean_photo(turn(page, angle)).image)) <= 0.5


def test_a_straight_or_empty_photo_is_not_turned(page):
    assert find_angle(page) == 0
    assert find_angle(np.full_like(page, 215)) == 0


def test_turning_loses_no_corner(page):
    height, width = turn(page, 10).shape[:2]
    assert height > page.shape[0] and width > page.shape[1]


def test_a_shadow_disappears_but_the_writing_stays(page):
    shadow = np.linspace(1, 0.4, page.shape[1])[None, :, None]
    flat = even_light((page * shadow).astype(np.uint8))[..., 0]
    paper = flat[20:120]  # above the writing
    assert int(paper.max()) - int(paper.min()) < 25
    assert flat.min() < 120


def test_the_phone_rotation_is_applied():
    file = io.BytesIO()
    image = Image.new("RGB", (400, 200), "white")
    exif = image.getexif()
    exif[0x0112] = 6  # the phone was held upright
    image.save(file, "JPEG", exif=exif)
    file.seek(0)
    assert load_photo(file).shape == (400, 200, 3)


# Lines


def test_words_are_joined_in_reading_order():
    first = [Box(100, 100, 200, 140), Box(220, 95, 330, 145), Box(350, 105, 400, 138)]
    second = [Box(90, 180, 260, 225), Box(280, 185, 420, 220)]
    lines = join_words([second[1], first[2], first[0], second[0], first[1]])
    assert lines == [Box(100, 95, 400, 145), Box(90, 180, 420, 225)]


def test_a_climbing_line_stays_one_line():
    climbing = [Box(100 * i, 300 - 12 * i, 100 * i + 80, 340 - 12 * i) for i in range(12)]
    below = [Box(100 * i, 370 - 12 * i, 100 * i + 80, 410 - 12 * i) for i in range(12)]
    assert len(join_words(climbing + below)) == 2


def test_no_words_give_no_lines():
    assert join_words([]) == []


def test_cut_words_are_left_out_and_counted():
    photo = Cleaned(np.zeros((400, 800, 3), np.uint8), 0.0, (400, 800))
    cut, whole = Box(0, 0, 500, 30), Box(0, 100, 500, 150)
    assert leave_out_cut([cut, whole], photo) == ([whole], 1)
    assert leave_out_cut([cut], photo) == ([cut], 0)  # better a cut word than nothing


@pytest.mark.parametrize("angle", [-6, 6])
def test_cut_words_are_found_after_straightening(angle):
    """The old edge now lies inside the larger picture. Mark a word there and turn the photo."""
    photo = np.full((400, 1600, 3), 255, np.uint8)
    photo[0:30, 1200:1400], photo[180:220, 1200:1400] = 0, 0
    cleaned = Cleaned(turn(photo, angle), angle, (400, 1600))
    dark = (cleaned.image[..., 0] < 128).astype(np.uint8)
    dark = cv2.erode(dark, np.ones((5, 5), np.uint8))
    _, _, stats, _ = cv2.connectedComponentsWithStats(dark)
    words = sorted((Box(x, y, x + w, y + h) for x, y, w, h, _ in stats[1:]), key=lambda b: b.top)
    assert len(words) == 2 and words[0].top > 5  # it does not touch the edge of the new picture
    assert leave_out_cut(words, cleaned) == ([words[1]], 1)


def test_line_images_stay_inside_the_photo(page):
    assert cut_out(page, Box(0, 0, 1600, 900)).shape == page.shape
    assert cut_out(page, Box(100, 100, 300, 200)).shape == (130, 230, 3)


@pytest.mark.parametrize("wrap", [lambda table: {"words": table}, lambda table: table])
def test_doctr_positions_become_pixels(page, wrap):
    table = np.array([[0.1, 0.2, 0.3, 0.4, 0.9], [0.5, 0.5, 0.5, 0.6, 0.9]])  # the second is empty
    finder = LineFinder(lambda photos: [wrap(table)])
    assert finder.find_words(page) == [Box(160, 180, 480, 360)]


def test_the_line_detector_in_the_settings_exists():
    from doctr.models import detection

    assert callable(getattr(detection, SETTINGS["line_detector"], None))


# The whole reader


class Finder:
    def __init__(self, boxes, cut=0):
        self.answer = boxes, cut

    def find(self, cleaned):
        return self.answer


class Reader:
    """Reads "line 1", "line 2" and so on, and is less sure of every next line."""

    def read(self, images):
        return [(f"line {i}", 1 - 0.15 * i) for i in range(1, len(images) + 1)]


BOXES = [Box(100, 100, 500, 160), Box(100, 300, 500, 360)]


def test_lines_are_read_in_order_and_uncertain_ones_are_marked(page):
    result = PhotoReader(Finder(BOXES, cut=1), Reader(), SETTINGS).read(page)
    assert result.text == "line 1\nline 2"
    assert [line.uncertain for line in result.lines] == [False, True]
    assert "not read: 1" in result.note and result.problem == ""


def test_a_blurred_photo_is_not_read_unless_the_teacher_insists(page):
    blurred = cv2.GaussianBlur(page, (0, 0), 6)
    reader = PhotoReader(Finder(BOXES), Reader(), SETTINGS)
    assert "blurred" in reader.read(blurred).problem and reader.read(blurred).text == ""
    assert reader.read(blurred, check_quality=False).text == "line 1\nline 2"


def test_a_page_without_writing_is_explained(page):
    assert "No writing" in PhotoReader(Finder([]), Reader(), SETTINGS).read(page).problem
