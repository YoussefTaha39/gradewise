<p align="center">
  <img src="docs/assets/banner.svg" alt="GradeWise: suggested grades and feedback for written exam answers" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/status-final%20version-2f7d4f" alt="Status: final version">
  <img src="https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white" alt="Python 3.11 or 3.12">
  <img src="https://img.shields.io/badge/spaCy-NLP-09A3D5?logo=spacy&logoColor=white" alt="spaCy">
  <img src="https://img.shields.io/badge/Transformers-encoder%20%2B%20decoder-FFD21E?logo=huggingface&logoColor=white" alt="Transformers: encoder and decoder">
  <img src="https://img.shields.io/badge/scikit--learn-ML-F7931E?logo=scikitlearn&logoColor=white" alt="scikit-learn">
  <img src="https://img.shields.io/badge/Flask-web-3BABC3?logo=flask&logoColor=white" alt="Flask">
  <img src="https://img.shields.io/badge/PostgreSQL-database-4169E1?logo=postgresql&logoColor=white" alt="PostgreSQL">
</p>

GradeWise helps teachers grade written exams. Students answer online, or the teacher uploads photos of a paper exam. The system compares each answer with the teacher's reference answer and rubric, and suggests a grade with an explanation. The teacher always makes the final decision.

![The front page of GradeWise: a suggested mark in pencil, which the teacher can approve](docs/assets/home.png)

