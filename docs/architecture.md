# System architecture

**Status: planned design.** None of these components exists in code yet. Source: [project plan](GradeWise_Project_Plan.pdf), sections 4, 7 and 10.

## Components

```mermaid
flowchart LR
    T[Teacher] --> W[Flask web app]
    S[Student] --> W
    W <--> DB[(PostgreSQL)]
    W --> R{Question type}
    R -->|Short answer| SA[Short-answer engine]
    R -->|Essay| ES[Essay engine]
    SA --> G[Suggested grade]
    ES --> G
    G --> FB[Feedback generator]
    FB --> W
```

| Component | Responsibility | Planned tools |
|---|---|---|
| Web app | Login, exam setup, submission, teacher review | Flask, Flask-Login, Flask-WTF, Bootstrap |
| Short-answer engine | Classify correctness, check concepts, suggest marks | DistilBERT encoder, spaCy, scikit-learn |
| Essay engine | Extract features, predict a score | spaCy, Sentence Transformers, XGBoost |
| Feedback generator | Turn covered and missing concepts into text | FLAN-T5 encoder-decoder |
| Database | Store users, exams, answers and grade reviews | PostgreSQL, Flask-SQLAlchemy |

The grading engines stay separate from the web app. They can then be tested from a notebook or script, and the demo does not depend on the website working.

## Data model

```mermaid
erDiagram
    USERS ||--o{ EXAMS : creates
    USERS ||--o{ SUBMISSIONS : makes
    EXAMS ||--o{ QUESTIONS : contains
    EXAMS ||--o{ SUBMISSIONS : receives
    QUESTIONS ||--o{ RUBRIC_CRITERIA : "is marked by"
    QUESTIONS ||--o{ ANSWERS : has
    SUBMISSIONS ||--o{ ANSWERS : includes
    ANSWERS ||--o{ GRADE_REVIEWS : "is reviewed in"
```

| Entity | Key information |
|---|---|
| Users | Name, email, password hash, role (teacher or student) |
| Exams | Teacher, title, instructions, status, dates |
| Questions | Exam, type, prompt, maximum marks, reference answer |
| Rubric criteria | Question, description, marks, expected concepts |
| Submissions | Student, exam, submission time |
| Answers | Submission, question, response text, predicted score, feedback |
| Grade reviews | Answer, suggested score, teacher's score, reviewer, time |

Suggested and teacher-approved scores are stored separately. This keeps the teacher's decision final and makes the override rate measurable.
