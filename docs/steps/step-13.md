# Step 13: Build paper exams

**Result:** a photographed answer reaches an approved grade. The teacher uploads a photo, marks the part to read, corrects the text and sends it to the same grading as online exams. This is **Milestone C**.

## What we did

1. Let teachers open paper exams and add a paper for each student.
2. Built the upload, with a tool to mark the part of the photo to read.
3. Connected the photo reader from [step 12](step-12.md), in the background.
4. Built a page that shows the photo beside the text, so the teacher can correct it.
5. Sent the confirmed text to the grading from [step 11](step-11.md), without changing the grading.
6. Wrote 29 automated tests, and ran the full path in a browser with a real photo.

| File | What it does |
|---|---|
| `app/paper.py` | The pages for paper exams, and private access to photos |
| `app/reading.py` | Stores photos safely and reads them in the background |
| `app/background.py` | Background work, shared by reading and grading |
| `app/templates/paper.html`, `app/static/js/paper.js` | The page for one paper, with the crop tool |
| `app/models.py` | New table `photo_lines` |
| `tests/test_paper.py` | Tests for this step |

## The path of a paper

```mermaid
flowchart TD
    A[Teacher chooses a student] --> B[Uploads a photo and marks the answer]
    B --> C{Clear enough?}
    C -->|No| D[Reason, and the choice to read it anyway]
    C -->|Yes| E[docTR and TrOCR read it]
    D -->|Read it anyway| E
    E --> F[Teacher corrects the text beside the photo]
    F --> G[Teacher confirms and sends]
    G --> H[Same grading as online exams]
    H --> I[Teacher approves the marks]
```

After "sends", paper and online exams are the same. This is why the plan kept the grading separate from the website: it only sees text and does not know where the text came from.

## Three texts are kept

| | Where | Can it change? |
|---|---|---|
| The photo | `uploads/`, with its name in `answer_images` | No |
| What TrOCR read | `photo_lines` and `answers.photo_text` | No |
| What the teacher confirmed | `answers.text` | Until the paper is sent |

Only the confirmed text is graded. The other two show later what the reader got wrong, and step 15 can use them.

## Why we made these choices

**Why does the teacher crop the photo?** In step 12, notebook rings and dots were read as text. Cropping solves this, and nothing disappears without the teacher noticing.

**Why does the page say "Compare every word"?** In step 12, TrOCR changed "involes" to "involves" with 90% confidence. The least certain lines are listed, but the others can be wrong too.

**Why keep the student's mistakes?** The answer must be graded as it was written.

**Why can a rejected photo still be read?** The blur check is careful and sometimes rejects photos that could be read. The teacher decides.

**Why can an exam with unsent papers not be closed?** Closing would grade text that nobody has checked.

## Protecting the photos

- Only the teacher of the exam can see a photo, and the student whose answer it is, after the paper was sent. Everyone else gets "This page does not exist".
- Photos are in `uploads/`, which is not on GitHub.
- Every photo is saved again from its pixels, under a random name. This removes hidden data, such as the place where it was taken, and anything in the file that is not a picture.
- Only real JPG and PNG pictures of at most 20 MB are accepted.
- When a paper is deleted, its photos are deleted from the disk.

## What this step cannot tell us

- The automated tests use stand-ins for the models. The real models are checked by running the site.
- Students need an account before a teacher can add their paper.
- One photo should hold one answer. A photo of a whole page must be uploaded once for each question and cropped each time.
- A paper cannot be corrected after it was sent. The teacher can still change the marks.
- iPhone photos in HEIC format must be saved as JPG first on a computer.
- We did not measure whether this is faster than grading on paper.

## How to run it

This step adds a table, so the database needs one command. **Your data stays.**

```bash
python -m flask --app app init-db
python -m flask --app app run
```

**Expected output:** the list of tables now includes `photo_lines`. `pytest` shows `241 passed`.

## The demo, in 6 steps

1. Write an answer to "What does iron need in order to rust?" on paper and photograph it.
2. Teacher: open **Science sample B** and click **Open exam to add papers**.
3. Choose the student and click **Add paper**.
4. Choose the photo for question 1, drag over the answer and click **Read this photo**.
5. Correct the text, click **Check and send**, and confirm.
6. Open the paper, approve the marks and close the exam. The student sees the marks and the photo.

## Questions to practise

1. Why does the grading not need to know that an answer came from a photo?
2. Which three texts are kept, and why?
3. What happens to a photo that is blurred?
4. How do we make sure that a student cannot see the photos of others?
5. Why is the text not graded immediately after it was read?

## Next

Step 14 scores essays.
