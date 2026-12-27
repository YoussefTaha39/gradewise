"""Tests for text preparation. They fail until src/gradewise/preprocessing/text.py is written."""

import pytest

from gradewise.preprocessing import text


def test_clean_fixes_spaces():
    assert text.clean_text("  It   does NOT\n melt. ") == "It does NOT melt."


def test_clean_straightens_curly_quotes():
    assert text.clean_text("It doesn’t “melt”") == 'It doesn\'t "melt"'


def test_clean_accepts_empty_text():
    assert text.clean_text("   ") == ""


def test_simplify_uses_lowercase():
    assert text.simplify_text("The Ice MELTS") == "the ice melts"


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        ("It does not melt", "it does not melt"),
        ("It doesn't melt", "it does not melt"),
        ("It doesn’t melt", "it does not melt"),
        ("It can't melt", "it can not melt"),
        ("It won't melt", "it will not melt"),
        ("It never melts", "it never melts"),
    ],
)
def test_simplify_keeps_negation(answer, expected):
    assert text.simplify_text(answer) == expected


def test_opposite_answers_stay_different():
    assert text.simplify_text("It melts") != text.simplify_text("It doesn't melt")
