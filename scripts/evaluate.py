"""Command line script that runs the final evaluation.

Rehearse on validation data:  python scripts/evaluate.py --rehearse
Run the final test:           python scripts/evaluate.py --final

Decided before the test data was opened:

1. The models are fixed: the grader in models/NLI-start, which the website uses, and the baselines
   from steps 4 and 5. All of them learned from the same training answers.
2. The final test runs once. The script stops if its results already exist.
3. Main question: is the grader better than TF-IDF on new questions (test_uq and test_ud)? It is
   confirmed on a table if the grader has the higher Macro-F1 in at least 95% of 2,000 draws.
4. Nothing is changed after the results are known.
"""

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from gradewise.data.asap import DEFAULT_PATH, load_asap, split_asap, to_score
from gradewise.data.checks import normalize
from gradewise.data.scientsbank import load_scientsbank
from gradewise.essay.features import essay_features, essay_vectors
from gradewise.essay.scorer import build_model, kappa, predict_test, score_report
from gradewise.evaluation.errors import add_reading_errors, win_share
from gradewise.evaluation.metrics import accuracy, label_report, macro_f1
from gradewise.pipeline import Grader
from gradewise.schema import LABELS, MIN_MARKED, GradingRequest
from gradewise.short_answer.baseline import train_majority, train_tfidf
from gradewise.short_answer.embeddings import features, load_encoder, train_embeddings

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
GRADER = "DistilBERT, NLI start"
TFIDF = "TF-IDF with reference, SVM"
TABLES = {
    "test_ua": "new answers",
    "test_uq": "new questions",
    "test_ud": "new subjects",
}


def evaluate_answers(tables: dict[str, pd.DataFrame], train: pd.DataFrame, classifier, encoder):
    """Return the predictions of every model for every table."""
    majority = train_majority(train)
    tfidf = train_tfidf(train, "svm", use_reference=True)
    meaning = train_embeddings(features(train, encoder, use_reference=False), train, "svm")
    seen = set(zip(train["question_id"], train["student_answer"].str.lower(), strict=True))
    results = []
    for name, table in tables.items():
        keys = zip(table["question_id"], table["student_answer"].str.lower(), strict=True)
        results.append(
            table.assign(
                **{
                    "table": name,
                    "seen in training": [key in seen for key in keys],
                    "Majority class": majority.predict(table),
                    TFIDF: tfidf.predict(table),
                    "Sentence-BERT, SVM": meaning.predict(
                        features(table, encoder, use_reference=False)
                    ),
                    GRADER: classifier.predict(table),
                }
            )
        )
    return pd.concat(results, ignore_index=True)


def answer_scores(predictions: pd.DataFrame) -> pd.DataFrame:
    """Macro-F1, accuracy and accepted contradictions for every model and table."""
    rows = []
    parts = {name: part for name, part in predictions.groupby("table", sort=False)}
    if "test_ua" in parts:
        fresh = parts["test_ua"]
        parts["test_ua without seen answers"] = fresh[~fresh["seen in training"]]
    for name, part in parts.items():
        wrong = part[part["label"] == "contradictory"]
        for model in ("Majority class", TFIDF, "Sentence-BERT, SVM", GRADER):
            rows.append(
                {
                    "table": name,
                    "model": model,
                    "answers": len(part),
                    "Macro-F1": macro_f1(part["label"], part[model]),
                    "accuracy": accuracy(part["label"], part[model]),
                    "contradictory": len(wrong),
                    "called correct": int((wrong[model] == "correct").sum()),
                }
            )
    return pd.DataFrame(rows)


def compare_models(predictions: pd.DataFrame) -> pd.DataFrame:
    """Answer the main question."""
    rows = []
    for name, part in predictions.groupby("table", sort=False):
        share, low, high = win_share(part, GRADER, TFIDF)
        gain = macro_f1(part["label"], part[GRADER]) - macro_f1(part["label"], part[TFIDF])
        rows.append(
            {
                "table": name,
                "questions": part["question_id"].nunique(),
                "gain": gain,
                "95% from": low,
                "95% to": high,
                "grader wins": share,
                "confirmed": share >= 0.95,
            }
        )
    return pd.DataFrame(rows)


