"""Paper exam pages: upload photos, compare them with the text, correct it and send it to grading.

Input:  photos of a student's answers
Output: the same kind of submission as an online exam, with text that the teacher confirmed

Only confirmed text is graded. From there on, paper and online exams are the same.
"""

import math

from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from flask_login import current_user, login_required
from sqlalchemy.exc import IntegrityError

from app import grading, reading
from app.auth import role_required
from app.exams import own_exam
from app.extensions import db
from app.models import Answer, AnswerImage, Exam, Submission, User
from app.online import MAX_LETTERS, save_answers
from gradewise.handwriting.quality import PROBLEMS

bp = Blueprint("paper", __name__, url_prefix="/teacher/exams/<int:exam_id>/paper")

MAX_UPLOAD = 20 * 1024 * 1024
MAX_PHOTOS = 5  # for one answer
MESSAGES = PROBLEMS | {"failed": reading.ReadingDesk.problem_message}
CAN_INSIST = ("small", "dark", "blurred")


def open_exam(exam_id: int) -> Exam:
    exam = own_exam(exam_id)
    return exam if exam.mode == "paper" and exam.status == "open" else abort(404)


def draft_paper(exam_id: int, submission_id: int, lock: bool = True) -> Submission:
    """Return a paper of this exam that is not sent yet."""
    query = db.select(Submission).filter_by(
        id=submission_id, exam_id=open_exam(exam_id).id, status="draft"
    )
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    return db.session.scalar(query) or abort(404)


def own_answer(paper: Submission, answer_id: int) -> Answer:
    return next((a for a in paper.answers if a.id == answer_id), None) or abort(404)


def page(paper: Submission, answer: Answer | None = None):
    place = f"#answer-{answer.id}" if answer else ""
    url = url_for("paper.write", exam_id=paper.exam_id, submission_id=paper.id)
    return redirect(url + place)


def read_crop() -> tuple[float, float, float, float]:
    """Read the chosen part of the photo, from 0 to 1. Without a clear choice, use all of it."""
    whole = (0.0, 0.0, 1.0, 1.0)
    try:
        values = [float(request.form[side]) for side in ("left", "top", "right", "bottom")]
    except (KeyError, ValueError):
        return whole
    if not all(math.isfinite(value) for value in values):
        return whole
    left, top, right, bottom = (min(1.0, max(0.0, value)) for value in values)
    return (left, top, right, bottom) if right - left > 0.02 and bottom - top > 0.02 else whole


@bp.post("/new")
@role_required("teacher")
def new(exam_id: int):
    """Start a paper for a student."""
    exam = open_exam(exam_id)
    student = db.session.get(User, request.form.get("student", type=int) or 0)
    if student is None or student.is_teacher:
        flash("Choose a student from the list.")
        return redirect(url_for("exams.show", exam_id=exam.id))
    answers = [Answer(question_id=question.id, text="") for question in exam.questions]
    paper = Submission(exam_id=exam.id, student_id=student.id, answers=answers)
    db.session.add(paper)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("This student already has a paper in this exam.")
        return redirect(url_for("exams.show", exam_id=exam_id))
    return page(paper)


@bp.get("/<int:submission_id>")
@role_required("teacher")
def write(exam_id: int, submission_id: int):
    paper = draft_paper(exam_id, submission_id, lock=False)
    return render_template(
        "paper.html",
        exam=paper.exam,
        paper=paper,
        messages=MESSAGES,
        can_insist=CAN_INSIST,
        max_letters=MAX_LETTERS,
        max_photos=MAX_PHOTOS,
        listed=reading.desk().listed,
    )


@bp.post("/<int:submission_id>")
@role_required("teacher")
def save(exam_id: int, submission_id: int):
    """Save the corrected text. The page calls this by itself while the teacher is typing."""
    paper = draft_paper(exam_id, submission_id)
    save_answers(paper.exam, paper)
    db.session.commit()
    if request.headers.get("X-Requested-With") == "fetch":
        return {"saved": True}
    if request.form.get("next") == "check":
        return redirect(url_for("paper.check", exam_id=exam_id, submission_id=submission_id))
    flash("The text is saved.")
    return page(paper)


