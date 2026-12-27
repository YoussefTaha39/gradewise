"""Database tables, as described in docs/architecture.md.

A suggested mark and a teacher's mark are stored in different tables. The suggestion belongs to
the answer, and every decision by a teacher is a new row in grade_reviews.
"""

from datetime import UTC, datetime

from flask_login import UserMixin
from sqlalchemy import CheckConstraint, UniqueConstraint
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, login_manager
from gradewise.schema import QUESTION_TYPES

ROLES = ("teacher", "student")
EXAM_MODES = ("online", "paper")
EXAM_STATUSES = ("draft", "open", "closed")
SUBMISSION_STATUSES = ("draft", "submitted")


def now() -> datetime:
    return datetime.now(UTC)


def one_of(column: str, values) -> CheckConstraint:
    """Let the database refuse any value outside the list."""
    allowed = ", ".join(f"'{value}'" for value in values)
    return CheckConstraint(f"{column} IN ({allowed})", name=f"valid_{column}")


class User(UserMixin, db.Model):
    __tablename__ = "users"
    __table_args__ = (one_of("role", ROLES),)

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(254), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(10), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=now)

    exams = db.relationship("Exam", back_populates="teacher")
    submissions = db.relationship(
        "Submission", back_populates="student", foreign_keys="Submission.student_id"
    )

    @property
    def is_teacher(self) -> bool:
        return self.role == "teacher"

    def set_password(self, password: str) -> None:
        """Store a salted hash. The password itself is never saved."""
        self.password_hash = generate_password_hash(password)

    def has_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)


@login_manager.user_loader
def load_user(user_id: str) -> User | None:
    return db.session.get(User, int(user_id))


class Exam(db.Model):
    __tablename__ = "exams"
    __table_args__ = (one_of("mode", EXAM_MODES), one_of("status", EXAM_STATUSES))

    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    instructions = db.Column(db.Text, nullable=False, default="")
    mode = db.Column(db.String(10), nullable=False)
    status = db.Column(db.String(10), nullable=False, default="draft")
    opens_at = db.Column(db.DateTime(timezone=True))
    closes_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=now)

    teacher = db.relationship("User", back_populates="exams")
    questions = db.relationship(
        "Question",
        back_populates="exam",
        order_by="Question.position",
        cascade="all, delete-orphan",
    )
    submissions = db.relationship("Submission", back_populates="exam", cascade="all, delete-orphan")

    @property
    def total_marks(self) -> float:
        return sum(question.max_marks for question in self.questions)

    @property
    def can_change(self) -> bool:
        return self.status == "draft" and not self.submissions


class Question(db.Model):
    __tablename__ = "questions"
    __table_args__ = (
        one_of("type", QUESTION_TYPES),
        CheckConstraint("max_marks > 0", name="positive_marks"),
        UniqueConstraint("exam_id", "position"),
    )

    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.ForeignKey("exams.id"), nullable=False)
    position = db.Column(db.Integer, nullable=False)
    type = db.Column(db.String(20), nullable=False, default="short_answer")
    prompt = db.Column(db.Text, nullable=False)
    reference_answer = db.Column(db.Text, nullable=False, default="")
    max_marks = db.Column(db.Float, nullable=False)

    exam = db.relationship("Exam", back_populates="questions")
    criteria = db.relationship(
        "RubricCriterion",
        back_populates="question",
        order_by="RubricCriterion.position",
        cascade="all, delete-orphan",
    )
    answers = db.relationship("Answer", back_populates="question", cascade="all, delete-orphan")


class RubricCriterion(db.Model):
    """One expected concept. All concepts of a question count equally."""

    __tablename__ = "rubric_criteria"
    __table_args__ = (UniqueConstraint("question_id", "position"),)

    id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(db.ForeignKey("questions.id"), nullable=False)
    position = db.Column(db.Integer, nullable=False)
    wordings = db.Column(db.Text, nullable=False)  # "ice melts | turns into water"

    question = db.relationship("Question", back_populates="criteria")

    @property
    def name(self) -> str:
        """The first wording, which is the one people see."""
        return self.wordings.split("|")[0].strip()

    @property
    def other_wordings(self) -> list[str]:
        return [wording.strip() for wording in self.wordings.split("|")[1:]]


