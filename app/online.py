"""Online exam pages: the student types, saves and hands in answers.

Input:  the text of each answer
Output: one submission for each student and exam, with its answers

No address contains the ID of a submission. The site always looks for the submission of the person
who is logged in, so there is no number to change that would show another student's answers.
"""

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy.exc import IntegrityError

from app.auth import role_required
from app.extensions import db
from app.grading import desk
from app.models import Answer, Exam, Submission
from app.text import clean

bp = Blueprint("online", __name__, url_prefix="/student/exams")

MAX_LETTERS = {"short_answer": 2000, "essay": 20000}


def own_submission(exam_id: int, lock: bool = False) -> Submission | None:
    query = db.select(Submission).filter_by(exam_id=exam_id, student_id=current_user.id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    return db.session.scalar(query)


def online_exam(exam_id: int, lock: bool = False) -> Exam:
    """Return an online exam that students may know about."""
    query = db.select(Exam).filter(
        Exam.id == exam_id, Exam.mode == "online", Exam.status != "draft"
    )
    if lock:  # the teacher cannot close the exam while an answer is being saved
        query = query.with_for_update(read=True).execution_options(populate_existing=True)
    return db.session.scalar(query) or abort(404)


def is_writable(exam: Exam, submission: Submission | None) -> bool:
    return exam.status == "open" and (submission is None or submission.status == "draft")


def save_answers(exam: Exam, submission: Submission | None) -> Submission:
    """Store the text of every question. Questions missing from the form keep their old text."""
    if submission is None:
        submission = Submission(exam=exam, student_id=current_user.id)
        db.session.add(submission)
    saved = {answer.question_id: answer for answer in submission.answers}
    for question in exam.questions:
        text = request.form.get(f"answer-{question.id}")
        if text is None:
            continue
        if question.id not in saved:
            saved[question.id] = Answer(question_id=question.id)
            submission.answers.append(saved[question.id])
        saved[question.id].text = clean(text)[: MAX_LETTERS[question.type]]
    return submission


def texts(submission: Submission | None) -> dict[int, str]:
    return {a.question_id: a.text for a in submission.answers} if submission else {}


@bp.get("/<int:exam_id>")
@role_required("student")
def write(exam_id: int):
    """Show the exam to write in, or the finished answers to read."""
    submission = own_submission(exam_id)
    if submission is not None and submission.status == "submitted":
        exam = submission.exam  # also a paper exam that the teacher uploaded
    else:
        exam = online_exam(exam_id)
    if is_writable(exam, submission):
        return render_template(
            "write.html", exam=exam, answers=texts(submission), max_letters=MAX_LETTERS
        )
    if submission is None:
        flash("This exam is closed.")
        return redirect(url_for("pages.student"))
    # Marks and feedback reach the page only when they are released.
    released = submission.answers if submission.is_released else []
    return render_template(
        "handed_in.html",
        exam=exam,
        submission=submission,
        answers=texts(submission),
        reviews={answer.question_id: answer.review for answer in released},
        images={answer.question_id: answer.images for answer in submission.answers},
    )


@bp.post("/<int:exam_id>")
@role_required("student")
def save(exam_id: int):
    """Save the answers. The page calls this by itself while the student is typing."""
    from_script = request.headers.get("X-Requested-With") == "fetch"
    exam, submission = online_exam(exam_id, lock=True), own_submission(exam_id, lock=True)
    if not is_writable(exam, submission):
        if from_script:
            return {"error": "closed"}, 409
        flash("This exam is already handed in or closed, so nothing was changed.")
        return redirect(url_for("online.write", exam_id=exam_id))
    save_answers(exam, submission)
    try:
        db.session.commit()
    except IntegrityError:
        # The first two saves arrived together and the other one created the submission.
        db.session.rollback()
        save_answers(online_exam(exam_id, lock=True), own_submission(exam_id, lock=True))
        db.session.commit()
    if from_script:
        return {"saved": True}
    if request.form.get("next") == "check":
        return redirect(url_for("online.check", exam_id=exam_id))
    flash("Your answers are saved.")
    return redirect(url_for("online.write", exam_id=exam_id))


@bp.get("/<int:exam_id>/check")
@role_required("student")
def check(exam_id: int):
    """The last look before handing in."""
    exam, submission = online_exam(exam_id), own_submission(exam_id)
    if submission is None or not is_writable(exam, submission):
        return redirect(url_for("online.write", exam_id=exam_id))
    return render_template("check.html", exam=exam, answers=texts(submission))


@bp.post("/<int:exam_id>/hand-in")
@role_required("student")
def hand_in(exam_id: int):
    exam, submission = online_exam(exam_id, lock=True), own_submission(exam_id, lock=True)
    if submission is not None and is_writable(exam, submission):
        submission.hand_in(by=current_user)
        db.session.commit()
        desk().add([submission.id])
        flash("Your exam is handed in.")
    return redirect(url_for("online.write", exam_id=exam_id))
