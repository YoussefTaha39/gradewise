"""Teacher page to approve or change suggested marks.

Input:  the teacher's mark and feedback for one answer
Output: a new row in grade_reviews; older decisions are kept
"""

import math

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.auth import role_required
from app.exams import own_exam
from app.extensions import db
from app.grading import desk
from app.models import Answer, Exam, GradeReview, Submission
from app.text import clean
from gradewise.schema import MIN_MARKED

bp = Blueprint("review", __name__, url_prefix="/teacher/exams/<int:exam_id>")

MAX_FEEDBACK = 2000


def finished_paper(exam: Exam, submission_id: int) -> Submission:
    """Return a paper of this exam that is handed in. Teachers do not read unfinished papers."""
    for paper in exam.handed_in:
        if paper.id == submission_id:
            return paper
    abort(404)


def read_marks(text: str | None, max_marks: float) -> float | None:
    """Return the marks, or nothing if they are not whole or half marks within the limits."""
    try:
        marks = float(text or "")
    except ValueError:
        return None
    if not math.isfinite(marks) or not 0 <= marks <= max_marks:
        return None
    return marks if marks * 2 == int(marks * 2) else None


@bp.get("/papers/<int:submission_id>")
@role_required("teacher")
def paper(exam_id: int, submission_id: int):
    exam = own_exam(exam_id)
    paper = finished_paper(exam, submission_id)
    others = [other for other in exam.handed_in if other is not paper and not other.is_marked]
    return render_template(
        "review.html",
        exam=exam,
        paper=paper,
        next_paper=others[0] if others else None,
        problem=desk().problem,
        min_marked=MIN_MARKED,
    )


@bp.post("/papers/<int:submission_id>/answers/<int:answer_id>")
@role_required("teacher")
def decide(exam_id: int, submission_id: int, answer_id: int):
    """Store the teacher's mark for one answer."""
    paper = finished_paper(own_exam(exam_id), submission_id)
    answer = next((a for a in paper.answers if a.id == answer_id), None) or abort(404)
    from_script = request.headers.get("X-Requested-With") == "fetch"
    page = url_for("review.paper", exam_id=exam_id, submission_id=submission_id)

    max_marks = answer.question.max_marks
    marks = read_marks(request.form.get("marks"), max_marks)
    if marks is None:
        message = f"Use whole or half marks from 0 to {max_marks:g}."
        if from_script:
            return {"error": message}, 400
        flash(message)
        return redirect(f"{page}#answer-{answer.id}")

    comment = (clean(request.form.get("feedback")) or "")[:MAX_FEEDBACK]
    last = answer.review
    if last is None or (last.final_marks, last.comment) != (marks, comment):
        answer.reviews.append(
            GradeReview(
                reviewer_id=current_user.id,
                suggested_marks=answer.suggested_marks,
                final_marks=marks,
                comment=comment,
            )
        )
        db.session.commit()
        suggest_other_essays(answer)
    if from_script:
        return {"marks": marks, "marked": paper.marked_count, "total": paper.final_marks}
    return redirect(f"{page}#answer-{answer.id}")


def suggest_other_essays(answer: Answer) -> None:
    """When the teacher has marked enough essays, ask for suggestions for the others."""
    if answer.question.can_learn:
        others = [
            other for other in answer.question.answers if other.submission.status == "submitted"
        ]
        desk().add([other.submission_id for other in others if other.needs_suggestion])


@bp.post("/grade")
@role_required("teacher")
def grade(exam_id: int):
    """Ask for the suggestions that are missing, for example after the website was restarted."""
    exam = own_exam(exam_id)
    desk().add([paper.id for paper in exam.handed_in if paper.waiting_count])
    return redirect(url_for("exams.show", exam_id=exam.id))


@bp.get("/progress")
@role_required("teacher")
def progress(exam_id: int):
    """Tell the page how many answers still wait for a suggestion."""
    papers = own_exam(exam_id).handed_in
    listed = desk().listed
    return {
        "waiting": sum(paper.waiting_count for paper in papers),
        "running": any(paper.id in listed for paper in papers),
    }
