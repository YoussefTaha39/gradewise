"""The five test exams about AI, and the command that puts them in the website."""

import pandas as pd
import pytest
import yaml
from website import PASSWORD

from app.commands import ROOT, fill_essay_demo
from app.extensions import db
from app.models import Answer, AnswerImage, Exam, Question, Submission, User
from gradewise.schema import LABELS
from gradewise.short_answer.concepts import check_concepts

EXAMS = yaml.safe_load((ROOT / "configs/ai_exams.yaml").read_text(encoding="utf-8"))


def run(app, *options, answer="y\n"):
    return app.test_cli_runner().invoke(args=["add-ai-exams", *options], input=answer)


def count(app, table):
    with app.app_context():
        return db.session.scalar(db.select(db.func.count()).select_from(table))


def test_every_exam_is_complete():
    assert [exam["mode"] for exam in EXAMS].count("paper") == 2
    for exam in EXAMS:
        assert len(exam["questions"]) == 10
        for question in exam["questions"]:
            assert question["reference_answer"] and len(question["concepts"]) == 2
            assert len(question["answers"]) == 3
            assert all(answer["label"] in LABELS for answer in question["answers"])


@pytest.mark.parametrize("exam", EXAMS, ids=lambda exam: exam["title"])
def test_the_rubric_tells_good_answers_from_wrong_ones(exam):
    for question in exam["questions"]:
        good, half, wrong = (
            len(check_concepts(answer["text"], question["concepts"])[0])
            for answer in question["answers"]
        )
        assert good >= half == 1 >= wrong, question["question"]


def test_clean_replaces_all_old_exams_and_deletes_their_photos(app):
    with app.app_context():
        fill_essay_demo(pd.DataFrame([("A happy home.", 2)], columns=["essay", "score"]))
        app.config["UPLOAD_FOLDER"].mkdir()
        photo = app.config["UPLOAD_FOLDER"] / "old.jpg"
        photo.write_bytes(b"photo")
        answer = db.session.scalar(db.select(Answer))
        answer.images = [AnswerImage(file_path="old.jpg")]
        db.session.commit()

    result = run(app, "--clean")
    assert result.exit_code == 0, result.output
    assert "Essay sample (online, 1 papers)" in result.output
    assert not photo.exists()
    assert (count(app, Exam), count(app, Question), count(app, Submission)) == (5, 50, 9)
    with app.app_context():
        emails = set(db.session.scalars(db.select(User.email)))
        assert "writer1@gradewise.test" not in emails and "student@gradewise.test" in emails
        answers = db.session.scalars(db.select(Answer)).all()
        assert len(answers) == 90
        assert all(answer.suggested_marks is not None for answer in answers)

    assert run(app, "--clean").exit_code == 0  # can be used again to reset the test
    assert count(app, Exam) == 5


def test_nothing_is_deleted_without_a_yes(app):
    assert run(app, "--clean", answer="n\n").exit_code == 1
    assert count(app, Exam) == 2


def test_without_clean_old_exams_stay_and_nothing_is_added_twice(app):
    assert run(app).exit_code == 0
    assert count(app, Exam) == 7
    assert "already exist" in run(app).output
    assert count(app, Exam) == 7


def test_the_test_students_use_the_password_of_the_demo_student(app, client):
    run(app, "--clean")
    data = {"email": "strong@gradewise.test", "password": PASSWORD}
    assert client.post("/login", data=data).status_code == 302
