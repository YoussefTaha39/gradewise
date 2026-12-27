# Step 9: Set up the website

**Result:** the website runs. Teachers and students can create accounts and log in, and each sees a different page. All eight database tables exist in PostgreSQL.

## What we did

1. Wrote the database tables from the design in [architecture.md](../architecture.md).
2. Built sign-up, login and logout for two roles.
3. Designed the site and built its first pages.
4. Wrote commands that prepare the database and add demo data.
5. Tested the site with 25 automated tests, on a real PostgreSQL server, and on computer and phone screen sizes.

| File | What it does |
|---|---|
| `app/__init__.py` | Builds the website, its security headers and its error pages |
| `app/models.py` | The database tables |
| `app/auth.py` | Sign-up, login, logout, and pages for one role only |
| `app/pages.py` | Front page, teacher page, exam page and student page |
| `app/commands.py` | `setup`, `init-db` and `add-demo` |
| `app/examples.py` | Real results shown on the front page |
| `app/templates/`, `app/static/` | Pages, design, fonts and Bootstrap |
| `tests/test_app.py` | Tests, with a small database in memory |

## The database

```mermaid
erDiagram
    USERS ||--o{ EXAMS : creates
    USERS ||--o{ SUBMISSIONS : "belong to"
    EXAMS ||--o{ QUESTIONS : contains
    EXAMS ||--o{ SUBMISSIONS : receives
    QUESTIONS ||--o{ RUBRIC_CRITERIA : "is marked by"
    QUESTIONS ||--o{ ANSWERS : has
    SUBMISSIONS ||--o{ ANSWERS : includes
    ANSWERS ||--o{ ANSWER_IMAGES : "is read from"
    ANSWERS ||--o{ GRADE_REVIEWS : "is reviewed in"
```

A line ending in a fork means "many": one exam contains many questions. The "many" side stores the ID of the "one" side, so each question has an `exam_id`. This is called a **foreign key**.

The database also protects the data itself. It refuses an unknown role or exam mode, two accounts with the same email, and two submissions by one student for the same exam.

## The design

**One idea runs through the site: pencil is a suggestion, ink is a decision.** A mark from the system is grey with a dashed circle. When a teacher approves it, it becomes red ink. This shows the main rule of GradeWise without explaining it.

- The pages look like exam papers: a red margin line with the marks, ruled lines for the answer, and booklet covers for login and exams.
- On the front page, visitors can approve or change a mark themselves. The answers, marks and warnings there are real results from step 7. A test compares them with `results/07_samples.csv`.
- The front page also shows three wrong answers that got marks, because a teacher should know the limits before using it.

## Why we made these choices

**Why PostgreSQL and not a file?** Many students can save answers at the same moment, and the tables depend on each other. PostgreSQL handles both and refuses broken data.

**Why are passwords hashed?** We store only a scrambled version that cannot be turned back into the password. If someone copied the database, they would not see any passwords.

**Why does a teacher need a code?** Without it, any student could sign up as a teacher. The code is in `.env`, not on GitHub.

**Why is a wrong email treated like a wrong password?** Different messages would let a stranger find out who has an account.

**Why are the fonts and Bootstrap in the repository?** The site then looks the same without internet, for example during the discussion.

**Why does the website not load the grading model yet?** It would make every start slow. Step 11 connects them.

## What is not there yet

- Teachers cannot create exams, and students cannot answer them. That is step 10. The demo exams come from a command.
- Every student sees every open online exam. There are no classes or groups.
- Nothing limits how often someone can guess a password, and there is no "forgot password". Both are needed before real use.
- If we change a table later, `init-db --reset` creates it again and **deletes all data**. A real product would use migrations.

## How to run it

PostgreSQL must be installed and running.

```bash
python -m flask --app app setup      # once: asks for your PostgreSQL password
python -m flask --app app add-demo   # once: asks you to choose a password for the demo accounts
python -m flask --app app run
```

Open http://127.0.0.1:5000 and log in as `teacher@gradewise.test` or `student@gradewise.test`. Press `Ctrl+C` to stop the site.

`setup` creates the database, the tables and the private `.env` file, and shows the teacher code.

**Expected output:** `135 passed` from `pytest`. The teacher sees two exams, and the student sees one.

## Questions to practise

1. What is a foreign key? Give an example from our tables.
2. Why are the suggested mark and the teacher's mark stored in different tables?
3. What does the database store instead of a password?
4. What happens when a student opens a teacher page?
5. Why is `.env` not on GitHub?

## Next

Step 10 lets teachers create exams and students answer them online.
