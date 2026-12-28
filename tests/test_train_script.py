"""The training script on a fresh copy, where the finished runs exist but the model does not."""

import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def script(monkeypatch, tmp_path):
    spec = importlib.util.spec_from_file_location("train", ROOT / "scripts/train_encoder.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.trained, module.saved = [], []

    class StandIn:
        def predict(self, table):
            return table["label"].to_numpy()

        def save(self, path):
            module.saved.append(path)

    def train_new(data, validation, **options):
        module.trained.append(options)
        return StandIn(), None

    table = pd.DataFrame({"id": ["1", "2"], "label": ["correct", "contradictory"]})
    monkeypatch.setattr(module, "load_scientsbank", lambda: {"train": table, "validation": table})
    monkeypatch.setattr(module.encoder, "train_new", train_new)
    monkeypatch.setattr(module.encoder, "DEFAULT_PATH", tmp_path / "NLI-start")
    return module


def test_grader_option_creates_the_model_that_the_website_loads(script, monkeypatch):
    before = (ROOT / "results/06_runs.csv").read_bytes()
    monkeypatch.setattr(sys, "argv", ["train_encoder.py", "--grader"])
    script.main()
    assert script.trained == [{"seed": 42, "start_from": "nli_model"}]
    assert script.saved == [script.encoder.DEFAULT_PATH]
    assert (ROOT / "results/06_runs.csv").read_bytes() == before


def test_a_fresh_copy_is_told_how_to_create_the_missing_model(
    script, monkeypatch, tmp_path, capsys
):
    results = tmp_path / "results"
    results.mkdir()
    for name in ("06_runs.csv", "06_epochs.csv", "06_predictions.csv"):
        (results / name).write_bytes((ROOT / "results" / name).read_bytes())
    monkeypatch.setattr(script, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["train_encoder.py"])
    script.main()
    assert script.trained == []
    assert "--grader" in capsys.readouterr().out


def test_grader_option_never_replaces_the_tested_model(script, monkeypatch):
    script.encoder.DEFAULT_PATH.mkdir()
    (script.encoder.DEFAULT_PATH / "input.json").write_text("{}")
    monkeypatch.setattr(sys, "argv", ["train_encoder.py", "--grader"])
    with pytest.raises(SystemExit):
        script.main()
    assert script.trained == []
