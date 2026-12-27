"""Creating exams and answering them online, tested with a database in memory."""

import pytest
from website import sign_up

from app.extensions import db
from app.models import Answer, Exam, Question, Submission

QUESTION = {
    "type": "short_answer",
    "prompt": "Why does ice float?",
    "max_marks": "1.5",
    "reference_answer": "Ice is less dense than water.",
    "concept": ["ice is less dense", ""],
    "others": ["ice has a lower density,  ice is lighter ,", ""],
}


@pytest.fixture(autouse=True)
def ask(app):
    """Let the helpers below look into the database, separately from the people who are logged in."""

    def run(question):
        with app.app_context():
            return question()

    global look
    look = run


def exam_id(title="Science sample A"):
    return look(lambda: db.session.scalar(db.select(Exam.id).filter_by(title=title)))


def new_exam(teacher, title="Physics", mode="online", questions=1):
    page = teacher.post("/teacher/exams/new", data={"title": title, "mode": mode})
    url = page.headers["Location"]
    for _ in range(questions):
        assert teacher.post(f"{url}/questions/new", data=QUESTION).status_code == 302
    return url


def set_status(teacher, url, status):
    return teacher.post(f"{url}/status", data={"status": status}, follow_redirects=True).text


def status_of(title):
    return look(lambda: db.session.scalar(db.select(Exam.status).filter_by(title=title)))


def question_ids(exam):
    query = db.select(Question.id).filter_by(exam_id=exam).order_by(Question.position)
    return look(lambda: db.session.scalars(query).all())


def saved_texts():
    """Return what students typed, without the blank answers."""
    query = db.select(Answer.text).where(Answer.text != "").order_by(Answer.question_id)
    return look(lambda: db.session.scalars(query).all())


def paper():
    """Return the status of the only submission, and whether the student handed it in."""
    item = db.session.scalar(db.select(Submission))
    return item.status, item.submitted_by_id == item.student_id


def concepts(prompt):
    question = db.session.scalar(db.select(Question).filter_by(prompt=prompt))
    return [item.wordings for item in question.criteria]


# Teacher


def test_teacher_creates_an_exam_with_a_rubric(teacher):
    new_exam(teacher)
    assert status_of("Physics") == "draft"
    wordings = "ice is less dense | ice has a lower density | ice is lighter"
    assert look(lambda: concepts("Why does ice float?")) == [wordings]


@pytest.mark.parametrize(
    "changes",
    [
        {"prompt": " "},
        {"max_marks": "0"},
        {"max_marks": "1.3"},
        {"max_marks": "nan"},
        {"max_marks": "inf"},
        {"max_marks": "many"},
        {"reference_answer": ""},
        {"concept": [""], "others": [""]},
        {"type": "multiple_choice"},
    ],
)
def test_incomplete_questions_are_refused(teacher, changes):
    url = new_exam(teacher, questions=0)
    assert teacher.post(f"{url}/questions/new", data=QUESTION | changes).status_code == 200
    assert not question_ids(exam_id("Physics"))


def test_an_essay_needs_no_reference_answer_or_concepts(teacher):
    url = new_exam(teacher, questions=0)
    essay = QUESTION | {"type": "essay", "reference_answer": "", "concept": [], "others": []}
    assert teacher.post(f"{url}/questions/new", data=essay).status_code == 302


def test_editing_a_question_replaces_its_concepts(teacher):
    url = new_exam(teacher)
    (question,) = question_ids(exam_id("Physics"))
    changed = QUESTION | {"concept": ["low density", "it floats"], "others": ["", ""]}
    teacher.post(f"{url}/questions/{question}", data=changed)
    assert look(lambda: concepts(QUESTION["prompt"])) == ["low density", "it floats"]


def test_deleting_a_question_renumbers_the_others(teacher):
    url = new_exam(teacher, questions=4)
    first, second, third, fourth = question_ids(exam_id("Physics"))
    teacher.post(f"{url}/questions/{second}/delete")
    query = db.select(Question.id, Question.position).filter_by(exam_id=exam_id("Physics"))
    left = look(lambda: db.session.execute(query.order_by(Question.position)).all())
    assert left == [(first, 1), (third, 2), (fourth, 3)]


def test_an_open_exam_cannot_change(teacher):
    url = new_exam(teacher)
    (question,) = question_ids(exam_id("Physics"))
    set_status(teacher, url, "open")
    teacher.post(f"{url}/edit", data={"title": "Other", "mode": "paper"})
    teacher.post(f"{url}/questions/new", data=QUESTION)
    teacher.post(f"{url}/questions/{question}/delete")
    teacher.post(f"{url}/delete")
    assert status_of("Physics") == "open"
    assert question_ids(exam_id("Physics")) == [question]


def test_empty_and_paper_exams_cannot_open(teacher):
    assert "Add a question" in set_status(teacher, new_exam(teacher, questions=0), "open")
    on_paper = new_exam(teacher, title="Paper", mode="paper")
    assert "photo upload is not ready" in set_status(teacher, on_paper, "open")
    assert status_of("Physics") == status_of("Paper") == "draft"


