# Data

Datasets are **not stored in this repository**. `.gitignore` excludes everything in this folder except this file, so downloaded data cannot be committed by accident.

Nothing has been downloaded or processed yet. This page records where each dataset comes from and what to check first.

## Sources

| Dataset | Used for | Size | Access and license |
|---|---|---|---|
| [SciEntsBank](https://huggingface.co/datasets/nkazi/SciEntsBank) | Short-answer grading | 10,804 answers to 197 science questions in 15 domains | Hugging Face, listed as CC BY 4.0 |
| [ASAP-AES](https://www.kaggle.com/c/asap-aes) | Essay scoring | 12,978 training essays across 8 prompts, grades 7 to 10 | Kaggle account needed; competition rules apply |
| [PERSUADE 2.0](https://github.com/scrosseye/persuade_corpus_2.0) (optional) | Extra essay analysis | Over 25,000 essays, 15 prompts, grades 6 to 12 | Repository lists CC BY 4.0 |

Read each license or set of rules at its source before using or sharing the data.

## Handwritten answer photos

The datasets above contain text only, so the team will create its own photo test set. Store it in `data/raw/handwriting/`, which Git ignores.

- [ ] Choose answers from SciEntsBank, covering every label
- [ ] Have several people copy them by hand
- [ ] Photograph them with different phones and lighting
- [ ] Save the exact text beside each photo
- [ ] Get each writer's permission and leave names off the paper

The [IAM Handwriting Database](https://fki.tic.heia-fr.ch/databases/iam-handwriting-database) is an optional extra source, free for non-commercial research after registration. TrOCR's handwriting model was fine-tuned on it, so good results there do not prove it works on phone photos.

## SciEntsBank

```python
from datasets import load_dataset

dataset = load_dataset("nkazi/SciEntsBank")
```

| Split | Rows | What it tests |
|---|---|---|
| `train` | 4,969 | Training |
| `test_ua` | 540 | New answers to questions seen in training |
| `test_uq` | 733 | Questions not seen in training |
| `test_ud` | 4,562 | Science domains not seen in training |

Each row has a question, a reference answer, a student answer and one of five labels: `correct`, `contradictory`, `partially_correct_incomplete`, `irrelevant`, `non_domain`.

## ASAP-AES

1. Sign in to Kaggle and accept the competition rules.
2. Download the training file from the competition's data page.
3. Save it in `data/raw/asap-aes/`.

Each prompt has its own score range, so raw scores cannot be compared across prompts.

## Checks before any modeling

- [ ] Confirm the license or rules of each dataset
- [ ] Record columns, types and missing values
- [ ] Count exact and near-duplicate answers within and across splits
- [ ] Plot label counts (SciEntsBank) and score distributions per prompt (ASAP-AES)
- [ ] Record the size of the rarest class
- [ ] Keep the official test splits untouched until final evaluation
