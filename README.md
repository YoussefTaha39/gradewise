<p align="center">
  <img src="docs/assets/banner.svg" alt="GradeWise: suggested grades and feedback for written exam answers" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/status-planning-orange" alt="Status: planning">
  <img src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white" alt="Python 3.11">
  <img src="https://img.shields.io/badge/spaCy-NLP-09A3D5?logo=spacy&logoColor=white" alt="spaCy">
  <img src="https://img.shields.io/badge/scikit--learn-ML-F7931E?logo=scikitlearn&logoColor=white" alt="scikit-learn">
  <img src="https://img.shields.io/badge/Flask-web-3BABC3?logo=flask&logoColor=white" alt="Flask">
  <img src="https://img.shields.io/badge/PostgreSQL-database-4169E1?logo=postgresql&logoColor=white" alt="PostgreSQL">
</p>

GradeWise helps teachers grade written exam answers. It compares a student's answer with the teacher's reference answer and rubric, then suggests a grade and explains it. The teacher always makes the final decision.

> [!NOTE]
> **Current stage: planning.** The design, tools and datasets are chosen. Grading code and results are not available yet.

## Contents

- [Why GradeWise](#why-gradewise)
- [Features](#features)
- [How it works](#how-it-works)
- [NLP approach](#nlp-approach)
- [Datasets](#datasets)
- [Evaluation](#evaluation)
- [Tools](#tools)
- [Getting started](#getting-started)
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
- Typed student submissions in English
- Suggested grades for short answers and essays
- Feedback on covered and missing concepts
- Teacher review, with the option to change any grade

**Later:** Arabic answers and typed math, followed by tables, handwriting and graphs.

## How it works

```mermaid
flowchart LR
    A[Teacher sets questions and rubric] --> C{Question type}
    B[Student submits answers] --> C
    C -->|Short answer| D[Compare meaning and check concepts]
    C -->|Essay| E[Extract features and predict score]
    D --> F[Suggested grade and feedback]
    E --> F
    F --> G[Teacher approves or changes]
```

Short answers and essays use separate engines. A short answer can be checked against one reference answer, while an essay score depends on many features. The full design is in [docs/architecture.md](docs/architecture.md).

## NLP approach

| Step | Method | Why |
|---|---|---|
| 1. Prepare text | Light cleaning with spaCy, keeping words such as "not" | Removing a negation can reverse the meaning |
| 2. Set a baseline | Majority class and TF-IDF | Shows whether a more complex model is worth it |
| 3. Represent meaning | Sentence-BERT embeddings | Can match answers that share few words |
| 4. Grade short answers | Logistic Regression or SVM, plus concept matching | Works with a few thousand examples and supports partial marks |
| 5. Score essays | XGBoost on semantic, linguistic and rubric features | Combines different kinds of evidence |

Similarity alone never decides a grade. "The current increases" and "the current does not increase" look alike but mean the opposite. More detail is in [docs/methodology.md](docs/methodology.md).

## Datasets

| Dataset | Used for | Size |
|---|---|---|
| [SciEntsBank](https://huggingface.co/datasets/nkazi/SciEntsBank) | Short answers, five correctness labels | 10,804 answers |
| [ASAP-AES](https://www.kaggle.com/c/asap-aes) | Essays, eight prompts | 12,978 training essays |

The files are not stored in this repository. See [data/README.md](data/README.md) for access and license notes.

## Evaluation

| Task | Main metric | Also reported |
|---|---|---|
| Short answers | Macro-F1 | Precision, recall, accuracy |
| Essays | Quadratic Weighted Kappa | Mean Absolute Error, Pearson correlation |

Every model will be compared with a baseline on the same held-out test data. Results will be published here once the experiments have run.

## Tools

| Area | Tools |
|---|---|
| Data and charts | pandas, NumPy, Hugging Face Datasets, Matplotlib, Seaborn, Jupyter |
| NLP | spaCy, Sentence Transformers |
| Machine learning | scikit-learn, XGBoost, joblib |
| Web application | Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF, Bootstrap |
| Database | PostgreSQL |
| Quality | pytest, Ruff, GitHub |

[docs/tools.md](docs/tools.md) explains what each tool does and why it was chosen.

## Getting started

You need Git and Python 3.11.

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
python -m spacy download en_core_web_sm
```

The install includes PyTorch, so the download is large. There is no application to run yet. The run command and a worked example will be added with the short-answer engine.

## Repository structure

```text
gradewise/
├── README.md
├── requirements.txt           Libraries the system needs
├── requirements-dev.txt       Adds notebook, chart and test tools
├── data/
│   └── README.md              Dataset sources and checks
└── docs/
    ├── architecture.md        Components and data model
    ├── methodology.md         NLP method and evaluation design
    ├── tools.md               Tool choices and reasons
    ├── roadmap.md             Phases and checklists
    ├── GradeWise_Project_Plan.pdf
    └── assets/                Images used in the documentation
```

`notebooks/`, `src/`, `app/`, `results/` and `tests/` will be added with their first files.

## Roadmap

- [x] Project plan and repository
- [ ] Data exploration
- [ ] Preprocessing
- [ ] Short-answer engine
- [ ] Essay engine
- [ ] Web application
- [ ] Integration and testing
- [ ] Final report and demo

Detailed checklists are in [docs/roadmap.md](docs/roadmap.md).

## Limitations

- A wrong answer can use nearly the same words as the correct one.
- Both datasets contain school-level writing, so results may not carry over to university exams.
- Human scores used for training may be inconsistent.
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
- The Hewlett Foundation (2012). [Automated Essay Scoring](https://www.kaggle.com/c/asap-aes). Kaggle.
