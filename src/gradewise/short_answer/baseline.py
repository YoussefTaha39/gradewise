"""Majority-class and TF-IDF baselines.

Input:  a table with reference_answer and student_answer
Output: one of the five labels for each row
"""

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, hstack
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import make_scorer
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

from gradewise.data.checks import normalize
from gradewise.evaluation.metrics import macro_f1
from gradewise.preprocessing.text import simplify_text

NEGATION = {"not", "no", "never"}
SEARCH = {"model__C": [0.01, 0.1, 1, 10], "model__class_weight": [None, "balanced"]}


def compare(answer: str, reference: str) -> list[float]:
    """Compare two answers word by word."""
    a = set(normalize(simplify_text(answer)).split())
    r = set(normalize(simplify_text(reference)).split())
    shared = len(a & r)
    return [
        shared / max(len(r), 1),  # how much of the reference the student covered
        shared / max(len(a), 1),  # how much of the answer is in the reference
        float(bool(a & NEGATION) != bool(r & NEGATION)),  # only one of them has a negation
        np.log1p(len(answer.split())),  # length of the answer
    ]


class AnswerFeatures(BaseEstimator, TransformerMixin):
    """Turn answers into numbers: TF-IDF words, and optionally a comparison with the reference."""

    def __init__(self, use_reference: bool = True):
        self.use_reference = use_reference

    def fit(self, table: pd.DataFrame, y=None):
        texts = [*table["student_answer"], *table["reference_answer"].unique()]
        self.vectorizer_ = TfidfVectorizer(preprocessor=simplify_text, sublinear_tf=True)
        self.vectorizer_.fit(texts)
        if self.use_reference:
            self.scaler_ = StandardScaler().fit(self._comparison(table))
        return self

    def transform(self, table: pd.DataFrame):
        words = self.vectorizer_.transform(table["student_answer"])
        if not self.use_reference:
            return words
        return hstack([words, csr_matrix(self.scaler_.transform(self._comparison(table)))]).tocsr()

    def _comparison(self, table: pd.DataFrame) -> np.ndarray:
        answers = self.vectorizer_.transform(table["student_answer"])
        references = self.vectorizer_.transform(table["reference_answer"])
        cosine = np.asarray(answers.multiply(references).sum(axis=1)).ravel()
        pairs = zip(table["student_answer"], table["reference_answer"], strict=True)
        return np.column_stack([cosine, [compare(a, r) for a, r in pairs]])


def train_majority(train: pd.DataFrame) -> DummyClassifier:
    """Always predict the most common training label."""
    return DummyClassifier(strategy="most_frequent").fit(train, train["label"])


def choose_settings(pipeline, search: dict, data, train: pd.DataFrame, seed: int) -> GridSearchCV:
    """Try every setting on five folds of the training data, with each question in one fold only."""
    folds = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
    grid = GridSearchCV(pipeline, search, scoring=make_scorer(macro_f1), cv=folds)
    return grid.fit(data, train["label"], groups=train["question_id"])


def train_tfidf(
    train: pd.DataFrame, model: str = "svm", use_reference: bool = True, seed: int = 42
) -> GridSearchCV:
    """Train Logistic Regression or an SVM, choosing settings inside the training data only."""
    models = {
        "logistic_regression": LogisticRegression(max_iter=3000),
        "svm": LinearSVC(random_state=seed),
    }
    pipeline = Pipeline([("features", AnswerFeatures(use_reference)), ("model", models[model])])
    return choose_settings(pipeline, SEARCH, train, train, seed)
