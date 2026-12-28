"""Command line script that tests the likely cause of one error from the final evaluation.

Run:  python scripts/check_reference.py

The grader failed most on question WA_20b ("Describe 2 ways Ron can make the water move"). The
reference answer is very short: "Expand the drop. Tilt the notebook." Most students wrote "add more
water" or "make the slope steeper", which are correct.

If the short reference is the cause, the same model should be right more often with a clearer
reference. The model itself is not changed. This was done after the final test and does not change
its results.
"""

from pathlib import Path

import pandas as pd

from gradewise.data.scientsbank import load_scientsbank
from gradewise.evaluation.metrics import accuracy
from gradewise.short_answer.encoder import AnswerClassifier

ROOT = Path(__file__).resolve().parents[1]
QUESTION = "WA_20b"
REFERENCES = {
    "original": "Expand the drop. Tilt the notebook.",
    "clearer, written by us": (
        "Ron can add more water to make the drop bigger and heavier. "
        "Ron can tilt the notebook more to make the slope steeper."
    ),
}


def main() -> None:
    tables = load_scientsbank()
    table = pd.concat([tables[name] for name in ("test_ua", "test_uq", "test_ud")])
    table = table[table["question_id"] == QUESTION].reset_index(drop=True)
    classifier = AnswerClassifier.load()
    correct = table["label"] == "correct"
    rows = []
    for name, reference in REFERENCES.items():
        predicted = classifier.predict(table.assign(reference_answer=reference))
        rows.append(
            {
                "reference": name,
                "answers": len(table),
                "all labels right": accuracy(table["label"], predicted),
                "correct answers recognized": (predicted[correct] == "correct").mean(),
                "other answers called correct": (predicted[~correct] == "correct").mean(),
            }
        )
    result = pd.DataFrame(rows)
    result.round(4).to_csv(ROOT / "results/15_reference.csv", index=False)
    print(result.round(2).to_string(index=False))
    print("Saved in results/15_reference.csv")


if __name__ == "__main__":
    main()
