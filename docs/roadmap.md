# Roadmap

The plan estimates 24 working days, or about 4 to 6 weeks for two people. Tick a box only when the work is in the repository.

| Phase | Estimate | Lead | Adds to the repository |
|---|---|---|---|
| 0. Repository setup | Done | | README, docs, dependencies |
| 1. Research and data | 3 days | Member 1 | `notebooks/` |
| 2. Preprocessing | 3 days | Member 1 | `src/`, `tests/` |
| 3. Short-answer engine | 4 days | Member 1 | `src/`, `results/` |
| 4. Essay engine | 4 days | Member 1 | `src/`, `results/` |
| 5. Web application | 5 days | Member 2 | `app/`, `.env.example` |
| 6. Integration and testing | 3 days | Both | `tests/` |
| 7. Report and demo | 2 days | Both | Report, slides |

## Phase checklists

**1. Research and data**
- [ ] Complete the checks in [data/README.md](../data/README.md)
- [ ] Explore both datasets in a notebook

**2. Preprocessing**
- [ ] Write one reusable preprocessing module with tests
- [ ] Save a before-and-after example

**3. Short-answer engine**
- [ ] Majority-class and TF-IDF baselines
- [ ] Sentence-BERT features and classifier
- [ ] Concept matching and feedback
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

## If time runs short

Finish the short-answer engine with its evaluation and a runnable demo first. The essay engine comes next, then the web application. Arabic, typed math, tables and images stay out of the first version.
