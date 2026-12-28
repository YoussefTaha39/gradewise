"""Grading in the website, marking by the teacher, and results for the student."""

import re
from threading import Event

import pytest
from website import StandIn, sign_up

from app.extensions import db
from app.grading import GradingDesk
from app.models import Answer, Exam, GradeReview, Question, Submission
from gradewise.pipeline import Grader

ANSWER = "It becomes liquid."  # covers one of two concepts, so a "correct" label gives 1.5 of 2


@pytest.fixture
def ask(app):
    def run(question):
        with app.app_context():
            return question()

    return run


@pytest.fixture
def exam(ask):
    """The open demo exam: its address for teachers, for students, and its question IDs."""

    def find():
        exam = db.session.scalar(db.select(Exam).filter_by(title="Science sample A"))
        return exam.id, [question.id for question in exam.questions]

    number, questions = ask(find)
    return {
        "teacher": f"/teacher/exams/{number}",
        "student": f"/student/exams/{number}",
        "first": f"answer-{questions[0]}",
    }


def write_and_hand_in(client, exam, text=ANSWER):
    client.post(exam["student"], data={exam["first"]: text})
    client.post(f"{exam['student']}/hand-in")


def answers(ask):
    """Return the ID and suggestion of every answer, in the order of the questions."""
    query = db.select(Answer).join(Question).order_by(Answer.submission_id, Question.position)
    return ask(
        lambda: [
            (a.id, a.submission_id, a.label, a.suggested_marks) for a in db.session.scalars(query)
        ]
    )


def decide(teacher, exam, answer, marks, feedback="Good", **options):
    url = f"{exam['teacher']}/papers/{answer[1]}/answers/{answer[0]}"
    return teacher.post(url, data={"marks": marks, "feedback": feedback}, **options)


def reviews(ask):
    query = db.select(GradeReview).order_by(GradeReview.id)
    return ask(
        lambda: [(r.suggested_marks, r.final_marks, r.comment) for r in db.session.scalars(query)]
    )


def approve_all(teacher, exam, ask, marks="1"):
    for answer in answers(ask):
        decide(teacher, exam, answer, marks)


def close(teacher, exam):
    teacher.post(f"{exam['teacher']}/status", data={"status": "closed"})


# Suggestions


def test_answers_are_graded_after_handing_in(student, exam, ask):
    write_and_hand_in(student, exam)
    first, *others = answers(ask)
    assert first[2:] == ("correct", 1.5)
    assert len(others) == 5
    assert all(answer[2:] == ("non_domain", 0.0) for answer in others)  # the blank ones


def test_nothing_is_graded_while_the_student_is_writing(student, exam, ask):
    student.post(exam["student"], data={exam["first"]: ANSWER})
    assert [answer[2] for answer in answers(ask)] == [None]


def test_closing_the_exam_grades_unfinished_papers(teacher, student, exam, ask):
    student.post(exam["student"], data={exam["first"]: ANSWER})
    close(teacher, exam)
    assert answers(ask)[0][2:] == ("correct", 1.5)


def test_a_missing_model_stops_nothing(app, teacher, student, exam, ask):
    class Missing:
        def grade(self, request):
            raise FileNotFoundError

    desk = app.extensions["grading"]
    working, desk.model = desk.model, Missing()
    write_and_hand_in(student, exam)
    page = teacher.get(exam["teacher"]).text
    assert "The grading model was not found" in page and "Suggest marks" in page
    assert decide(teacher, exam, answers(ask)[0], "1").status_code == 302  # marking by hand

    desk.model = working
    teacher.post(f"{exam['teacher']}/grade")
    assert answers(ask)[0][2:] == ("correct", 1.5)
    assert "The grading model was not found" not in teacher.get(exam["teacher"]).text


def test_one_bad_answer_does_not_stop_the_next_student(app, student, exam, ask):
    class Fragile(StandIn):
        def predict(self, table):
            if "break" in table["student_answer"][0]:
                raise RuntimeError
            return super().predict(table)

    app.extensions["grading"].model = Grader(classifier=Fragile())
    write_and_hand_in(student, exam, "break it")
    other = app.test_client()
    sign_up(other)
    write_and_hand_in(other, exam)
    given = answers(ask)
    assert given[0][2] is None and given[6][2] == "correct"


def test_the_background_thread_takes_each_paper_once(app):
    done, seen = Event(), []

    class Watched(GradingDesk):
        def handle_safely(self, submission_id):
            seen.append(submission_id)
            if submission_id == 6:
                done.set()

    Watched(app).add([5, 5, 6])
    assert done.wait(5)
    assert seen == [5, 6]


def test_essays_wait_for_the_teacher(teacher, student, ask):
    page = teacher.post("/teacher/exams/new", data={"title": "Essay", "mode": "online"})
    url = page.headers["Location"]
    essay = {"type": "essay", "prompt": "Describe the water cycle.", "max_marks": "10"}
    teacher.post(f"{url}/questions/new", data=essay)
    teacher.post(f"{url}/status", data={"status": "open"})
    essay_exam = {"teacher": url, "student": url.replace("teacher", "student"), "first": "x"}
    write_and_hand_in(student, essay_exam)
    ((number, submission, label, marks),) = answers(ask)
    assert label is None and marks is None
    assert "No suggestion yet. Enter your mark" in teacher.get(f"{url}/papers/{submission}").text
    decide(teacher, essay_exam, (number, submission), "7.5")
    assert reviews(ask) == [(None, 7.5, "Good")]


