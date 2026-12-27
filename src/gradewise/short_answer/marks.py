"""Turn the label and concepts into suggested marks.

Input:  label, covered and missing concepts, maximum marks
Output: suggested marks, and a warning when the teacher should look closely

Half of the marks come from the label and half from the rubric:

    marks = maximum * (label value + share of concepts covered) / 2

An answer labelled contradictory, irrelevant or non_domain gets 0. If the question has no
concepts, only the label counts. Marks are rounded to the nearest half.
"""

import math

LABEL_VALUE = {
    "correct": 1.0,
    "partially_correct_incomplete": 0.5,
    "contradictory": 0.0,
    "irrelevant": 0.0,
    "non_domain": 0.0,
}


def round_to_half(marks: float) -> float:
    """Round to the nearest half mark, and up when exactly between two."""
    halves = round(marks * 2, 6)  # removes tiny computer errors, such as 1.7499999 for 1.75
    return math.floor(halves + 0.5) / 2


def suggest_marks(label: str, covered: int, missing: int, max_marks: float) -> float:
    """Combine the label and the number of concepts into marks."""
    value = LABEL_VALUE[label]
    if value == 0:
        return 0.0
    concepts = covered + missing
    share = covered / concepts if concepts else value
    return min(round_to_half(max_marks * (value + share) / 2), max_marks)


def find_warning(label: str, covered: int, missing: int, denied: tuple[str, ...] = ()) -> str:
    """Tell the teacher when the label and the rubric do not fit together."""
    warnings = []
    concepts = covered + missing
    gets_marks = LABEL_VALUE[label] > 0
    if gets_marks and denied:
        warnings.append(f"The answer seems to say the opposite of: {'; '.join(denied)}.")
    if gets_marks and concepts and not covered:
        warnings.append("It gets marks, but no expected concept was found.")
    elif label == "correct" and covered < concepts / 2:
        warnings.append("The model says correct, but fewer than half of the concepts were found.")
    if not gets_marks and concepts and covered >= concepts / 2:
        warnings.append(f"The model says {label}, but at least half of the concepts were found.")
    return " ".join(warnings)
