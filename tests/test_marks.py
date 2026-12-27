"""Tests for the marks."""

import pytest

from gradewise.schema import LABELS
from gradewise.short_answer.marks import find_warning, suggest_marks


@pytest.mark.parametrize(
    ("label", "covered", "missing", "marks"),
    [
        ("correct", 2, 0, 2.0),
        ("correct", 1, 1, 1.5),
        ("correct", 0, 2, 1.0),
        ("partially_correct_incomplete", 1, 1, 1.0),
        ("partially_correct_incomplete", 0, 2, 0.5),
        ("contradictory", 2, 0, 0.0),
        ("irrelevant", 0, 2, 0.0),
        ("correct", 0, 0, 2.0),
        ("partially_correct_incomplete", 0, 0, 1.0),
    ],
)
def test_marks_out_of_two(label, covered, missing, marks):
    assert suggest_marks(label, covered, missing, max_marks=2) == marks


@pytest.mark.parametrize("label", LABELS)
@pytest.mark.parametrize("max_marks", [0.25, 1, 2.5, 10])
def test_marks_stay_between_zero_and_the_maximum(label, max_marks):
    for covered in range(4):
        assert 0 <= suggest_marks(label, covered, 3 - covered, max_marks) <= max_marks


def test_exactly_between_two_halves_rounds_up():
    assert suggest_marks("partially_correct_incomplete", 2, 1, max_marks=3) == 2  # 1.75


def test_teacher_is_warned_about_an_opposite_statement():
    assert "opposite of: light" in find_warning("correct", 2, 1, denied=("light",))
    assert find_warning("contradictory", 0, 2, denied=("light",)) == ""


def test_teacher_is_warned_when_model_and_rubric_disagree():
    assert "no expected concept" in find_warning("correct", 0, 2)
    assert "fewer than half" in find_warning("correct", 1, 2)
    assert "contradictory" in find_warning("contradictory", 2, 0)
    assert find_warning("correct", 2, 0) == ""
    assert find_warning("irrelevant", 0, 2) == ""