# Marking


def test_teacher_sees_the_suggestion_and_changes_it(teacher, student, exam, ask):
    write_and_hand_in(student, exam)
    first = answers(ask)[0]
    page = teacher.get(f"{exam['teacher']}/papers/{first[1]}").text
    assert ANSWER in page and "Suggested by GradeWise" in page and "ice melts" in page
    decide(teacher, exam, first, "1", "Say why it melts.")
    assert reviews(ask) == [(1.5, 1.0, "Say why it melts.")]
    assert answers(ask)[0][3] == 1.5  # the suggestion itself never changes
    assert "You changed 1 of the 1 suggested mark" in teacher.get(exam["teacher"]).text


def test_every_decision_is_kept_and_the_newest_counts(teacher, student, exam, ask):
    write_and_hand_in(student, exam)
    first = answers(ask)[0]
    for marks in ("1", "1", "2"):  # the second is the same, so it is not a new decision
        decide(teacher, exam, first, marks)
    assert [review[1] for review in reviews(ask)] == [1.0, 2.0]


@pytest.mark.parametrize("marks", ["", "-0.5", "2.5", "1.2", "nan", "inf", "many"])
def test_impossible_marks_are_refused(teacher, student, exam, ask, marks):
    write_and_hand_in(student, exam)
    first = answers(ask)[0]
    response = decide(teacher, exam, first, marks, headers={"X-Requested-With": "fetch"})
    assert response.status_code == 400 and "from 0 to 2" in response.json["error"]
    decide(teacher, exam, first, marks)
    assert reviews(ask) == []


def test_unfinished_papers_stay_private(teacher, student, exam, ask):
    student.post(exam["student"], data={exam["first"]: ANSWER})
    first = answers(ask)[0]
    assert teacher.get(f"{exam['teacher']}/papers/{first[1]}").status_code == 404
    assert decide(teacher, exam, first, "1").status_code == 404


def test_only_the_teacher_of_the_exam_can_mark(app, student, exam, ask):
    write_and_hand_in(student, exam)
    first = answers(ask)[0]
    other = app.test_client()
    sign_up(other, role="teacher", teacher_code="staff-room")
    for client, code in ((student, 403), (other, 404)):
        assert client.get(f"{exam['teacher']}/papers/{first[1]}").status_code == code
        assert client.get(f"{exam['teacher']}/progress").status_code == code
        assert client.post(f"{exam['teacher']}/grade").status_code == code
        assert decide(client, exam, first, "2").status_code == code
    assert reviews(ask) == []


def test_an_answer_is_found_only_through_its_own_paper(app, teacher, student, exam, ask):
    write_and_hand_in(student, exam)
    other = app.test_client()
    sign_up(other)
    write_and_hand_in(other, exam)
    given = answers(ask)
    mixed = (given[0][0], given[6][1])  # an answer of one student, in the paper of the other
    assert decide(teacher, exam, mixed, "2").status_code == 404


# Results


def test_student_sees_marks_only_when_closed_and_all_approved(teacher, student, exam, ask):
    write_and_hand_in(student, exam)

    def sees_marks():
        return "You got" in student.get(exam["student"]).text

    page = student.get(exam["student"]).text
    assert "You are on the right track" not in page and "1.5" not in page
    approve_all(teacher, exam, ask)
    assert not sees_marks()  # other students may still be writing
    close(teacher, exam)
    assert sees_marks()
    page = student.get(exam["student"]).text
    assert re.search(r"6 of 14</strong> marks", page) and "Good" in page
    assert "6 of 14" in student.get("/student").text


def test_one_answer_without_approval_holds_back_all_marks(teacher, student, exam, ask):
    write_and_hand_in(student, exam)
    close(teacher, exam)
    for answer in answers(ask)[1:]:
        decide(teacher, exam, answer, "0", "Hidden note")
    page = student.get(exam["student"]).text
    assert "You got" not in page and "Hidden note" not in page


def test_reopening_hides_the_marks_again(teacher, student, exam, ask):
    write_and_hand_in(student, exam)
    approve_all(teacher, exam, ask)
    close(teacher, exam)
    teacher.post(f"{exam['teacher']}/status", data={"status": "open"})
    assert "You got" not in student.get(exam["student"]).text


def test_student_never_sees_the_suggestion(teacher, student, exam, ask):
    write_and_hand_in(student, exam, "Ice is white.")
    approve_all(teacher, exam, ask, marks="0")
    close(teacher, exam)
    page = student.get(exam["student"]).text
    assert "GradeWise suggested" not in page and "no expected concept" not in page
    assert "gives its particles more energy" not in page


def test_progress_counts_waiting_answers(app, teacher, student, exam):
    app.extensions["grading"].model = None
    app.extensions["grading"].load = lambda: 1 / 0
    write_and_hand_in(student, exam)
    assert teacher.get(f"{exam['teacher']}/progress").json == {"waiting": 6, "running": False}


def test_handing_in_creates_an_answer_for_every_question(student, exam, ask):
    write_and_hand_in(student, exam)
    count = db.select(db.func.count(Answer.id)).join(Submission)
    assert ask(lambda: db.session.scalar(count)) == 6
