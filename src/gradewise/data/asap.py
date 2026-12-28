"""Load ASAP-AES: school essays on eight topics, scored by people.

Input:  data/raw/asap-aes/training_set_rel3.tsv, downloaded from Kaggle by hand
Output: one table with essay_id, topic, essay, score and share

Every topic has its own scale, such as 2 to 12 or 0 to 60. "share" is the score on a scale from
0 to 1, so that all topics can be compared and used together.
"""

import re
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

DEFAULT_PATH = Path(__file__).resolve().parents[3] / "data/raw/asap-aes/training_set_rel3.tsv"

# Lowest and highest possible score of each topic, from the competition's description.
SCALES = {
    1: (2, 12),
    2: (1, 6),
    3: (0, 3),
    4: (0, 3),
    5: (0, 4),
    6: (0, 4),
    7: (0, 30),
    8: (0, 60),
}
HIDDEN_NAME = re.compile(r"@[A-Z]+\d*")  # names were replaced, for example by @PERSON1


def to_share(score, topic: int):
    """Turn a score into a number from 0 to 1."""
    low, high = SCALES[topic]
    return (score - low) / (high - low)


def to_score(share, topic: int):
    """Turn a number from 0 to 1 back into a whole score of this topic."""
    low, high = SCALES[topic]
    return (pd.Series(share).clip(0, 1) * (high - low) + low).round().astype(int).to_numpy()


def load_asap(path: Path = DEFAULT_PATH) -> pd.DataFrame:
    """Read the essays and keep each different text once."""
    if not Path(path).exists():
        raise FileNotFoundError(
            f"{path} is missing. Accept the rules at https://www.kaggle.com/c/asap-aes "
            "and put training_set_rel3.tsv there."
        )
    raw = pd.read_csv(path, sep="\t", encoding="latin-1")
    table = raw[["essay_id", "essay_set", "essay", "domain1_score"]].dropna()
    table.columns = ["essay_id", "topic", "essay", "score"]
    table["essay"] = table["essay"].str.replace(HIDDEN_NAME, "Name", regex=True).str.strip()
    table = table.drop_duplicates("essay").reset_index(drop=True)
    table["score"] = table["score"].astype(int)
    table["share"] = [to_share(s, t) for s, t in zip(table["score"], table["topic"], strict=True)]
    return table


def split_asap(table: pd.DataFrame, seed: int = 42) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Keep 20% of every topic for the final test in step 15."""
    train, test = train_test_split(table, test_size=0.2, stratify=table["topic"], random_state=seed)
    return train.reset_index(drop=True), test.reset_index(drop=True)
