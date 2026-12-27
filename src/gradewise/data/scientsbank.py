"""Load SciEntsBank with its official splits.

The data comes from the repository of the SemEval-2013 Task 7 organizers. The
download is pinned to one version and checked, so every team member gets the
same file. Nothing is changed in the text of the answers.

Input:  none (downloads about 13 MB the first time, then uses the local copy)
Output: a dictionary of tables: train, validation, test_ua, test_uq, test_ud
"""

import hashlib
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

VERSION = "5157c69f914e8c581045c03e98f96398d40a91b8"
URL = f"https://raw.githubusercontent.com/myrosia/semeval-2013-task7/{VERSION}/semeval-5way.zip"
SHA256 = "57c14e5c260d8cfd774f3fb954985d94bcfa3407029bfe585179650b907dbf9b"
DEFAULT_PATH = Path(__file__).resolve().parents[3] / "data/raw/scientsbank/semeval-5way.zip"

LABELS = [
    "correct",
    "contradictory",
    "partially_correct_incomplete",
    "irrelevant",
    "non_domain",
]
FOLDERS = {
    "train": "train",
    "test_ua": "test-unseen-answers",
    "test_uq": "test-unseen-questions",
    "test_ud": "test-unseen-domains",
}


def download(path: Path = DEFAULT_PATH) -> Path:
    """Download the archive once and confirm it is the expected file."""
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix(".part")
        urllib.request.urlretrieve(URL, partial)
        partial.replace(path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256:
        raise ValueError(f"{path} is damaged or not the expected version. Delete it and try again.")
    return path


def read_split(path: Path, split: str) -> pd.DataFrame:
    """Read one official split. Each XML file holds one question and its answers."""
    folder = f"sciEntsBank/{FOLDERS[split]}/Core/"
    rows = []
    with zipfile.ZipFile(path) as archive:
        names = [n for n in archive.namelist() if n.startswith(folder) and n.endswith(".xml")]
        for name in sorted(names):
            question = ET.fromstring(archive.read(name))
            reference = question.find(".//referenceAnswer")
            for answer in question.iter("studentAnswer"):
                rows.append(
                    {
                        "id": answer.get("id"),
                        "question_id": question.get("id"),
                        "module": question.get("module"),
                        "question": question.findtext("questionText").strip(),
                        "reference_answer": reference.text.strip(),
                        "student_answer": answer.text.strip(),
                        "label": answer.get("accuracy"),
                    }
                )
    return pd.DataFrame(rows)


def split_validation(
    train: pd.DataFrame, folds: int = 7, seed: int = 42
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Hold out about 1/folds of the training data, keeping each question on one side only."""
    splitter = StratifiedGroupKFold(n_splits=folds, shuffle=True, random_state=seed)
    keep, hold = next(splitter.split(train, train["label"], groups=train["question_id"]))
    return train.iloc[keep].reset_index(drop=True), train.iloc[hold].reset_index(drop=True)


def load_scientsbank(path: Path = DEFAULT_PATH) -> dict[str, pd.DataFrame]:
    """Return train, validation and the three official test splits."""
    path = download(path)
    official = {split: read_split(path, split) for split in FOLDERS}
    train, validation = split_validation(official.pop("train"))
    return {"train": train, "validation": validation, **official}
