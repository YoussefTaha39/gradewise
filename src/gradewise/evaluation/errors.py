"""Collect wrong predictions, group them by pattern, and imitate reading errors.

Input:  answers with true and predicted labels
Output: error tables, and texts with random character errors
"""

import string

import numpy as np
import pandas as pd

from gradewise.data.checks import normalize
from gradewise.evaluation.metrics import macro_f1
from gradewise.preprocessing.text import simplify_text
from gradewise.short_answer.baseline import NEGATION

GETS_MARKS = {"correct", "partially_correct_incomplete"}


def error_type(true: str, predicted: str) -> str:
    """Say what an error would mean for the student."""
    if true == predicted:
        return "right"
    if true in GETS_MARKS and predicted in GETS_MARKS:
        return "correct and partly correct mixed up"
    if predicted in GETS_MARKS:
        return "wrong answer gets marks"
    if true in GETS_MARKS:
        return "good answer gets no marks"
    return "no marks, but for the wrong reason"


def describe_answers(table: pd.DataFrame) -> pd.DataFrame:
    """Add things that could explain an error: length, shared words and negation."""
    rows = []
    for answer, reference in zip(table["student_answer"], table["reference_answer"], strict=True):
        a = set(normalize(simplify_text(answer)).split())
        r = set(normalize(simplify_text(reference)).split())
        rows.append(
            {
                "words": len(answer.split()),
                "shared words": len(a & r) / max(1, len(a)),
                "negation differs": bool(a & NEGATION) != bool(r & NEGATION),
            }
        )
    return pd.concat([table.reset_index(drop=True), pd.DataFrame(rows)], axis=1)


def win_share(table: pd.DataFrame, first: str, second: str, draws: int = 2000, seed: int = 0):
    """Draw the questions again and again, and count how often the first model is better.

    Whole questions are drawn, because answers to the same question are alike.
    Returns the share of draws and the 95% range of the difference in Macro-F1.
    """
    rng = np.random.default_rng(seed)
    parts = [part for _, part in table.groupby("question_id")]
    gains = []
    for _ in range(draws):
        drawn = pd.concat([parts[i] for i in rng.integers(0, len(parts), len(parts))])
        gains.append(
            macro_f1(drawn["label"], drawn[first]) - macro_f1(drawn["label"], drawn[second])
        )
    return float(np.mean(np.array(gains) > 0)), *np.percentile(gains, [2.5, 97.5]).tolist()


def add_reading_errors(text: str, rate: float, rng: np.random.Generator) -> str:
    """Change, remove or add letters at random, like a reader that makes mistakes.

    Real reading errors are not random: TrOCR often writes another real word instead.
    """
    letters = list(string.ascii_lowercase)
    result = []
    for character in text:
        if character == " " or rng.random() >= rate:
            result.append(character)
            continue
        kind = rng.integers(3)
        if kind == 0:
            result.append(str(rng.choice(letters)))
        elif kind == 1:
            result += [character, str(rng.choice(letters))]
    return "".join(result)
