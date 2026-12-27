"""Tests for the scores, using an example worked out by hand in docs/steps/step-04.md."""

import pytest

from gradewise.evaluation import metrics

TRUE = ["correct", "correct", "correct", "contradictory", "contradictory"]


def test_macro_f1_matches_hand_calculation():
    predicted = ["correct", "correct", "contradictory", "correct", "contradictory"]
    assert metrics.macro_f1(TRUE, predicted) == pytest.approx((2 / 3 + 1 / 2) / 2)
    assert metrics.accuracy(TRUE, predicted) == pytest.approx(3 / 5)


def test_always_answering_correct_gets_a_low_macro_f1():
    assert metrics.accuracy(TRUE, ["correct"] * 5) == pytest.approx(0.6)
    assert metrics.macro_f1(TRUE, ["correct"] * 5) == pytest.approx(0.375)


def test_absent_label_is_left_out_of_the_average():
    predicted = ["correct", "correct", "irrelevant", "contradictory", "contradictory"]
    assert metrics.macro_f1(TRUE, predicted) == pytest.approx((0.8 + 1.0) / 2)


def test_report_has_a_row_for_every_label():
    report = metrics.label_report(TRUE, TRUE, ["correct", "contradictory", "non_domain"])
    assert report["answers"].tolist() == [3, 2, 0]
