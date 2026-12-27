"""Tests for the Sentence-BERT features. A small stand-in replaces the real model."""

import numpy as np
import pandas as pd
import pytest

from gradewise.short_answer import embeddings


class StandIn:
    """Counts letters, so equal texts always get equal vectors."""

    def __init__(self):
        self.encoded = 0

    def encode(self, texts, normalize_embeddings, show_progress_bar):
        self.encoded += len(texts)
        letters = "abcdefghijklmnopqrstuvwxyz"
        vectors = np.array([[t.lower().count(x) for x in letters] for t in texts], float) + 0.01
        return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def table(rows):
    return pd.DataFrame(
        rows, columns=["question_id", "reference_answer", "student_answer", "label"]
    )


def test_repeated_texts_are_encoded_once_and_keep_their_order():
    encoder = StandIn()
    vectors = embeddings.embed(["ice", "salt", "ice"], encoder)
    assert encoder.encoded == 2
    assert np.allclose(vectors[0], vectors[2])
    assert not np.allclose(vectors[0], vectors[1])


def test_same_answer_has_similarity_one():
    rows = [("q", "It melts", "It melts", ""), ("q", "It melts", "Dogs", "")]
    same, different = embeddings.similarity(table(rows), StandIn())
    assert same == pytest.approx(1)
    assert different < same


def test_feature_sizes():
    rows = table([("q", "It melts", "It is ice", "")])
    assert embeddings.features(rows, StandIn(), use_reference=False).shape == (1, 26)
    assert embeddings.features(rows, StandIn()).shape == (1, 3 * 26 + 1)


def test_classifier_learns_a_simple_pattern():
    rows = []
    for q in range(10):
        rows += [(f"q{q}", "zinc melts", "zinc melts", "correct")] * 3
        rows += [(f"q{q}", "zinc melts", "a dog barks", "irrelevant")] * 2
    data = table(rows)
    vectors = embeddings.features(data, StandIn())
    model = embeddings.train_embeddings(vectors, data, "svm")
    assert (model.predict(vectors) == data["label"]).all()
