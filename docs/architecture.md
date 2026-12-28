# System architecture

**Status:** the short-answer engine, the feedback, the database, the login, online exams, grade review, paper exams and essays exist in code ([steps 1 to 14](steps/)). Source: [project plan](GradeWise_Project_Plan.pdf), sections 4, 7 and 10.

## Components

```mermaid
flowchart TD
    S[Student] -->|Online: types answers| W[Flask web app]
    T[Teacher] -->|Paper: uploads photos| W
    W <--> DB[(PostgreSQL)]
    W -->|Paper only| O[Photo-to-text service]
    O --> V[Teacher checks text]
    W -->|Online| R{Question type}
    V --> R
    R -->|Short answer| SA[Short-answer engine]
    R -->|Essay| ES[Essay engine]
    SA --> G[Suggested grade]
    ES --> G
    G --> FB[Feedback generator]
    FB --> TR[Teacher reviews grade]
```

| Component | Responsibility | Planned tools |
|---|---|---|
| Web app | Login, exam setup, online exam page, photo upload, text check, grade review | Flask, Flask-Login, Flask-WTF, Bootstrap |
| Photo-to-text service | Clean the photo, find lines, read handwriting ([details](photo_to_text.md)) | OpenCV, docTR, TrOCR |
| Short-answer engine | Classify correctness, check concepts, suggest marks | DistilBERT encoder, spaCy, scikit-learn |
| Essay engine | Learn from essays that the teacher marked, then suggest marks for the others | spaCy, scikit-learn; XGBoost in the experiments |
| Feedback generator | Turn covered and missing concepts into text | Fixed sentences; FLAN-T5 can be switched on |
| Database | Store users, exams, answers and grade reviews | PostgreSQL, Flask-SQLAlchemy |

## Exam modes

The teacher chooses a mode when creating the exam.

| Step | Online | Paper |
|---|---|---|
| 1 | Student logs in and opens the exam | Teacher selects the student and question |
| 2 | Student types answers, which are saved as drafts | Teacher uploads and crops photos of each answer |
| 3 | Student hands in, or the teacher closes the exam | System reads the text and the teacher confirms it |
| 4 | Grading starts | Grading starts |
| 5 | Teacher approves or changes the grade | Teacher approves or changes the grade |
| 6 | Student sees approved grades and feedback, after the exam is closed | Student sees them online, or the teacher shares them |

After step 3 both modes store the same thing: the answer text. Everything that follows is shared.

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
    ANSWER_IMAGES ||--o{ PHOTO_LINES : contains
    ANSWERS ||--o{ GRADE_REVIEWS : "is reviewed in"
```

| Entity | Key information |
|---|---|
| Users | Name, email, password hash, role (teacher or student) |
| Exams | Teacher, mode (online or paper), title, instructions, status, dates |
| Questions | Exam, type, prompt, maximum marks, reference answer |
| Rubric criteria | Question, one expected concept with its accepted wordings. All concepts count equally |
| Submissions | Student, exam, status, who submitted it (student or teacher), time |
| Answers | Submission, question, final answer text, text read from the photo (paper only), label, suggested marks, concepts, feedback, warning |
| Answer images (paper only) | Answer, file name, page order, quality result |
| Photo lines (paper only) | Photo, text as TrOCR read it, confidence |
| Grade reviews | Answer, suggested marks, teacher's marks and feedback, reviewer, time. The newest one counts |

Suggested and teacher-approved scores are stored separately. This keeps the teacher's decision final and makes the override rate measurable.
