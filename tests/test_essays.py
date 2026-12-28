"""Essay features, models and suggestions. The essays here are made up."""

import numpy as np
import pandas as pd
import pytest

from app.commands import fill_essay_demo
from app.extensions import db
from app.models import Answer, Exam, GradeReview
from gradewise.data.asap import SCALES, load_asap, split_asap, to_score, to_share
from gradewise.essay.features import NAMES, essay_features, essay_vectors
from gradewise.essay.scorer import kappa, learn_from_teacher, predict_new_topics, score_report
from gradewise.pipeline import grade_essay
from gradewise.schema import MIN_MARKED, GradingRequest

SENTENCE = "The author remembers a happy home because the family cooked together, number {}."


def essay(length):
    return " ".join(SENTENCE.format(i) for i in range(length))


def marked(count=MIN_MARKED):
    """Essays whose marks grow with their length, from 0 to 4."""
    return [(essay(1 + i % 9), float((i % 9) / 2)) for i in range(count)]


def request(text, **changes):
    values = {
        "question": "What mood does the author create?",
        "reference_answer": "",
        "student_answer": text,
        "max_marks": 4,
        "question_type": "essay",
    }
    return GradingRequest(**(values | changes))


# Data


def test_scores_and_shares_fit_together():
    for topic, (low, high) in SCALES.items():
        scores = np.arange(low, high + 1)
        shares = [to_share(score, topic) for score in scores]
        assert min(shares) == 0 and max(shares) == 1
        assert list(to_score(shares, topic)) == list(scores)


def test_essays_are_loaded_without_hidden_names_and_repeats(tmp_path):
    path = tmp_path / "essays.tsv"
    columns = {"essay_id": range(12), "essay_set": 3, "domain1_score": [0, 1, 2, 3] * 3}
    texts = [f"Dear @PERSON1, I am number {i}" for i in range(11)] + [
        "Dear @PERSON2, I am number 0"
    ]
    pd.DataFrame(columns | {"essay": texts}).to_csv(path, sep="\t", index=False)
    table = load_asap(path)
    assert len(table) == 11 and "@" not in " ".join(table["essay"])
    train, test = split_asap(table)
    assert len(train) + len(test) == 11 and not set(train["essay"]) & set(test["essay"])


def test_missing_essays_are_explained(tmp_path):
    with pytest.raises(FileNotFoundError, match="kaggle"):
        load_asap(tmp_path / "missing.tsv")


# Features and models


def test_features_of_a_small_essay():
    row = essay_features(["The ice melts. It melts because of heat, slowly."]).iloc[0]
    assert (row["words"], row["sentences"], row["words per sentence"]) == (9, 2, 4.5)
    assert row["different words"] == 8  # "melts" appears twice
    assert row["commas"] == pytest.approx(1 / 9) == row["connecting words"]


def test_empty_essays_do_not_crash():
    table = essay_features(["", "!!!"])
    assert list(table.columns) == NAMES and np.isfinite(table.to_numpy()).all()


def test_kappa_punishes_large_errors_more():
    true = [0, 1, 2, 3]
    assert kappa(true, true) == 1
    assert kappa(true, [1, 1, 2, 3]) > kappa(true, [3, 1, 2, 3])
    # By hand: observed error 4 x 1, expected error (0+1+4+9 + 1+0+1+4 + 4+1+0+1 + 9+4+1+0) / 4
    assert kappa(true, [1, 0, 3, 2]) == pytest.approx(1 - 4 / 10)


def test_a_new_topic_is_never_used_for_training():
    rng = np.random.default_rng(0)
    table = pd.DataFrame({"topic": [1] * 40 + [2] * 40, "share": [0.2] * 40 + [0.9] * 40})
    table["score"] = [
        to_score([s], t)[0] for s, t in zip(table["share"], table["topic"], strict=True)
    ]
    features = pd.DataFrame(rng.random((80, len(NAMES))), columns=NAMES)
    predicted = predict_new_topics("average", features, table)
    assert predicted[0] == pytest.approx(0.9) and predicted[-1] == pytest.approx(0.2)
    assert list(score_report(table, predicted).index) == [1, 2]


# Suggestions


