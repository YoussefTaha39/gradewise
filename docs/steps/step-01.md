# Step 1: Explore the data

**Result:** the short-answer data loads with one function, has been checked, and is ready for step 2.

## What we did

1. Downloaded SciEntsBank from the task organizers' repository.
2. Turned its XML files into tables, one row per student answer.
3. Took a validation table out of the training data.
4. Checked labels, repeats and leakage between tables.
5. Ran everything in a notebook and wrote tests.

| File | What it does |
|---|---|
| `src/gradewise/data/scientsbank.py` | Downloads, reads and splits the data |
| `src/gradewise/data/checks.py` | Counts labels and finds repeats and leakage |
| `notebooks/01_data_exploration.ipynb` | Shows real examples, the chart and all checks |
| `tests/test_data.py` | 7 tests, including one on the real data |

## What one row looks like

| Column | Example |
|---|---|
| `question` | Carrie wanted to find out which was harder, a penny or a nickel, so she did a scratch test. How would this tell her which is harder? |
| `reference_answer` | The harder coin will scratch the other. |
| `student_answer` | If just the penny could scratch and the nickel could not the penny is harder. |
| `label` | `correct` |

The student is right but shares few words with the reference. This is why matching keywords is not enough.

## The tables

| Table | Answers | Questions | Used for |
|---|---|---|---|
| `train` | 4,288 | 118 | Teaching the model |
| `validation` | 681 | 17 | Choosing between models and settings |
| `test_ua` | 540 | 135 | Final test: new answers to questions seen in training |
| `test_uq` | 733 | 15 | Final test: new questions |
| `test_ud` | 4,562 | 46 | Final test: new questions from new science topics |

`train` and `validation` together are the official training set of 4,969 answers. The test tables are unchanged. `test_ua` covers all 135 official training questions, so 17 of them are now in `validation` instead of `train`.

## What we found

![Label counts in the training table](../../results/figures/01_label_counts.png)

| Finding | Why it matters | What we do |
|---|---|---|
| `correct` is 40.8% of training answers | Always answering `correct` already gets about 4 in 10 right | Use Macro-F1 as the main metric, not accuracy |
| `non_domain` has only 20 training answers, such as "I do not know." | The model may never learn this class | Report its score separately |
| `test_uq` has no `non_domain` answers | A class that is absent can distort Macro-F1 | Average only over classes present in the table, and say so |
| 25 of 540 `test_ua` answers are also in `train` | The model could remember them instead of understanding them | Report `test_ua` with and without them |
| 15 training answers have an identical twin with another label | Human graders disagree sometimes | Keep them; no model can reach 100% |
| 26.0% of `contradictory` answers contain a negation word, against 14.6% of `correct` ones | "Not" helps to spot a contradiction | Keep negation words in step 2 |
| 60 of 196 questions mention a graph, picture, diagram or table | The model cannot see it | State this as a limitation |

## Why we made these choices

**Why this dataset?** Each row has a question, a reference answer, a student answer and a human label. That is the same information GradeWise will have.

**Why the organizers' copy?** It is the original source. The download is pinned to one version and checked with a SHA-256 fingerprint, so all four of us work on the same file.

**Why split validation by question?** Teachers will write new questions. If answers to the same question were in both tables, the validation score would look better than it should. We used `StratifiedGroupKFold`, which keeps each question on one side and keeps the label shares similar: `correct` is 40.8% in `train` and 38.0% in `validation`.

**Why not delete the 25 leaked answers?** Changing an official test table would make our results impossible to compare with other work. Reporting both scores is more honest.

**Why ignore case and punctuation when looking for repeats?** "It melts." and "it melts" are the same answer. This is used only for comparing. The stored text is never changed.

## What this step cannot tell us

- The answers are short, with a middle length of 11 words. We do not know yet how a model will handle paragraphs.
- The questions are school science in English. Other subjects are not tested.
- No model has been trained, so there is no grading score yet.

## How to run it

```bash
git checkout step-01-data
pip install -r requirements-dev.txt
pip install -e .
pytest tests/test_data.py
jupyter notebook notebooks/01_data_exploration.ipynb
```

The first run downloads about 13 MB. On Google Colab, open the notebook from its badge and choose **Run all**.

**Expected output:** the first table shows 4,288 training and 681 validation answers. The leakage check prints `25 of 540 answers in test_ua are also in train`.

## Questions to practise

1. Why is Macro-F1 a better choice than accuracy here?
2. What is the difference between validation and test data?
3. What is data leakage, and where did we find it?
4. Why must one question never appear in both `train` and `validation`?
5. Which class is the rarest, and what might the model do with it?

## Next

Step 2 prepares the text. The main decision, keeping negation words, already has evidence from this step.
