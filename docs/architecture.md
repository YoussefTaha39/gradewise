# System architecture

**Status: planned design.** None of these components exists in code yet. Source: [project plan](GradeWise_Project_Plan.pdf), sections 4, 7 and 10.

## Components

```mermaid
flowchart TD
    T[Teacher] --> W[Flask web app]
    S[Student paper] -->|Photographed| T
    W <--> DB[(PostgreSQL)]
    W --> O[Photo-to-text service]
    O --> V[Teacher checks text]
    V --> R{Question type}
    R -->|Short answer| SA[Short-answer engine]
    R -->|Essay| ES[Essay engine]
    SA --> G[Suggested grade]
    ES --> G
    G --> FB[Feedback generator]
    FB --> W
```

| Component | Responsibility | Planned tools |
|---|---|---|
| Web app | Login, exam setup, photo upload, text check, grade review | Flask, Flask-Login, Flask-WTF, Bootstrap |
| Photo-to-text service | Clean the photo, find lines, read handwriting ([details](photo_to_text.md)) | OpenCV, docTR, TrOCR |
| Short-answer engine | Classify correctness, check concepts, suggest marks | DistilBERT encoder, spaCy, scikit-learn |
| Essay engine | Extract features, predict a score | spaCy, Sentence Transformers, XGBoost |
| Feedback generator | Turn covered and missing concepts into text | FLAN-T5 encoder-decoder |
| Database | Store users, exams, answers and grade reviews | PostgreSQL, Flask-SQLAlchemy |

Students do not need an account to submit, because the teacher uploads the papers. A student login is only for viewing approved grades and feedback.

The grading engines work on text and do not know whether it came from a photo. They stay separate from the web app, so they can be tested from a notebook or script, and the demo does not depend on the website working.

## Data model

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

| Entity | Key information |
|---|---|
| Users | Name, email, password hash, role (teacher or student) |
| Exams | Teacher, title, instructions, status, dates |
| Questions | Exam, type, prompt, maximum marks, reference answer |
| Rubric criteria | Question, description, marks, expected concepts |
| Submissions | Student, exam, uploading teacher, upload time |
| Answers | Submission, question, text read by the model, text confirmed by the teacher, predicted score, feedback |
| Answer images | Answer, file location, page order, quality result |
| Grade reviews | Answer, suggested score, teacher's score, reviewer, time |

Suggested and teacher-approved scores are stored separately. This keeps the teacher's decision final and makes the override rate measurable.
