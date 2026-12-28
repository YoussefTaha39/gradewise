"""Tests for the full grading, with a stand-in for the trained model."""

import pytest

from gradewise.pipeline import Grader
from gradewise.schema import GradingRequest


class StandIn:
    """Always gives the same label and remembers what it was asked."""

    def __init__(self, label):
        self.label, self.asked = label, None

    def predict(self, table):
        self.asked = table
        return [self.label] * len(table)


def request(answer, **changes):
    values = {
        "question": "What happens to ice when it is heated?",
        "reference_answer": "It melts because its particles gain energy.",
        "student_answer": answer,
        "max_marks": 2,
        "concepts": ("ice melts", "gain energy"),
    }
    return GradingRequest(**(values | changes))


def test_label_and_concepts_become_marks():
    model = StandIn("correct")
    result = Grader(model).grade(request("The ice melts."))
    assert result.suggested_marks == 1.5
    assert result.covered_concepts == ("ice melts",)
    assert result.missing_concepts == ("gain energy",)
    assert "Review this: gain energy." in result.feedback
    assert model.asked["student_answer"].tolist() == ["The ice melts."]


def test_wrong_answer_with_the_right_words_gets_zero_and_a_warning():
    result = Grader(StandIn("contradictory")).grade(request("The ice melts and gains energy."))
    assert result.suggested_marks == 0
    assert result.warning


def test_blank_answer_gets_zero_without_asking_the_model():
    model = StandIn("correct")
    result = Grader(model).grade(request("  "))
    assert result.suggested_marks == 0
    assert model.asked is None


def test_essays_have_their_own_function():
    with pytest.raises(ValueError, match="grade_essay"):
        Grader(classifier=StandIn("correct")).grade(request("text", question_type="essay"))
