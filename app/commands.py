"""Commands to prepare the website: setup, init-db and add-demo."""

import secrets
from pathlib import Path

import click
import psycopg
import yaml
from flask import Flask
from psycopg import sql
from sqlalchemy.engine import URL

from app.extensions import db

ROOT = Path(__file__).resolve().parents[1]
DEMO_EXAMS = (
    (1, "Science sample A", "online", "open"),
    (2, "Science sample B", "paper", "draft"),
)


def add_commands(app: Flask) -> None:
    for command in (setup, init_db, add_demo):
        app.cli.add_command(command)


@click.command("setup")
@click.option("--user", default="postgres", show_default=True)
@click.option("--host", default="localhost", show_default=True)
@click.option("--port", default=5432, show_default=True)
@click.option("--database", default="gradewise", show_default=True)
@click.password_option(
    "--password", prompt="PostgreSQL password (it stays hidden)", confirmation_prompt=False
)
def setup(user, host, port, database, password):
    """Create the database, the .env file and the tables."""
    env = ROOT / ".env"
    if env.exists():
        raise click.ClickException(".env already exists. Delete it first to start again.")
    try:
        with psycopg.connect(
            host=host, port=port, user=user, password=password, dbname="postgres", autocommit=True
        ) as connection:
            query = "SELECT 1 FROM pg_database WHERE datname = %s"
            if not connection.execute(query, (database,)).fetchone():
                connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database)))
    except psycopg.OperationalError as error:
        raise click.ClickException(f"PostgreSQL did not accept the connection.\n{error}") from None

    url = URL.create("postgresql+psycopg", user, password, host, port, database)
    code = secrets.token_hex(4)
    env.write_text(
        "# Private settings for this computer. Never commit this file.\n"
        f"SECRET_KEY={secrets.token_hex(32)}\n"
        f"DATABASE_URL='{url.render_as_string(hide_password=False)}'\n"
        f"TEACHER_CODE={code}\n"
        "UPLOAD_FOLDER=uploads\n",
        encoding="utf-8",
    )

    from app import create_app

    with create_app().app_context():
        create_tables()
    click.echo(f"Teacher code: {code}  (teachers need it to sign up; it is saved in .env)")


def create_tables() -> None:
    from app import models  # noqa: F401  (tells SQLAlchemy about the tables)

    db.create_all()
    click.echo(f"Tables ready: {', '.join(sorted(db.metadata.tables))}")


@click.command("init-db")
@click.option("--reset", is_flag=True, help="Delete all tables and their data first.")
def init_db(reset):
    """Create the tables that are missing."""
    from flask import current_app

    with current_app.app_context():
        if reset:
            click.confirm("Delete every account, exam and answer?", abort=True)
            from app import models  # noqa: F401

            db.drop_all()
        create_tables()


@click.command("add-demo")
@click.password_option("--password", prompt="Password for both demo accounts")
def add_demo(password):
    """Add a demo teacher and student, and two exams with our sample questions."""
    from flask import current_app

    if len(password) < 8:
        raise click.ClickException("Use at least 8 characters.")
    with current_app.app_context():
        fill_demo(password)
    click.echo("Added teacher@gradewise.test and student@gradewise.test, with 2 exams.")


def fill_demo(password: str) -> None:
    from app.models import Exam, Question, RubricCriterion, User

    if db.session.scalar(db.select(User).filter_by(email="teacher@gradewise.test")):
        raise click.ClickException("The demo accounts already exist.")
    teacher = User(name="Demo Teacher", email="teacher@gradewise.test", role="teacher")
    student = User(name="Demo Student", email="student@gradewise.test", role="student")
    for user in (teacher, student):
        user.set_password(password)
        db.session.add(user)

    path = ROOT / "configs/sample_questions.yaml"
    samples = yaml.safe_load(path.read_text(encoding="utf-8"))
    for number, title, mode, status in DEMO_EXAMS:
        exam = Exam(teacher=teacher, title=title, mode=mode, status=status)
        exam.instructions = "Answer every question in one or two full sentences."
        chosen = [sample for sample in samples if sample.get("set", 1) == number]
        for position, sample in enumerate(chosen, start=1):
            question = Question(
                position=position,
                prompt=sample["question"],
                reference_answer=sample["reference_answer"],
                max_marks=sample["max_marks"],
            )
            question.criteria = [
                RubricCriterion(position=i, wordings=wordings)
                for i, wordings in enumerate(sample["concepts"], start=1)
            ]
            exam.questions.append(question)
        db.session.add(exam)
    db.session.commit()
