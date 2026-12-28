# Data

Datasets are **not stored in this repository**. `.gitignore` excludes everything in this folder except this file, so downloaded data cannot be committed by accident.

SciEntsBank has been loaded and checked in [step 1](../docs/steps/step-01.md), and ASAP-AES in [step 14](../docs/steps/step-14.md). PERSUADE has not been used.

## Sources

| Dataset | Used for | Size | Access and license |
|---|---|---|---|
| [SciEntsBank](https://github.com/myrosia/semeval-2013-task7) | Short-answer grading | 10,804 answers to 196 science questions | Organizers' repository, Creative Commons Attribution-ShareAlike |
| [ASAP-AES](https://www.kaggle.com/c/asap-aes) | Essay scoring | 12,976 training essays across 8 prompts, grades 7 to 10 | Kaggle account needed; competition rules apply |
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

The loader downloads the file the first time and saves it in `data/raw/scientsbank/`:

```python
from gradewise.data.scientsbank import load_scientsbank

splits = load_scientsbank()
```

| Table | Rows | What it tests |
|---|---|---|
| `train` | 4,288 | Training |
| `validation` | 681 | Choosing models; questions not used in `train` |
| `test_ua` | 540 | New answers to questions from the official training set |
| `test_uq` | 733 | New questions |
| `test_ud` | 4,562 | New science topics |

Each row has a question, a reference answer, a student answer and one of five labels: `correct`, `contradictory`, `partially_correct_incomplete`, `irrelevant`, `non_domain`.

A [copy on Hugging Face](https://huggingface.co/datasets/nkazi/SciEntsBank) has the same split sizes but lists its license as CC BY 4.0. We follow the organizers' license.

## ASAP-AES

1. Sign in to Kaggle and accept the competition rules.
2. Download the training file from the competition's data page.
3. Save it in `data/raw/asap-aes/`.

Each prompt has its own score range, so raw scores cannot be compared across prompts.

## Checks before any modeling

| Check | SciEntsBank | ASAP-AES |
|---|---|---|
| License or rules confirmed | Done | Step 14 |
| Missing values | Done, none | Step 14 |
| Repeated answers and leakage | Done | Step 14 |
| Label or score distribution | Done | Step 14 |
| Rarest class | Done, `non_domain` | Not applicable |

Keep the official test tables untouched until the final evaluation.
