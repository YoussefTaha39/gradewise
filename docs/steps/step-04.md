# Step 4: Build the baselines

**Result:** the first models that label an answer. The best baseline scores a Macro-F1 of **0.351** on new questions. That is weak, and it is the score later models must beat.

## What we did

1. Wrote the scores: Macro-F1, accuracy and a table for each label.
2. Built the simplest possible model, which always answers `correct`.
3. Built TF-IDF models with Logistic Regression and an SVM.
4. Tested whether seeing the teacher's answer helps.
5. Read real mistakes.

| File | What it does |
|---|---|
| `src/gradewise/evaluation/metrics.py` | The scores |
| `src/gradewise/short_answer/baseline.py` | The majority and TF-IDF models |
| `notebooks/04_short_answer_models.ipynb` | Trains, compares and shows mistakes |
| `tests/test_metrics.py`, `tests/test_baseline.py` | 8 tests |
| `results/04_validation_scores.csv` | The saved scores |

## How the TF-IDF model works

1. **TF-IDF** turns an answer into numbers. A word counts more if the student uses it, and less if everybody uses it.
2. **Comparison with the reference** adds five numbers: TF-IDF similarity, how much of the reference is covered, how much of the answer is in the reference, whether only one of them has a negation, and the answer's length.
3. **A classifier** learns which numbers go with which label. We tried Logistic Regression and a linear SVM.

## Results

Validation table: 681 answers to 17 questions the models never saw.

| Model | Macro-F1 | Accuracy |
|---|---|---|
| Majority class | 0.110 | 0.380 |
| TF-IDF, answer only, Logistic Regression | 0.254 | 0.357 |
| TF-IDF, answer only, SVM | 0.260 | 0.341 |
| TF-IDF with reference, Logistic Regression | 0.277 | 0.398 |
| **TF-IDF with reference, SVM** | **0.351** | **0.432** |

**Accuracy can mislead.** Always answering `correct` gets 38% accuracy, which beats two TF-IDF models. Its Macro-F1 is only 0.110, because it never finds any other label.

**The teacher's answer helps.** It raised the SVM from 0.260 to 0.351. Words alone teach the model about old questions, not new ones.

### The best model, label by label

| Label | Precision | Recall | F1 | Answers |
|---|---|---|---|---|
| `correct` | 0.51 | 0.51 | 0.51 | 259 |
| `contradictory` | 0.21 | 0.26 | 0.23 | 69 |
| `partially_correct_incomplete` | 0.39 | 0.23 | 0.29 | 189 |
| `irrelevant` | 0.46 | 0.62 | 0.53 | 161 |
| `non_domain` | 0.14 | 0.33 | 0.20 | 3 |

The most serious problem: 27 of the 69 `contradictory` answers were labelled `correct`. A wrong answer would get marks.

`non_domain` has only 3 answers here, yet it is one fifth of the Macro-F1. One answer more or less changes the total noticeably, so small differences between models should not be trusted.

## Macro-F1 by hand

| | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| True | correct | correct | correct | contradictory | contradictory |
| Predicted | correct | correct | contradictory | correct | contradictory |

- **Precision:** of the answers we called X, how many were X?
- **Recall:** of the answers that are X, how many did we find?
- **F1** = 2 × precision × recall ÷ (precision + recall)

| Label | Precision | Recall | F1 |
|---|---|---|---|
| `correct` | 2/3 | 2/3 | 0.667 |
| `contradictory` | 1/2 | 1/2 | 0.500 |

**Macro-F1** = (0.667 + 0.500) ÷ 2 = **0.583**. Accuracy is 3/5 = 0.600. This example is also a test in `tests/test_metrics.py`.

## Real mistakes

| Reference | Student | True label | Predicted |
|---|---|---|---|
| During a flood there is more water in the creek and the water flows faster. | The water flow in a creek during a flood compared to normal water flow is the same. | `contradictory` | `correct` |
| 40 meters. The change in elevation is 20 meters between A and B... | 60 meters, Because it said the change in elevation from line A to B is 20 meters... | `contradictory` | `correct` |
| Compare prints to see if the patterns are the same. | They will look exactly the same, same size same pattern. | `correct` | `partially_correct_incomplete` |

The first two share many words with the reference but are wrong. The third is right in other words. **The model counts words and does not understand them.** Steps 5 and 6 test models that may do better.

## Why we made these choices

**Why build weak models first?** Without them, a Transformer score of 0.5 would mean nothing. Now we know what simple methods can do.

**Why use only the validation table?** We will choose between models by their scores. If we used the test tables for that, they would no longer be a fair final exam.

**Why choose settings with folds inside `train`?** Each fold keeps complete questions apart, so the settings are chosen for new questions. The validation table is then used only to compare models.

**Why `class_weight="balanced"`?** It makes mistakes on rare labels cost more. The search chose it for the best model.

## What this step cannot tell us

- All scores come from 17 validation questions. Other questions could give different scores.
- The model predicts a label, not marks. Marks come in step 7.

## How to run it

```bash
pytest
jupyter notebook notebooks/04_short_answer_models.ipynb
```

Choose **Run all**. Training takes about a minute.

**Expected output:** `36 passed`, and the scores in the table above.

## Questions to practise

1. Calculate Macro-F1 for the five answers above without looking.
2. Why is the majority model's accuracy higher than some TF-IDF models?
3. What does TF-IDF give more weight to, and why?
4. Why did "is the same" get labelled `correct`?
5. What is the difference between choosing settings and comparing models?

## Next

Step 5 replaces word counts with Sentence-BERT vectors, on the same data and with the same score.
