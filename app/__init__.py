"""Flask web application.

Input:  settings from .env
Output: the website, started with `flask --app app run`

The grading model is loaded in the background when the first exam is handed in (see grading.py),
so the website starts quickly.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, render_template
from flask_wtf.csrf import CSRFError

from app.extensions import csrf, db, login_manager

ROOT = Path(__file__).resolve().parents[1]

# Pages may only load files from this website, which limits what injected code could do.
CONTENT_POLICY = (
    "default-src 'self'; img-src 'self' data:; form-action 'self'; "
    "base-uri 'none'; object-src 'none'; frame-ancestors 'none'"
)


def create_app(settings: dict | None = None) -> Flask:
    """Build the website. Tests pass their own settings and do not read .env."""
    app = Flask(__name__)
    if settings is None:
        load_dotenv(ROOT / ".env")
        settings = {
            "SECRET_KEY": os.getenv("SECRET_KEY"),
            "SQLALCHEMY_DATABASE_URI": os.getenv("DATABASE_URL"),
            "TEACHER_CODE": os.getenv("TEACHER_CODE", ""),
        }
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
    # Forms stay valid until logout. The default of one hour is too short for an exam.
    app.config.update(WTF_CSRF_TIME_LIMIT=None, MAX_CONTENT_LENGTH=2 * 1024 * 1024)
    app.config.update(settings)
    ready = bool(app.config.get("SECRET_KEY") and app.config.get("SQLALCHEMY_DATABASE_URI"))

    from app.commands import add_commands

    add_commands(app)
    if not ready:
        # `flask setup` must work before .env exists, so only the pages are missing here.
        @app.route("/")
        def not_ready():
            return "GradeWise is not set up yet. Run: python -m flask --app app setup", 503

        return app

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)

    from app import auth, exams, online, pages, review
    from app.grading import GradingDesk

    app.extensions["grading"] = GradingDesk(
        app, app.config.get("GRADER"), app.config.get("GRADE_IN_BACKGROUND", True)
    )

    app.register_blueprint(auth.bp)
    app.register_blueprint(pages.bp)
    app.register_blueprint(exams.bp)
    app.register_blueprint(online.bp)
    app.register_blueprint(review.bp)
    add_error_pages(app)

    @app.after_request
    def add_headers(response):
        response.headers["Content-Security-Policy"] = CONTENT_POLICY
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        return response

    return app


def add_error_pages(app: Flask) -> None:
    """Show errors in the design of the site, with a way back."""
    messages = {
        403: ("This page is not for your account", "Teachers and students see different pages."),
        404: ("This page does not exist", "The link may be old, or the exam may not be yours."),
        500: ("Something broke on our side", "Your last change may not be saved. Try again."),
    }

    def show(error):
        code = getattr(error, "code", 500)
        title, text = messages.get(code, messages[500])
        return render_template("error.html", title=title, text=text), code

    for code in messages:
        app.register_error_handler(code, show)

    @app.errorhandler(CSRFError)
    def form_expired(error):
        text = "You may have logged out in another tab. Go back, reload the page and send it again."
        return render_template("error.html", title="This form is no longer valid", text=text), 400
