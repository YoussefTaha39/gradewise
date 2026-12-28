"""Shared format between the website and the grading engine.

Input:  GradingRequest, built by the website from the exam and the student's answer
Output: GradingResult, returned by the engine and shown to the teacher

Both sides depend on these fields, so agree with the whole team before changing them.
"""

from dataclasses import dataclass

LABELS = [
    "correct",
    "contradictory",
    "partially_correct_incomplete",
    "irrelevant",
    "non_domain",
]
QUESTION_TYPES = ("short_answer", "essay")

# Essays of one question that a teacher marks before we suggest marks for the others. See step 14.
MIN_MARKED = 50


@dataclass(frozen=True)
class GradingRequest:
    """One answer to grade. The answer text looks the same for online and paper exams."""

    question: str
    reference_answer: str
    student_answer: str
    max_marks: float
    concepts: tuple[str, ...] = ()  # "ice melts | turns into water": two wordings, one concept
    question_type: str = "short_answer"

    def __post_init__(self):
        if self.max_marks <= 0:
            raise ValueError("max_marks must be more than 0")
        if self.question_type not in QUESTION_TYPES:
            raise ValueError(f"question_type must be one of {QUESTION_TYPES}")


@dataclass(frozen=True)
class GradingResult:
    """The suggestion for the teacher. It is never the final grade."""

    suggested_marks: float
    max_marks: float
    label: str | None = None  # essays have no label
    covered_concepts: tuple[str, ...] = ()
    missing_concepts: tuple[str, ...] = ()
    feedback: str = ""
    warning: str = ""  # tells the teacher what to look at first

    def __post_init__(self):
        if not 0 <= self.suggested_marks <= self.max_marks:
            raise ValueError("suggested_marks must be between 0 and max_marks")
        if self.label is not None and self.label not in LABELS:
            raise ValueError(f"label must be one of {LABELS}")
