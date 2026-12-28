"""Run the full grading of one answer.

Input:  a grading request (see schema.py)
Output: a grading result (see schema.py)

This is the only part the website needs to call. Short answers use the trained model. Essays are
compared with essays of the same question that the teacher has already marked.
"""

import re

import pandas as pd

from gradewise.config import load_settings
from gradewise.data.checks import normalize
from gradewise.essay.scorer import learn_from_teacher
from gradewise.feedback.template import write_template
from gradewise.schema import MIN_MARKED, GradingRequest, GradingResult
from gradewise.short_answer.concepts import check_concepts, find_denied
from gradewise.short_answer.marks import find_warning, round_to_half, suggest_marks


class Grader:
    """Holds the trained model, so that it is loaded only once."""

    def __init__(self, classifier=None, generator=None):
        if classifier is None:
            # Imported here, so that tests can run without loading a Transformer.
            from gradewise.short_answer.encoder import AnswerClassifier

            classifier = AnswerClassifier.load()
        if generator is None and load_settings("feedback_generator")["enabled"]:
            from gradewise.feedback.generator import FeedbackGenerator

            generator = FeedbackGenerator.load()
        self.classifier = classifier
        self.generator = generator

    def write_feedback(self, question: str, label: str, covered, missing) -> str:
        """Use FLAN-T5 when it is switched on, and fixed sentences if not."""
        if self.generator is None:
            return write_template(label, covered, missing)
        return self.generator.write(question, label, covered, missing)

    def grade(self, request: GradingRequest) -> GradingResult:
        """Suggest marks for one answer. The teacher always makes the final decision."""
        if request.question_type != "short_answer":
            raise ValueError("Use grade_essay for essays.")

        covered, missing = check_concepts(request.student_answer, request.concepts)
        if not request.student_answer.strip():
            return GradingResult(
                suggested_marks=0.0,
                max_marks=request.max_marks,
                label="non_domain",
                missing_concepts=missing,
                feedback=write_template("non_domain", (), missing),
                warning="The answer is blank.",
            )

        table = pd.DataFrame(
            [
                {
                    "question": request.question,
                    "reference_answer": request.reference_answer,
                    "student_answer": request.student_answer,
                }
            ]
        )
        label = str(self.classifier.predict(table)[0])
        counts = len(covered), len(missing)
        return GradingResult(
            suggested_marks=suggest_marks(label, *counts, request.max_marks),
            max_marks=request.max_marks,
            label=label,
            covered_concepts=covered,
            missing_concepts=missing,
            feedback=self.write_feedback(request.question, label, covered, missing),
            warning=find_warning(
                label, *counts, denied=find_denied(request.student_answer, request.concepts)
            ),
        )


FORM_ONLY = (
    "This mark comes from the length, words and sentences of the essay, compared with essays that "
    "you marked. GradeWise does not check whether the essay is true or makes sense."
)


def repeats_itself(text: str) -> bool:
    """True when a fifth of the sentences appear more than once. Repeating raises the mark."""
    sentences = [normalize(part) for part in re.split(r"[.!?\n]+", text)]
    sentences = [sentence for sentence in sentences if len(sentence.split()) > 3]
    return len(sentences) - len(set(sentences)) > len(sentences) / 5


def grade_essay(request: GradingRequest, marked: list[tuple[str, float]]) -> GradingResult | None:
    """Suggest marks for an essay, or return nothing while too few essays are marked.

    `marked` holds the text and the teacher's marks of other essays for the same question.
    """
    if not request.student_answer.strip():
        return GradingResult(
            suggested_marks=0.0,
            max_marks=request.max_marks,
            feedback=write_template("non_domain", (), ()),
            warning="The answer is blank.",
        )
    if len(marked) < MIN_MARKED:
        return None
    share = learn_from_teacher(
        [text for text, _ in marked],
        [marks / request.max_marks for _, marks in marked],
        request.student_answer,
    )
    covered, missing = check_concepts(request.student_answer, request.concepts)
    warning = FORM_ONLY
    if repeats_itself(request.student_answer):
        warning = f"The essay repeats sentences, which raises this mark. {warning}"
    return GradingResult(
        suggested_marks=min(round_to_half(share * request.max_marks), request.max_marks),
        max_marks=request.max_marks,
        covered_concepts=covered,
        missing_concepts=missing,
        warning=warning,
    )
