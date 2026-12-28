# Step 6: Fine-tune the Transformer encoder

**Result:** a plain DistilBERT did not beat the baseline (Macro-F1 **0.309** against **0.351** for TF-IDF), and it rarely recognized contradictions. Starting from a DistilBERT that was already trained to recognize them raised the average to **0.383**. This is our grading model.

> **Update from step 15:** the final test confirmed the lead over TF-IDF on new questions (0.514 against 0.351). On new subjects it is a tie. See [step 15](step-15.md).

## What we did

1. Joined the reference and the student's answer into one input.
2. Fine-tuned DistilBERT on the 4,288 training answers with an NVIDIA RTX 3050.
3. Trained every setup three times with different random seeds.
4. Compared three setups that differ in one thing only.
5. Looked at the mistakes to find out why it did not win.
6. Tried one more starting point, chosen because of those mistakes.

| File | What it does |
|---|---|
| `src/gradewise/short_answer/encoder.py` | Builds the input, trains, predicts, saves and loads |
| `scripts/train_encoder.py` | Trains all twelve models |
| `notebooks/04_short_answer_models.ipynb`, sections 3 to 6 | Tokens, attention, scores and mistakes |
| `tests/test_encoder.py` | 9 tests, using a tiny model instead of DistilBERT |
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
| TF-IDF with reference | 0.351 | | 0.432 | |
| DistilBERT | 0.309 | 0.290 to 0.326 | 0.455 | worse |
| DistilBERT with question | 0.262 | 0.246 to 0.271 | 0.414 | worse |
| DistilBERT, balanced labels | 0.316 | 0.308 to 0.330 | 0.448 | worse |
| **DistilBERT, NLI start** (extra experiment) | **0.383** | 0.371 to 0.395 | **0.524** | **better** |

DistilBERT rows are averages of three runs. All twelve models took about 40 minutes.

## Controlled comparisons

**Does the question text help? No.** Adding it lowered the score by 0.047, and it was lower for all three seeds. This comparison was planned before training.

| Seed | Without question | With question |
|---|---|---|
| 42 | 0.326 | 0.269 |
| 43 | 0.290 | 0.271 |
| 44 | 0.311 | 0.246 |

**Do balanced labels help? No clear effect.** The normal model never predicts `non_domain`, which has only 20 training answers. We made mistakes on rare labels cost more, with the same formula as the TF-IDF baseline. The average rose by 0.007, a tie. We added this experiment **after** seeing the first results.

## Why did the normal DistilBERT not win?

**1. It gets zero for `non_domain`.** No run found any of the 3 answers with this label, and the label is one fifth of Macro-F1. Without it, DistilBERT and TF-IDF are about equal, 0.386 and 0.39.

**2. It does not recognize contradictions.** There are 69 `contradictory` answers:

| Model | Found | Wrongly called `correct` |
|---|---|---|
| TF-IDF with reference | 18 | 27 |
| DistilBERT, three runs | 7, 2, 5 | 29, 37, 32 |
| DistilBERT, balanced, three runs | 5, 7, 10 | 30, 33, 27 |

**3. It handles negation badly.** We wrote six pairs of our own. The normal model got one right:

| Reference | Our answer | Should be | Normal DistilBERT | NLI start |
|---|---|---|---|---|
| The motor will not work. | It will not run. | `correct` | `contradictory` | **`correct`** |
| The motor will not work. | The motor will work. | `contradictory` | `correct` | **`contradictory`** |
| The ice melts. | The ice turns into water. | `correct` | `irrelevant` | `irrelevant` |
| The ice melts. | The ice does not melt. | `contradictory` | `correct` | **`contradictory`** |
| Metal conducts electricity. | Electricity can pass through metal. | `correct` | **`correct`** | **`correct`** |
| Metal conducts electricity. | Metal is an insulator. | `contradictory` | `correct` | `correct` |

After the first two pairs we thought it had learned a shortcut, "a negation means contradictory". The fourth pair does not fit: the answer contains "not", but the model says `correct`. So we know that it does not use negation properly, but not why. Six examples cannot tell us more.

**4. There are few questions to learn from.** The training table has 4,288 answers but only 118 questions. That may be too little to learn what "opposite" means and apply it to a new question.

## Extra experiment: start from a model that knows contradiction

**Natural Language Inference (NLI)** is the task of deciding whether two sentences agree, contradict each other or are unrelated. We started from the same DistilBERT after it had been trained on 433,000 such pairs, and then fine-tuned it on our data in the same way. Only the starting point changed.

We added this **after** seeing the results above, because of the mistakes with contradictions. We tried it once, with a rule written before training: at least 0.03 above TF-IDF, and it becomes our grader.

| Seed | Normal start | NLI start |
|---|---|---|
| 42 | 0.326 | **0.395** |
| 43 | 0.290 | **0.371** |
| 44 | 0.311 | **0.383** |
| Average | 0.309 | **0.383** |

It is 0.032 above TF-IDF, so it passes the rule, but only just.

| 69 `contradictory` answers | Found | Wrongly called `correct` |
|---|---|---|
| TF-IDF with reference | 18 | 27 |
| Normal DistilBERT, three runs | 7, 2, 5 | 29, 37, 32 |
| **NLI start, three runs** | 13, 15, 12 | **15, 16, 12** |

**What improved:** the most dangerous mistake, accepting a wrong answer, happens about half as often as with TF-IDF. The NLI start was better than the normal start for all three seeds.

**What did not:**

- About half of the contradictory answers are called `partially_correct_incomplete` (33, 22 and 38 of 69). A wrong answer could still get some marks.
- It never finds `non_domain`.
- It still accepts "60 meters" where the answer is 40, and "Metal is an insulator" where metal conducts.

**How sure are we?** We drew 17 questions at random from the 17 validation questions, with repeats, 1,000 times. The NLI start beat TF-IDF in 71% of the draws. That is encouraging, not certain. The test tables in step 15 will give a better answer.

## Why we made these choices

**Why three seeds?** The same setup scored between 0.290 and 0.326 with only the random start changed. One run could have misled us.

**Why not keep the best epoch?** The first model scored 0.347 after epoch 3 and 0.326 after epoch 4. Choosing the epoch by its validation score would make the result look better than it is.

**Why report a result that did not win?** The goal was a fair comparison. It shows where the model fails, which tells us what to try next.

**Which model do we use now?** The NLI start with seed 42. That seed was chosen before training, and it is the first of the three, not picked for its score. The teacher still checks every grade.

## What this step cannot tell us

- We tried one set of training settings. Others might work better.
- The validation table has 17 questions and only 3 `non_domain` answers.
- We chose the NLI start after studying validation mistakes, so its validation score may be a little too kind.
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
python scripts/train_encoder.py --grader  # only the model that the website uses
python scripts/train_encoder.py           # the full experiment, about 40 minutes on an RTX 3050
```

If training stops, run the same command again. Finished models are skipped. Then open the notebook, run the first code cell and everything from section 3.

**The trained models are not on GitHub**, because each one is about 270 MB. The script creates them in `models/`. The page of the NLI model lists no license, so we do not share the model we trained from it.

**Expected output:** `49 passed`, and scores close to the table above. Small differences between computers are normal.

## Questions to practise

1. What do `[CLS]` and `[SEP]` do?
2. What is the difference between training from scratch and fine-tuning?
3. Why did DistilBERT have better accuracy but a lower Macro-F1 than TF-IDF?
4. What is NLI, and why did starting from it help?
5. Why do we train every setup three times?

## Next

Step 7 turns the label into marks. It also checks which expected concepts are in the answer.
