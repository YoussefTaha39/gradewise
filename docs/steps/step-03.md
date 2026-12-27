# Step 3: Try reading handwriting

**Result:** TrOCR read our photos with 4% character errors when it was given one line at a time. We keep it for paper exams.

## What we did

1. Three people wrote six short answers by hand, and we photographed them.
2. We wrote down exactly what was on the paper, including mistakes.
3. TrOCR read each photo twice: the full photo, and only the box around the sentence.
4. We measured the errors and compared them with limits set before the test.

| File | What it does |
|---|---|
| `notebooks/03_handwriting_trial.ipynb` | Reads the photos and measures the errors |
| `src/gradewise/config.py` | Loads settings from `configs/models.yaml` |
| `tests/test_config.py` | 3 tests |

The photos are private, so they are not on GitHub.

## What we found

| Input | Character errors | Word errors | Read perfectly |
|---|---|---|---|
| Full photo | 22% | 45% | 1 of 6 |
| One line | **4%** | 15% | 3 of 6 |

The model and settings were the same. Only the input changed.

| Exact text | Read from one line | Confidence |
|---|---|---|
| the motor will not work | the motor will not work | 95% |
| The motor will still work | The **master** will still work | 68% |
| The harder coin will scrach the other | The harder coin **williscrach** the other | 68% |
| we evaporated the water | we evaporated **themalter** . | 64% |
| Because it had no vitamin C | Because it had no Vitamin C | 69% |
| The other 2 will stay lit | The Other 2 will stay lit . | 71% |

Capital letters and punctuation are ignored when counting errors.

**1. Finding the line matters most.** The full photo includes the notebook rings and parts of other lines. TrOCR was made for one line, so it invents words for the rest.

**2. On one line it did not correct the student.** The writer wrote "scrach". From the single line, TrOCR kept the mistake. From the full photo it wrote "scratch", which would have hidden it.

**3. A small error can change the answer.** "Motor" became "master". That is only a few characters, but the sentence now means something else. This is why the teacher checks the text before grading.

**4. Confidence is not a safe filter yet.** The three wrong readings had the lowest confidence, but the gap is tiny: 68% for a wrong one and 69% for a perfect one. The teacher must check every answer, not only the uncertain ones.

## Why we made these choices

**Why test this so early?** Paper exams depend on it. If TrOCR had failed, we would have changed the plan before building the website around it.

**Why set the limits first?** Choosing them after seeing the result would let us call any result a success. The limits were: up to 10% keep, 10% to 25% clean the photos first, more than 25% try another reader.

**Why Character Error Rate?** A word with one wrong letter counts as fully wrong in Word Error Rate. Character Error Rate shows how close the reading was. We report both.

## What this step cannot tell us

- Six photos from three writers can reveal a big problem, but they cannot prove that TrOCR works for every student.
- We marked the boxes by hand. Finding lines automatically may be less accurate, and step 12 must measure that.
- Every answer was one short line in fairly good light. Long answers, poor light and crossed-out words were not tested.

## How to run it

Put the photos and `labels.csv` in `data/raw/handwriting/`, open the notebook and choose **Run all**. The first run downloads about 1.3 GB.

**Expected output:** `CER on one line: 4%. Keep TrOCR.`

The line about `encoder.pooler` weights being `MISSING` is harmless, because reading text does not use that layer.

## Questions to practise

1. What is the difference between Character Error Rate and Word Error Rate?
2. Why did the full photo give worse results with the same model?
3. Why is it good that TrOCR kept "scrach"?
4. What do the encoder and the decoder each do in TrOCR?
5. Why does the teacher still check the text if the error rate is only 4%?

## Next

Step 4 builds the first grading models: a majority-class baseline and TF-IDF.
