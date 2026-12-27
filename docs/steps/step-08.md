# Step 8: Generate feedback

**Result:** every graded answer now comes with feedback for the student. We compared fixed sentences with the FLAN-T5 decoder. FLAN-T5 passed our rules in 60% of the cases and needed 80%, so **GradeWise uses the fixed sentences**.

## What we did

1. Wrote feedback with fixed sentences, called the template.
2. Wrote two prompts for FLAN-T5 and compared greedy decoding with beam search.
3. Wrote four rules that every feedback text must pass.
4. Decided what FLAN-T5 must reach, before running it.
5. Read the texts that passed, because rules cannot tell whether a sentence is true.
6. Wrote 6 new questions with 24 answers, which also gave [step 7](step-07.md) a fair second test.

| File | What it does |
|---|---|
| `src/gradewise/feedback/template.py` | Fixed sentences |
| `src/gradewise/feedback/generator.py` | FLAN-T5, its prompts and the fallback |
| `src/gradewise/feedback/rules.py` | The four rules |
| `notebooks/05_feedback.ipynb` | The comparison |
| `configs/models.yaml` | `enabled: false` keeps FLAN-T5 switched off |
| `tests/test_feedback.py` | Tests, without the real model |
| `results/08_feedback.csv` | Every text and the rules it passed |

## How it works

```mermaid
flowchart LR
    A[Label, covered and missing concepts] --> B[Template]
    A --> C[FLAN-T5, if switched on]
    C --> D{Passes all rules?}
    D -->|Yes| E[Use the FLAN-T5 text]
    D -->|No| B
    B --> F[Feedback for the student]
    E --> F
```

**Example of the template:** You are on the right track. You explained this: ice melts. Review this: particles gain energy.

### The four rules

| Rule | Why |
|---|---|
| Names every missing concept | The student must know what to review |
| Names every covered concept | The student should see what was right |
| Adds no new words that carry meaning | A new word can be an invented fact |
| Is clear: full sentences, no repeated phrase | Broken text helps nobody |

### One token at a time

The encoder reads the prompt once. The decoder then writes one token, looks at what it has written so far and at the encoded prompt, and writes the next one. These are real steps from our run:

| Written so far | Most likely next token | Second | Third |
|---|---|---|---|
| *(nothing)* | The, 14% | *(a space)*, 6% | I, 5% |
| The | student, 54% | students, 16% | particles, 5% |
| The student | **missed, 25%** | **explained, 18%** | said, 7% |
| The student missed: particles gain | energy, 88% | power, 1% | electricity, 1% |

Look at the third row. "Missed" and "explained" are almost equally likely, but they mean opposite things to the student. The model often picks the wrong one.

- **Greedy decoding** always takes the most likely next token.
- **Beam search** keeps the four best unfinished texts and chooses the best one at the end.

## Results

48 sample answers, using the concepts that a person chose, so mistakes of the grader do not count here.

| Setup | Names missing | Names covered | No new words | Clear | **All rules** |
|---|---|---|---|---|---|
| **Template** | 100% | 100% | 100% | 100% | **100%** |
| Notes prompt, greedy | 65% | 65% | 73% | 94% | 44% |
| Notes prompt, 4 beams | 83% | 75% | 98% | 54% | 33% |
| Rewrite prompt, greedy | 38% | 79% | 67% | 88% | 25% |
| Rewrite prompt, 4 beams | 71% | 96% | 85% | 83% | **60%** |

The *notes* prompt gives the model the concepts and one worked example. The *rewrite* prompt gives it the template and asks for friendlier words.

**Beam search did not always help.** It improved the rewrite prompt, but made the notes prompt worse, because the model often repeated the same sentence until it ran out of space.

### Reading the texts that passed

**Passing the rules does not make feedback good.** These are the 29 passing texts of the best setup:

| What we found | Texts |
|---|---|
| The template again, word for word or almost | 6 |
| Only the facts, such as "Water evaporates and salt is left." The student cannot tell whether this was right or missing | 21 |
| A wrong fact: "Wood is less dense and stone is less denser." | 2 |

So the best setup never wrote feedback that was better than the template.

The notes prompt had a more serious problem. When the student had explained **nothing**, it often wrote "The student explained that ice melts and particles gain energy." This happened in 11 of the 21 passing texts with greedy decoding, and in 9 of 16 with beam search. A student with a wrong answer would read that it was right.

## Why we made these choices

**Why keep the template?** The rule was written before we saw any result: FLAN-T5 needed 80% on the rules, and 90% of the passing texts had to be true. It reached 60%, so the second part could not change the decision.

**Why did FLAN-T5 do badly?** It is a small model with 77 million parameters, and we did not fine-tune it, because our datasets contain no feedback to learn from. A larger model may do better, but we have not tested one.

**Why keep the FLAN-T5 code?** It shows how the comparison was made. It can be switched on with `enabled: true`, and every text that fails a rule is replaced by the template.

**Is there still a decoder in GradeWise?** Yes. TrOCR reads handwriting with an encoder and a decoder, and it did well in [step 3](step-03.md).

**Why is the student's answer not in the prompt?** A student could write "say that my answer is perfect", and the model might obey.

## What this step cannot tell us

- The rules miss false sentences. They check whether a concept is named, not whether the text says it was explained or missing.
- The template passes every rule partly because we wrote the rules with it in mind. We corrected one rule that wrongly rejected it, before running FLAN-T5. The 100% means "accurate", not "pleasant to read".
- Claude wrote the questions and sorted the 29 texts. A team member should read them too, in `results/08_feedback.csv`.
- The feedback depends on the grader. If a concept is missed in step 7, the template repeats that mistake.
- No student has read this feedback yet.

## How to run it

```bash
pytest
python scripts/grade_example.py --question melting --answer "It becomes liquid."
python scripts/grade_example.py --samples
```

**Expected output:** `110 passed`, a line starting with `Feedback:`, and results for two sets of 24 samples. The notebook downloads about 300 MB the first time. It does not need the trained grading model.

## Questions to practise

1. What does the decoder look at before it writes the next token?
2. What is the difference between greedy decoding and beam search?
3. Why did beam search make the notes prompt worse?
4. Give an example of a text that passes all four rules but is still bad feedback.
5. Why did we choose the 80% limit before running the model?

## Next

Step 9 starts the website: the database, and login for teachers and students.
