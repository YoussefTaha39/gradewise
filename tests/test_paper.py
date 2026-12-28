"""Paper exams, tested with drawn photos and stand-ins for the models."""

import io
import re

import numpy as np
import pytest
from PIL import Image
from website import sign_up

from app.extensions import db
from app.models import Answer, AnswerImage, Exam, Submission, User
from gradewise.handwriting.quality import PROBLEMS

READ = "It becomes liquid\nbecouse it is warm"


def picture(width=1200, height=800, kind="JPEG", exif=None):
    file = io.BytesIO()
    noise = np.random.default_rng(0).integers(0, 255, (height, width, 3), np.uint8)
    Image.fromarray(noise).save(file, kind, **({"exif": exif} if exif else {}))
    file.seek(0)
    return file


@pytest.fixture
def ask(app):
    def run(question):
        with app.app_context():
            return question()

    return run


@pytest.fixture
def exam(teacher, ask):
    """The address of the paper exam, open for adding papers."""
    number = ask(lambda: db.session.scalar(db.select(Exam.id).filter_by(title="Science sample B")))
    teacher.post(f"/teacher/exams/{number}/status", data={"status": "open"})
    return f"/teacher/exams/{number}"


@pytest.fixture
def paper(teacher, exam, ask):
    """The address of a new paper of the demo student."""
    student = ask(lambda: db.session.scalar(db.select(User.id).filter_by(role="student")))
    return teacher.post(f"{exam}/paper/new", data={"student": student}).headers["Location"]


def answers(ask):
    query = db.select(Answer).order_by(Answer.question_id)
    return ask(lambda: [(a.id, a.question_id, a.text) for a in db.session.scalars(query)])


def images(ask):
    query = db.select(AnswerImage).order_by(AnswerImage.id)
    return ask(lambda: [(i.id, i.quality, i.file_path) for i in db.session.scalars(query)])


def upload(teacher, paper, answer, file=None, name="photo.jpg", **crop):
    data = {"photo": (file or picture(), name)} | crop
    return teacher.post(f"{paper}/answers/{answer}/photo", data=data)


def shown(teacher, paper):
    return teacher.get(paper).text


def test_a_photo_becomes_text_that_the_teacher_corrects(teacher, paper, ask):
    number, question, _ = answers(ask)[0]
    upload(teacher, paper, number)
    assert answers(ask)[0][2] == READ
    page = shown(teacher, paper)
    assert "becouse it is warm</li>" in page  # marked as uncertain
    assert "It becomes liquid</li>" not in page
    teacher.post(paper, data={f"answer-{question}": "It becomes liquid because it is warm"})
    assert answers(ask)[0][2] == "It becomes liquid because it is warm"
    assert ask(lambda: db.session.get(Answer, number).photo_text) == READ  # what was read stays


def test_confirmed_text_goes_through_the_same_grading(teacher, student, exam, paper, ask):
    upload(teacher, paper, answers(ask)[0][0])
    assert "5 questions without an answer: 2, 3, 4, 5, 6" in teacher.get(f"{paper}/check").text
    teacher.post(f"{paper}/send")
    first = ask(lambda: db.session.scalar(db.select(Answer).order_by(Answer.question_id)))
    assert first.label == "correct" and first.suggested_marks is not None

    review = f"{exam}/papers/{paper.rsplit('/', 1)[1]}"
    assert "Photo of the answer" in teacher.get(review).text
    for number, _, _ in answers(ask):
        teacher.post(f"{review}/answers/{number}", data={"marks": "1", "feedback": "Good"})
    result = exam.replace("teacher", "student")
    assert "You got" not in student.get(result).text
    teacher.post(f"{exam}/status", data={"status": "closed"})
    page = student.get(result).text
    assert re.search(r"6 of 14</strong> marks", page) and "Photo of your answer" in page


def test_nothing_is_graded_before_the_teacher_confirms(teacher, paper, ask):
    upload(teacher, paper, answers(ask)[0][0])
    labels = db.select(Answer.label)
    assert set(ask(lambda: db.session.scalars(labels).all())) == {None}


