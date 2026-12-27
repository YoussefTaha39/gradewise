"""Tests for loading and checking the data."""

import pandas as pd
import pytest

from gradewise.data import checks, scientsbank


def table(rows):
    return pd.DataFrame(rows, columns=["question_id", "student_answer", "label"])


def test_leak_is_found_despite_case_and_punctuation():
    train = table([("q1", "It melts.", "correct")])
    test = table([("q1", "it melts", "correct"), ("q2", "It melts.", "correct")])
    assert list(checks.leaked_answers(train, test).index) == [0]


def test_negation_is_not_treated_as_a_repeat():
    train = table([("q1", "It melts.", "correct")])
    test = table([("q1", "It does not melt.", "contradictory")])
    assert checks.leaked_answers(train, test).empty


def test_conflicting_labels_are_found():
    rows = [("q1", "Yes", "correct"), ("q1", "yes.", "irrelevant"), ("q1", "No", "correct")]
    assert len(checks.conflicting_answers(table(rows))) == 2


def test_label_counts_show_zero():
    counts = checks.label_counts({"a": table([("q1", "x", "correct")])}, scientsbank.LABELS)
    assert counts.loc["non_domain", "a"] == 0


def test_validation_shares_no_question_with_train():
    rows = [(f"q{i % 20}", f"answer {i}", scientsbank.LABELS[i % 3]) for i in range(200)]
    train, validation = scientsbank.split_validation(table(rows))
    assert not set(train["question_id"]) & set(validation["question_id"])
    assert len(train) + len(validation) == 200


def test_damaged_file_is_rejected(tmp_path):
    path = tmp_path / "data.zip"
    path.write_bytes(b"not the dataset")
    with pytest.raises(ValueError, match="damaged"):
        scientsbank.download(path)


@pytest.mark.skipif(not scientsbank.DEFAULT_PATH.exists(), reason="dataset not downloaded")
def test_real_data_matches_published_sizes():
    splits = scientsbank.load_scientsbank()
    sizes = {name: len(t) for name, t in splits.items()}
    assert sizes["train"] + sizes["validation"] == 4969
    assert (sizes["test_ua"], sizes["test_uq"], sizes["test_ud"]) == (540, 733, 4562)
    for name in ("validation", "test_uq", "test_ud"):
        assert checks.leaked_answers(splits["train"], splits[name]).empty