**Start here:** [technical report](docs/report/GradeWise_Report.pdf) · [slides](docs/report/GradeWise_Slides.pptx) · [main notebook with the final results](notebooks/07_error_analysis.ipynb) · [run one example](#getting-started)

## Contents

- [Why GradeWise](#why-gradewise)
- [Features](#features)
- [How it works](#how-it-works)
- [The website](#the-website)
- [NLP approach](#nlp-approach)
- [Transformer models](#transformer-models)
- [Datasets](#datasets)
- [Evaluation](#evaluation)
- [Tools](#tools)
- [Getting started](#getting-started)
- [Expected output](#expected-output)
- [Repository structure](#repository-structure)
- [Roadmap](#roadmap)
- [Limitations](#limitations)
- [Team](#team)
- [References](#references)

## Why GradeWise

| Problem | What GradeWise aims to do |
|---|---|
| Grading written answers takes a lot of time | Suggest a grade for the teacher to check |
| Keyword graders reject correct answers in different words | Compare meaning as well as words |
| Marks vary between markers | Apply the same rubric to every answer |
| Students get a score with no explanation | Show which concepts were covered and missed |

## Features

**First version**

- Exam setup with questions, reference answers and rubrics
- **Online exams:** students type their answers on the platform
- **Paper exams:** the teacher uploads photos, and the system reads the handwriting
- Suggested grades for short answers and essays
- Feedback on covered and missing concepts
- Teacher review, with the option to change any grade

**Later:** Arabic handwriting and math, followed by tables and graphs.

## How it works

```mermaid
flowchart TD
    M{Exam mode} -->|Online| A[Student answers on the platform]
    M -->|Paper| B[Teacher uploads photos of the paper]
    B --> C[TrOCR reads the handwriting]
    C --> D[Teacher checks the text]
    A --> E{Question type}
    D --> E
    E -->|Short answer| F[Compare meaning and check concepts]
    E -->|Essay| G[Compare with essays the teacher marked]
    F --> H[Suggested grade and feedback]
    G --> H
    H --> I[Teacher approves or changes the grade]
```

| | Online exam | Paper exam |
|---|---|---|
| Who enters the answers | The student | The teacher |
| Input | Typed text | Photos of the paper |
| Handwriting reading | Not needed | TrOCR, then a teacher check |
| Grading | Starts after the student submits | Starts after the text is confirmed |
| Final grade | Teacher approves | Teacher approves |

Both modes use the same grading engines, so the same answer text gets the same suggested grade. Paper exams need the extra text check because a misread word could cost a student marks. See [docs/photo_to_text.md](docs/photo_to_text.md) for the photo steps.

Short answers and essays use separate engines. A short answer can be checked against one reference answer. An essay cannot, so the system learns from essays that the teacher has marked. The full design is in [docs/architecture.md](docs/architecture.md).

## The website

Pencil means suggestion, and ink means decision. Here, the model accepted a wrong answer, but the rubric check noticed that the student denies the need for light:

![Marking page with a suggestion of 2.5 of 3 and a warning about sunlight](docs/assets/review.png)

The student sees only the marks that the teacher approved, after the exam is closed:

![Results page of a student with approved marks in red ink](docs/assets/result.png)

The screenshots show recorded results of our trained model, from [results/07_samples.csv](results/07_samples.csv).

## NLP approach

| Step | Method | Why |
|---|---|---|
| 1. Prepare text | Light cleaning with spaCy, keeping words such as "not" | Removing a negation can reverse the meaning |
| 2. Set a baseline | Majority class and TF-IDF | Shows whether a more complex model is worth it |
| 3. Represent meaning | Sentence-BERT embeddings | Can match answers that share few words |
| 4. Grade short answers | Fine-tuned DistilBERT encoder, compared with Logistic Regression and SVM | Reads the reference and student answer together |
| 5. Check concepts | Match the answer against the rubric | Supports partial marks |
| 6. Score essays | Regression that learns from 50 essays the teacher marked, compared with XGBoost and Sentence-BERT | A model trained on other topics was not good enough for a new question |
| 7. Write feedback | Fixed sentences, compared with FLAN-T5 | Tells the student what was covered and what to review |

Similarity alone never decides a grade. "The current increases" and "the current does not increase" look alike but mean the opposite. More detail is in [docs/methodology.md](docs/methodology.md).

## Transformer models

GradeWise uses Transformers to read handwriting and to understand answers. We also tested one for writing feedback.

```mermaid
flowchart TD
    P[Paper exam photo] --> Q[TrOCR encoder and decoder]
    Q --> A[Student answer text]
    O[Online typed answer] --> A
    R[Reference answer] --> B[DistilBERT encoder]
    A --> B
    B --> C[Correctness label]
    C --> D[Rubric and concept check]
    D --> E[Suggested marks]
    D --> F[Covered and missing concepts]
    F --> I[Feedback from fixed sentences]
    F -.->|Tested, switched off| H[FLAN-T5 encoder and decoder]
```

| Part | Model | Job | How it is used |
|---|---|---|---|
| Encoder and decoder | [TrOCR](https://huggingface.co/microsoft/trocr-base-handwritten), about 0.3B parameters | Read each line of handwriting | Pretrained on English handwriting |
| Encoder | [DistilBERT](https://huggingface.co/distilbert/distilbert-base-uncased), 67M parameters | Understand the answer and predict its label | Trained on NLI, then fine-tuned on SciEntsBank |
| Encoder and decoder | [FLAN-T5 small](https://huggingface.co/google/flan-t5-small), 77M parameters | Generate feedback one token at a time | Pretrained, guided by a prompt. Tested, but switched off |

FLAN-T5 is switched off because its best setup passed our feedback rules in only 60% of the cases, and we had asked for 80%. Some of its texts told students that they had explained something they had missed. [Step 8](docs/steps/step-08.md) has the details. Marks never depend on it: they come from the classifier, the rubric and the teacher. Settings are in [configs/models.yaml](configs/models.yaml).

## Datasets

| Dataset | Used for | Size |
|---|---|---|
| [SciEntsBank](https://github.com/myrosia/semeval-2013-task7) | Short answers, five correctness labels | 10,804 answers |
| [ASAP-AES](https://www.kaggle.com/c/asap-aes) | Essays, eight prompts | 12,976 training essays |

Both contain text only, so we tested the photo step on seven photos of our own handwriting. They are private and not in this repository.

The files are not stored in this repository. See [data/README.md](data/README.md) for access and license notes.

## Evaluation

| Task | Main metric | Also reported |
|---|---|---|
| Handwriting reading | Character Error Rate | Word Error Rate, effect on grades |
| Short answers | Macro-F1 | Precision, recall, accuracy |
| Essays | Quadratic Weighted Kappa | Mean Absolute Error, Pearson correlation |
| Feedback | Factual accuracy, scored with written rules | Coverage of missing concepts |

Every model is compared with a baseline on the same held-out test data. For feedback, the baseline is a fixed sentence template.

### Final results

The rules were committed before the test data was opened, and the test ran once.

**Short answers** (Macro-F1):

| Model | New answers | New questions | New subjects |
|---|---|---|---|
| Majority class | 0.121 | 0.146 | 0.118 |
| TF-IDF with the reference answer | 0.432 | 0.351 | **0.442** |
| Sentence-BERT | 0.493 | 0.259 | 0.351 |
| **DistilBERT that first learned contradiction (NLI)** | **0.511** | **0.514** | 0.437 |

The lead on new questions is confirmed: our grader wins in 99.6% of 2,000 random draws of the questions. On new subjects it is a tie. With the official score of the dataset's organizers, it reaches 0.639, 0.514 and 0.546, against 0.581, 0.384 and 0.375 for the best system of 2013.

**Essays** (average Kappa):

| | Known topics | New topics | After 50 marked essays |
|---|---|---|---|
| Our models | 0.75 | 0.45 | 0.63 |
| Two people | 0.76 | | |

**What it cannot do:** 39% of contradictory answers still get marks, and with only 5% wrong letters from a photo, 38% of the marks change. This is why the teacher confirms every text and approves every mark. [Step 15](docs/steps/step-15.md) has the details and real examples.

## Tools

| Area | Tools |
|---|---|
| Data and charts | pandas, NumPy, Matplotlib, Seaborn, Jupyter |
| Photo to text | OpenCV, docTR, TrOCR |
| NLP | spaCy, Sentence Transformers |
| Transformers | Hugging Face Transformers, PyTorch |
| Machine learning | scikit-learn, XGBoost, joblib |
| Web application | Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF, Bootstrap |
| Database | PostgreSQL |
| Quality | pytest, Ruff, GitHub |

[docs/tools.md](docs/tools.md) explains what each tool does and why it was chosen.

## Getting started

You need Git and Python 3.11 or 3.12.

**1. Clone the repository**

```bash
git clone https://github.com/YoussefTaha39/gradewise.git
cd gradewise
```

**2. Create and activate a virtual environment**

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # macOS or Linux
```

**3. Install the tools**

```bash
pip install -r requirements-dev.txt
pip install -e .
python -m spacy download en_core_web_sm
```

The install includes PyTorch, so the download is large.

**4. Create the grading model**

```bash
python scripts/train_encoder.py --grader
```

The trained model is not on GitHub, because the page of its starting model lists no license. This command downloads the data and trains the model that the website uses. It takes about 6 minutes on an RTX 3050 and roughly 40 minutes without a graphics card. [Step 6](docs/steps/step-06.md) explains how to use an NVIDIA card on Windows. Without the option, the script repeats our full experiment.

**5. Grade an answer**

```bash
python scripts/grade_example.py --list
python scripts/grade_example.py --question melting --answer "It becomes liquid."
python scripts/grade_example.py --question melting --answer "It becomes liquid." --steps
```

`--steps` also shows what happens in between: the cleaned text, the tokens and their IDs, the probability of every label, and the calculation of the marks.

**6. Open the website**

PostgreSQL must be installed and running.

```bash
python -m flask --app app setup      # once: creates the database and your private .env file
python -m flask --app app add-demo   # once: adds a demo teacher, a demo student and two exams
python -m flask --app app run
```

`python -m flask --app app add-ai-exams` adds five exams about machine learning and AI for testing. [Test exams](docs/ai_exams.md) explains them.

`python -m flask --app app add-essay-demo` adds an exam with 50 marked essays. It needs the essays from Kaggle, see [step 14](docs/steps/step-14.md).

If you set up the website before step 13, run `python -m flask --app app init-db` once. It adds the new table and keeps your data.

Then open http://127.0.0.1:5000. [Step 9](docs/steps/step-09.md) explains the accounts and the teacher code.

## Expected output

```text
Question:  What happens to ice when it is heated, and why?
Reference: The ice melts and turns into water because heat gives its particles more energy.
Student:   It becomes liquid.

Label:     partially_correct_incomplete
Marks:     1 of 2 (suggested)
Covered:   ice melts
Missing:   particles gain energy
Feedback:  You are on the right track. You explained this: ice melts. Review this: particles gain energy.
```

When the model and the rubric disagree, a line starting with `Check:` tells the teacher what to look at. [Step 7](docs/steps/step-07.md) explains how the marks are calculated.

## Repository structure

```text
gradewise/
├── src/gradewise/             Grading engine
│   ├── data/                  Load and check datasets
│   ├── preprocessing/         Prepare text
│   ├── short_answer/          Baselines, encoder, concepts and marks
│   ├── feedback/              Template and FLAN-T5 feedback
│   ├── handwriting/           Read photos of paper exams
│   ├── essay/                 Essay features and scoring
│   ├── evaluation/            Metrics and error analysis
│   ├── schema.py              Format shared with the website
│   └── pipeline.py            Grade one answer from start to finish
├── app/                       Flask website
├── notebooks/                 Experiments, numbered in order
├── scripts/                   Train, evaluate and grade from the command line
├── configs/models.yaml        Model names and settings
├── data/                      Dataset instructions, no data files
├── results/                   Measured results
├── tests/                     Automated tests
└── docs/
    ├── plan.md                Step-by-step project plan
    ├── steps/                 What was done in each step, and why
    ├── architecture.md        Components and data model
    ├── methodology.md         NLP method and evaluation design
    ├── photo_to_text.md       Reading handwritten answers
    ├── tools.md               Tool choices and reasons
    ├── ai_exams.md            Five exams for testing the website
    └── report/                Technical report and slides
```

Every Python file starts with its job, input and output.

## Roadmap

- [x] Design and file structure
- [x] Short-answer data loaded and checked
- [x] Text cleaning and shared grading format
- [x] Handwriting trial: 4% character errors on six single-line photos
- [x] Baselines: Macro-F1 of 0.351 on new validation questions
- [x] Sentence-BERT: 0.332, a tie with the best baseline
- [x] DistilBERT: 0.383 on average when it starts from a contradiction model, our best grader so far
- [x] Marks from the label and the rubric, with warnings for the teacher
- [x] Feedback for the student from fixed sentences, after a comparison with FLAN-T5
- [x] **Milestone A:** grading model works from the command line
- [x] Website with a database, login for teachers and students, and its own design
- [x] Online exams: teachers write questions and rubrics, students type, save and hand in
- [x] Suggested marks on the website, approved or changed by the teacher
- [x] **Milestone B:** online exams work from start to finish
- [x] Photo reader: 9% character errors on our seven photos, with automatic line finding
- [x] Paper exams on the website: upload, crop, read, correct and grade
- [x] **Milestone C:** paper exams work from photos
- [x] Essays: Kappa of 0.75 on known topics, the same as two people, but only 0.46 on new ones
- [x] Final evaluation: 0.514 against 0.351 for TF-IDF on new questions, and a tie on new subjects
- [x] **Milestone D:** report, slides and a setup test from a fresh copy

[docs/plan.md](docs/plan.md) lists all 16 steps with their files, tasks and checks.

## Limitations

- Unclear handwriting or poor photos can lead to misread answers.
- A wrong answer can use nearly the same words as the correct one.
- Both datasets contain school-level writing, so results may not carry over to university exams.
- Human scores used for training may be inconsistent.
- Feedback repeats what the grader found, so a grading mistake also appears in the feedback.
- Essay suggestions look at form, not meaning. An essay with shuffled words keeps its mark, so every suggestion has a warning.
- A suggested grade can be wrong or unfair, so a teacher must approve it.

## Team

| Team members |
|---|
| Youssef Taha |
| Manar Ibrahim |
| Maya Ahmed |
| Hala Maged |

## References

- Dzikovska et al. (2013). [SemEval-2013 Task 7: The Joint Student Response Analysis and 8th Recognizing Textual Entailment Challenge](https://aclanthology.org/S13-2045/).
- Reimers and Gurevych (2019). [Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks](https://arxiv.org/abs/1908.10084).
- Li et al. (2021). [TrOCR: Transformer-based Optical Character Recognition with Pre-trained Models](https://arxiv.org/abs/2109.10282).
- Vaswani et al. (2017). [Attention Is All You Need](https://arxiv.org/abs/1706.03762).
- Sanh et al. (2019). [DistilBERT, a distilled version of BERT](https://arxiv.org/abs/1910.01108).
- Chung et al. (2022). [Scaling Instruction-Finetuned Language Models](https://arxiv.org/abs/2210.11416).
- The Hewlett Foundation (2012). [Automated Essay Scoring](https://www.kaggle.com/c/asap-aes). Kaggle.
