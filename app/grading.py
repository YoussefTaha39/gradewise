"""Ask the grading engine for suggestions, without making anyone wait.

Input:  the ID of a submission that is handed in
Output: label, suggested marks, concepts, feedback and warning, stored with each answer

Loading the model takes several seconds, so one background thread does the grading and keeps the
model in memory. If something fails, nothing is lost: the teacher can try again or mark by hand.
"""

from flask import current_app

from app.background import BackgroundDesk
from app.extensions import db
from app.models import Answer, Submission
from gradewise.schema import GradingRequest, GradingResult


class GradingDesk(BackgroundDesk):
    """Grades submissions that are handed in."""

    name = "grading"
    missing_message = "The grading model was not found. Train it first, or mark by hand."
    problem_message = "Grading stopped because of a problem. Try again, or mark by hand."

    def handle(self, submission_id: int) -> None:
        submission = db.session.get(Submission, submission_id)
        if submission is None or submission.status != "submitted":
            return
        for answer in [a for a in submission.answers if a.needs_suggestion]:
            result = self.suggest(answer)
            if result is None:
                continue
            answer.label = result.label
            answer.suggested_marks = result.suggested_marks
            answer.covered_concepts = list(result.covered_concepts)
            answer.missing_concepts = list(result.missing_concepts)
            answer.feedback = result.feedback
            answer.warning = result.warning
            db.session.commit()  # after each answer, so a problem later does not undo it

    def suggest(self, answer: Answer) -> GradingResult | None:
        """Short answers use the trained model. Essays learn from the teacher's own marks."""
        request = build_request(answer)
        if answer.question.type == "short_answer":
            return self.load().grade(request)
        from gradewise.pipeline import grade_essay

        return grade_essay(request, answer.question.marked_essays)

    def load_model(self):
        # Imported here, because PyTorch would make every start of the website slow.
        from gradewise.pipeline import Grader

        return Grader()


def build_request(answer: Answer) -> GradingRequest:
    """Join a stored answer with its question, in the format that the engine expects."""
    question = answer.question
    return GradingRequest(
        question=question.prompt,
        reference_answer=question.reference_answer,
        student_answer=answer.text,
        max_marks=question.max_marks,
        concepts=tuple(criterion.wordings for criterion in question.criteria),
        question_type=question.type,
    )


def desk() -> GradingDesk:
    return current_app.extensions["grading"]
