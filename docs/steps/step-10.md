# Step 10: Build online exams

**Result:** a teacher can create an exam with questions and rubrics and open it. A student can answer it online, with automatic saving, and hand it in. Answers are not graded yet.

## What we did

1. Built pages where teachers create, edit, open and close exams.
2. Built the exam page for students, which saves while they type.
3. Added a check page before handing in, because it cannot be undone.
4. Tested the rules with 26 new automated tests.
5. Tested the full path in a real browser with PostgreSQL, on computer and phone sizes.

| File | What it does |
|---|---|
| `app/exams.py` | Teacher pages: exams, questions, rubrics, opening and closing |
| `app/online.py` | Student pages: write, save, check and hand in |
| `app/text.py` | Cleans typed text before it is stored |
| `app/static/js/write.js` | Saves by itself and shows whether it worked |
| `app/static/js/concepts.js` | Adds and removes concepts in the question form |
| `tests/test_exams.py` | Tests for this step |
| `tests/conftest.py`, `tests/website.py` | What the website tests share |

## The path of an answer

```mermaid
sequenceDiagram
    participant S as Student's browser
    participant F as Flask
    participant D as PostgreSQL
    S->>S: Types, then stops for 1.5 seconds
    S->>F: Sends all answers
    F->>F: Is this a student? Is the form genuine?
    F->>D: Is the exam open? Is it not handed in yet?
    F->>D: Saves the text in the answers table
    F->>S: Saved at 01:18
```

If the connection is lost, the page says so and tries again every 5 seconds. The text stays on the page.

## The life of an exam

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Open: teacher opens it
    Open --> Draft: only if nobody has started
    Open --> Closed: unfinished answers are handed in
    Closed --> Open: teacher reopens it
```

Questions can change only in a draft. Otherwise, two students could get different questions in the same exam.

## How answers stay private

- **No page address contains the number of a submission.** The site looks for the submission of the person who is logged in. There is no number that a student could change to see someone else's answers.
- A teacher can open only their own exams. Any other exam shows "This page does not exist".
- The reference answer and the rubric are never sent to the student's browser.
- The server checks every rule again when it saves. Hiding a button is not protection, because a request can be sent without the button.

## Problems we planned for

| Problem | What happens |
|---|---|
| Two saves arrive at the same moment | Only one submission is created. We sent 10 at once to check |
| The teacher closes the exam while a student types | The last saved text is handed in, and the student is told |
| The student closes the page by accident | The browser asks first if something is not saved |
| The student writes code instead of an answer | It is shown as normal text and never runs |
| JavaScript does not work | The Save button still works |

Our tests also found a mistake of our own: typing "nan" as the marks crashed the page. It is fixed and has a test.

## Why we made these choices

**Why must a short answer have a concept?** Half of its marks come from the rubric ([step 7](step-07.md)). Without concepts, the system could not explain a mark.

**Why save automatically?** Losing an answer in an exam is worse than an extra request to the server.

**Why does the teacher close the exam by hand?** It is simple and clear for a first version. A timer would need decisions about time zones, late students and extra time.

## What is not there yet

- Answers are not graded, and teachers cannot read them on the website. That is step 11.
- Paper exams can be prepared but not opened until step 13. Essays can be written, but they get no suggested mark until step 14.
- Every student sees every open exam, because there are no classes.
- If a student uses two tabs, the last save wins.
- Questions stay in the order in which they were added.

## How to run it

```bash
pytest
python -m flask --app app run
```

**Expected output:** `161 passed`.

Try it with two people at once. Log in as the teacher in a normal window and as the student in a private window:

1. Teacher: create an exam, add two questions and open it.
2. Student: start the exam, type something and wait for "Saved at".
3. Student: reload the page. The answer is still there.
4. Teacher: close the exam. Then the student types again and sees that it is closed.

## Questions to practise

1. Follow an answer from the keyboard to the database. Which checks does it pass?
2. Why can a student not open another student's answers by changing the address?
3. Why does the server check the rules if the button is already hidden?
4. Why can questions not change after an exam is open?
5. What happens to an unfinished exam when the teacher closes it?

## Next

Step 11 grades the answers. The teacher sees the suggested marks in pencil and approves them in ink.
