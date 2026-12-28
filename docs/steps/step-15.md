# Step 15: Run the final evaluation

**Result:** on new questions, our grader is clearly better than the TF-IDF baseline (Macro-F1 0.51 against 0.35). On new subjects, it is a tie. It still gives marks to 39% of the contradictory answers, so a teacher must check the suggestions.

## What we did

1. Wrote the rules and the test script, and rehearsed with validation data.
2. **Committed the rules before opening the test data.** The Git history shows this.
3. Ran the final test once.
4. Read real wrong answers and grouped them.
5. Tested the likely cause of the worst error.
6. Measured how reading errors change the marks.

| File | What it does |
|---|---|
| `scripts/evaluate.py` | The final test. It refuses to run twice |
| `src/gradewise/evaluation/errors.py` | Groups errors and imitates reading errors |
| `notebooks/07_error_analysis.ipynb` | Tables, patterns and real examples |
| `scripts/check_reference.py` | Tests the cause of one error |
| `tests/test_evaluation.py` | Tests of these tools |
| `results/15_*.csv` | All results |

## The rules, decided before the test

1. The models are fixed: the grader that the website uses, and the baselines from steps 4 and 5. All of them learned from the same answers.
2. The test runs once, and nothing is changed afterwards.
3. "Better" is confirmed only if our grader wins in at least 95% of 2,000 random draws of the questions.

## Short answers

| Test table | What is new | Questions | Answers |
|---|---|---|---|
| `test_ua` | Only the answers | 135 | 540 |
| `test_uq` | The questions too | 15 | 733 |
| `test_ud` | The subjects too | 46 | 4,562 |

### Macro-F1

| Model | New answers | New questions | New subjects |
|---|---|---|---|
| Majority class | 0.121 | 0.146 | 0.118 |
| TF-IDF with reference | 0.432 | 0.351 | **0.442** |
| Sentence-BERT | 0.493 | 0.259 | 0.351 |
| **DistilBERT, NLI start** | **0.511** | **0.514** | 0.437 |

| Our grader against TF-IDF | Difference | 95% range | Wins | Confirmed |
|---|---|---|---|---|
| New answers | +0.079 | −0.008 to +0.172 | 96% | Yes |
| **New questions** | **+0.163** | +0.039 to +0.266 | **99.6%** | **Yes** |
| New subjects | −0.005 | −0.063 to +0.054 | 40% | **No** |

25 of the 540 new answers also appear in the training data. Without them, our grader has 0.514, so they did not help it.

Accuracy is 0.667, 0.591 and 0.572. TF-IDF has 0.526, 0.423 and 0.499.

### Why is it a tie on new subjects?

Macro-F1 gives every label the same weight. `non_domain` ("I don't know") has only 20 of the 4,562 answers, but it counts as much as `correct`. TF-IDF finds some of them. Our grader never predicts this label, probably because it saw very few examples.

For the four other labels, our grader is better on every one. **The verdict stays "not confirmed"**, because Macro-F1 over all labels was our rule.

### Compared with published results

*Added after the test.*

