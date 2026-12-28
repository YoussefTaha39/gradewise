"""Things that several test files use. pytest finds this file by itself."""

import pytest
from website import PASSWORD, StandIn, StandInReader, log_in

from app import create_app
from app.commands import fill_demo
from app.extensions import db
from gradewise.pipeline import Grader


@pytest.fixture
def app(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "only-for-tests",
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "WTF_CSRF_ENABLED": False,
            "TEACHER_CODE": "staff-room",
            "GRADER": Grader(classifier=StandIn()),
            "READER": StandInReader(),
            "WORK_IN_BACKGROUND": False,
            "UPLOAD_FOLDER": tmp_path / "uploads",
        }
    )
    with app.app_context():
        db.create_all()
        fill_demo(PASSWORD)
    return app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def teacher(app):
    client = app.test_client()
    log_in(client, "teacher")
    return client


@pytest.fixture
def student(app):
    client = app.test_client()
    log_in(client, "student")
    return client
