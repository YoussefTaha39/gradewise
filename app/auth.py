"""Login for teachers and students.

Input:  name, email, password, and a code for teachers
Output: a session, and `role_required` to protect pages
"""

import hmac
from functools import wraps
from urllib.parse import urlsplit

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from flask_wtf import FlaskForm
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash
from wtforms import EmailField, PasswordField, RadioField, StringField
from wtforms.fields.choices import SelectChoice
from wtforms.validators import DataRequired, EqualTo, Length, Regexp, ValidationError

from app.extensions import db
from app.models import User

bp = Blueprint("auth", __name__)

# Checked when the email is unknown, so that both cases take the same time.
UNUSED_HASH = generate_password_hash("no account has this password")


def tidy(value):
    return value.strip() if value else value


def tidy_email(value):
    return value.strip().lower() if value else value


class LoginForm(FlaskForm):
    email = EmailField("Email", [DataRequired("Enter your email.")], filters=[tidy_email])
    password = PasswordField("Password", [DataRequired("Enter your password.")])


class SignupForm(FlaskForm):
    role = RadioField(
        "I am a",
        choices=[SelectChoice("student", "Student"), SelectChoice("teacher", "Teacher")],
        default="student",
        validators=[DataRequired("Choose student or teacher.")],
    )
    name = StringField(
        "Full name",
        [DataRequired("Enter your name."), Length(max=120, message="Use at most 120 letters.")],
        filters=[tidy],
    )
    email = EmailField(
        "Email",
        [
            DataRequired("Enter your email."),
            Length(max=254, message="This email is too long."),
            Regexp(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", message="Write it like name@example.com."),
        ],
        filters=[tidy_email],
    )
    password = PasswordField(
        "Password",
        [
            DataRequired("Choose a password."),
            Length(8, 128, message="Use 8 to 128 characters."),
        ],
    )
    repeat = PasswordField(
        "Repeat the password", [EqualTo("password", message="The two passwords are different.")]
    )
    teacher_code = StringField("Teacher code", filters=[tidy])

    def validate_email(self, field):
        if db.session.scalar(db.select(User).filter_by(email=field.data)):
            raise ValidationError("This email already has an account. Log in instead.")

    def validate_teacher_code(self, field):
        """Without the code, anyone could sign up as a teacher and see the answers."""
        if self.role.data != "teacher":
            return
        code = current_app.config.get("TEACHER_CODE") or ""
        if not code or not hmac.compare_digest((field.data or "").encode(), code.encode()):
            raise ValidationError("This code is not right. Ask the person who runs GradeWise.")


def role_required(role: str):
    """Allow a page for one role only. Others get a 403, and visitors go to the login page."""

    def decorate(view):
        @wraps(view)
        @login_required
        def checked(*args, **kwargs):
            if current_user.role != role:
                abort(403)
            return view(*args, **kwargs)

        return checked

    return decorate


def safe_next(target: str | None) -> str:
    """Follow ?next= only inside this website, so a link cannot send people elsewhere."""
    if target and target.startswith("/") and "\\" not in target and target.isprintable():
        parts = urlsplit(target)
        if not parts.scheme and not parts.netloc and not target.startswith("//"):
            return target
    return url_for("pages.desk")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("pages.desk"))
    form = LoginForm()
    if form.validate_on_submit():
        user = db.session.scalar(db.select(User).filter_by(email=form.email.data))
        known = check_password_hash(user.password_hash if user else UNUSED_HASH, form.password.data)
        if user and known:
            login_user(user)
            return redirect(safe_next(request.args.get("next")))
        # The same message in both cases, so nobody can find out which emails have accounts.
        form.password.errors = ["The email or the password is not right."]
    return render_template("login.html", form=form)


@bp.route("/signup", methods=["GET", "POST"])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for("pages.desk"))
    form = SignupForm()
    if form.validate_on_submit():
        user = User(name=form.name.data, email=form.email.data, role=form.role.data)
        user.set_password(form.password.data)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:  # someone used the same email a moment earlier
            db.session.rollback()
            form.email.errors = ["This email already has an account. Log in instead."]
        else:
            login_user(user)
            flash("Your account is ready.")
            return redirect(url_for("pages.desk"))
    return render_template("signup.html", form=form)


@bp.post("/logout")
@login_required
def logout():
    logout_user()
    flash("You are logged out.")
    return redirect(url_for("pages.home"))
