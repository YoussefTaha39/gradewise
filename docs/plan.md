# Project plan

Follow the steps in order, or split into the two tracks described below. Each step ends with something that works, a check, and evidence to show in the final discussion.

**Status:** steps 1 to 15 are done. In step 16, only the check on a second computer and the rehearsal are left.

## Overview

| Step | What we build | Branch | Estimate |
|---|---|---|---|
| 0 | Repository, design and file structure | `main` | Done |
| 1 | [Explore the data](#step-1-explore-the-data) | `step-01-data` | 2 days |
| 2 | [Prepare the text](#step-2-prepare-the-text) | `step-02-preprocessing` | 1 day |
| 3 | [Try reading handwriting](#step-3-try-reading-handwriting) | `step-03-handwriting-trial` | 1 day |
| 4 | [Build the baselines](#step-4-build-the-baselines) | `step-04-baselines` | 2 days |
| 5 | [Add Sentence-BERT](#step-5-add-sentence-bert) | `step-05-sentence-bert` | 1 day |
| 6 | [Fine-tune the Transformer encoder](#step-6-fine-tune-the-transformer-encoder) | `step-06-encoder` | 3 days |
| 7 | [Turn labels into marks](#step-7-turn-labels-into-marks) | `step-07-marks` | 2 days |
| 8 | [Generate feedback](#step-8-generate-feedback) | `step-08-feedback` | 2 days |
| 9 | [Set up the website](#step-9-set-up-the-website) | `step-09-website-setup` | 2 days |
| 10 | [Build online exams](#step-10-build-online-exams) | `step-10-online-exams` | 3 days |
| 11 | [Connect grading and review](#step-11-connect-grading-and-review) | `step-11-review` | 2 days |
| 12 | [Read answers from photos](#step-12-read-answers-from-photos) | `step-12-photo-reader` | 3 days |
| 13 | [Build paper exams](#step-13-build-paper-exams) | `step-13-paper-exams` | 2 days |
| 14 | [Score essays](#step-14-score-essays) | `step-14-essays` | 3 days |
| 15 | [Run the final evaluation](#step-15-run-the-final-evaluation) | `step-15-evaluation` | 2 days |
| 16 | [Finish and rehearse](#step-16-finish-and-rehearse) | `step-16-finish` | 3 days |

The rough total is **34 working days** if everything is done in order. These are planning guesses and will be corrected after the first few steps.

## Working in parallel

With four people, two tracks can run side by side after step 2:

| Track | Steps |
|---|---|
| Models | 4 to 8, then 12 and 14 |
| Website | 9 and 10, using a fixed fake grade until step 7 is ready |

The two tracks meet in step 11. This works only if the request and result format in `schema.py` is agreed in step 2 and does not change without telling everyone.

## Routine for every step

1. Switch to the step's branch and bring it up to date: `git checkout step-02-preprocessing`, then `git merge origin/main`.
2. Write the code and its tests.
3. Write `docs/steps/step-XX.md`. It explains what was done, why, what we found and what comes next.
4. Commit from your own GitHub account, so the history shows who did what.
5. Open a pull request into `main` and ask one teammate to review it.
6. Merge, tick the boxes below and update the status line above.

A step is not finished until its documentation is written. All branches were created at the start, so the update in point 1 matters: without it, a branch is missing the work of earlier steps.

## Steps

### Step 1: Explore the data

**Goal:** Know exactly what the short-answer data contains.

**Files:** `notebooks/01_data_exploration.ipynb`, `src/gradewise/data/scientsbank.py`, `src/gradewise/data/checks.py`

- [x] Load SciEntsBank with its official splits
- [x] Read real answers for every label
- [x] Count the labels and find the rarest class
- [x] Check duplicates and overlap between training and test data
- [x] Set aside validation data by question, taken from training only

**Done when:** The notebook runs from top to bottom and the leakage check is written down.

**Keep for the discussion:** One example with its label, the label chart and the leakage check.

**Documentation:** [steps/step-01.md](steps/step-01.md)

### Step 2: Prepare the text

**Goal:** Clean the text without changing its meaning.

**Files:** `notebooks/02_text_preprocessing.ipynb`, `src/gradewise/preprocessing/text.py`, `src/gradewise/schema.py`

- [x] Write one cleaning function and test it
- [x] Show the same answer before and after cleaning
- [x] Show the tokens for one answer
- [x] Agree on the request and result format in `schema.py`

**Done when:** Tests pass and "not" is never removed.

**Keep for the discussion:** Before-and-after example and the two token lists.

**Documentation:** [steps/step-02.md](steps/step-02.md)

### Step 3: Try reading handwriting

**Goal:** Learn early whether paper exams are realistic.

**Files:** `notebooks/03_handwriting_trial.ipynb`, `src/gradewise/config.py`

- [x] Photograph short handwritten answers from several people (6 photos, 3 writers)
- [x] Write down the exact text of each one
- [x] Run TrOCR on cropped lines
- [x] Measure character and word error rates

**Done when:** The team has decided to keep TrOCR or try another reader.

**Keep for the discussion:** One photo, the text the model read and its error rate.

**Documentation:** [steps/step-03.md](steps/step-03.md)

### Step 4: Build the baselines

**Goal:** Have simple scores that later models must beat.

**Files:** `notebooks/04_short_answer_models.ipynb`, `src/gradewise/short_answer/baseline.py`, `src/gradewise/evaluation/metrics.py`

- [x] Majority-class baseline
- [x] TF-IDF with Logistic Regression and SVM
- [x] Macro-F1, checked on a small example by hand

**Done when:** Validation scores for each baseline are in `results/README.md`.

**Keep for the discussion:** The Macro-F1 calculation and the baseline table.

**Documentation:** [steps/step-04.md](steps/step-04.md)

### Step 5: Add Sentence-BERT

**Goal:** Test whether meaning helps more than word overlap.

**Files:** `notebooks/04_short_answer_models.ipynb`, `src/gradewise/short_answer/embeddings.py`

- [x] Create embeddings for both answers
- [x] Train the same classifiers on them
- [x] Compare with TF-IDF on the same data

**Done when:** The comparison table has a Sentence-BERT row.

**Keep for the discussion:** An embedding's shape and one similarity score explained.

**Documentation:** [steps/step-05.md](steps/step-05.md)

### Step 6: Fine-tune the Transformer encoder

**Goal:** Train DistilBERT to predict the label.

**Files:** `scripts/train_encoder.py`, `src/gradewise/short_answer/encoder.py`, `configs/models.yaml`

- [x] Encode the reference and student answers as a pair
- [x] Fine-tune on a GPU, an NVIDIA RTX 3050
- [x] Tune on validation data only
- [x] Change one setting and compare both runs
- [x] Save the model outside Git and write down how to get it
- [x] Extra: start from a model trained to recognize contradiction

**Done when:** DistilBERT is compared fairly with every earlier model, whether or not it wins.

**Keep for the discussion:** Token IDs, attention, and the two-run comparison.

**Documentation:** [steps/step-06.md](steps/step-06.md)

### Step 7: Turn labels into marks

**Goal:** Grade one new answer from start to finish.

**Files:** `src/gradewise/short_answer/concepts.py`, `src/gradewise/short_answer/marks.py`, `src/gradewise/pipeline.py`, `scripts/grade_example.py`

- [x] Write rubrics with concepts for 5 to 10 questions, because SciEntsBank has none
- [x] Match concepts in the answer, including negated ones
- [x] Write a clear rule from label and concepts to marks
- [x] Grade a new answer from the command line

**Done when:** One command grades a new answer and prints the full result.

**Keep for the discussion:** A live run on an answer nobody prepared.

**Documentation:** [steps/step-07.md](steps/step-07.md)

### Step 8: Generate feedback

**Goal:** Explain the grade in readable sentences.

**Files:** `notebooks/05_feedback.ipynb`, `src/gradewise/feedback/template.py`, `src/gradewise/feedback/generator.py`, `src/gradewise/feedback/rules.py`

- [x] Write the template version first
- [x] Write the FLAN-T5 prompt
- [x] Compare greedy decoding with beam search
- [x] Score both versions with the same written rules

**Done when:** Feedback works, and the template is used if generation fails.

**Keep for the discussion:** How the decoder produces text one token at a time.

**Documentation:** [steps/step-08.md](steps/step-08.md)

> **Milestone A, reached:** the grading model works from the command line.

### Step 9: Set up the website

**Goal:** Have a running site with accounts.

**Files:** `app/__init__.py`, `app/models.py`, `app/auth.py`, `app/pages.py`, `app/commands.py`, `app/templates/`, `app/static/`, `.env.example`

- [x] Create the PostgreSQL tables
- [x] Teacher and student login
- [x] Shared page layout with Bootstrap

**Done when:** A teacher and a student can log in and see different pages.

**Keep for the discussion:** The database tables and how they connect.

**Documentation:** [steps/step-09.md](steps/step-09.md)

### Step 10: Build online exams

**Goal:** Let students answer on the platform.

**Files:** `app/exams.py`, `app/online.py`

- [x] Teacher creates an exam, its questions and rubrics
- [x] Teacher chooses online or paper mode
- [x] Student types answers, saves drafts and submits
- [x] Students cannot open another student's answers

**Done when:** A student can complete and submit an online exam.

**Keep for the discussion:** The path of an answer from the page to the database.

**Documentation:** [steps/step-10.md](steps/step-10.md)

### Step 11: Connect grading and review

**Goal:** Complete the online system.

**Files:** `app/review.py`, `app/grading.py`

- [x] Grade each answer after submission
- [x] Show the suggested grade, concepts and feedback
- [x] Teacher approves or changes the grade
- [x] Student sees approved grades only

**Done when:** An online exam works from creation to approved grade.

**Keep for the discussion:** The full online demo.

**Documentation:** [steps/step-11.md](steps/step-11.md)

> **Milestone B, reached:** the online exam system is complete. This is the smallest version worth presenting.

### Step 12: Read answers from photos

**Goal:** Turn a photo into text.

**Files:** `src/gradewise/handwriting/quality.py`, `src/gradewise/handwriting/cleanup.py`, `src/gradewise/handwriting/lines.py`, `src/gradewise/handwriting/reader.py`

- [x] Reject unclear photos
- [x] Straighten and clean the photo
- [x] Find the lines and keep their order
- [x] Read each line and mark uncertain ones

**Done when:** Error rates are measured on the team's own photo test set.

**Keep for the discussion:** A photo at every stage, from upload to text.

**Documentation:** [steps/step-12.md](steps/step-12.md)

### Step 13: Build paper exams

**Goal:** Let the teacher upload paper answers.

**Files:** `app/paper.py`, `app/reading.py`, `app/background.py`

- [x] Upload photos for a student and question
- [x] Crop the photo to the answer, because rings and other text cause mistakes
- [x] Show the photo beside the text for correction
- [x] Send confirmed text to the same grading pipeline
- [x] Accept image files only, with a size limit

**Done when:** A photographed answer reaches an approved grade.

**Keep for the discussion:** The full paper demo.

**Documentation:** [steps/step-13.md](steps/step-13.md)

> **Milestone C, reached:** paper exams work too.

### Step 14: Score essays

**Goal:** Add the second question type.

**Files:** `notebooks/06_essay_scoring.ipynb`, `src/gradewise/data/asap.py`, `src/gradewise/essay/features.py`, `src/gradewise/essay/scorer.py`

- [x] Accept the Kaggle rules and download ASAP-AES
- [x] Build the features
- [x] Compare a regression baseline with XGBoost
- [x] Report Kappa and mean absolute error per prompt

**Done when:** Essay scores are compared with a baseline and connected to the site.

**Keep for the discussion:** Kappa explained with one example.

**Documentation:** [steps/step-14.md](steps/step-14.md)

### Step 15: Run the final evaluation

**Goal:** Measure the finished system honestly.

**Files:** `scripts/evaluate.py`, `notebooks/07_error_analysis.ipynb`, `src/gradewise/evaluation/errors.py`, `results/README.md`

- [x] Run the test splits once, after all choices are fixed
- [x] Report unseen answers, questions and domains separately
- [x] Read real errors and group them
- [x] Measure how reading errors change grades

**Done when:** Every number in the README matches a saved result.

**Keep for the discussion:** One real error, its likely cause and a test for that cause.

**Documentation:** [steps/step-15.md](steps/step-15.md)

### Step 16: Finish and rehearse

**Goal:** Be ready to present.

**Files:** `README.md`, `docs/report/`

- [x] Add a real example, screenshots and results to the README
- [x] Write the report, including limits and AI assistance
- [x] Prepare the slides
- [ ] Ask a teammate to set up the project from a fresh copy
- [ ] Rehearse with unfamiliar questions, so everyone can explain every part

**Done when:** A teammate can run the project using only the README.

**Keep for the discussion:** The complete project.

**Documentation:** [steps/step-16.md](steps/step-16.md)

> **Milestone D:** the project is ready to submit.

## If time runs short

| Situation | What to do |
|---|---|
| Very little time | Finish step 7 and show the model from a notebook or the command line |
| Enough for a website | Reach Milestone B, then go to steps 15 and 16 |
| Handwriting is read badly | Keep paper mode, but let the teacher correct or type the text |
| Essays do not fit | Leave out step 14 and list it as future work |

Never leave out steps 15 and 16. Arabic, math, tables and drawings stay out of the first version.

## Repository deliverables

| Required item | Where | Status |
|---|---|---|
| Source code and notebooks | `src/`, `app/`, `scripts/`, `notebooks/` | Steps 1 to 15 done |
| Required packages | `requirements.txt`, `requirements-dev.txt` | Ready |
| Model configurations | `configs/models.yaml` | Starting values set |
| Dataset access instructions | `data/README.md` | Ready |
| README with execution instructions | `README.md` | Setup and first run command ready |
| Expected outputs | `README.md` | Real example of a short answer |
