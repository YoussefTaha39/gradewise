"""Tests for the feedback, without the real FLAN-T5."""

from pathlib import Path

import pytest
import yaml

from gradewise.feedback.generator import FeedbackGenerator, build_prompt
from gradewise.feedback.rules import check_rules, is_clear, new_words
from gradewise.feedback.template import join, write_template
from gradewise.schema import LABELS

QUESTION = "What happens to ice when it is heated?"


def test_lists_are_joined_like_a_sentence():
    assert [join([]), join(["a"]), join(["a", "b", "c"])] == ["", "a", "a, b and c"]


@pytest.mark.parametrize("label", LABELS)
def test_template_passes_its_own_rules(label):
    covered, missing = ("ice melts",), ("particles gain energy",)
    text = write_template(label, covered, missing)
    assert all(check_rules(text, covered, missing, QUESTION).values()), text


def test_template_passes_for_every_sample_answer():
    path = Path(__file__).resolve().parents[1] / "configs/sample_questions.yaml"
    for question in yaml.safe_load(path.read_text(encoding="utf-8")):
        names = [concept.split("|")[0].strip() for concept in question["concepts"]]
        for answer in question["answers"]:
            covered = [names[i - 1] for i in answer["covers"]]
            missing = [name for name in names if name not in covered]
            text = write_template(answer["label"], covered, missing)
            result = check_rules(text, covered, missing, question["question"])
            assert all(result.values()), (text, result)


def test_missing_concept_must_be_named():
    result = check_rules(
        "You explained that ice melts.", ("ice melts",), ("gain energy",), QUESTION
    )
    assert result["names covered"]
    assert not result["names missing"]


def test_invented_words_are_found():
    assert "temperature" in new_words("Also explain the temperature.", QUESTION)
    assert new_words("Good answer. Also explain the ice.", QUESTION) == set()


def test_repeated_or_unfinished_text_is_not_clear():
    assert is_clear("Good start. Also explain the ice.")
    assert not is_clear("Explain why the ice melts and explain why the ice melts.")
    assert not is_clear("Good start. Also explain the")


def test_student_text_is_never_part_of_the_prompt():
    prompt = build_prompt("notes", QUESTION, "correct", ("ice melts",), ())
    assert "ice melts" in prompt
    assert "missed: nothing" in prompt


class FixedText(FeedbackGenerator):
    """Returns a prepared text instead of running a model."""

    def __init__(self, text):
        self.text, self.settings = text, {"prompt": "notes"}

    def generate(self, prompt, num_beams=None):
        return self.text


def test_good_text_is_used_and_bad_text_is_replaced():
    covered, missing = ("ice melts",), ("particles gain energy",)
    good = "Good start. You explained that ice melts. Also explain that particles gain energy."
    template = write_template("correct", covered, missing)
    assert FixedText(good).write(QUESTION, "correct", covered, missing) == good
    assert FixedText("Ice is cold").write(QUESTION, "correct", covered, missing) == template