def test_two_photos_of_one_answer_are_joined_in_order(teacher, paper, ask):
    number = answers(ask)[0][0]
    upload(teacher, paper, number)
    upload(teacher, paper, number)
    assert answers(ask)[0][2] == f"{READ}\n{READ}"


def test_a_rejected_photo_can_be_read_anyway(app, teacher, paper, ask):
    app.extensions["reading"].model.problem = PROBLEMS["blurred"]
    upload(teacher, paper, answers(ask)[0][0])
    ((image, quality, _),) = images(ask)
    assert quality == "blurred" and answers(ask)[0][2] == ""
    assert "The photo is blurred" in shown(teacher, paper)
    teacher.post(f"{paper}/photos/{image}/read")
    assert images(ask)[0][1] == "read" and answers(ask)[0][2] == READ
    teacher.post(f"{paper}/photos/{image}/read")  # a second time adds nothing
    assert answers(ask)[0][2] == READ


def test_a_failure_keeps_the_photo_and_can_be_repeated(app, teacher, paper, ask):
    desk = app.extensions["reading"]
    working, desk.model = desk.model, None
    desk.load_model = lambda: 1 / 0
    upload(teacher, paper, answers(ask)[0][0])
    ((image, quality, _),) = images(ask)
    assert quality == "failed" and "Read again" in shown(teacher, paper)
    desk.model = working
    teacher.post(f"{paper}/photos/{image}/read")
    assert answers(ask)[0][2] == READ


def test_only_the_chosen_part_is_stored(app, teacher, paper, ask):
    number = answers(ask)[0][0]
    upload(teacher, paper, number, left="0.25", top="0.5", right="0.75", bottom="1")
    assert app.extensions["reading"].model.shape == (400, 600, 3)


@pytest.mark.parametrize("left", ["nan", "0.99", "", "x"])
def test_a_strange_crop_means_the_whole_photo(app, teacher, paper, ask, left):
    number = answers(ask)[0][0]
    upload(teacher, paper, number, left=left, top="0", right="1", bottom="1")
    assert app.extensions["reading"].model.shape == (800, 1200, 3)


def test_hidden_data_is_removed_from_photos(app, teacher, paper, ask):
    exif = Image.Exif()
    exif[0x010F] = "Secret phone"
    upload(teacher, paper, answers(ask)[0][0], picture(exif=exif), name="../../My name.jpg")
    ((_, _, name),) = images(ask)
    stored = app.config["UPLOAD_FOLDER"] / name
    assert re.fullmatch(r"[0-9a-f]{32}\.jpg", name)
    assert b"Secret phone" not in stored.read_bytes()


@pytest.mark.parametrize(
    "file",
    [
        io.BytesIO(b"<script>alert(1)</script>"),
        io.BytesIO(b""),
        picture(kind="GIF"),
        io.BytesIO(picture().read()[:3000]),
    ],
)
def test_files_that_are_not_photos_are_refused(app, teacher, paper, ask, file):
    file = io.BytesIO(file.getvalue())
    upload(teacher, paper, answers(ask)[0][0], file)
    assert "cannot be opened as a photo" in shown(teacher, paper)
    assert images(ask) == []


def test_large_photos_are_accepted_only_by_the_upload_page(app, client, teacher, paper, ask):
    app.config["WTF_CSRF_ENABLED"] = True
    token = re.search(r'name="csrf_token" value="([^"]+)"', shown(teacher, paper)).group(1)
    large = picture(2600, 1800, "PNG")
    assert len(large.getvalue()) > app.config["MAX_CONTENT_LENGTH"]
    upload(teacher, paper, answers(ask)[0][0], large, csrf_token=token)
    assert answers(ask)[0][2] == READ
    data = {"photo": (picture(2600, 1800, "PNG"), "x.png"), "csrf_token": token}
    assert teacher.post(paper, data=data).status_code == 413


