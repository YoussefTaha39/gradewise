"""The website, tested with an empty database in memory instead of PostgreSQL."""

import csv
from pathlib import Path

import pytest

from app import create_app, examples
from app.auth import safe_next
from app.commands import fill_demo
from app.extensions import db
from app.models import Exam, User

ROOT = Path(__file__).resolve().parents[1]
PASSWORD = "a-long-password"


@pytest.fixture
def app():
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "only-for-tests",
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "WTF_CSRF_ENABLED": False,
            "TEACHER_CODE": "staff-room",
        }
    )
    with app.app_context():
        db.create_all()
        fill_demo(PASSWORD)
    return app


@pytest.fixture
def client(app):
    return app.test_client()


def log_in(client, role, password=PASSWORD, **options):
    data = {"email": f"{role}@gradewise.test", "password": password}
    return client.post("/login", data=data, **options)


def sign_up(client, **changes):
    data = {"role": "student", "name": "Mona", "email": "mona@example.com", "teacher_code": ""}
    data |= {"password": PASSWORD, "repeat": PASSWORD} | changes
    return client.post("/signup", data=data)


def count_users(app):
    with app.app_context():
        return db.session.scalar(db.select(db.func.count(User.id)))


def test_teacher_and_student_see_different_pages(app):
    for role, other in (("teacher", "student"), ("student", "teacher")):
        client = app.test_client()
        assert log_in(client, role, follow_redirects=True).request.path == f"/{role}"
        assert client.get(f"/{other}").status_code == 403


def test_visitors_are_sent_to_login(client):
    for path in ("/teacher", "/student", "/teacher/exams/1"):
        assert "/login" in client.get(path).headers["Location"]


def test_wrong_password_and_unknown_email_look_the_same(client):
    wrong = log_in(client, "teacher", password="not-the-password").text
    unknown = log_in(client, "nobody").text
    message = "The email or the password is not right."
    assert message in wrong and message in unknown
    assert "/login" in client.get("/teacher").headers["Location"]


def test_password_is_stored_as_a_hash(app, client):
    sign_up(client)
    with app.app_context():
        user = db.session.scalar(db.select(User).filter_by(email="mona@example.com"))
        assert PASSWORD not in user.password_hash
        assert user.has_password(PASSWORD)


@pytest.mark.parametrize("code", ["", "wrong", "كود"])
def test_teacher_sign_up_needs_the_code(app, client, code):
    before = count_users(app)
    assert "This code is not right" in sign_up(client, role="teacher", teacher_code=code).text
    assert count_users(app) == before


def test_teacher_sign_up_works_with_the_code(client):
    assert sign_up(client, role="teacher", teacher_code="staff-room").status_code == 302
    assert client.get("/teacher").status_code == 200


def test_no_teacher_sign_up_when_no_code_is_set(app, client):
    app.config["TEACHER_CODE"] = ""
    assert "This code is not right" in sign_up(client, role="teacher").text


@pytest.mark.parametrize(
    "changes",
    [
        {"email": "Student@GradeWise.test"},  # taken, in other capital letters
        {"email": "not-an-email"},
        {"password": "short", "repeat": "short"},
        {"repeat": "something-else"},
        {"name": "   "},
        {"role": "admin"},
    ],
)
def test_bad_sign_ups_are_refused(app, client, changes):
    before = count_users(app)
    assert sign_up(client, **changes).status_code == 200
    assert count_users(app) == before


def test_student_sees_only_open_online_exams_without_answers(client):
    log_in(client, "student")
    page = client.get("/student").text
    assert "Science sample A" in page
    assert "Science sample B" not in page
    assert "gives its particles more energy" not in page


def test_teacher_cannot_open_an_exam_of_another_teacher(app, client):
    with app.app_context():
        exam_id = db.session.scalar(db.select(Exam.id))
    sign_up(client, role="teacher", teacher_code="staff-room")
    assert client.get(f"/teacher/exams/{exam_id}").status_code == 404
    assert "No exams yet" in client.get("/teacher").text


def test_exam_page_shows_questions_and_rubric(app, client):
    with app.app_context():
        exam_id = db.session.scalar(db.select(Exam.id).filter_by(title="Science sample A"))
    log_in(client, "teacher")
    page = client.get(f"/teacher/exams/{exam_id}").text
    assert "What happens to ice when it is heated" in page
    assert "also accepted: turns into water" in page


def test_log_out(client):
    log_in(client, "teacher")
    client.post("/logout")
    assert "/login" in client.get("/teacher").headers["Location"]


def test_forms_need_a_csrf_token(app, client):
    app.config["WTF_CSRF_ENABLED"] = True
    assert log_in(client, "teacher").status_code == 400


def test_login_never_redirects_to_another_website(app):
    with app.test_request_context():
        assert safe_next("/teacher/exams/1") == "/teacher/exams/1"
        for bad in (None, "", "https://evil.example", "//evil.example", "/\\evil.example"):
            assert safe_next(bad) == "/desk"


def test_names_are_escaped(client):
    sign_up(client, name="<script>alert(1)</script>")
    assert "<script>alert(1)" not in client.get("/student").text


def test_front_page_shows_only_measured_results(client):
    with open(ROOT / "results/07_samples.csv", encoding="utf-8", newline="") as file:
        measured = {row["answer"]: row for row in csv.DictReader(file)}
    page = client.get("/")
    assert page.status_code == 200
    for item in examples.ANSWERS:
        row = measured[item["text"]]
        assert row["marks"] == f"{item['marks']} of {examples.MAX_MARKS}"
        assert row["feedback"] == item["feedback"]
    for item in examples.WARNINGS:
        assert measured[item["text"]]["marks"] == item["marks"]
        assert measured[item["text"]]["warning"] == item["warning"]


def test_unknown_page_has_a_way_back(client):
    response = client.get("/nothing-here")
    assert response.status_code == 404
    assert "Back to the front page" in response.text


def test_website_without_settings_explains_setup():
    response = create_app({}).test_client().get("/")
    assert response.status_code == 503
    assert "setup" in response.text
