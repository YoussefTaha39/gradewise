"""Tests for the format shared by the website and the grading engine."""

import pytest

from gradewise.schema import GradingRequest, GradingResult


def test_blank_answer_is_allowed():
    assert GradingRequest("Why?", "Because.", "", max_marks=2).student_answer == ""


def test_request_rejects_zero_marks():
    with pytest.raises(ValueError, match="max_marks"):
        GradingRequest("Why?", "Because.", "It melts", max_marks=0)


def test_request_rejects_unknown_question_type():
    with pytest.raises(ValueError, match="question_type"):
        GradingRequest("Why?", "Because.", "It melts", max_marks=2, question_type="mcq")


@pytest.mark.parametrize("marks", [-1, 3])
def test_result_rejects_marks_out_of_range(marks):
    with pytest.raises(ValueError, match="suggested_marks"):
        GradingResult(suggested_marks=marks, max_marks=2)


def test_result_rejects_unknown_label():
    with pytest.raises(ValueError, match="label"):
        GradingResult(suggested_marks=1, max_marks=2, label="almost")