def evaluate_essays(train: pd.DataFrame, test: pd.DataFrame, encoder) -> pd.DataFrame:
    """Kappa on the test essays, for known topics, new topics and the way the website works."""
    raw = pd.read_csv(DEFAULT_PATH, sep="\t", encoding="latin-1").set_index("essay_id")
    form, test_form = essay_features(train["essay"]), essay_features(test["essay"])

    def with_meaning(table, columns):
        vectors = essay_vectors(table["essay"], encoder)
        names = [f"meaning {i}" for i in range(vectors.shape[1])]
        return pd.concat([columns, pd.DataFrame(vectors, columns=names)], axis=1)

    both, test_both = with_meaning(train, form), with_meaning(test, test_form)
    setups = {
        "words only": ("words only", form, test_form),
        "regression, 14 features": ("regression", form, test_form),
        "XGBoost with meaning": ("xgboost", both, test_both),
    }
    reports = []
    for setting in ("known topics", "new topics"):
        for name, (model, columns, test_columns) in setups.items():
            shares = predict_test(
                model, (columns, train), (test_columns, test), setting == "new topics"
            )
            report = score_report(test, shares).reset_index()
            reports.append(report.assign(setting=setting, model=name))

    rows = []
    for topic, part in test.groupby("topic"):
        places = np.flatnonzero(train["topic"] == topic)
        values = []
        for seed in range(20):
            chosen = np.random.default_rng(seed).permutation(places)[:MIN_MARKED]
            model = build_model("regression").fit(form.iloc[chosen], train["share"].iloc[chosen])
            points = to_score(model.predict(test_form.loc[part.index]).clip(0, 1), topic)
            values.append(kappa(part["score"], points))
        rows.append({"topic": topic, "essays": len(part), "kappa": np.mean(values)})
    website = pd.DataFrame(rows).assign(
        setting=f"after {MIN_MARKED} marked essays", model="website"
    )

    people = [
        {
            "topic": topic,
            "essays": len(part),
            "kappa": kappa(*(raw.loc[part["essay_id"], f"rater{i}_domain1"] for i in (1, 2))),
        }
        for topic, part in test.groupby("topic")
    ]
    people = pd.DataFrame(people).assign(setting="two people", model="two people")
    return pd.concat([people, *reports, website], ignore_index=True)


def evaluate_reading(grader: Grader, repeats: int = 10) -> pd.DataFrame:
    """Grade our sample answers again with random character errors, and compare the marks."""
    text = (ROOT / "configs/sample_questions.yaml").read_text(encoding="utf-8")
    requests = [
        {
            "question": question["question"],
            "reference_answer": question["reference_answer"],
            "student_answer": answer["text"],
            "max_marks": question["max_marks"],
            "concepts": tuple(question["concepts"]),
        }
        for question in yaml.safe_load(text)
        for answer in question["answers"]
    ]
    exact = [grader.grade(GradingRequest(**request)) for request in requests]
    rng = np.random.default_rng(0)
    rows = []
    for rate in (0.02, 0.05, 0.10, 0.20):
        for _ in range(repeats):
            for request, before in zip(requests, exact, strict=True):
                changed = add_reading_errors(request["student_answer"], rate, rng)
                after = grader.grade(GradingRequest(**(request | {"student_answer": changed})))
                rows.append(
                    {
                        "character errors": rate,
                        "label changed": after.label != before.label,
                        "change": after.suggested_marks - before.suggested_marks,
                        "maximum": request["max_marks"],
                    }
                )
    table = pd.DataFrame(rows)
    return table.groupby("character errors").apply(
        lambda part: pd.Series(
            {
                "labels changed": part["label changed"].mean(),
                "marks changed": (part["change"] != 0).mean(),
                "average change in marks": part["change"].abs().mean(),
                "marks lost": (part["change"] < 0).mean(),
                "marks gained": (part["change"] > 0).mean(),
            }
        ),
        include_groups=False,
    )


