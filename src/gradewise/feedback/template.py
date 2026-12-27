"""Feedback from fixed sentences, used as the baseline and fallback.

Input:  label, covered and missing concepts
Output: feedback text

It is always accurate, because it only repeats what the grader found.
"""


def join(items) -> str:
    """Write a list the way a person would: "a", "a and b" or "a, b and c"."""
    items = list(items)
    if len(items) < 2:
        return "".join(items)
    return f"{', '.join(items[:-1])} and {items[-1]}"


def write_template(label: str, covered=(), missing=()) -> str:
    """Write short feedback for the student."""
    if label == "non_domain":
        start = "There is no answer to the question yet."
    elif label == "irrelevant":
        start = "Your answer does not address the question."
    elif label == "contradictory":
        start = "Your answer does not agree with the expected answer."
    elif label == "correct" and not missing:
        start = "Well done, your answer is correct."
    else:
        start = "You are on the right track."

    sentences = [start]
    if covered:
        sentences.append(f"You explained this: {join(covered)}.")
    if missing:
        sentences.append(f"Review this: {join(missing)}.")
    return " ".join(sentences)
