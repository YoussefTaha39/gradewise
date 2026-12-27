# Step 2: Prepare the text

**Result:** two tested cleaning functions, and a fixed format for the website and the grading engine to share.

## What we did

1. Wrote `clean_text` for the Transformers and `simplify_text` for TF-IDF.
2. Measured what happens to real answers when common words are removed.
3. Looked at how spaCy and DistilBERT split a sentence into tokens.
4. Fixed the format of a grading request and a grading result.

| File | What it does |
|---|---|
| `src/gradewise/preprocessing/text.py` | The two cleaning functions |
| `src/gradewise/schema.py` | `GradingRequest` and `GradingResult` |
| `notebooks/02_text_preprocessing.ipynb` | Examples, the stop-word comparison and tokens |
| `tests/test_text.py`, `tests/test_schema.py` | 18 tests |

## Before and after

| Raw text | `clean_text` | `simplify_text` |
|---|---|---|
| `"  The ice doesn’t   melt "` | `The ice doesn't melt` | `the ice does not melt` |
| `"It CAN'T conduct\nelectricity."` | `It CAN'T conduct electricity.` | `it can not conduct electricity.` |

These two examples are made up to show messy typing.

## What we found

**1. The dataset was already clean.** `clean_text` changed 0 of 4,288 training answers. We keep it because answers typed on the website or read from photos will be messier.

**2. TF-IDF can lose the word "not".** It ignores single letters, so it turns "doesn't" into "doesn". Writing it as "does not" keeps the meaning. The training answers contain no "n't", but 66 contain "cannot", which becomes "can not".

**3. Removing common words hurts.** An answer is in conflict when another answer to the same question has the same text but a different label.

| Option | Training answers in conflict |
|---|---|
| Keep every word | 15 |
| Remove stop words, keep "not", "no" and "never" | 54 |
| Remove all stop words | 67 |

A real example, both without stop words:

| Answer | Label | Becomes |
|---|---|---|
| The motor will not work. | `contradictory` | motor work |
| The motor will still work. | `partially_correct_incomplete` | motor work |

Protecting "not" helps, but not enough. Words such as "still" matter too.

## Why we made these choices

**Why two functions?** TF-IDF only counts words, so "Ice" and "ice" would count as different words. Transformers were trained on natural sentences, so we give them the text almost as it was written.

**Why keep stop words?** The table above shows that removing them makes different answers look the same.

**Why no spelling correction?** A corrected answer is no longer the student's answer. It could hide the mistake being graded.

**Why no stemming?** It cuts words down, such as "melting" to "melt". Transformers do not need it. Step 7 will use spaCy lemmas where word forms matter.

**Why fix the format now?** The website and the grading engine can be built at the same time only if both know exactly what is sent and returned.

## The shared format

| `GradingRequest` | `GradingResult` |
|---|---|
| `question` | `suggested_marks` |
| `reference_answer` | `max_marks` |
| `student_answer` | `label` (none for essays) |
| `max_marks` | `covered_concepts` |
| `concepts` | `missing_concepts` |
| `question_type` | `feedback` |

It rejects impossible values, such as 3 marks out of 2. A blank answer is allowed, because students do leave questions empty. The engine does not know whether an exam was online or on paper.

`LABELS` moved from `scientsbank.py` to `schema.py`, because the website needs the labels but not the dataset code.

## What this step cannot tell us

- The conflict count shows lost information. It is not a model score. Step 4 will test the effect on a real model.
- Only the lowercase and negation rules were checked. Misspelled words stay as they are.

## How to run it

```bash
python -m spacy download en_core_web_sm
pytest
jupyter notebook notebooks/02_text_preprocessing.ipynb
```

Choose **Run all**. The DistilBERT cell downloads its tokenizer the first time.

**Expected output:** `25 passed`, and a conflict table showing 15, 54 and 67.

## Questions to practise

1. Why do we clean text differently for TF-IDF and for DistilBERT?
2. What goes wrong if we remove stop words? Give the motor example.
3. Why must "can't" be replaced before the general "n't"?
4. What do `[CLS]`, `[SEP]` and `##` mean?
5. Why do we not correct the student's spelling?

## Next

Step 3 tests whether TrOCR can read about 10 real photos of handwritten answers.
