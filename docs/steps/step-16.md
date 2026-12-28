# Step 16: Finish and rehearse

**Result:** the report, the slides and the README are ready. A setup test from a fresh copy found a serious problem, and it is fixed. A check on a second computer and the rehearsal are still open.

## What we did

1. Followed the README on a fresh copy of the repository.
2. Fixed what did not work there.
3. Added a view that shows every stage of the grading.
4. Added screenshots and the final results to the README.
5. Wrote the technical report and the slides.
6. Corrected sentences in the documents that were still written as plans.

| File | What it is |
|---|---|
| `docs/report/GradeWise_Report.pdf`, `.docx` | Technical report, 8 pages |
| `docs/report/GradeWise_Slides.pptx` | 12 slides with speaker notes |
| `docs/assets/*.png` | Screenshots of the website |
| `scripts/train_encoder.py` | New option `--grader` |
| `scripts/grade_example.py` | New option `--steps` |
| `tests/test_train_script.py` | Tests for the fresh copy |

## The problem that we found

On a fresh copy, `python scripts/train_encoder.py` finished in seconds and **created no model**. Without a model, nothing can be graded.

**The cause:** the script skips finished runs, so that training can continue after an interruption. It decides this from `results/06_runs.csv`. That file is in the repository, so on every new computer all 12 runs looked finished. We never noticed it, because our own computer already had the model.

**The fix:** `--grader` trains only the model that the website uses and does not touch `results/`. It refuses to replace a model that already exists, because our final results belong to exactly that model. If the model is missing, the messages now say which command creates it.

**The lesson:** a project that works on the computer where it was built is not proof that it works anywhere else.

## The fresh-copy test

| README step | Python 3.11 on Linux, no graphics card |
|---|---|
| Install the packages | Works |
| `pytest` | Works. One test is skipped, because it needs the essays from Kaggle |
| `flask setup`, `add-demo`, `run` | Works with a new, empty PostgreSQL database |
| `train_encoder.py --grader` | The option is tested with a stand-in. The real training **could not be tested there**, because that computer cannot reach Hugging Face |

## Every stage of one answer

```bash
python scripts/grade_example.py --question melting --answer "It becomes liquid." --steps
```

It prints the raw text, the cleaned text, the tokens, their IDs, the probability of every label, the number of concepts and the calculation of the marks. The normal result follows below.

## About the screenshots

The website is real. The labels were not calculated again for the pictures: a stand-in repeated what our trained model had said about the same answers in `results/07_samples.csv`. The marks, warnings and feedback were then calculated by the normal code.

## What is still open

- [ ] A teammate follows the README on another computer, including the training
- [ ] [final_check.md](../final_check.md) with the real models on the computer for the discussion
- [ ] A rehearsal with answers that nobody has prepared

## Expected output

`271 passed` from `pytest`, or `270 passed, 1 skipped` without the essays.

## Questions to practise

1. Why did the training script do nothing on a fresh copy?
2. Why does `--grader` refuse to replace an existing model?
3. Which stage of `--steps` would you check first if a mark looks wrong?
