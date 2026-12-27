# Step 5: Add Sentence-BERT

**Result:** Sentence-BERT did not beat the best baseline. It scored **0.332** against 0.351, which we count as a tie. It is better at recognizing meaning, but it still confuses an answer with its opposite.

## What we did

1. Turned every answer into a vector of 384 numbers with Sentence-BERT.
2. Measured the similarity between answers that mean the same and answers that mean the opposite.
3. Trained the same two classifier types as in step 4, with the same folds and the same score.
4. Compared the results and the mistakes.

| File | What it does |
|---|---|
| `src/gradewise/short_answer/embeddings.py` | Creates the vectors and trains the classifiers |
| `notebooks/04_short_answer_models.ipynb`, section 2 | Examples, scores and mistakes |
| `tests/test_embeddings.py` | 4 tests, using a small stand-in instead of the real model |
| `results/05_validation_scores.csv` | The saved scores |

## How it works

TF-IDF gives every word its own number, so "evaporated" and "vapor" have nothing in common. Sentence-BERT is a Transformer encoder. It reads the whole sentence and returns one vector that represents its meaning.

**Cosine similarity** compares the direction of two vectors. Close to 1 means very similar, and close to 0 means unrelated. Our vectors have length 1, so it is simply the sum of the products of their numbers.

| First sentence | Second sentence | Similarity | Meaning |
|---|---|---|---|
| We evaporated the water. | The water was turned into vapor by heating. | 0.67 | The same |
| The motor will work. | The motor will not work. | **0.75** | **The opposite** |
| The motor will work. | Dogs have four legs. | -0.03 | Unrelated |

The opposite pair is **more** similar than the pair with the same meaning. The model sees that both sentences are about a motor working, and "not" changes the vector only a little.

## Similarity is not a grade

Average similarity between the student's answer and the reference, on the validation table:

| Label | Average | Answers |
|---|---|---|
| `correct` | 0.57 | 259 |
| `partially_correct_incomplete` | 0.56 | 189 |
| `contradictory` | 0.49 | 69 |
| `irrelevant` | 0.30 | 161 |
| `non_domain` | 0.05 | 3 |

It separates answers about the topic from answers about something else. It does not separate right from wrong: the values within one label vary by about 0.16 to 0.19, which is more than the gap between `correct` and `contradictory`.

## Results

Validation table: 681 answers to 17 questions the models never saw.

| Model | Macro-F1 | Accuracy | Macro-F1 in training folds |
|---|---|---|---|
| Majority class | 0.110 | 0.380 | |
| **TF-IDF with reference, SVM** (step 4) | **0.351** | **0.432** | 0.378 |
| Sentence-BERT answer only, Logistic Regression | 0.305 | 0.330 | 0.360 |
| Sentence-BERT answer only, SVM | 0.332 | 0.367 | 0.350 |
| Sentence-BERT with reference, Logistic Regression | 0.299 | 0.417 | 0.408 |
| Sentence-BERT with reference, SVM | 0.286 | 0.399 | 0.366 |

Before the test we decided that a difference below 0.03 is a tie, because there are only 17 questions. The difference is 0.019.

**What supports Sentence-BERT:** when both see only the student's answer, it beats TF-IDF, 0.332 against 0.260 with the SVM. The vectors carry more than word counts.

**What does not:** adding the reference answer lowered its validation score, although the same model with Logistic Regression had the best score in the training folds (0.408). The two checks disagree, so we cannot call a winner.

### Label by label

F1 of the best model from each step:

| Label | TF-IDF | Sentence-BERT | Answers |
|---|---|---|---|
| `correct` | 0.51 | 0.44 | 259 |
| `contradictory` | 0.23 | 0.27 | 69 |
| `partially_correct_incomplete` | 0.29 | 0.24 | 189 |
| `irrelevant` | 0.53 | 0.43 | 161 |
| `non_domain` | 0.20 | 0.29 | 3 |

`non_domain` flatters Sentence-BERT. It depends on only 3 answers. Without that label the averages are about 0.39 for TF-IDF and 0.35 for Sentence-BERT.

**The most serious mistake remains.** Of 69 `contradictory` answers, TF-IDF calls 27 `correct` and Sentence-BERT calls 25 `correct`.

### The three mistakes from step 4

| Student's answer | True label | TF-IDF | Sentence-BERT |
|---|---|---|---|
| ...compared to normal water flow is the same. | `contradictory` | `correct` | `partially_correct_incomplete` |
| 60 meters, Because it said the change in elevation... | `contradictory` | `correct` | `correct` |
| They will look exactly the same, same size same pattern. | `correct` | `partially_correct_incomplete` | `correct` |

It fixed the answer written in different words. It still accepted 60 meters instead of 40.

## Why we made these choices

**Why report a model that did not win?** It answers a real question: is similarity of meaning enough to grade? It is not, and that is the reason for step 6.

**Why `all-MiniLM-L6-v2`?** It is small and runs on a normal laptop.

**Why did the reference not help here?** One possible reason is size. With the reference, each answer has 1,153 numbers, but the model learns from only 118 questions, so it may memorize them. We did not test this.

## What this step cannot tell us

- We used Sentence-BERT as it comes, without training it on our data.
- The training showed 5 warnings that an SVM setting had not fully settled. The scores of the affected settings are approximate.
- The step 4 Logistic Regression with reference scored 0.281 on this computer and 0.277 on another. It stops when it is close enough, and that point differs slightly between machines.

## How to run it

```bash
pytest
jupyter notebook notebooks/04_short_answer_models.ipynb
```

Choose **Run all**. It downloads about 90 MB the first time and takes several minutes.

**Expected output:** `40 passed`, and the scores above. Small differences in the third decimal are normal.

## Questions to practise

1. What does the shape (3, 384) mean?
2. Why is "work" so similar to "not work" for Sentence-BERT?
3. Why can we not turn similarity directly into marks?
4. Why do we call 0.332 against 0.351 a tie?
5. Sentence-BERT reads the two answers separately. How could reading them together help?

## Next

Step 6 fine-tunes DistilBERT. It reads the reference and the student's answer **together**, so it can compare them word by word, and the Transformer itself learns from our labels, not only the classifier on top.
