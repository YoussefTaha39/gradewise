"""Grade the 150 test answers of configs/ai_exams.yaml with the real model.

Shows how the grader works on a subject that is not in its training data.
Run: python scripts/check_ai_exams.py
"""

from pathlib import Path

import pandas as pd
import yaml

from gradewise.pipeline import Grader
from gradewise.schema import GradingRequest

ROOT = Path(__file__).resolve().parents[1]
KINDS = {"good": 1.0, "half": 0.5, "wrong": 0.0}  # the share of the marks a person would give


def main() -> None:
    exams = yaml.safe_load((ROOT / "configs/ai_exams.yaml").read_text(encoding="utf-8"))
    grader, rows = Grader(), []
    for exam in exams:
        for number, question in enumerate(exam["questions"], start=1):
            for (kind, share), answer in zip(KINDS.items(), question["answers"], strict=True):
                result = grader.grade(
                    GradingRequest(
                        question=question["question"],
                        reference_answer=question["reference_answer"],
                        student_answer=answer["text"],
                        max_marks=question["max_marks"],
                        concepts=tuple(question["concepts"]),
                    )
                )
                rows.append(
                    {
                        "exam": exam["title"],
                        "number": number,
                        "kind": kind,
                        "answer": answer["text"],
                        "expected label": answer["label"],
                        "label": result.label,
                        "expected marks": share * question["max_marks"],
                        "marks": result.suggested_marks,
                        "warning": result.warning,
                    }
                )
    table = pd.DataFrame(rows)
    table.to_csv(ROOT / "results/16_ai_exams.csv", index=False)

    difference = (table["marks"] - table["expected marks"]).abs()
    wrong = table[(table["kind"] == "wrong") & (table["marks"] > 0)]
    print(table.pivot_table(index="exam", columns="kind", values="marks", aggfunc="sum"))
    print(f"\nLabels as expected:       {(table['label'] == table['expected label']).sum()} of 150")
    print(f"Marks exactly as expected: {(difference == 0).sum()} of 150")
    print(f"Marks within half a mark:  {(difference <= 0.5).sum()} of 150")
    print(f"Wrong answers with marks:  {len(wrong)} of 50, {(wrong['warning'] != '').sum()} warned")
    print("Saved in results/16_ai_exams.csv")


if __name__ == "__main__":
    main()