def test_the_teachers_marks_are_learned():
    texts, marks = zip(*marked(), strict=True)
    shares = [mark / 4 for mark in marks]
    low, high = (learn_from_teacher(list(texts), shares, essay(n)) for n in (2, 8))
    assert 0 <= low < 0.35 and 0.65 < high <= 1


def test_no_suggestion_before_enough_essays_are_marked():
    assert grade_essay(request(essay(5)), marked(MIN_MARKED - 1)) is None


def test_essay_suggestions_always_say_what_they_are_based_on():
    result = grade_essay(request(essay(5), concepts=("happy home", "sad ending")), marked())
    assert result.suggested_marks * 2 == int(result.suggested_marks * 2)
    assert result.covered_concepts == ("happy home",)
    assert "does not check whether the essay is true" in result.warning
    assert "repeats" not in result.warning


def test_repeated_essays_are_reported():
    assert "repeats sentences" in grade_essay(request(f"{essay(4)} {essay(4)}"), marked()).warning


def test_blank_essays_get_zero():
    assert grade_essay(request("  "), []).suggested_marks == 0


# Website


@pytest.fixture
def essay_exam(app):
    """An essay exam in which the teacher has marked all but one of the needed essays."""
    rows = [(text, mark) for text, mark in marked(MIN_MARKED - 1)]
    with app.app_context():
        fill_essay_demo(pd.DataFrame(rows, columns=["essay", "score"]))
        exam = db.session.scalar(db.select(Exam).filter_by(title="Essay sample"))
        return exam.id, exam.questions[0].id


def hand_in(client, exam, text):
    url = f"/student/exams/{exam[0]}"
    client.post(url, data={f"answer-{exam[1]}": text})
    client.post(f"{url}/hand-in")


def newest(app):
    with app.app_context():
        answer = db.session.scalar(db.select(Answer).order_by(Answer.id.desc()))
        return answer.id, answer.submission_id, answer.suggested_marks, answer.warning


def test_the_website_learns_when_enough_essays_are_marked(app, teacher, student, essay_exam):
    from website import sign_up

    hand_in(student, essay_exam, essay(8))
    other = app.test_client()
    sign_up(other)
    first = newest(app)
    assert first[2] is None
    page = teacher.get(f"/teacher/exams/{essay_exam[0]}/papers/{first[1]}").text
    assert "You have marked 49 of the 50 essays" in page

    hand_in(other, essay_exam, essay(2))
    second = newest(app)
    assert second[2] is None
    # The teacher marks the 50th essay, and the one that is left gets a suggestion by itself.
    url = f"/teacher/exams/{essay_exam[0]}/papers/{first[1]}/answers/{first[0]}"
    teacher.post(url, data={"marks": "3.5", "feedback": ""})
    after = newest(app)
    assert after[0] == second[0] and after[2] is not None and after[2] < 2
    assert "does not check whether the essay is true" in after[3]
    # Essays that the teacher marked without a suggestion do not wait for one.
    progress = teacher.get(f"/teacher/exams/{essay_exam[0]}/progress").json
    assert progress == {"waiting": 0, "running": False}


def test_demo_writers_cannot_log_in_and_are_not_offered_for_papers(
    app, client, teacher, essay_exam
):
    for password in ("!", "", "password"):
        data = {"email": "writer1@gradewise.test", "password": password}
        assert client.post("/login", data=data).status_code == 200
    with app.app_context():
        number = db.session.scalar(db.select(Exam.id).filter_by(title="Science sample B"))
        assert db.session.scalar(db.select(db.func.count(GradeReview.id))) == MIN_MARKED - 1
    teacher.post(f"/teacher/exams/{number}/status", data={"status": "open"})
    page = teacher.get(f"/teacher/exams/{number}").text
    assert "Demo Student" in page and "Writer 01" not in page


@pytest.mark.parametrize("count", [3, 40])
def test_every_essay_gets_one_vector(count):
    """Also when there are fewer essays than numbers in a vector, as in the rehearsal of step 15."""

    class Encoder:
        def encode(self, texts, **options):
            return np.array([np.full(12, len(text.split())) for text in texts], float)

    essays = ["word " * 200] * count  # cut into parts of 150 and 50 words
    vectors = essay_vectors(essays, Encoder())
    assert vectors.shape == (count, 12)
    assert (vectors == 100).all()