The organizers of [SemEval-2013 Task 7](https://aclanthology.org/S13-2045/) leave `non_domain` out for this dataset. With their score, we can compare:

| Official score | New answers | New questions | New subjects |
|---|---|---|---|
| Majority class, published | 0.151 | 0.146 | 0.148 |
| Majority class, ours | 0.151 | 0.146 | 0.148 |
| Word overlap, published | 0.375 | 0.329 | 0.311 |
| TF-IDF, ours | 0.485 | 0.351 | 0.422 |
| Best system of 2013 | 0.581 | 0.384 | 0.375 |
| **Our grader** | **0.639** | **0.514** | **0.546** |

The first two rows are the same, so we calculate the score in the same way.

**This is not a fair race.** The systems are from 2013, before Transformers. Newer systems exist, and we did not compare with them.

## What does it get wrong?

| Kind of error | Share of 5,835 answers |
|---|---|
| Right label | 58% |
| Correct and partly correct mixed up | 15% |
| **A wrong answer gets marks** | **15%** |
| **A good answer gets no marks** | **9%** |
| No marks, but for the wrong reason | 3% |

**Contradictions are still a weak point.** Of 539 contradictory answers, 208 (39%) get marks. TF-IDF gives marks to 245.

**Shared words mislead it.** When most words of a contradictory answer are also in the reference, it is called correct in 47% of the cases. With few shared words, it is 10%.

We read 48 of the worst errors. These patterns came back:

| Pattern | Reference | Student | People | Grader |
|---|---|---|---|---|
| Correct in other words | Expand the drop. | Add more water. | correct | irrelevant |
| One word swapped | Cold water is denser. | The hot water was more dense. | contradictory | correct |
| Right topic, wrong point | The stimulus is seeing or hearing the cup fall. | The stimulus is dropping the cup. | irrelevant | correct |
| Hard for people too | Condensed water vapor from the air. | It was condensation. | partly correct | irrelevant |

The last row shows that the labels themselves are sometimes debatable. No system can reach 100%.

### One error, its cause, and a test

**The error.** Question `WA_20b` asks for two ways to make a drop of water move down a notebook. Only 20% of the labels were right, the worst of all questions about new subjects.

**The likely cause.** The reference is only "Expand the drop. Tilt the notebook." Students wrote "Add more water" or "Make the slope steeper".

**The test.** We wrote a clearer reference and graded the same 100 answers with the same model:

| Reference | All labels right | Correct answers recognized | Other answers called correct |
|---|---|---|---|
| Original | 20% | 8% | 0% |
| Clearer, written by us | **44%** | **35%** | 0% |

The model recognizes four times as many correct answers and still accepts no wrong ones. The short reference was an important cause, but not the only one: 65% are still not recognized.

**What we changed.** The website now tells teachers to write the reference in full sentences and in the words that students use. The model is unchanged.

## Essays

2,595 essays that were kept since step 14:

| Average Kappa | Known topics | New topics | After 50 marked essays |
|---|---|---|---|
| Number of words | 0.63 | 0.30 | |
| Regression, 14 features | 0.71 | 0.43 | **0.63** |
| XGBoost with meaning | **0.75** | 0.45 | |
| *Two people* | *0.76* | | |

These are almost the same numbers as in step 14, so those results were not luck. The rule still holds: suggestions only after 50 marked essays, where the average is 0.63 and the lowest topic is 0.50.

## Do reading errors change the marks?

We changed random letters in our 48 sample answers and graded them again, 10 times:

| Wrong letters | Labels changed | Marks changed | Marks lost | Marks gained |
|---|---|---|---|---|
| 2% | 11% | 18% | 16% | 3% |
| **5%** | 27% | **38%** | 34% | 3% |
| 10% | 43% | 54% | 48% | 6% |
| 20% | 61% | 67% | 59% | 8% |

**Yes, very much, and almost always against the student.** Our photo reader had 9% errors in step 12. Without the teacher's correction, about half of the marks could change.

Real errors behave a little differently. For four photographed answers we compared the label of the exact text with the label of what TrOCR read. On normal photos, 1 of 4 changed. On the harder copies, 2 of 4 changed. In one case, "will stay lit" was read as "will stop kit", and a correct answer became contradictory.

This is why step 13 grades only text that the teacher has confirmed.

## What this evaluation cannot tell us

- The test measures **labels**, not marks. SciEntsBank has no marks and no rubric, so marks were checked only on our 48 sample answers in step 7.
- `test_uq` has only 15 questions, so the exact size of the lead is uncertain.
- All answers are from American school students in science. University answers may be different.
- Random letter errors are only an imitation of real reading errors.
- No real teacher has used GradeWise, so we do not know how much time it saves.

## How to run it

```bash
pytest
python scripts/evaluate.py --rehearse
```

The final test has been run, so `--final` now stops with a message. The results are in `results/15_*.csv`, and the notebook shows them.

**Expected output:** `267 passed` from `pytest`.

## Questions to practise

1. Why did we write the rules before the test?
2. Why can accuracy be better while Macro-F1 is a tie?
3. What does "wins in 99.6% of the draws" mean?
4. Which error is worse: a wrong answer with marks, or a good answer without marks?
5. How did we test the cause of the worst error?

## Next

Step 16 finishes the project: the report, the slides and the rehearsal.