@bp.post("/<int:submission_id>/answers/<int:answer_id>/photo")
@role_required("teacher")
def upload(exam_id: int, submission_id: int, answer_id: int):
    paper = draft_paper(exam_id, submission_id)
    answer = own_answer(paper, answer_id)
    file = request.files.get("photo")
    if file is None or not file.filename:
        flash("Choose a photo first.")
        return page(paper, answer)
    if len(answer.images) >= MAX_PHOTOS:
        flash(f"One answer can have at most {MAX_PHOTOS} photos.")
        return page(paper, answer)
    try:
        name = reading.store_photo(file.stream, read_crop())
    except ValueError as error:
        flash(str(error))
        return page(paper, answer)
    image = AnswerImage(file_path=name, page=len(answer.images) + 1)
    answer.images.append(image)
    db.session.commit()
    reading.desk().add([image.id])
    return page(paper, answer)


@bp.post("/<int:submission_id>/photos/<int:image_id>/read")
@role_required("teacher")
def read_again(exam_id: int, submission_id: int, image_id: int):
    """Read a photo that was rejected or that failed. The teacher decides that it is worth it."""
    paper = draft_paper(exam_id, submission_id)
    images = [image for answer in paper.answers for image in answer.images]
    image = next((image for image in images if image.id == image_id), None) or abort(404)
    if image.quality != "read":
        image.quality = "insist" if image.quality in CAN_INSIST else "waiting"
        db.session.commit()
        reading.desk().add([image.id])
    return page(paper, image.answer)


@bp.post("/<int:submission_id>/answers/<int:answer_id>/clear")
@role_required("teacher")
def clear(exam_id: int, submission_id: int, answer_id: int):
    """Remove the photos and the text of one answer, to start again."""
    paper = draft_paper(exam_id, submission_id)
    answer = own_answer(paper, answer_id)
    names = [image.file_path for image in answer.images]
    answer.images.clear()
    answer.text, answer.photo_text = "", None
    db.session.commit()
    reading.delete_files(names)
    return page(paper, answer)


@bp.get("/<int:submission_id>/progress")
@role_required("teacher")
def progress(exam_id: int, submission_id: int):
    """Tell the page whether photos are still being read."""
    paper = draft_paper(exam_id, submission_id, lock=False)
    listed = reading.desk().listed
    images = [image for answer in paper.answers for image in answer.images if image.is_waiting]
    return {"waiting": len(images), "running": any(image.id in listed for image in images)}


@bp.get("/<int:submission_id>/check")
@role_required("teacher")
def check(exam_id: int, submission_id: int):
    """The last look before grading."""
    paper = draft_paper(exam_id, submission_id, lock=False)
    if paper.has_waiting_photos:
        flash("Wait until all photos are read, or remove them.")
        return page(paper)
    return render_template("paper_check.html", exam=paper.exam, paper=paper)


@bp.post("/<int:submission_id>/send")
@role_required("teacher")
def send(exam_id: int, submission_id: int):
    """Confirm the text and hand it to the same grading as online exams."""
    paper = draft_paper(exam_id, submission_id)
    if paper.has_waiting_photos:
        flash("Wait until all photos are read, or remove them.")
        return page(paper)
    paper.hand_in(by=current_user)
    db.session.commit()
    grading.desk().add([paper.id])
    flash(f"The paper of {paper.student.name} is sent to grading.")
    return redirect(url_for("exams.show", exam_id=exam_id))


@bp.post("/<int:submission_id>/delete")
@role_required("teacher")
def delete(exam_id: int, submission_id: int):
    paper = draft_paper(exam_id, submission_id)
    name = paper.student.name
    files = [image.file_path for answer in paper.answers for image in answer.images]
    db.session.delete(paper)
    db.session.commit()
    reading.delete_files(files)
    flash(f"Deleted the paper of {name}.")
    return redirect(url_for("exams.show", exam_id=exam_id))


photos = Blueprint("photos", __name__)


@photos.get("/photos/<int:image_id>")
@login_required
def show(image_id: int):
    """Show a photo to the teacher of the exam, and to its student after it was sent."""
    image = db.session.get(AnswerImage, image_id) or abort(404)
    paper = image.answer.submission
    is_teacher = paper.exam.teacher_id == current_user.id
    is_student = paper.student_id == current_user.id and paper.status == "submitted"
    if not (is_teacher or is_student):
        abort(404)
    response = send_from_directory(reading.folder().resolve(), image.file_path)
    response.headers["Cache-Control"] = "private, max-age=3600"
    return response
