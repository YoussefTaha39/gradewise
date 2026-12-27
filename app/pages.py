"""Front page, and the first page that teachers and students see after login."""

from flask import Blueprint, abort, redirect, render_template, url_for
from flask_login import current_user, login_required
from sqlalchemy.orm import selectinload

from app import examples
from app.auth import role_required
from app.extensions import db
from app.models import Exam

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


@bp.get("/teacher/exams/<int:exam_id>")
@role_required("teacher")
def exam(exam_id: int):
    exam = db.session.get(Exam, exam_id)
    if exam is None or exam.teacher_id != current_user.id:
        abort(404)  # the same answer in both cases, so nobody learns which exams exist
    return render_template("exam.html", exam=exam)


@bp.get("/student")
@role_required("student")
def student():
    exams = db.session.scalars(
        db.select(Exam)
        .filter_by(mode="online", status="open")
        .options(selectinload(Exam.questions), selectinload(Exam.teacher))
        .order_by(Exam.created_at.desc(), Exam.id.desc())
    ).all()
    return render_template("student.html", exams=exams)