def test_starting_again_removes_photos_from_the_disk(app, teacher, paper, ask):
    number = answers(ask)[0][0]
    upload(teacher, paper, number)
    teacher.post(f"{paper}/answers/{number}/clear")
    assert images(ask) == [] and answers(ask)[0][2] == ""
    assert list(app.config["UPLOAD_FOLDER"].iterdir()) == []


def test_deleting_a_paper_removes_everything(app, teacher, exam, paper, ask):
    upload(teacher, paper, answers(ask)[0][0])
    teacher.post(f"{paper}/delete")
    assert answers(ask) == [] and list(app.config["UPLOAD_FOLDER"].iterdir()) == []
    assert "Add paper" in teacher.get(exam).text


def test_photos_are_private(app, client, teacher, student, paper, ask):
    upload(teacher, paper, answers(ask)[0][0])
    url = f"/photos/{images(ask)[0][0]}"
    other_student, other_teacher = app.test_client(), app.test_client()
    sign_up(other_student)
    sign_up(other_teacher, role="teacher", teacher_code="staff-room", email="t@example.com")
    assert teacher.get(url).mimetype == "image/jpeg"
    assert "/login" in client.get(url).headers["Location"]
    assert student.get(url).status_code == 404  # not sent yet
    teacher.post(f"{paper}/send")
    assert student.get(url).status_code == 200
    assert other_student.get(url).status_code == other_teacher.get(url).status_code == 404


def test_only_the_teacher_of_the_exam_can_work_on_a_paper(app, student, exam, paper, ask):
    other = app.test_client()
    sign_up(other, role="teacher", teacher_code="staff-room")
    number = answers(ask)[0][0]
    for person, code in ((student, 403), (other, 404)):
        assert person.get(paper).status_code == code
        assert person.get(f"{paper}/progress").status_code == code
        assert person.post(f"{exam}/paper/new", data={"student": 2}).status_code == code
        for path in ("", "/send", "/delete", f"/answers/{number}/clear"):
            assert person.post(paper + path).status_code == code
        assert upload(person, paper, number).status_code == code
    assert images(ask) == []


def test_a_sent_paper_cannot_change(teacher, paper, ask):
    number, question, _ = answers(ask)[0]
    teacher.post(f"{paper}/send")
    assert teacher.post(paper, data={f"answer-{question}": "changed"}).status_code == 404
    assert upload(teacher, paper, number).status_code == 404
    assert answers(ask)[0][2] == ""


def test_a_paper_waits_until_its_photos_are_read(app, teacher, paper, ask):
    app.extensions["reading"].handle = lambda number: None  # the photo stays in the waiting line
    upload(teacher, paper, answers(ask)[0][0])
    assert teacher.get(f"{paper}/progress").json == {"waiting": 1, "running": False}
    page = teacher.post(f"{paper}/send", follow_redirects=True).text
    assert "Wait until all photos are read" in page
    status = db.select(Submission.status)
    assert ask(lambda: db.session.scalar(status)) == "draft"


def test_an_exam_with_unsent_papers_cannot_close(teacher, exam, paper):
    page = teacher.post(f"{exam}/status", data={"status": "closed"}, follow_redirects=True).text
    assert "Papers not sent to grading yet: 1" in page


def test_a_student_has_one_paper_and_does_not_see_it_early(teacher, student, exam, paper, ask):
    teacher.post(f"{exam}/paper/new", data={"student": 2})
    count = db.select(db.func.count(Submission.id))
    assert ask(lambda: db.session.scalar(count)) == 1
    assert student.get(exam.replace("teacher", "student")).status_code == 404
    assert "Science sample B" not in student.get("/student").text


@pytest.mark.parametrize("person", ["", "x", "999", "1"])
def test_papers_need_a_real_student(teacher, exam, person):
    page = teacher.post(f"{exam}/paper/new", data={"student": person}, follow_redirects=True).text
    assert "Choose a student from the list" in page
