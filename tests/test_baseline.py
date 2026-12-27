"""Tests for the baselines, on a small made-up table."""

import pandas as pd

from gradewise.short_answer import baseline


def small_table():
    rows = []
    for q in range(10):
        reference = f"The metal number{q} conducts electricity"
        rows += [(f"q{q}", reference, reference, "correct")] * 3
        rows += [(f"q{q}", reference, "It does not conduct", "contradictory")] * 2
    return pd.DataFrame(
        rows, columns=["question_id", "reference_answer", "student_answer", "label"]
    )


def test_majority_always_gives_the_most_common_label():
    table = small_table()
    assert set(baseline.train_majority(table).predict(table)) == {"correct"}


def test_compare_notices_a_negation():
    same = baseline.compare("It conducts", "It conducts")
    opposite = baseline.compare("It doesn't conduct", "It conducts")
    assert same[:3] == [1.0, 1.0, 0.0]
    assert opposite[2] == 1.0


def test_compare_accepts_a_blank_answer():
    assert baseline.compare("", "It conducts")[:2] == [0.0, 0.0]


def test_tfidf_learns_a_simple_pattern():
    table = small_table()
    model = baseline.train_tfidf(table, "svm")
    assert (model.predict(table) == table["label"]).all()
