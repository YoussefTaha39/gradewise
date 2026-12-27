"""Ask the grading engine for suggestions, without making anyone wait.

Input:  the ID of a submission that is handed in
Output: label, suggested marks, concepts, feedback and warning, stored with each answer

Loading the model takes several seconds, so one background thread does the grading and keeps the
model in memory. If something fails, nothing is lost: the teacher can try again or mark by hand.
"""

import logging
from queue import Queue
from threading import Lock, Thread

from flask import Flask, current_app

from app.extensions import db
from app.models import Answer, Submission
from gradewise.schema import GradingRequest

log = logging.getLogger(__name__)


class GradingDesk:
    """Holds the model, the waiting submissions and the last problem."""

    def __init__(self, app: Flask, grader=None, in_background: bool = True):
        self.app, self.grader, self.in_background = app, grader, in_background
        self.waiting: Queue[int] = Queue()
        self.listed: set[int] = set()  # submissions that are waiting or being graded
        self.problem = ""
        self.lock = Lock()
        self.thread: Thread | None = None

    def add(self, submission_ids) -> None:
        """Put submissions in the queue. Call this after the database commit."""
        with self.lock:
            new = [n for n in dict.fromkeys(submission_ids) if n not in self.listed]
            self.listed.update(new)
            if self.in_background and new and self.thread is None:
                self.thread = Thread(target=self.work, name="grading", daemon=True)
                self.thread.start()
        for number in new:
            if self.in_background:
                self.waiting.put(number)
            else:
                self.grade_safely(number)

    def work(self) -> None:
        while True:
            self.grade_safely(self.waiting.get())

    def grade_safely(self, submission_id: int) -> None:
        """One problem must not stop the submissions that come after it."""
        try:
            with self.app.app_context():
                self.grade(submission_id)
            self.problem = ""
        except FileNotFoundError:
            log.exception("The grading model is missing")
            self.problem = "The grading model was not found. Train it first, or mark by hand."
        except Exception:
            log.exception("Submission %s was not graded", submission_id)
            self.problem = "Grading stopped because of a problem. Try again, or mark by hand."
        finally:
            with self.lock:
                self.listed.discard(submission_id)

    def grade(self, submission_id: int) -> None:
        submission = db.session.get(Submission, submission_id)
        if submission is None or submission.status != "submitted":
            return
        for answer in [a for a in submission.answers if a.needs_suggestion]:
            result = self.load().grade(build_request(answer))
            answer.label = result.label
            answer.suggested_marks = result.suggested_marks
            answer.covered_concepts = list(result.covered_concepts)
            answer.missing_concepts = list(result.missing_concepts)
            answer.feedback = result.feedback
            answer.warning = result.warning
            db.session.commit()  # after each answer, so a problem later does not undo it

    def load(self):
        if self.grader is None:
            # Imported here, because PyTorch would make every start of the website slow.
            from gradewise.pipeline import Grader

            self.grader = Grader()
        return self.grader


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
