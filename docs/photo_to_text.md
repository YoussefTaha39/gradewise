# From photo to text

**Status:** built. [Step 12](steps/step-12.md) measures the reading, and [step 13](steps/step-13.md) brings it to the website.

This page covers **paper exams** only. In online exams students type their answers, so these steps are skipped.

For a paper exam, the teacher photographs the answers and uploads them. GradeWise must turn each photo into text before it can grade anything, so a reading mistake here can become a grading mistake later.

## Steps

```mermaid
flowchart TD
    A[Teacher uploads photo] --> B[Check quality]
    B -->|Unclear| A
    B -->|Clear| C[Clean and straighten]
    C --> D[Find text lines]
    D --> E[TrOCR encoder]
    E --> F[TrOCR decoder]
    F --> G[Teacher checks text]
    G --> H[Grading engine]
```

| Step | What happens | Tool |
|---|---|---|
| 1. Upload | The teacher picks the student, adds a photo for each answer and marks the part to read | Flask, Pillow |
| 2. Quality check | Reject photos that are blurred, too dark or too small, and ask for a new one | OpenCV |
| 3. Clean-up | Even out shadows and fix the rotation | OpenCV |
| 4. Find lines | Detect words, group them into lines and sort them from top to bottom | docTR |
| 5. Read lines | Turn each line image into text | TrOCR |
| 6. Teacher check | Show the photo beside the text so the teacher can correct it | Web app |
| 7. Grade | Send the confirmed text to the grading engine | Short-answer or essay engine |

## Reading model: TrOCR

[TrOCR](https://huggingface.co/microsoft/trocr-base-handwritten) is a Transformer with both halves:

- **Encoder:** splits the line image into 16×16 patches and represents them with self-attention.
- **Decoder:** writes the text one token at a time, looking back at the image through cross-attention.

It reads **one line at a time**, which is why step 4 is needed. Its handwriting version was fine-tuned on English text from the IAM database, so Arabic handwriting needs a different model.

## Rules

1. **Never correct the student.** Our code changes nothing, but TrOCR itself sometimes writes the correct spelling. The teacher must compare the text with the photo.
2. **Mark uncertain lines.** Lines with low model confidence are highlighted for the teacher.
3. **Keep three things:** the photo, the text the model read and the text the teacher confirmed.
4. **Grade only confirmed text.**

## How it will be tested

| Question | Measure |
|---|---|
| How accurate is the reading? | Character Error Rate and Word Error Rate |
| How much do reading errors change grades? | Grade the same answers from exact text and from TrOCR text, then compare |
| Does clean-up help? | Error rate with and without step 3, on the same photos |
| How much work is left for the teacher? | Share of lines corrected |

SciEntsBank and ASAP-AES contain text only, with no photos of the papers. The team will need its own test set: handwritten copies of selected answers, photographed with phones, with the exact text written down. Use several writers and different lighting.

## Taking a good photo

- One answer per photo, with the whole answer visible
- Paper flat, camera directly above
- Even light, with no shadow across the text
- Dark pen on white or lined paper
- No notebook rings in the picture, or crop them away

## Privacy

Answer papers can show names, student numbers and handwriting. Uploaded photos stay out of Git, names should be covered in test photos, and nobody's paper is used without permission.

## Limits of the first version

English handwriting only. Drawings, tables, equations and crossed-out text are not handled. The teacher can type the answer when a photo cannot be read.

## Alternative considered

Vision-language models can read a whole page without a separate line-detection step. They are larger or run as paid services that would receive student papers, and they may correct the student's mistakes. They remain an option if TrOCR is not accurate enough on the team's test photos.
