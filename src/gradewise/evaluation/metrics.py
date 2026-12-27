"""Scores for the grading models.

Input:  true labels and predicted labels
Output: Macro-F1, accuracy and a table with one row per label

Macro-F1 is the average F1 of the labels that appear in the true labels. A label with no
true examples is left out of the average, because the model cannot get it right.
"""

import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, precision_recall_fscore_support


def macro_f1(true, predicted) -> float:
    """Average F1 over the labels present in `true`, with equal weight for each label."""
    present = sorted(set(true))
    return float(f1_score(true, predicted, labels=present, average="macro", zero_division=0))


def accuracy(true, predicted) -> float:
    """Share of answers with the right label."""
    return float(accuracy_score(true, predicted))


def label_report(true, predicted, labels: list[str]) -> pd.DataFrame:
    """Precision, recall and F1 for every label, and how many true examples it has."""
    precision, recall, f1, count = precision_recall_fscore_support(
        true, predicted, labels=labels, zero_division=0
    )
    columns = {"precision": precision, "recall": recall, "F1": f1, "answers": count}
    return pd.DataFrame(columns, index=labels)
