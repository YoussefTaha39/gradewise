"""Command line script that fine-tunes DistilBERT.

It trains four setups, three times each with different random seeds. It saves the scores and
predictions in results/, and three models in models/ (not in Git). If it stops, run it again: runs
already saved in results/ are skipped. To start over, delete the results/06_*.csv files.

The finished runs are in the repository, so a fresh copy would skip all of them. To create only the
model that grades answers, use --grader. It does not change anything in results/.

Grading model:   python scripts/train_encoder.py --grader
Full experiment: python scripts/train_encoder.py
Short test:      python scripts/train_encoder.py --quick
"""

import argparse
import gc
import time
from pathlib import Path

import pandas as pd
import torch

from gradewise.data.scientsbank import load_scientsbank
from gradewise.evaluation.metrics import accuracy, macro_f1
from gradewise.short_answer import encoder

ROOT = Path(__file__).resolve().parents[1]
SEEDS = (42, 43, 44)
VARIANTS = {
    "without question": {},
    "with question": {"use_question": True},
    "balanced labels": {"balanced": True},
    "NLI start": {"start_from": "nli_model"},
}
SAVED = ("without question", "balanced labels", "NLI start")
GRADER = "NLI start"  # chosen in step 6, with the first seed


def train_grader(data: pd.DataFrame, validation: pd.DataFrame) -> None:
    """Train and save only the model that the website uses."""
    classifier, _ = encoder.train_new(data, validation, seed=SEEDS[0], **VARIANTS[GRADER])
    classifier.save(encoder.DEFAULT_PATH)
    score = macro_f1(validation["label"], classifier.predict(validation))
    print(f"Macro-F1 on validation: {score:.3f}. Ours was 0.395, small differences are normal.")
    print(f"Saved in {encoder.DEFAULT_PATH}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Fine-tune DistilBERT on the training answers.")
    parser.add_argument("--quick", action="store_true", help="short test that saves nothing")
    parser.add_argument("--grader", action="store_true", help="train only the grading model")
    options = parser.parse_args()
    if options.grader and (encoder.DEFAULT_PATH / "input.json").exists():
        parser.error(f"{encoder.DEFAULT_PATH} already exists. Rename it first to train a new one.")
    quick = options.quick

    device = encoder.pick_device()
    print("Training on", torch.cuda.get_device_name() if device == "cuda" else "the processor")
    if device == "cpu" and not quick:
        print("Warning: no NVIDIA card found. One model takes about 40 minutes, all of them hours.")

    splits = load_scientsbank()
    data, validation = splits["train"], splits["validation"]
    if options.grader:
        train_grader(data, validation)
        return
    if quick:
        data, validation = data.sample(64, random_state=0), validation.sample(64, random_state=0)

    scores, epochs = [], []
    predictions = validation[["id", "label"]].reset_index(drop=True)
    if not quick and (ROOT / "results/06_runs.csv").exists():
        scores = pd.read_csv(ROOT / "results/06_runs.csv").to_dict("records")
        epochs = [pd.read_csv(ROOT / "results/06_epochs.csv")]
        predictions = pd.read_csv(ROOT / "results/06_predictions.csv")
        print(f"{len(scores)} finished runs found. They will be skipped.")
    done = {(row["variant"], row["seed"]) for row in scores}

    for name, settings in VARIANTS.items():
        for seed in SEEDS[:1] if quick else SEEDS:
            if (name, seed) in done:
                continue
            print(f"DistilBERT {name}, seed {seed}", flush=True)
            start = time.time()
            classifier, history = encoder.train_new(data, validation, seed=seed, **settings)
            predicted = classifier.predict(validation)
            minutes = (time.time() - start) / 60
            print(f"  finished in {minutes:.1f} minutes")
            predictions[f"{name}, seed {seed}"] = predicted
            epochs.append(history.assign(variant=name, seed=seed))
            scores.append(
                {
                    "variant": name,
                    "seed": seed,
                    "Macro-F1": macro_f1(validation["label"], predicted),
                    "Accuracy": accuracy(validation["label"], predicted),
                    "minutes": minutes,
                }
            )
            if not quick:
                # Saved after every run, so an interruption does not lose finished work.
                pd.DataFrame(scores).round(3).to_csv(ROOT / "results/06_runs.csv", index=False)
                pd.concat(epochs).round(3).to_csv(ROOT / "results/06_epochs.csv", index=False)
                predictions.to_csv(ROOT / "results/06_predictions.csv", index=False)
                if seed == SEEDS[0] and name in SAVED:
                    classifier.save(ROOT / "models" / name.replace(" ", "-"))
            del classifier
            gc.collect()
            torch.cuda.empty_cache()

    print(pd.DataFrame(scores).round(3).to_string(index=False))
    print("Quick test passed. Nothing was saved." if quick else "Saved in results/ and models/.")
    if not quick and not (encoder.DEFAULT_PATH / "input.json").exists():
        print("The grading model is missing. Create it with: train_encoder.py --grader")


if __name__ == "__main__":
    main()
