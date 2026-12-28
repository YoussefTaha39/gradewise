"""DistilBERT encoder that reads both answers together.

Input:  a table with question, reference_answer and student_answer
Output: one of the five labels for each row, with a probability for every label

The two texts are joined into one input, so attention can link words across them:
[CLS] reference answer [SEP] student answer [SEP]
"""

import json
import random
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    get_linear_schedule_with_warmup,
)

from gradewise.config import load_settings
from gradewise.evaluation.metrics import macro_f1
from gradewise.preprocessing.text import clean_text
from gradewise.schema import LABELS

DEFAULT_PATH = Path(__file__).resolve().parents[3] / "models/NLI-start"


def pick_device() -> str:
    """Use the NVIDIA card when PyTorch can see it."""
    return "cuda" if torch.cuda.is_available() else "cpu"


def set_seed(seed: int) -> None:
    """Make the random choices repeatable."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def text_pairs(table: pd.DataFrame, use_question: bool) -> tuple[list[str], list[str]]:
    """Return the first and second text of every input."""
    first = table["reference_answer"].map(clean_text)
    if use_question:
        first = table["question"].map(clean_text) + " " + first
    return first.tolist(), table["student_answer"].map(clean_text).tolist()


def label_weights(labels: pd.Series) -> torch.Tensor:
    """Give rare labels more weight: all answers / (number of labels * answers with this label).

    This is the formula behind class_weight="balanced" in the TF-IDF baseline.
    """
    counts = labels.value_counts()
    weights = len(labels) / (len(counts) * counts)
    return torch.tensor([weights.get(label, 0.0) for label in LABELS], dtype=torch.float)


class AnswerClassifier:
    """A Transformer with one output per label."""

    def __init__(self, model, tokenizer, use_question: bool = False, max_length: int = 256):
        self.device = pick_device()
        self.model = model.to(self.device)
        self.tokenizer = tokenizer
        self.use_question = use_question
        self.max_length = max_length

    @classmethod
    def pretrained(
        cls, settings: dict, use_question: bool = False, start_from: str = "model"
    ) -> "AnswerClassifier":
        """Start from a published model, with a new untrained output layer."""
        model = AutoModelForSequenceClassification.from_pretrained(
            settings[start_from],
            num_labels=len(LABELS),
            id2label=dict(enumerate(LABELS)),
            label2id={label: i for i, label in enumerate(LABELS)},
            ignore_mismatched_sizes=True,  # the NLI model has 3 labels, we need 5
        )
        tokenizer = AutoTokenizer.from_pretrained(settings[start_from])
        return cls(model, tokenizer, use_question, settings["max_length"])

    @classmethod
    def load(cls, path: Path = DEFAULT_PATH) -> "AnswerClassifier":
        """Load a model trained by scripts/train_encoder.py."""
        path = Path(path)
        if not (path / "input.json").exists():
            raise FileNotFoundError(
                f"No model in {path}. Create it with: python scripts/train_encoder.py --grader"
            )
        options = json.loads((path / "input.json").read_text(encoding="utf-8"))
        model = AutoModelForSequenceClassification.from_pretrained(path)
        return cls(model, AutoTokenizer.from_pretrained(path), **options)

    def save(self, path: Path = DEFAULT_PATH) -> None:
        """Save the model and how its input is built."""
        path = Path(path)
        self.model.save_pretrained(path)
        self.tokenizer.save_pretrained(path)
        options = {"use_question": self.use_question, "max_length": self.max_length}
        (path / "input.json").write_text(json.dumps(options), encoding="utf-8")

    def encode(self, table: pd.DataFrame):
        """Turn the texts into token IDs. If they are too long, only the first text is cut."""
        first, second = text_pairs(table, self.use_question)
        return self.tokenizer(
            first,
            second,
            truncation="only_first",
            max_length=self.max_length,
            padding=True,
            return_tensors="pt",
        ).to(self.device)

    def probabilities(self, table: pd.DataFrame, batch_size: int = 64) -> pd.DataFrame:
        """Return one column per label. Every row adds up to 1."""
        self.model.eval()
        parts = []
        for start in range(0, len(table), batch_size):
            with torch.no_grad():
                logits = self.model(**self.encode(table.iloc[start : start + batch_size])).logits
            parts.append(logits.float().softmax(dim=-1).cpu().numpy())
        return pd.DataFrame(np.concatenate(parts), columns=LABELS, index=table.index)

    def predict(self, table: pd.DataFrame) -> np.ndarray:
        """Return the most likely label for every row."""
        return self.probabilities(table).idxmax(axis=1).to_numpy()


def train(
    classifier: AnswerClassifier,
    data: pd.DataFrame,
    validation: pd.DataFrame,
    settings: dict,
    seed: int,
    balanced: bool = False,
) -> pd.DataFrame:
    """Fine-tune the classifier and return the loss and score after every epoch.

    The number of epochs is fixed in advance. Validation scores are only recorded, not used to
    pick the best epoch, because that would make the final score look better than it is.

    With `balanced`, mistakes on rare labels cost more. See label_weights.
    """
    size, epochs = settings["batch_size"], settings["epochs"]
    model, device = classifier.model, classifier.device
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=settings["learning_rate"], weight_decay=settings["weight_decay"]
    )
    steps = epochs * -(-len(data) // size)
    schedule = get_linear_schedule_with_warmup(optimizer, steps // 10, steps)
    scaler = torch.amp.GradScaler(device, enabled=device == "cuda")
    targets = torch.tensor([LABELS.index(label) for label in data["label"]])
    weights = label_weights(data["label"]).to(device) if balanced else None
    shuffle = np.random.default_rng(seed)
    history = []

    for epoch in range(1, epochs + 1):
        model.train()
        order, total = shuffle.permutation(len(data)), 0.0
        for start in range(0, len(data), size):
            rows = order[start : start + size]
            with torch.autocast(device, enabled=device == "cuda"):  # smaller numbers, less memory
                logits = model(**classifier.encode(data.iloc[rows])).logits
                loss = torch.nn.functional.cross_entropy(
                    logits, targets[rows].to(device), weight=weights
                )
            optimizer.zero_grad()
            scaler.scale(loss).backward()  # how should every weight change?
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(optimizer)  # change the weights a little
            scaler.update()
            schedule.step()
            total += loss.item() * len(rows)
        score = macro_f1(validation["label"], classifier.predict(validation))
        history.append({"epoch": epoch, "loss": total / len(data), "validation Macro-F1": score})
        print(f"  epoch {epoch}: loss {total / len(data):.3f}, validation Macro-F1 {score:.3f}")
    return pd.DataFrame(history)


def train_new(
    data: pd.DataFrame,
    validation: pd.DataFrame,
    use_question: bool = False,
    balanced: bool = False,
    start_from: str = "model",
    seed: int = 42,
) -> tuple[AnswerClassifier, pd.DataFrame]:
    """Start from a published model and fine-tune it with the settings in configs/models.yaml."""
    settings = load_settings("encoder_classifier")
    set_seed(seed)
    classifier = AnswerClassifier.pretrained(settings, use_question, start_from)
    return classifier, train(classifier, data, validation, settings, seed, balanced)
