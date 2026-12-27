# Roadmap

The original estimates add up to 24 working days if phases run one after another. The Transformer work was added later and still needs its own estimate. Some can run in parallel. Tick a box only when the work is in the repository.

| Phase | Estimate | Adds to the repository |
|---|---|---|
| 0. Repository setup | Done | README, docs, dependencies |
| 1. Research and data | 3 days | `notebooks/` |
| 2. Preprocessing | 3 days | `src/`, `tests/` |
| 3. Short-answer engine and Transformers | 4 days, to be revised | `notebooks/`, `src/`, `results/` |
| 4. Essay engine | 4 days | `src/`, `results/` |
| 5. Web application | 5 days | `app/`, `.env.example` |
| 6. Integration and testing | 3 days | `tests/` |
| 7. Report and demo | 2 days | Report, slides |

## Phase checklists

**1. Research and data**
- [ ] Complete the checks in [data/README.md](../data/README.md)
- [ ] Explore both datasets in a notebook

**2. Preprocessing**
- [ ] Write one reusable preprocessing module with tests
- [ ] Save a before-and-after example

**3. Short-answer engine and Transformers**
- [ ] Majority-class and TF-IDF baselines
- [ ] Sentence-BERT features and classifier
- [ ] Fine-tune the DistilBERT encoder
- [ ] Concept matching
- [ ] Template feedback, then FLAN-T5 decoder feedback
- [ ] One controlled comparison

**4. Essay engine**
- [ ] Regression baseline
- [ ] XGBoost experiment with prompt-aware splits
- [ ] Conversion back to each prompt's score range

**5. Web application**
- [ ] Login, exam setup and submission
- [ ] Teacher review and override

**6. Integration and testing**
- [ ] Agree on the input and output format between the engines and the web app (do this before phase 5)
- [ ] Test the full workflow with new text

**7. Report and demo**
- [ ] Technical report and slides, including a description of AI assistance
- [ ] README tested from a fresh copy by a teammate
- [ ] Live demo rehearsed with unfamiliar input

## Repository deliverables

| Required item | Where | Status |
|---|---|---|
| Source code and notebooks | `src/`, `app/`, `notebooks/` | Not started |
| Required packages | `requirements.txt`, `requirements-dev.txt` | Ready |
| Model configurations | `configs/models.yaml` | Starting values set |
| Dataset access instructions | `data/README.md` | Ready |
| README with execution instructions | `README.md` | Setup ready, run command pending |
| Expected outputs | `README.md` | Format set, real example pending |

## If time runs short

Finish the short-answer engine, including the Transformer encoder, with its evaluation and a runnable demo first. The essay engine comes next, then the web application. Arabic, typed math, tables and images stay out of the first version.
