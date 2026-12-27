"""Front page, and the first page that teachers and students see after login."""

from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user, login_required
from sqlalchemy.orm import selectinload

from app import examples
from app.auth import role_required
from app.extensions import db
from app.models import Exam, Submission

bp = Blueprint("pages", __name__)


@bp.get("/")
def home():
    return render_template("home.html", examples=examples)


@bp.get("/desk")
@login_required
def desk():
    """Send each person to the page for their role."""
    return redirect(url_for("pages.teacher" if current_user.is_teacher else "pages.student"))


@bp.get("/teacher")
@role_required("teacher")
def teacher():
    exams = db.session.scalars(
        db.select(Exam)
        .filter_by(teacher_id=current_user.id)
        .options(selectinload(Exam.questions), selectinload(Exam.submissions))
        .order_by(Exam.created_at.desc(), Exam.id.desc())
    ).all()
    return render_template("teacher.html", exams=exams)


@bp.get("/student")
@role_required("student")
def student():
    """Show exams to write, and exams that this student has handed in."""
    mine = db.select(Submission).filter_by(student_id=current_user.id)
    submissions = db.session.scalars(
        mine.options(selectinload(Submission.exam)).order_by(Submission.submitted_at.desc())
    ).all()
    handed_in = [item for item in submissions if item.status == "submitted"]
    open_exams = db.session.scalars(
        db.select(Exam)
        .filter_by(mode="online", status="open")
        .filter(Exam.id.not_in([item.exam_id for item in handed_in]))
        .options(selectinload(Exam.questions), selectinload(Exam.teacher))
        .order_by(Exam.opens_at.desc(), Exam.id.desc())
    ).all()
    started = {item.exam_id for item in submissions}
    return render_template("student.html", exams=open_exams, started=started, handed_in=handed_in)
