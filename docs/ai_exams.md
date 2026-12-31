# Test exams about AI

Five exams with ten questions each, to test the website. Every question has a reference answer, a rubric with two concepts and three test answers.

| Exam | Taken | Papers after the setup |
|---|---|---|
| AI 1: Machine learning basics | Online | 3 |
| AI 2: Neural networks | Online | 3 |
| AI 3: Language and Transformers | Online | 3 |
| AI 4: Ideas of artificial intelligence | On paper | 0, the teacher adds photos |
| AI 5: Testing a model | On paper | 0, the teacher adds photos |

## Set up

```bash
python -m flask --app app add-ai-exams --clean
```

`--clean` **deletes all old exams of every teacher** with their answers, marks and photos. It lists them and asks first. Accounts stay, except the writers of the essay demo. Without `--clean`, the new exams are added next to the old ones. Run it again with `--clean` to start a test from the beginning.

The command also adds three students. They have the same password as `student@gradewise.test`, who has not answered anything yet.

| Student | Answers |
|---|---|
| `strong@gradewise.test` | Good answers |
| `halfway@gradewise.test` | Half of every answer |
| `wrong@gradewise.test` | Wrong answers, often with the right words |

## How well does the grader work on these questions?

The model learned from school science. AI is a new subject for it, so this is a useful check:

```bash
python scripts/check_ai_exams.py
```

| 150 test answers, 2 marks each | Result |
|---|---|
| Mark exactly as expected | 92 (61%) |
| Mark at most half a mark away | 138 (92%) |
| Good answers with full marks | 45 of 50 |
| Wrong answers that still get marks | 20 of 50, and 18 of them have a warning |

**Swapped facts are the main problem.** "Classification predicts a number and regression predicts a category" gets 1 of 2, because every word is right. The rubric finds no concept, so the teacher sees a warning. Two wrong answers get 1.5 of 2 without any warning.

**This is not a fair test of quality.** Claude wrote the questions, the references and the answers, so they are more regular than answers from real students. We also added missing wordings to the rubric after checking it with these answers, but before the model graded them. The answers themselves were not changed. The final evaluation in [step 15](steps/step-15.md) remains our main result.