def evaluate_photos(classifier, train: pd.DataFrame) -> pd.DataFrame:
    """Compare the label of the exact text with the label of the text read from our photos.

    Only photos whose sentence belongs to a question in the training data can be used.
    """
    read = pd.read_csv(RESULTS / "12_reading.csv")
    read = read[read["setup"] == "straightened, even light"]
    known = train.assign(key=train["student_answer"].map(normalize)).drop_duplicates("key")
    joined = read.assign(key=read["exact"].map(normalize)).merge(known, on="key")
    exact = classifier.predict(joined.assign(student_answer=joined["exact"]))
    from_photo = classifier.predict(joined.assign(student_answer=joined["read"].fillna("")))
    return joined[["photo", "photos", "exact", "read"]].assign(
        **{"label of exact text": exact, "label of read text": from_photo}
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the final evaluation.")
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--rehearse", action="store_true", help="use validation data, save nothing")
    choice.add_argument("--final", action="store_true", help="use the test data, only once")
    final = parser.parse_args().final
    if final and (RESULTS / "15_answers.csv").exists():
        parser.error("the final test has already been run. Its results are in results/15_*.csv.")

    splits = load_scientsbank()
    essays, test_essays = split_asap(load_asap())
    if final:
        tables = {name: splits[name] for name in TABLES}
    else:
        print("Rehearsal with validation data. The test data stays closed.\n")
        tables = {"validation": splits["validation"]}
        essays, test_essays = split_asap(essays.groupby("topic").head(150).reset_index(drop=True))

    grader, encoder = Grader(), load_encoder()
    print("1 of 3: short answers", flush=True)
    predictions = evaluate_answers(tables, splits["train"], grader.classifier, encoder)
    scores, comparison = answer_scores(predictions), compare_models(predictions)
    print(scores.round(3).to_string(index=False), "\n")
    print(comparison.round(3).to_string(index=False), "\n")
    labels = pd.concat(
        label_report(part["label"], part[GRADER], LABELS).assign(table=name)
        for name, part in predictions.groupby("table", sort=False)
    )

    print("2 of 3: essays. This takes several minutes.", flush=True)
    essay_scores = evaluate_essays(essays, test_essays, encoder)
    averages = essay_scores.groupby(["setting", "model"], sort=False)["kappa"].agg(["mean", "min"])
    print(averages.round(3).to_string(), "\n")

    print("3 of 3: reading errors", flush=True)
    start = time.time()
    reading = evaluate_reading(grader, repeats=10 if final else 1)
    print(reading.round(3).to_string(), "\n")
    photos = evaluate_photos(grader.classifier, splits["train"])
    print(photos.to_string(index=False), "\n")
    print(f"Time for this part: {time.time() - start:.0f} seconds")

    if not final:
        print("\nThe rehearsal worked. Nothing was saved.")
        return
    predictions.drop(columns=["module"]).to_csv(RESULTS / "15_predictions.csv", index=False)
    comparison.round(4).to_csv(RESULTS / "15_comparison.csv", index=False)
    labels.round(4).to_csv(RESULTS / "15_labels.csv", index_label="label")
    essay_scores.round(4).to_csv(RESULTS / "15_essays.csv", index=False)
    reading.round(4).to_csv(RESULTS / "15_reading.csv")
    photos.to_csv(RESULTS / "15_photos.csv", index=False)
    scores.round(4).to_csv(RESULTS / "15_answers.csv", index=False)
    print("\nThe final results are saved in results/15_*.csv.")


if __name__ == "__main__":
    main()
