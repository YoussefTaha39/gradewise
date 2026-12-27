"""Tests for finding concepts in an answer."""

import pytest

from gradewise.short_answer.concepts import check_concepts, find_denied


def covers(answer, concept):
    return check_concepts(answer, [concept])[0] != ()


def test_word_endings_do_not_matter():
    assert covers("The ice is melting", "ice melts")


def test_any_wording_is_enough_and_the_first_is_the_name():
    covered, missing = check_concepts(
        "It becomes water", ["ice melts | becomes water", "more energy"]
    )
    assert covered == ("ice melts",)
    assert missing == ("more energy",)


@pytest.mark.parametrize(
    "answer", ["The ice does not melt", "The ice never melts", "The ice doesn’t melt"]
)
def test_negated_concept_is_not_covered(answer):
    assert not covers(answer, "ice melts")


def test_concept_with_a_negation_needs_a_negation():
    assert covers("The current can't flow", "current cannot flow")
    assert not covers("The current can flow", "current cannot flow")


def test_words_from_two_statements_are_not_joined():
    assert not covers("Wood is denser and the stone is less dense", "wood is less dense")


def test_small_spelling_mistake_is_accepted():
    assert covers("The coin will scrach it", "scratch")


@pytest.mark.parametrize(
    ("written", "expected"),
    [("mitosis", "meiosis"), ("asexual", "sexual"), ("exothermic", "endothermic")],
)
def test_similar_science_words_stay_different(written, expected):
    assert not covers(f"This is {written}", expected)


def test_opposite_statement_is_reported():
    concepts = ["light", "water"]
    assert find_denied("They need water. They do not need light.", concepts) == ("light",)


def test_blank_answer_covers_nothing():
    assert check_concepts("", ["ice melts"]) == ((), ("ice melts",))