class Submission(db.Model):
    """One student's copy of one exam. On paper, the teacher submits it for the student."""

    __tablename__ = "submissions"
    __table_args__ = (
        one_of("status", SUBMISSION_STATUSES),
        UniqueConstraint("exam_id", "student_id"),
    )

    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.ForeignKey("exams.id"), nullable=False)
    student_id = db.Column(db.ForeignKey("users.id"), nullable=False, index=True)
    submitted_by_id = db.Column(db.ForeignKey("users.id"))
    status = db.Column(db.String(10), nullable=False, default="draft")
    submitted_at = db.Column(db.DateTime(timezone=True))

    exam = db.relationship("Exam", back_populates="submissions")
    student = db.relationship("User", back_populates="submissions", foreign_keys=[student_id])
    submitted_by = db.relationship("User", foreign_keys=[submitted_by_id])
    answers = db.relationship("Answer", back_populates="submission", cascade="all, delete-orphan")

    def hand_in(self, by: User) -> None:
        """Finish the exam. After this, the answers cannot change."""
        self.status = "submitted"
        self.submitted_by = by
        self.submitted_at = now()


class Answer(db.Model):
    """The answer text and what the system suggests for it. The final mark is not stored here."""

    __tablename__ = "answers"
    __table_args__ = (UniqueConstraint("submission_id", "question_id"),)

    id = db.Column(db.Integer, primary_key=True)
    submission_id = db.Column(db.ForeignKey("submissions.id"), nullable=False)
    question_id = db.Column(db.ForeignKey("questions.id"), nullable=False, index=True)
    text = db.Column(db.Text, nullable=False, default="")
    photo_text = db.Column(db.Text)  # what the reader saw, before the teacher corrected it
    label = db.Column(db.String(40))
    suggested_marks = db.Column(db.Float)
    covered_concepts = db.Column(db.JSON, nullable=False, default=list)
    missing_concepts = db.Column(db.JSON, nullable=False, default=list)
    feedback = db.Column(db.Text, nullable=False, default="")
    warning = db.Column(db.Text, nullable=False, default="")

    submission = db.relationship("Submission", back_populates="answers")
    question = db.relationship("Question", back_populates="answers")
    images = db.relationship(
        "AnswerImage",
        back_populates="answer",
        order_by="AnswerImage.page",
        cascade="all, delete-orphan",
    )
    reviews = db.relationship(
        "GradeReview",
        back_populates="answer",
        order_by="GradeReview.id",
        cascade="all, delete-orphan",
    )


class AnswerImage(db.Model):
    """A photo of a paper answer. Only its location is stored, never the photo itself."""

    __tablename__ = "answer_images"

    id = db.Column(db.Integer, primary_key=True)
    answer_id = db.Column(db.ForeignKey("answers.id"), nullable=False, index=True)
    file_path = db.Column(db.String(300), nullable=False)
    page = db.Column(db.Integer, nullable=False, default=1)
    quality = db.Column(db.String(40), nullable=False, default="")

    answer = db.relationship("Answer", back_populates="images")


class GradeReview(db.Model):
    """A teacher's decision. The newest one is the final mark, and older ones are kept."""

    __tablename__ = "grade_reviews"
    __table_args__ = (CheckConstraint("final_marks >= 0", name="marks_not_negative"),)

    id = db.Column(db.Integer, primary_key=True)
    answer_id = db.Column(db.ForeignKey("answers.id"), nullable=False, index=True)
    reviewer_id = db.Column(db.ForeignKey("users.id"), nullable=False)
    suggested_marks = db.Column(db.Float)
    final_marks = db.Column(db.Float, nullable=False)
    comment = db.Column(db.Text, nullable=False, default="")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=now)

    answer = db.relationship("Answer", back_populates="reviews")
    reviewer = db.relationship("User")
