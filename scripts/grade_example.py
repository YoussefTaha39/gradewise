"""Command line script that grades one new answer.

List the questions:       python scripts/grade_example.py --list
Grade your own answer:    python scripts/grade_example.py --question melting --answer "It melts."
Grade all sample answers: python scripts/grade_example.py --samples
"""

import argparse
from pathlib import Path

import pandas as pd
import yaml

from gradewise.pipeline import Grader
from gradewise.schema import GradingRequest, GradingResult

ROOT = Path(__file__).resolve().parents[1]


def load_questions() -> dict[str, dict]:
    """Read the sample questions, by id."""
    text = (ROOT / "configs/sample_questions.yaml").read_text(encoding="utf-8")
    return {question["id"]: question for question in yaml.safe_load(text)}


def build_request(question: dict, answer: str) -> GradingRequest:
    """Join a question with one answer."""
    return GradingRequest(
        question=question["question"],
        reference_answer=question["reference_answer"],
        student_answer=answer,
        max_marks=question["max_marks"],
        concepts=tuple(question["concepts"]),
    )


def show(request: GradingRequest, result: GradingResult) -> None:
    """Print the full result of one answer."""
    print("Question: ", request.question)
    print("Reference:", request.reference_answer)
    print("Student:  ", request.student_answer or "(blank)")
    print()
    print("Label:    ", result.label)
    print(f"Marks:     {result.suggested_marks:g} of {result.max_marks:g} (suggested)")
    print("Covered:  ", "; ".join(result.covered_concepts) or "-")
    print("Missing:  ", "; ".join(result.missing_concepts) or "-")
    print("Feedback: ", result.feedback)
    if result.warning:
        print("Check:    ", result.warning)


def grade_samples(grader: Grader, questions: dict[str, dict]) -> None:
    """Grade every sample answer and compare with what a person expects."""
    rows = []
    for question in questions.values():
        names = [concept.split("|")[0].strip() for concept in question["concepts"]]
        for sample in question["answers"]:
            result = grader.grade(build_request(question, sample["text"]))
            expected = {names[number - 1] for number in sample["covers"]}
            right = sum((name in result.covered_concepts) == (name in expected) for name in names)
            rows.append(
                {
                    "set": question.get("set", 1),
                    "question": question["id"],
                    "answer": sample["text"],
                    "expected label": sample["label"],
                    "label": result.label,
                    "marks": f"{result.suggested_marks:g} of {result.max_marks:g}",
                    "expected concepts": len(expected),
                    "found concepts": len(result.covered_concepts),
                    "concepts right": right,
                    "concepts checked": len(names),
                    "warning": result.warning,
                    "feedback": result.feedback,
                }
            )
    table = pd.DataFrame(rows)
    table.to_csv(ROOT / "results/07_samples.csv", index=False)
    print(
        table.drop(columns=["warning", "feedback", "concepts right", "concepts checked"]).to_string(
            index=False, max_colwidth=60
        )
    )
    for number, part in table.groupby("set"):
        same = (part["label"] == part["expected label"]).sum()
        right, checked = part["concepts right"].sum(), part["concepts checked"].sum()
        print(f"\nSet {number}")
        print(f"Labels as expected:   {same} of {len(part)}")
        print(f"Concepts as expected: {right} of {checked}")
        print(f"Warnings:             {(part['warning'] != '').sum()}")
    print("Saved in results/07_samples.csv")


def main() -> None:
    questions = load_questions()
    parser = argparse.ArgumentParser(description="Grade a short answer.")
    parser.add_argument("--list", action="store_true", help="show the questions")
    parser.add_argument("--samples", action="store_true", help="grade all sample answers")
    parser.add_argument("--question", choices=questions, help="id of the question")
    parser.add_argument("--answer", help="the student's answer")
    options = parser.parse_args()

    if options.list:
        for name, question in questions.items():
            print(f"{name}: {question['question']} ({question['max_marks']} marks)")
    elif options.samples:
        grade_samples(Grader(), questions)
    elif options.question and options.answer is not None:
        request = build_request(questions[options.question], options.answer)
        show(request, Grader().grade(request))
    else:
        parser.error("use --list, --samples, or --question with --answer")


if __name__ == "__main__":
    main()
