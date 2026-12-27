"""Tests for loading the model settings."""

import pytest

from gradewise.config import load_settings
from gradewise.schema import LABELS


def test_reader_never_corrects_the_student():
    assert load_settings("handwriting_reader")["autocorrect"] is False


def test_encoder_labels_match_the_shared_format():
    assert load_settings("encoder_classifier")["labels"] == LABELS


def test_unknown_section_is_explained():
    with pytest.raises(KeyError, match="Available"):
        load_settings("missing")
