"""Check missing values, duplicates, label counts and leakage between splits.

Input:  dataset tables from scientsbank.py
Output: summary tables
"""

import re

import pandas as pd


def normalize(text: str) -> str:
    """Lowercase and drop punctuation. Used only to compare answers, never to change them."""
    return re.sub(r"\W+", " ", text.lower()).strip()


def answer_key(table: pd.DataFrame) -> pd.Series:
    """Identify an answer by its question and its normalized text."""
    return table["question_id"] + "|" + table["student_answer"].map(normalize)


def label_counts(splits: dict[str, pd.DataFrame], labels: list[str]) -> pd.DataFrame:
    """Count every label in every split, showing zeros."""
    counts = {name: table["label"].value_counts() for name, table in splits.items()}
    return pd.DataFrame(counts).reindex(labels).fillna(0).astype(int)


def leaked_answers(train: pd.DataFrame, other: pd.DataFrame) -> pd.DataFrame:
    """Return rows of `other` whose question and answer text also appear in `train`."""
    return other[answer_key(other).isin(answer_key(train))]


def conflicting_answers(table: pd.DataFrame) -> pd.DataFrame:
    """Return identical answers to the same question that were given different labels."""
    labels = table.groupby(answer_key(table))["label"].transform("nunique")
    return table[labels > 1]


def summarize(splits: dict[str, pd.DataFrame], reference: str = "train") -> pd.DataFrame:
    """One row per split with its size and quality checks. Leakage is measured against `reference`."""
    train = splits[reference]
    rows = {}
    for name, table in splits.items():
        is_train = name == reference
        shared = table["question_id"].isin(train["question_id"])
        rows[name] = {
            "answers": len(table),
            "questions": table["question_id"].nunique(),
            "missing": int((table.isna() | table.eq("")).to_numpy().sum()),
            "repeated answers": int(answer_key(table).duplicated().sum()),
            "questions also in train": "-"
            if is_train
            else table.loc[shared, "question_id"].nunique(),
            "answers also in train": "-" if is_train else len(leaked_answers(train, table)),
        }
    return pd.DataFrame(rows).T
