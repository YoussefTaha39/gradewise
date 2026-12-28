"""Teacher pages to create exams, questions and rubrics, and to open and close an exam.

Input:  what the teacher types
Output: rows in exams, questions and rubric_criteria

Questions can change only while an exam is a draft. After that, every student gets the same exam.
"""

import math

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from flask_wtf import FlaskForm
from wtforms import FloatField, RadioField, StringField, TextAreaField
from wtforms.fields.choices import SelectChoice
from wtforms.validators import DataRequired, InputRequired, Length, NumberRange, ValidationError

from app.auth import role_required
from app.extensions import db
from app.grading import desk
from app.models import NO_LOGIN, Exam, Question, RubricCriterion, User, now
from app.text import clean

bp = Blueprint("exams", __name__, url_prefix="/teacher/exams")

MAX_CONCEPTS = 12


class ExamForm(FlaskForm):
    title = StringField(
        "Title",
        [DataRequired("Enter a title."), Length(max=200, message="Use at most 200 letters.")],
        filters=[clean],
    )
    instructions = TextAreaField(
        "Instructions for students",
        [Length(max=2000, message="Use at most 2000 letters.")],
        filters=[clean],
    )
    mode = RadioField(
        "How will students answer?",
        choices=[SelectChoice("online", "Online"), SelectChoice("paper", "On paper")],
        default="online",
        validators=[DataRequired("Choose online or paper.")],
    )


class QuestionForm(FlaskForm):
    type = RadioField(
        "Type of question",
        choices=[SelectChoice("short_answer", "Short answer"), SelectChoice("essay", "Essay")],
        default="short_answer",
        validators=[DataRequired("Choose a type.")],
    )
    prompt = TextAreaField(
        "Question",
        [
            DataRequired("Enter the question."),
            Length(max=2000, message="Use at most 2000 letters."),
        ],
        filters=[clean],
    )
    max_marks = FloatField(
        "Marks",
        [
            InputRequired("Enter the marks."),
            NumberRange(0.5, 100, message="Use a number from 0.5 to 100."),
        ],
    )
    reference_answer = TextAreaField(
        "Reference answer", [Length(max=2000, message="Use at most 2000 letters.")], filters=[clean]
    )

    def validate_max_marks(self, field):
        if field.data is None or not math.isfinite(field.data):
            return  # the rules above already explain the problem
        if field.data * 2 != int(field.data * 2):
            raise ValidationError("Use whole or half marks, such as 2 or 2.5.")

    def validate_reference_answer(self, field):
        if self.type.data == "short_answer" and not field.data:
            raise ValidationError("Short answers are compared with this, so it cannot be empty.")


def own_exam(exam_id: int, lock: bool = False) -> Exam:
    """Return the exam if it belongs to this teacher, and "not found" in every other case."""
    query = db.select(Exam).filter_by(id=exam_id, teacher_id=current_user.id)
    exam = db.session.scalar(query.with_for_update() if lock else query)
    return exam or abort(404)


def draft_exam(exam_id: int) -> Exam:
    """Return the exam if its questions may still change."""
    exam = own_exam(exam_id, lock=True)
    if not exam.can_change:
        flash("This exam is no longer a draft, so its questions cannot change.")
        abort(redirect(url_for("exams.show", exam_id=exam.id)))
    return exam


def own_question(exam: Exam, question_id: int) -> Question:
    return next((q for q in exam.questions if q.id == question_id), None) or abort(404)


def read_concepts() -> list[dict]:
    """Read the concept rows of the form and skip the empty ones."""
    rows = []
    names, others = request.form.getlist("concept"), request.form.getlist("others")
    for name, other in zip(names, others, strict=False):
        # "|" separates wordings in the database, so it cannot be part of one.
        wordings = [clean(part.replace("|", " ")) for part in [name, *other.split(",")]]
        wordings = [wording for wording in wordings if wording]
        if wordings:
            rows.append({"name": wordings[0], "others": ", ".join(wordings[1:])})
    return rows


def concept_error(question_type: str, concepts: list[dict]) -> str:
    if question_type == "short_answer" and not concepts:
        return "Add at least one concept. Half of the marks depend on them."
    if len(concepts) > MAX_CONCEPTS:
        return f"Use at most {MAX_CONCEPTS} concepts."
    if any(len(c["name"]) + len(c["others"]) > 1000 for c in concepts):
        return "One of the concepts is too long. Use short phrases."
    return ""


@bp.route("/new", methods=["GET", "POST"])
@role_required("teacher")
def new():
    form = ExamForm()
    if form.validate_on_submit():
        exam = Exam(teacher_id=current_user.id)
        form.populate_obj(exam)
        db.session.add(exam)
        db.session.commit()
        return redirect(url_for("exams.show", exam_id=exam.id))
    return render_template("exam_form.html", form=form, exam=None)


@bp.get("/<int:exam_id>")
@role_required("teacher")
def show(exam_id: int):
    exam = own_exam(exam_id)
    return render_template(
        "exam.html",
        exam=exam,
        waiting=sum(paper.waiting_count for paper in exam.handed_in),
        running=any(paper.id in desk().listed for paper in exam.handed_in),
        problem=desk().problem,
        students=students_without_paper(exam) if exam.mode == "paper" else [],
    )


