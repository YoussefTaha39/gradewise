# Step 7: Turn labels into marks

**Result:** one command grades a new answer. On 24 sample answers, 14 got exactly the marks we expected. The average difference was 0.35 marks, and all four wrong answers that got marks also got a warning.

## What we did

1. Wrote 6 questions with rubrics and 24 answers, before writing the matching code.
2. Wrote a check that finds the expected concepts in an answer.
3. Wrote a rule that turns the label and the concepts into marks.
4. Joined everything into one function and one command.
5. Read the mistakes and added warnings for the teacher.

| File | What it does |
|---|---|
| `src/gradewise/short_answer/concepts.py` | Finds covered, missing and denied concepts |
| `src/gradewise/short_answer/marks.py` | Calculates marks and warnings |
| `src/gradewise/pipeline.py` | Grades one answer from start to finish |
| `scripts/grade_example.py` | The command |
| `configs/sample_questions.yaml` | Our questions, rubrics and answers |
| `tests/test_concepts.py`, `test_marks.py`, `test_pipeline.py` | Tests, without the real model |
| `results/07_samples.csv` | The graded samples |

## How it works

```mermaid
flowchart TD
    A[Student's answer] --> B[NLI DistilBERT]
    A --> C[Concept check]
    B --> D[Label]
    C --> E[Covered, missing and denied concepts]
    D --> F[Marks]
    E --> F
    D --> G[Warning if they disagree]
    E --> G
```

### Finding concepts

A concept is a short phrase, with other wordings after ` | `:

```text
ice melts | turns into water | becomes water | becomes liquid
```

It counts as covered when:

- its words appear in the same order, in one statement of the answer
- the negation is the same: "The ice does **not** melt" does not cover "ice melts"

Word endings do not matter, because spaCy turns "melting" and "melts" into "melt". Small spelling mistakes in long words are accepted, such as "scrach".

### Calculating marks

Half of the marks come from the label and half from the rubric:

**marks = maximum × (label value + share of concepts covered) ÷ 2**

| Label | Value |
|---|---|
| `correct` | 1 |
| `partially_correct_incomplete` | 0.5 |
| `contradictory`, `irrelevant`, `non_domain` | always 0 marks |

Marks are rounded to the nearest half.

**Example:** "It becomes liquid.", for 2 marks. The label is `partially_correct_incomplete` (0.5), and 1 of 2 concepts is covered (0.5). So 2 × (0.5 + 0.5) ÷ 2 = **1 mark**.

### Warnings

The teacher is warned when an answer gets marks but

- seems to say the opposite of an expected concept
- covers no expected concept
- is called `correct` with fewer than half of the concepts

and when an answer gets 0 marks although at least half of the concepts were found.

## Results on the 24 samples

| Check | Result |
|---|---|
| Labels as expected | 14 of 24 |
| Concepts as expected | 51 of 56 |
| Marks exactly as expected | 14 of 24 |
| Average difference in marks | 0.35 |
| Marks too high / too low | 5 / 5 |

"Expected marks" are what the rule gives for the label and concepts that a person chose.

**The model is weak on contradictions here too.** It recognized 2 of 6. The other four got marks:

| Wrong answer | Label | Marks | Warning |
|---|---|---|---|
| They take water from the soil and carbon dioxide from the air. They do not need light. | `correct` | 2.5 of 3 | Says the opposite of: sunlight |
| Copper does not conduct electricity but plastic does. | `partially_correct_incomplete` | 1 of 3 | Says the opposite of: copper conducts electricity. No concept found |
| Wood is denser than water and the stone is less dense. | `correct` | 1 of 2 | No concept found |
| The salt evaporates and the water is left. | `correct` | 1 of 2 | No concept found |

Three of these swap two things: wood and stone, salt and water, copper and plastic. The words are right, but they are attached to the wrong thing. The model does not notice, but the rubric does.

**The concept check misses new wordings.** It did not find "salt is left" in "leaving the salt", or "circuit is broken" in "a gap in the circuit". A teacher can add these wordings to the rubric.

### A second test on new questions

In step 8 we wrote 6 more questions with 24 answers. The code, the rule and the warnings were not changed afterwards, so this test is fairer than the first one.

| Check | First 24 | New 24 |
|---|---|---|
| Labels as expected | 14 | 13 |
| Concepts as expected | 51 of 56 | 51 of 56 |
| Marks exactly as expected | 14 | 11 |
| Average difference in marks | 0.35 | 0.40 |
| Contradictory answers recognized | 2 of 6 | 1 of 6 |
| Contradictory answers that got marks | 4 | 4 |
| Of those, with a warning | 4 | 4 |

The results are close, and the warnings again caught every contradictory answer that got marks. The weakness is the same too: "Your mass decreases but your weight stays the same" got 1.5 of 3 marks, although it is the wrong way round. "Idk" got half a mark, also with a warning.

## Why we made these choices

**Why use both a label and concepts?** They fail in different ways. The label understands different wordings but misses swapped facts. The rubric notices swapped facts but misses new wordings.

**Why half and half?** We have no data that tells us the best mix. Equal parts is the simplest rule to explain, and a teacher can check it by hand.

**Why does a contradiction always get 0?** The answer says something false, even if it uses the right words.

**Why warn instead of taking marks away?** Both checks make mistakes. The teacher can decide in a few seconds, and an automatic penalty could be unfair.

## What this step cannot tell us

- Claude wrote the questions and the answers. Real answers from students are messier. The team should add its own.
- The first version of the concept check was right 48 of 56 times. We fixed a mistake that these samples showed us, so 51 of 56 is a little too kind. On 14 other sentences it was right 13 times.
- We added two of the warnings after reading these results, so "all four were warned" was not a fair test. The new questions above are fairer, but there are only four such answers there too.
- We found one rounding error of our own while checking the marks: 1.75 became 1.5 instead of 2. It is fixed and has a test.

## How to run it

The trained model from step 6 must be in `models/NLI-start`.

```bash
pytest
python scripts/grade_example.py --list
python scripts/grade_example.py --question melting --answer "It becomes liquid."
python scripts/grade_example.py --samples
```

**Expected output:** all tests pass. For the first set of samples, 14 of 24 labels, 51 of 56 concepts and 7 warnings. For the second set, 13 of 24, 51 of 56 and 8.

## Questions to practise

1. Calculate the marks for a `correct` answer that covers 1 of 3 concepts, out of 3.
2. Why does "The ice does not melt" not cover "ice melts"?
3. Why do we need concepts if the model already gives a label?
4. What kind of wrong answer does the model miss most?
5. Why does the teacher get a warning instead of an automatic 0?

## Next

Step 8 turns the covered and missing concepts into feedback for the student: first with fixed sentences, then with the FLAN-T5 decoder.
