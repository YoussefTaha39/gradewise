"""Database tables, as described in docs/architecture.md.

A suggested mark and a teacher's mark are stored in different tables. The suggestion belongs to
the answer, and every decision by a teacher is a new row in grade_reviews.
"""

from datetime import UTC, datetime

from flask_login import UserMixin
from sqlalchemy import CheckConstraint, UniqueConstraint
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, login_manager
from gradewise.schema import MIN_MARKED, QUESTION_TYPES

ROLES = ("teacher", "student")
EXAM_MODES = ("online", "paper")
EXAM_STATUSES = ("draft", "open", "closed")
SUBMISSION_STATUSES = ("draft", "submitted")
NO_LOGIN = "!"  # no password has this hash; used for the writers of the demo essays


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

    @property
    def handed_in(self) -> list["Submission"]:
        """Finished papers, by the name of the student."""
        finished = [paper for paper in self.submissions if paper.status == "submitted"]
        return sorted(finished, key=lambda paper: (paper.student.name.lower(), paper.id))

    @property
    def changed_suggestions(self) -> tuple[int, int]:
        """Count how many suggested marks the teacher changed, and how many were reviewed."""
        reviews = [answer.review for paper in self.handed_in for answer in paper.answers]
        judged = [r for r in reviews if r is not None and r.suggested_marks is not None]
        return sum(r.final_marks != r.suggested_marks for r in judged), len(judged)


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

    @property
    def marked_essays(self) -> list[tuple[str, float]]:
        """Return the text and the teacher's marks of every marked essay that is not blank."""
        return [(a.text, a.review.final_marks) for a in self.answers if a.review and a.text]

    @property
    def can_learn(self) -> bool:
        """True when enough essays are marked to suggest marks for the others."""
        return self.type == "essay" and len(self.marked_essays) >= MIN_MARKED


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
        written = {answer.question_id for answer in self.answers}
        for question in self.exam.questions:  # every question needs an answer to mark
            if question.id not in written:
                self.answers.append(Answer(question=question, text=""))

    @property
    def answers_in_order(self) -> list["Answer"]:
        return sorted(self.answers, key=lambda answer: answer.question.position)

    @property
    def waiting_count(self) -> int:
        """Answers without a suggested mark."""
        return sum(answer.needs_suggestion for answer in self.answers)

    @property
    def has_waiting_photos(self) -> bool:
        return any(image.is_waiting for answer in self.answers for image in answer.images)

    @property
    def marked_count(self) -> int:
        return sum(answer.review is not None for answer in self.answers)

    @property
    def is_marked(self) -> bool:
        return self.marked_count == len(self.answers)

    @property
    def final_marks(self) -> float:
        """The sum of the teacher's marks. Suggestions are never counted."""
        return sum(answer.review.final_marks for answer in self.answers if answer.review)

    @property
    def is_released(self) -> bool:
        """Students see marks when all are approved and nobody can still write this exam."""
        return self.status == "submitted" and self.exam.status == "closed" and self.is_marked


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

    @property
    def review(self) -> "GradeReview | None":
        """The teacher's newest decision. Only this one counts."""
        return self.reviews[-1] if self.reviews else None

    @property
    def needs_suggestion(self) -> bool:
        """Essays get a suggestion only when the teacher has marked enough others."""
        if self.suggested_marks is not None:
            return False
        if self.question.type == "short_answer":
            return True
        return self.review is None and self.question.can_learn


class AnswerImage(db.Model):
    """A photo of a paper answer. The database stores only the name of the file.

    quality says what happened to it: waiting, insist (the teacher wants it read although it was
    rejected), read, failed, or a reason from gradewise.handwriting.quality.
    """

    __tablename__ = "answer_images"

    id = db.Column(db.Integer, primary_key=True)
    answer_id = db.Column(db.ForeignKey("answers.id"), nullable=False, index=True)
    file_path = db.Column(db.String(300), nullable=False)
    page = db.Column(db.Integer, nullable=False, default=1)
    quality = db.Column(db.String(40), nullable=False, default="waiting")

    answer = db.relationship("Answer", back_populates="images")
    lines = db.relationship(
        "PhotoLine",
        back_populates="image",
        order_by="PhotoLine.position",
        cascade="all, delete-orphan",
    )

    @property
    def is_waiting(self) -> bool:
        return self.quality in ("waiting", "insist")


class PhotoLine(db.Model):
    """One line as TrOCR read it, before the teacher corrected it."""

    __tablename__ = "photo_lines"

    id = db.Column(db.Integer, primary_key=True)
    image_id = db.Column(db.ForeignKey("answer_images.id"), nullable=False, index=True)
    position = db.Column(db.Integer, nullable=False)
    text = db.Column(db.Text, nullable=False)
    confidence = db.Column(db.Float, nullable=False)
    is_uncertain = db.Column(db.Boolean, nullable=False)

    image = db.relationship("AnswerImage", back_populates="lines")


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
