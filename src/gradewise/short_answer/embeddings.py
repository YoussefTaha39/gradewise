"""Sentence-BERT features with a simple classifier.

Input:  a table with reference_answer and student_answer
Output: one of the five labels for each row

Sentence-BERT turns a sentence into one vector. Sentences with similar meaning get vectors
that point in a similar direction, even when they share few words.
"""

import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

from gradewise.config import load_settings
from gradewise.preprocessing.text import clean_text
from gradewise.short_answer.baseline import choose_settings

SEARCH = {"model__C": [0.0001, 0.001, 0.01, 0.1], "model__class_weight": [None, "balanced"]}


def load_encoder() -> SentenceTransformer:
    """Load the model named in configs/models.yaml."""
    settings = load_settings("embeddings")
    encoder = SentenceTransformer(settings["model"])
    encoder.max_seq_length = settings["max_length"]
    return encoder


def embed(texts, encoder) -> np.ndarray:
    """Return one vector of length 1 per text. Repeated texts are encoded only once."""
    cleaned = pd.Series(list(texts)).map(clean_text)
    codes, unique = pd.factorize(cleaned)
    vectors = encoder.encode(list(unique), normalize_embeddings=True, show_progress_bar=False)
    return np.asarray(vectors)[codes]


def similarity(table: pd.DataFrame, encoder) -> np.ndarray:
    """Cosine similarity between each student answer and its reference answer."""
    answers = embed(table["student_answer"], encoder)
    references = embed(table["reference_answer"], encoder)
    return (answers * references).sum(axis=1)


def features(table: pd.DataFrame, encoder, use_reference: bool = True) -> np.ndarray:
    """Describe each answer by its vector, and optionally by how it differs from the reference."""
    answers = embed(table["student_answer"], encoder)
    if not use_reference:
        return answers
    references = embed(table["reference_answer"], encoder)
    cosine = (answers * references).sum(axis=1, keepdims=True)
    return np.hstack([answers, np.abs(answers - references), answers * references, cosine])


def train_embeddings(
    vectors: np.ndarray, train: pd.DataFrame, model: str = "svm", seed: int = 42
) -> GridSearchCV:
    """Train a classifier on the vectors, choosing settings inside the training data only."""
    models = {
        "logistic_regression": LogisticRegression(max_iter=3000),
        "svm": LinearSVC(random_state=seed),
    }
    pipeline = Pipeline([("scale", StandardScaler()), ("model", models[model])])
    return choose_settings(pipeline, SEARCH, vectors, train, seed)
