"""Tests for the DistilBERT classifier, with a tiny untrained model instead of the real one."""

import pandas as pd
import pytest
from transformers import (
    BertTokenizer,
    DistilBertConfig,
    DistilBertForSequenceClassification,
)

from gradewise.schema import LABELS
from gradewise.short_answer import encoder

WORDS = [
    "[PAD]",
    "[UNK]",
    "[CLS]",
    "[SEP]",
    "[MASK]",
    "why",
    "does",
    "ice",
    "melt",
    "it",
    "not",
    "cold",
    "hot",
    "dogs",
    "bark",
]
SETTINGS = {"batch_size": 8, "epochs": 60, "learning_rate": 0.003, "weight_decay": 0.0}


@pytest.fixture
def tiny(tmp_path, monkeypatch):
    monkeypatch.setattr(encoder, "pick_device", lambda: "cpu")  # same result on every computer
    (tmp_path / "vocab.txt").write_text("\n".join(WORDS), encoding="utf-8")
    config = DistilBertConfig(
        vocab_size=len(WORDS),
        dim=32,
        hidden_dim=64,
        n_heads=2,
        n_layers=1,
        num_labels=len(LABELS),
        dropout=0.0,
        attention_dropout=0.0,
        seq_classif_dropout=0.0,  # keeps the tests repeatable
    )
    encoder.set_seed(0)
    model = DistilBertForSequenceClassification(config)
    return encoder.AnswerClassifier(model, BertTokenizer(str(tmp_path / "vocab.txt")))


def table():
    rows = [("it does melt", "correct"), ("it does not melt", "contradictory")] * 8
    data = pd.DataFrame(rows, columns=["student_answer", "label"])
    return data.assign(question="why does ice melt", reference_answer="hot ice does melt")


def test_input_holds_both_answers_in_order(tiny):
    tokens = tiny.tokenizer.convert_ids_to_tokens(tiny.encode(table().iloc[[1]])["input_ids"][0])
    assert " ".join(tokens) == "[CLS] hot ice does melt [SEP] it does not melt [SEP]"


def test_long_input_never_cuts_the_student(tiny):
    tiny.max_length = 9
    tokens = tiny.tokenizer.convert_ids_to_tokens(tiny.encode(table().iloc[[1]])["input_ids"][0])
    assert " ".join(tokens).endswith("[SEP] it does not melt [SEP]")


def test_question_is_added_only_when_asked():
    assert encoder.text_pairs(table(), False)[0][0] == "hot ice does melt"
    assert encoder.text_pairs(table(), True)[0][0] == "why does ice melt hot ice does melt"


def test_probabilities_add_up_to_one(tiny):
    assert tiny.probabilities(table()).sum(axis=1).to_numpy() == pytest.approx(1, abs=1e-4)


def test_training_learns_to_notice_not_and_can_be_saved(tiny, tmp_path):
    data = table()
    history = encoder.train(tiny, data, data, SETTINGS, seed=0)
    assert history["loss"].iloc[-1] < history["loss"].iloc[0]
    assert (tiny.predict(data) == data["label"]).all()
    tiny.save(tmp_path / "saved")
    again = encoder.AnswerClassifier.load(tmp_path / "saved")
    assert (again.predict(data) == data["label"]).all()


def test_rare_labels_get_more_weight():
    labels = pd.Series(["correct"] * 7 + ["contradictory"])
    weights = dict(zip(LABELS, encoder.label_weights(labels).tolist(), strict=True))
    assert weights["correct"] == pytest.approx(8 / (2 * 7))
    assert weights["contradictory"] == pytest.approx(8 / (2 * 1))
    assert weights["non_domain"] == 0


def test_balanced_training_runs(tiny):
    history = encoder.train(tiny, table(), table(), SETTINGS, seed=0, balanced=True)
    assert history["loss"].iloc[-1] < history["loss"].iloc[0]


def test_starting_from_a_model_with_three_labels_gives_five(tiny, tmp_path):
    config = tiny.model.config
    three = DistilBertForSequenceClassification(
        DistilBertConfig(
            **config.to_dict()
            | {"id2label": {0: "a", 1: "b", 2: "c"}, "label2id": {"a": 0, "b": 1, "c": 2}}
        )
    )
    three.save_pretrained(tmp_path / "nli")
    tiny.tokenizer.save_pretrained(tmp_path / "nli")
    settings = {"nli_model": str(tmp_path / "nli"), "max_length": 64}
    new = encoder.AnswerClassifier.pretrained(settings, start_from="nli_model")
    assert three.config.num_labels == 3
    assert new.probabilities(table()).columns.tolist() == LABELS


def test_missing_model_is_explained(tmp_path):
    with pytest.raises(FileNotFoundError, match="train_encoder"):
        encoder.AnswerClassifier.load(tmp_path)
