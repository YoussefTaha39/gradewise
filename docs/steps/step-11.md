# Step 11: Connect grading and review

**Result:** online exams work from start to finish. The trained model suggests marks after a student hands in, the teacher approves or changes them, and the student sees only approved marks. This is **Milestone B**.

## What we did

1. Connected the website to the grading engine from [step 7](step-07.md), without changing the engine.
2. Moved the grading to the background, so nobody waits for the model.
3. Built the marking page, where a mark turns from pencil into ink when the teacher approves it.
4. Built the results page for students.
5. Wrote 25 automated tests, and ran the full demo in a browser with PostgreSQL.

| File | What it does |
|---|---|
| `app/grading.py` | Grades in the background and stores the suggestions |
| `app/review.py` | The teacher's decisions |
| `app/templates/review.html`, `app/static/js/review.js` | The marking page |
| `app/static/js/progress.js` | Reloads the exam page when the suggestions are ready |
| `app/models.py` | New rules: when a paper is marked, and when students may see it |
| `tests/test_review.py` | Tests for this step |

## The path of a mark

```mermaid
sequenceDiagram
    participant S as Student
    participant W as Website
    participant G as Grading thread
    participant T as Teacher
    S->>W: Hands in
    W->>G: Puts the paper in the queue
    W->>S: Your exam is handed in
    G->>G: Model gives a label, rubric check finds concepts
    G->>W: Stores suggested marks, feedback and warnings
    T->>W: Approves or changes each mark
    T->>W: Closes the exam
    W->>S: Shows the approved marks and feedback
```

## Two marks, two tables

| | Suggested mark | Final mark |
|---|---|---|
| Who gives it | The system | The teacher |
| Table | `answers` | `grade_reviews` |
| Can it change? | No | Yes. Every decision is kept, and the newest counts |
| Does the student see it? | Never | When it is released |

Because both are stored, the exam page can say how many suggestions the teacher changed. This is a useful measure of the system: if teachers change most marks, it does not save them time.

## When students see their marks

All three must be true:

1. The student has handed in.
2. The teacher has approved **every** answer. A half-marked exam would show a total that is too low.
3. The exam is **closed**. Otherwise, a student who finishes early could show the feedback to someone who is still writing.

## Why we made these choices

**Why grade in the background?** Loading the model takes several seconds. With one thread, the student gets an answer at once, and the model is in memory only once.

**Why can the teacher edit the feedback?** It is written from what the system found. If the system was wrong, the feedback is wrong too. When the teacher changes a mark but not the feedback, the page asks them to check it.

**Why does each answer need its own click?** An "approve all" button would be faster, but then nobody might read the answers. The warnings help only if the teacher looks.

**What if the model fails or is missing?** The answers are safe in the database. The teacher sees the problem, can ask again, or can mark by hand.

## What this step cannot tell us

- The suggestions are as good as in step 7, not better. The model still accepts many contradictory answers, so the warnings matter.
- A suggested mark can influence the teacher, even when it is wrong. We did not measure this.
- No real teacher or student has used the site yet.
- The automated tests use a stand-in for the model. The real model is checked by running the site.
- If the website stops while grading, the waiting papers are not graded by themselves. The **Suggest marks** button starts them again.
- Essays are marked by hand until step 14.

## How to run it

The trained model must be in `models/NLI-start` ([step 6](step-06.md)).

```bash
pytest
python -m flask --app app run
```

**Expected output:** `186 passed`.

## The demo, in 8 steps

Use a normal window for the teacher and a private window for the student.

1. Teacher: open **Science sample A**. If it is closed, reopen it.
2. Student: start it, or create a new student account if this one has already handed in.
3. Student: answer question 1 with "It becomes liquid."
4. Student: answer question 4 with "They take water from the soil and carbon dioxide from the air. They do not need light."
5. Student: hand in.
6. Teacher: open the exam and wait for the suggestions. Then open the student's paper.
7. Teacher: approve question 1. For question 4, read the warning, lower the mark and correct the feedback. Then mark the other answers.
8. Teacher: close the exam. The student opens it again and sees the marks in ink.

Step 7 is the most important moment. It shows what the model gets wrong, how the rubric notices it, and why a teacher decides.

## Questions to practise

1. Follow a mark from the model to the student. Where is it stored on the way?
2. Why are the suggested and the final mark in different tables?
3. Why does the student not see marks while the exam is open?
4. What happens if the grading model is missing?
5. What does it tell us if teachers change most of the suggestions?

## Next

Step 12 reads answers from photos of paper exams.
