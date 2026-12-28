"""The tools for the final evaluation."""

import numpy as np
import pandas as pd
import pytest

from gradewise.essay.scorer import predict_test
from gradewise.evaluation.errors import (
    add_reading_errors,
    describe_answers,
    error_type,
    win_share,
)
from gradewise.schema import LABELS


@pytest.mark.parametrize(
    ("true", "predicted", "expected"),
    [
        ("correct", "correct", "right"),
        ("correct", "partially_correct_incomplete", "correct and partly correct mixed up"),
        ("contradictory", "correct", "wrong answer gets marks"),
        ("correct", "irrelevant", "good answer gets no marks"),
        ("contradictory", "irrelevant", "no marks, but for the wrong reason"),
    ],
)
def test_errors_are_named_by_what_they_mean(true, predicted, expected):
    assert error_type(true, predicted) == expected


def test_every_pair_of_labels_has_a_type():
    types = {error_type(a, b) for a in LABELS for b in LABELS}
    assert len(types) == 5


def test_answers_are_described():
    table = pd.DataFrame(
        {
            "student_answer": ["The ice does not melt", "ice melts"],
            "reference_answer": ["The ice melts"] * 2,
        }
    )
    result = describe_answers(table)
    assert list(result["negation differs"]) == [True, False]
    assert list(result["words"]) == [5, 2]
    assert result["shared words"][1] == 1


def test_a_better_model_wins_and_equal_models_do_not():
    labels = ["correct", "contradictory"] * 30
    table = pd.DataFrame({"question_id": np.repeat(range(10), 6), "label": labels})
    table["good"], table["bad"] = labels, "correct"
    share, low, high = win_share(table, "good", "bad", draws=100)
    assert share == 1 and 0 < low <= high
    assert win_share(table, "good", "good", draws=100) == (0, 0, 0)


def test_reading_errors_follow_the_rate():
    rng = np.random.default_rng(0)
    text = "the motor will still work " * 40
    assert add_reading_errors(text, 0, rng) == text
    changed = add_reading_errors(text, 0.1, rng)
    assert changed != text and len(changed.split()) == pytest.approx(200, abs=10)


def test_test_essays_never_influence_the_model():
    table = pd.DataFrame({"topic": [1, 1, 2, 2], "share": [0.0, 0.2, 0.8, 1.0]})
    features = pd.DataFrame({"words": [1, 2, 3, 4]})
    test = pd.DataFrame({"topic": [1, 2]})
    pair = (features, table), (features.head(2), test)
    assert list(predict_test("average", *pair)) == pytest.approx([0.1, 0.9])
    assert list(predict_test("average", *pair, new_topics=True)) == pytest.approx([0.9, 0.1])