def test_an_exam_that_students_started_cannot_be_a_draft_again(teacher, student):
    number = exam_id()
    student.post(f"/student/exams/{number}")
    assert "Students have started" in set_status(teacher, f"/teacher/exams/{number}", "draft")
    assert status_of("Science sample A") == "open"


def test_another_teacher_cannot_do_anything_with_the_exam(app, teacher):
    url = new_exam(teacher)
    (question,) = question_ids(exam_id("Physics"))
    other = app.test_client()
    sign_up(other, role="teacher", teacher_code="staff-room")
    for path in ("", "/edit", "/questions/new", f"/questions/{question}"):
        assert other.get(url + path).status_code == 404
    for path in ("/edit", "/delete", "/status", f"/questions/{question}/delete"):
        assert other.post(url + path, data={"status": "open"}).status_code == 404
    # A question is found only through its own exam, also for the owner.
    assert teacher.get(f"/teacher/exams/{exam_id()}/questions/{question}").status_code != 200
    assert status_of("Physics") == "draft"


def test_students_cannot_use_teacher_pages(student):
    assert student.post("/teacher/exams/new", data={"title": "x"}).status_code == 403
    assert student.get(f"/teacher/exams/{exam_id()}").status_code == 403


# Student


def test_student_saves_continues_and_hands_in(student):
    number = exam_id()
    url = f"/student/exams/{number}"
    first, second = question_ids(number)[:2]
    student.post(url, data={f"answer-{first}": "It becomes liquid."})
    student.post(url, data={f"answer-{second}": "The current stops.\r\nIt cannot pass."})
    assert saved_texts() == ["It becomes liquid.", "The current stops.\nIt cannot pass."]
    assert "It becomes liquid." in student.get(url).text
    assert "4 questions without an answer: 3, 4, 5, 6" in student.get(f"{url}/check").text

    student.post(f"{url}/hand-in")
    assert look(paper) == ("submitted", True)
    page = student.get(url).text
    assert "It becomes liquid." in page and "<textarea" not in page


def test_nothing_changes_after_handing_in(student):
    number = exam_id()
    url, name = f"/student/exams/{number}", f"answer-{question_ids(number)[0]}"
    student.post(url, data={name: "first"})
    student.post(f"{url}/hand-in")
    student.post(url, data={name: "second"})
    answer = student.post(url, data={name: "third"}, headers={"X-Requested-With": "fetch"})
    assert answer.status_code == 409
    assert saved_texts() == ["first"]


def test_students_never_see_each_others_answers(app, student):
    number = exam_id()
    url, name = f"/student/exams/{number}", f"answer-{question_ids(number)[0]}"
    student.post(url, data={name: "my secret answer"})
    other = app.test_client()
    sign_up(other)
    assert "my secret answer" not in other.get(url).text
    other.post(url, data={name: "a different answer"})
    other.post(f"{url}/hand-in")
    assert "my secret answer" in student.get(url).text
    assert "my secret answer" not in other.get(url).text
    assert sorted(saved_texts()) == ["a different answer", "my secret answer"]


def test_students_cannot_open_drafts_or_paper_exams(teacher, student):
    new_exam(teacher)
    for title in ("Physics", "Science sample B"):
        url = f"/student/exams/{exam_id(title)}"
        assert student.get(url).status_code == 404
        assert student.post(url).status_code == 404
        assert student.post(f"{url}/hand-in").status_code == 404


def test_rubric_is_never_in_the_student_pages(student):
    url = f"/student/exams/{exam_id()}"
    page = student.get(url).text
    assert "What happens to ice" in page
    assert "gives its particles more energy" not in page and "turns into water" not in page


def test_closing_hands_in_unfinished_exams(app, teacher, student):
    number = exam_id()
    url, name = f"/student/exams/{number}", f"answer-{question_ids(number)[0]}"
    student.post(url, data={name: "not finished"})
    set_status(teacher, f"/teacher/exams/{number}", "closed")
    student.post(url, data={name: "too late"})
    assert look(paper) == ("submitted", False)
    assert saved_texts() == ["not finished"]
    late = app.test_client()
    sign_up(late)
    assert "This exam is closed" in late.get(url, follow_redirects=True).text


def test_answers_to_other_questions_are_ignored(teacher, student):
    new_exam(teacher)
    (foreign,) = question_ids(exam_id("Physics"))
    student.post(f"/student/exams/{exam_id()}", data={f"answer-{foreign}": "sneaky"})
    assert saved_texts() == []


def test_difficult_text_is_stored_and_shown_safely(student):
    number = exam_id()
    url, name = f"/student/exams/{number}", f"answer-{question_ids(number)[0]}"
    student.post(url, data={name: "</textarea><script>alert(1)</script>\x00 يذوب"})
    assert saved_texts() == ["</textarea><script>alert(1)</script> يذوب"]
    assert "<script>alert(1)" not in student.get(url).text
    student.post(url, data={name: "a" * 5000})
    assert len(saved_texts()[0]) == 2000
