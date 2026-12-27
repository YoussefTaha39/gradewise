"""Run the full grading of one answer.

Input:  a grading request (see schema.py)
Output: a grading result (see schema.py)

This is the only part the website needs to call. Feedback is added in step 8, essays in step 14.
"""

import pandas as pd

from gradewise.schema import GradingRequest, GradingResult
from gradewise.short_answer.concepts import check_concepts, find_denied
from gradewise.short_answer.marks import find_warning, suggest_marks


class Grader:
    """Holds the trained model, so that it is loaded only once."""

    def __init__(self, classifier=None):
        if classifier is None:
            # Imported here, so that tests can run without loading a Transformer.
            from gradewise.short_answer.encoder import AnswerClassifier

            classifier = AnswerClassifier.load()
        self.classifier = classifier

    def grade(self, request: GradingRequest) -> GradingResult:
        """Suggest marks for one answer. The teacher always makes the final decision."""
        if request.question_type != "short_answer":
            raise NotImplementedError("Essays are added in step 14.")

        covered, missing = check_concepts(request.student_answer, request.concepts)
        if not request.student_answer.strip():
            return GradingResult(
                suggested_marks=0.0,
                max_marks=request.max_marks,
                label="non_domain",
                missing_concepts=missing,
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
            warning=find_warning(
                label, *counts, denied=find_denied(request.student_answer, request.concepts)
            ),
        )
