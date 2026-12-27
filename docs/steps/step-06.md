# Step 6: Fine-tune the Transformer encoder

**Result:** DistilBERT did not beat the baseline. Its best setup averages a Macro-F1 of **0.316**, against **0.351** for TF-IDF. It is slightly more accurate overall, but it does not recognize answers that contradict the reference. TF-IDF stays our best grader for now.

## What we did

1. Joined the reference and the student's answer into one input.
2. Fine-tuned DistilBERT on the 4,288 training answers with an NVIDIA RTX 3050.
3. Trained every setup three times with different random seeds.
4. Compared three setups that differ in one thing only.
5. Looked at the mistakes to find out why it did not win.

| File | What it does |
|---|---|
| `src/gradewise/short_answer/encoder.py` | Builds the input, trains, predicts, saves and loads |
| `scripts/train_encoder.py` | Trains all nine models |
| `notebooks/04_short_answer_models.ipynb`, sections 3 to 5 | Tokens, attention, scores and mistakes |
| `tests/test_encoder.py` | 8 tests, using a tiny model instead of DistilBERT |
| `results/06_*.csv` | Scores, training history and predictions |

## How it works

```text
[CLS] the motor will not work . [SEP] it will not run . [SEP]
 101  1996 5013 2097 2025 2147 1012 102 2009 2097 2025 2448 1012 102
```

1. The tokenizer turns the two texts into token IDs. `[SEP]` marks where each one ends.
2. **Self-attention** lets every token look at all the others, including those in the other answer.
3. A new output layer turns the result into one score per label.
4. **Softmax** turns the scores into probabilities that add up to 1.

Fine-tuning means starting from a model that already knows English and changing its weights a little, using our labels. The output layer starts untrained. That is what the `MISSING: classifier` message means when training starts.

| Setting | Value |
|---|---|
| Learning rate | 0.00003 |
| Batch size | 16 |
| Epochs | 4, fixed before training |
| Random seeds | 42, 43, 44 |

## Results

Validation table: 681 answers to 17 questions the models never saw. A difference below 0.03 counts as a tie.

| Model | Macro-F1 | Lowest to highest | Accuracy | Against TF-IDF |
|---|---|---|---|---|
| Majority class | 0.110 | | 0.380 | |
| Sentence-BERT, answer only | 0.332 | | 0.367 | tie |
| **TF-IDF with reference** | **0.351** | | 0.432 | |
| DistilBERT | 0.309 | 0.290 to 0.326 | **0.455** | worse |
| DistilBERT with question | 0.262 | 0.246 to 0.271 | 0.414 | worse |
| DistilBERT, balanced labels | 0.316 | 0.308 to 0.330 | 0.448 | worse |

DistilBERT rows are averages of three runs. All nine models took 28 minutes.

## Controlled comparisons

**Does the question text help? No.** Adding it lowered the score by 0.047, and it was lower for all three seeds. This comparison was planned before training.

| Seed | Without question | With question |
|---|---|---|
| 42 | 0.326 | 0.269 |
| 43 | 0.290 | 0.271 |
| 44 | 0.311 | 0.246 |

**Do balanced labels help? No clear effect.** The normal model never predicts `non_domain`, which has only 20 training answers. We made mistakes on rare labels cost more, with the same formula as the TF-IDF baseline. The average rose by 0.007, a tie. We added this experiment **after** seeing the first results.

## Why did it not win?

**1. It gets zero for `non_domain`.** No run found any of the 3 answers with this label, and the label is one fifth of Macro-F1. Without it, DistilBERT and TF-IDF are about equal, 0.386 and 0.39.

**2. It does not recognize contradictions.** There are 69 `contradictory` answers:

| Model | Found | Wrongly called `correct` |
|---|---|---|
| TF-IDF with reference | 18 | 27 |
| DistilBERT, three runs | 7, 2, 5 | 29, 37, 32 |
| DistilBERT, balanced, three runs | 5, 7, 10 | 30, 33, 27 |

**3. It seems to use "not" as a shortcut.** We wrote three answers to the reference "The motor will not work." and asked the saved model:

| Our answer | Should be | Model says |
|---|---|---|
| It will not run. | `correct` | `contradictory` (84%) |
| The motor will work. | `contradictory` | `correct` (84%) |
| Dogs have four legs. | `irrelevant` | `contradictory` (54%) |

The first two are exactly the wrong way round. In our training data, contradictory answers contain a negation more often than correct ones (26.0% against 14.6%, step 1). The model may have learned "a negation means contradictory" instead of comparing the two answers. Three examples suggest this. They do not prove it.

**4. There are few questions to learn from.** The training table has 4,288 answers but only 118 questions. That may be too little to learn what "opposite" means and apply it to a new question.

## Why we made these choices

**Why three seeds?** The same setup scored between 0.290 and 0.326 with only the random start changed. One run could have misled us.

**Why not keep the best epoch?** The first model scored 0.347 after epoch 3 and 0.326 after epoch 4. Choosing the epoch by its validation score would make the result look better than it is.

**Why report a result that did not win?** The goal was a fair comparison. It shows where the model fails, which tells us what to try next.

**Which model do we use now?** TF-IDF with the reference and an SVM. It has the best Macro-F1 and finds the most contradictions. The teacher still checks every grade.

## What this step cannot tell us

- We tried one set of training settings. Others might work better.
- The validation table has 17 questions and only 3 `non_domain` answers.
- Attention shows where the model looks. It does not prove why it chose a label.

## How to run it

PyTorch from the normal package index does not use the graphics card on Windows. For an NVIDIA card with a recent driver:

```bash
pip install "torch==2.16.0+cu132" "torchvision==0.29.2+cu132" --index-url https://download.pytorch.org/whl/cu132
```

Then:

```bash
pytest
python scripts/train_encoder.py --quick   # a short test that saves nothing
python scripts/train_encoder.py           # about 30 minutes on an RTX 3050
```

If training stops, run the same command again. Finished models are skipped. Then open the notebook, run the first code cell and everything from section 3.

**The trained models are not on GitHub**, because each one is about 270 MB. The script creates them in `models/`.

**Expected output:** `48 passed`, and scores close to the table above. Small differences between computers are normal.

## Questions to practise

1. What do `[CLS]` and `[SEP]` do?
2. What is the difference between training from scratch and fine-tuning?
3. Why did DistilBERT have better accuracy but a lower Macro-F1 than TF-IDF?
4. What does "It will not run" show about what the model learned?
5. Why do we train every setup three times?

## Next

Step 7 turns labels into marks. One idea is still untested: starting from a Transformer that was already trained to recognize contradiction between two sentences, a task called Natural Language Inference.
