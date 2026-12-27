# GradeWise

**Automated exam grading support using Natural Language Processing**

![Status: planning](https://img.shields.io/badge/status-planning-orange)
![Python 3.11](https://img.shields.io/badge/python-3.11-blue)
![Course: AIE241](https://img.shields.io/badge/course-AIE241%20NLP-informational)

GradeWise is a planned web system that suggests grades and feedback for written exam answers. It compares each answer with the teacher's reference answer and rubric. The teacher reviews every suggestion and makes the final decision.

> [!IMPORTANT]
> **The project is in the planning stage.** This repository contains the design, dataset guide and roadmap. There is no grading code, trained model or measured result yet. Sections marked *planned* describe intentions.

## Contents

- [Overview](#overview)
- [Problem statement](#problem-statement)
- [Objectives](#objectives)
- [Scope](#scope)
- [Key features](#key-features)
- [Technologies](#technologies)
- [Workflow](#workflow)
- [Repository structure](#repository-structure)
- [Datasets](#datasets)
- [Preprocessing](#preprocessing)
- [NLP techniques](#nlp-techniques)
- [Model development](#model-development)
- [Evaluation metrics](#evaluation-metrics)
- [Results](#results)
- [Setup](#setup)
- [Running the project](#running-the-project)
- [Usage example](#usage-example)
- [Challenges and limitations](#challenges-and-limitations)
- [Future improvements](#future-improvements)
- [Team members and work distribution](#team-members-and-work-distribution)
- [References and acknowledgments](#references-and-acknowledgments)
- [License](#license)

## Overview

GradeWise is a team project for AIE241 Natural Language Processing, Faculty of Computer Science and Engineering. The first version covers English short answers and essays, for teachers and students in schools and universities.

## Problem statement

Grading written answers by hand takes time, and marks can vary between markers. Simple automated graders look for exact keywords, so they miss correct answers written in different words. Students often get a score with no explanation.

## Objectives

- Grade English short answers and essays automatically, as suggestions.
- Recognize correct answers that use different wording from the reference.
- Use the teacher's rubric to make each suggestion easier to explain.
- Tell students which concepts they covered and which they missed.
- Measure agreement between suggested and human grades.

## Scope

| First version | Possible extensions | Future work |
|---|---|---|
| English short answers | Arabic answers | Handwriting recognition |
| English essays | Typed math answers | Graph and image grading |
| Teacher review | Analytics | Table grading |

## Key features

| Feature | Status |
|---|---|
| Exam, reference answer and rubric setup | Planned |
| Student submission of typed answers | Planned |
| Short-answer grading | Planned |
| Essay grading | Planned |
| Feedback on covered and missing concepts | Planned |
| Teacher review, override and approval | Planned |

## Technologies

| Layer | Planned tools | Why |
|---|---|---|
| Data analysis | pandas, NumPy, Matplotlib, Seaborn | Explore and chart the datasets |
| NLP | NLTK, Sentence Transformers | Prepare text and represent its meaning |
| Machine learning | scikit-learn, XGBoost | Train classifiers and regressors on modest hardware |
| Web app | Flask, Bootstrap | Keep the backend in Python, next to the models |
| Database | PostgreSQL | Store related exams, answers and reviews |

## Workflow

*Planned*

```mermaid
flowchart TD
    A[Teacher sets questions, reference answers and rubric] --> C{Question type}
    B[Student submits typed answers] --> C
    C -->|Short answer| D[Semantic matching and concept check]
    C -->|Essay| E[Feature extraction and score prediction]
    D --> F[Suggested grade and feedback]
    E --> F
    F --> G[Teacher reviews, changes or approves]
    G --> H[Final grade]
```

Short answers and essays use separate engines because the tasks differ. A short answer can be checked against one reference, while an essay needs a score based on many features. See [docs/architecture.md](docs/architecture.md).

## Repository structure

```text
gradewise/
├── README.md                       Project guide
├── requirements.txt                Planned dependencies
├── .gitignore                      Keeps data, models and secrets out of Git
├── data/
│   └── README.md                   Dataset sources, access and checks
└── docs/
    ├── GradeWise_Project_Plan.pdf  Original project plan
    ├── architecture.md             Components and data model
    ├── methodology.md              NLP method and evaluation design
    └── roadmap.md                  Phases and checklists
```

These folders will be added when they have content:

| Folder | Purpose |
|---|---|
| `notebooks/` | Data exploration and experiments, numbered in order |
| `src/` | Preprocessing, short-answer engine, essay engine, evaluation |
| `app/` | Flask web application |
| `results/` | Measured results and figures |
| `tests/` | Automated tests |

## Datasets

| Dataset | Task | Size |
|---|---|---|
| [SciEntsBank](https://huggingface.co/datasets/nkazi/SciEntsBank) | Short-answer classification, five labels | 10,804 answers |
| [ASAP-AES](https://www.kaggle.com/c/asap-aes) | Essay scoring, eight prompts | 12,978 training essays |

The data is not included here. [data/README.md](data/README.md) explains how to get it and which license or rules apply.

## Preprocessing

*Planned.* Normalize whitespace, encoding and case, while keeping negation and domain terms. Removing "not" can turn a wrong answer into one that looks correct. Text for Sentence-BERT gets only light cleaning because the model expects natural sentences.

## NLP techniques

*Planned*

| Technique | How it will be used | Why |
|---|---|---|
| TF-IDF | Represent answers as weighted words | A simple baseline to beat |
| Sentence-BERT | Turn sentences into vectors | Can match paraphrases |
| Cosine similarity | Compare an answer with its reference | One feature, never the grade itself |
| Concept matching | Check for ideas the rubric expects | Supports partial marks and feedback |
| Linguistic features | Measure essay length, sentences and vocabulary | Inputs for essay scoring |

## Model development

*Planned*

- **Short answers:** start with a majority-class baseline and TF-IDF. Then compare Logistic Regression and SVM on Sentence-BERT features.
- **Essays:** compare a simple regression baseline with XGBoost, using splits that respect essay prompts.

A pretrained Sentence-BERT model will be used because the datasets are too small to train a transformer from scratch. See [docs/methodology.md](docs/methodology.md).

## Evaluation metrics

| Task | Metrics |
|---|---|
| Short answers | Macro-F1, precision, recall, accuracy |
| Essays | Mean Absolute Error, Quadratic Weighted Kappa, Pearson correlation |

Macro-F1 gives rare classes the same weight as common ones. Quadratic Weighted Kappa penalizes large disagreements with human markers more than small ones.

## Results

No experiments have been run. Results will be added with their metric, test set and baseline.

## Setup

Requires Git and Python 3.11, the version the dependencies were checked against.

```bash
git clone https://github.com/YoussefTaha39/gradewise.git
cd gradewise
python -m venv .venv
```

Activate the environment:

```bash
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # macOS or Linux
```

Install the planned dependencies:

```bash
pip install -r requirements.txt
```

This includes PyTorch, so the download is large.

## Running the project

There is nothing to run yet. The commands for one example, with its expected output, will go here once the short-answer engine works.

## Usage example

*Planned.* For one short answer, the system will work with:

| Input | Output |
|---|---|
| Question, reference answer and rubric | Correctness label |
| Student answer | Suggested marks |
| Maximum marks | Covered and missing concepts |

## Challenges and limitations

- A wrong answer can use nearly the same words as the right one.
- Both datasets contain school-level writing, so results may not carry over to university exams.
- Human scores used for training may be inconsistent.
- Suggested grades may be wrong or unfair, so a teacher must approve them.

## Future improvements

Arabic answers and typed math come first, once the English version is stable. Handwriting, graphs and tables need their own data and models.

## Team members and work distribution

The plan divides the work between two roles. Names and completed work will be added by the team.

| | Member 1: NLP and machine learning | Member 2: Web and integration |
|---|---|---|
| **Full name** | _To be added_ | _To be added_ |
| **GitHub** | _To be added_ | _To be added_ |
| **Responsibilities** | Data, models, experiments | Backend, database, interfaces |
| **Specific tasks** | Dataset exploration, preprocessing, both grading engines, evaluation | Flask app, PostgreSQL schema, exam workflow, model integration |
| **Implemented components** | None yet | None yet |
| **Deliverables** | Grading engines and evaluation results | Working teacher and student web app |

**Shared work:** data formats, end-to-end testing, report and demo.

**How the parts connect:** the web app sends a question, reference answer, rubric and student answer to a grading engine. The engine returns a suggested grade and feedback. The web app shows them to the teacher and stores the decision. Both members should agree on this format before building either side.

Progress is tracked in [docs/roadmap.md](docs/roadmap.md).

## References and acknowledgments

- Dzikovska et al. (2013). [SemEval-2013 Task 7: The Joint Student Response Analysis and 8th Recognizing Textual Entailment Challenge](https://aclanthology.org/S13-2045/).
- Reimers and Gurevych (2019). [Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks](https://arxiv.org/abs/1908.10084).
- The Hewlett Foundation. [Automated Essay Scoring (ASAP-AES)](https://www.kaggle.com/c/asap-aes), Kaggle, 2012.

**AI assistance:** Claude (Anthropic) was used to organize this repository and write its documentation from the team's project plan.

## License

No license has been chosen yet, so default copyright applies. The team will decide together. Datasets keep their own licenses.
