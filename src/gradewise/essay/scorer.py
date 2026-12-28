"""Predict essay scores from features.

Input:  feature table and scores as a share from 0 to 1
Output: predicted share for each essay

Models: the average score, a regression on the number of words, a regression on all features, and
XGBoost, which adds many small decision trees that correct each other.
"""

import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import RidgeCV
from sklearn.metrics import cohen_kappa_score
from sklearn.model_selection import KFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from xgboost import XGBRegressor

from gradewise.data.asap import to_score
from gradewise.essay.features import essay_features
from gradewise.schema import MIN_MARKED

MODELS = ("average", "words only", "regression", "xgboost")


def log_lengths(features: pd.DataFrame) -> pd.DataFrame:
    """The step from 100 to 200 words matters more than from 900 to 1000."""
    changed = features.copy()
    for name in {"words", "sentences", "different words"} & set(features.columns):
        changed[name] = np.log1p(changed[name])
    return changed


def build_model(name: str, seed: int = 42):
    """Return an untrained model."""
    if name == "average":
        return DummyRegressor()
    if name == "xgboost":
        return XGBRegressor(
            n_estimators=300,
            learning_rate=0.05,
            max_depth=4,
            subsample=0.8,
            colsample_bytree=0.8,
            min_child_weight=5,
            random_state=seed,
        )
    keep = ["words"] if name == "words only" else slice(None)
    choose = FunctionTransformer(lambda table: table.loc[:, keep])
    return make_pipeline(
        choose, FunctionTransformer(log_lengths), StandardScaler(), RidgeCV(np.logspace(-2, 3, 11))
    )


def predict_known_topics(name: str, features: pd.DataFrame, table: pd.DataFrame, seed: int = 42):
    """Predict every essay with a model for its topic that has not seen this essay."""
    predicted = np.zeros(len(table))
    for topic in sorted(table["topic"].unique()):
        rows = np.flatnonzero(table["topic"] == topic)
        for learn, check in KFold(5, shuffle=True, random_state=seed).split(rows):
            model = build_model(name, seed)
            model.fit(features.iloc[rows[learn]], table["share"].iloc[rows[learn]])
            predicted[rows[check]] = model.predict(features.iloc[rows[check]])
    return predicted.clip(0, 1)


def predict_new_topics(name: str, features: pd.DataFrame, table: pd.DataFrame, seed: int = 42):
    """Predict every essay with a model that has never seen its topic."""
    predicted = np.zeros(len(table))
    for topic in sorted(table["topic"].unique()):
        rows = table["topic"] == topic
        model = build_model(name, seed)
        model.fit(features[~rows], table.loc[~rows, "share"])
        predicted[rows] = model.predict(features[rows])
    return predicted.clip(0, 1)


def predict_test(
    name: str,
    learn: tuple[pd.DataFrame, pd.DataFrame],
    test: tuple[pd.DataFrame, pd.DataFrame],
    new_topics: bool = False,
    seed: int = 42,
):
    """Learn from the training essays and predict the test essays. Each pair is (features, table).

    With new_topics, the model for a topic learns only from the other topics.
    """
    (features, table), (test_features, test_table) = learn, test
    predicted = np.zeros(len(test_table))
    for topic in sorted(test_table["topic"].unique()):
        rows = (table["topic"] != topic) if new_topics else (table["topic"] == topic)
        check = (test_table["topic"] == topic).to_numpy()
        model = build_model(name, seed).fit(features[rows], table.loc[rows, "share"])
        predicted[check] = model.predict(test_features[check])
    return predicted.clip(0, 1)


def kappa(true, predicted) -> float:
    """Quadratic Weighted Kappa: 1 is perfect, 0 is what chance would give."""
    if len(set(true)) == len(set(predicted)) == 1:
        return 1.0 if set(true) == set(predicted) else 0.0
    return float(cohen_kappa_score(true, predicted, weights="quadratic"))


def score_report(table: pd.DataFrame, predicted) -> pd.DataFrame:
    """Return Kappa, the average error in points and as a share, for every topic."""
    rows = []
    for topic, part in table.groupby("topic"):
        shares = np.asarray(predicted)[part.index]
        points = to_score(shares, topic)
        rows.append(
            {
                "topic": topic,
                "essays": len(part),
                "kappa": kappa(part["score"], points),
                "error in points": float(np.abs(part["score"] - points).mean()),
                "error in share": float(np.abs(part["share"] - shares).mean()),
            }
        )
    return pd.DataFrame(rows).set_index("topic")


def learn_from_teacher(essays: list[str], shares: list[float], new_essay: str) -> float:
    """Predict the share for a new essay from essays of the same question that a teacher marked."""
    if len(essays) < MIN_MARKED:
        raise ValueError(f"At least {MIN_MARKED} marked essays are needed.")
    features = essay_features([*essays, new_essay])
    model = build_model("regression").fit(features.iloc[:-1], np.asarray(shares))
    return float(np.clip(model.predict(features.iloc[-1:])[0], 0, 1))