@bp.route("/<int:exam_id>/edit", methods=["GET", "POST"])
@role_required("teacher")
def edit(exam_id: int):
    exam = draft_exam(exam_id)
    form = ExamForm(obj=exam)
    if form.validate_on_submit():
        form.populate_obj(exam)
        db.session.commit()
        return redirect(url_for("exams.show", exam_id=exam.id))
    return render_template("exam_form.html", form=form, exam=exam)


@bp.post("/<int:exam_id>/delete")
@role_required("teacher")
def delete(exam_id: int):
    exam = draft_exam(exam_id)
    title = exam.title
    db.session.delete(exam)
    db.session.commit()
    flash(f"Deleted {title}.")
    return redirect(url_for("pages.teacher"))


@bp.route("/<int:exam_id>/questions/new", methods=["GET", "POST"])
@role_required("teacher")
def new_question(exam_id: int):
    exam = draft_exam(exam_id)
    question = Question(position=len(exam.questions) + 1)
    return question_page(exam, question)


@bp.route("/<int:exam_id>/questions/<int:question_id>", methods=["GET", "POST"])
@role_required("teacher")
def edit_question(exam_id: int, question_id: int):
    exam = draft_exam(exam_id)
    return question_page(exam, own_question(exam, question_id))


def question_page(exam: Exam, question: Question):
    """Show the question form, and save it when it is complete."""
    is_new = question.id is None
    form = QuestionForm(obj=None if is_new else question)
    concepts = [
        {"name": item.name, "others": ", ".join(item.other_wordings)} for item in question.criteria
    ]
    error = ""
    if form.is_submitted():
        concepts = read_concepts()
        error = concept_error(form.type.data, concepts)
        if form.validate() and not error:
            form.populate_obj(question)
            if is_new:
                exam.questions.append(question)
            question.criteria.clear()
            db.session.flush()  # remove the old rows first, because positions are unique
            question.criteria = [
                RubricCriterion(
                    position=position,
                    wordings=" | ".join([c["name"], *filter(None, c["others"].split(", "))]),
                )
                for position, c in enumerate(concepts, start=1)
            ]
            db.session.commit()
            flash(f"Question {question.position} is saved.")
            if request.form.get("next") == "another":
                return redirect(url_for("exams.new_question", exam_id=exam.id))
            return redirect(url_for("exams.show", exam_id=exam.id))
    return render_template(
        "question_form.html",
        form=form,
        exam=exam,
        question=question,
        is_new=is_new,
        concepts=concepts,
        concept_error=error,
        max_concepts=MAX_CONCEPTS,
    )


@bp.post("/<int:exam_id>/questions/<int:question_id>/delete")
@role_required("teacher")
def delete_question(exam_id: int, question_id: int):
    exam = draft_exam(exam_id)
    question = own_question(exam, question_id)
    later = [other for other in exam.questions if other.position > question.position]
    exam.questions.remove(question)
    db.session.flush()
    for other in later:  # one at a time, because two questions never share a position
        other.position -= 1
        db.session.flush()
    db.session.commit()
    flash("Question deleted.")
    return redirect(url_for("exams.show", exam_id=exam.id))


@bp.post("/<int:exam_id>/status")
@role_required("teacher")
def change_status(exam_id: int):
    """Open, close, reopen, or take an exam back to draft."""
    exam = own_exam(exam_id, lock=True)
    wanted = request.form.get("status")
    problem = status_problem(exam, wanted)
    if problem:
        flash(problem)
        return redirect(url_for("exams.show", exam_id=exam.id))

    unfinished = []
    if wanted == "open":
        exam.opens_at, exam.closes_at = exam.opens_at or now(), None
        online = exam.mode == "online"
        flash(
            "The exam is open. " + ("Students can answer it now." if online else "Add the papers.")
        )
    elif wanted == "closed":
        exam.closes_at = now()
        unfinished = [paper for paper in exam.submissions if paper.status == "draft"]
        for paper in unfinished:
            paper.hand_in(by=current_user)
        late = f" Unfinished exams handed in as they were: {len(unfinished)}." if unfinished else ""
        flash(f"The exam is closed.{late}")
    else:
        exam.opens_at = None
        flash("The exam is a draft again. Students cannot see it.")
    exam.status = wanted
    db.session.commit()
    desk().add([paper.id for paper in unfinished])
    return redirect(url_for("exams.show", exam_id=exam.id))


def students_without_paper(exam: Exam) -> list[User]:
    """List the students that a paper can still be added for."""
    taken = [paper.student_id for paper in exam.submissions]
    query = db.select(User).where(
        User.role == "student", User.id.not_in(taken), User.password_hash != NO_LOGIN
    )
    return list(db.session.scalars(query.order_by(db.func.lower(User.name), User.email)))


def status_problem(exam: Exam, wanted: str | None) -> str:
    """Explain why the exam cannot get this status. An empty text means that it can."""
    allowed = {"draft": ("open",), "open": ("closed", "draft"), "closed": ("open",)}
    if wanted not in allowed[exam.status]:
        return "The exam has changed since you opened this page. Look at it again."
    if wanted == "open" and not exam.questions:
        return "Add a question before you open the exam."
    drafts = sum(paper.status == "draft" for paper in exam.submissions)
    if wanted == "closed" and exam.mode == "paper" and drafts:
        return f"Papers not sent to grading yet: {drafts}. Send or delete them first."
    if wanted == "draft" and exam.submissions:
        return "Students have started, so this exam cannot be a draft again."
    return ""
