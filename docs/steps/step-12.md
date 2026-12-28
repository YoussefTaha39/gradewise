# Step 12: Read answers from photos

**Result:** GradeWise can turn a photo of a handwritten answer into text. It checks the photo, cleans it, finds the lines and reads each one. On our normal photos, 9% of the characters were wrong, so it passed the limit of 10% that we set before. The teacher must still check every line.

## What we did

1. Wrote a check that rejects blurred, dark and small photos, with a reason.
2. Wrote a clean-up that straightens the photo and removes shadows.
3. Found the words with docTR and wrote our own code that joins them into lines.
4. Read each line with TrOCR and marked the uncertain ones.
5. Added a new photo of a page with five lines, and measured everything on seven photos.

| File | What it does |
|---|---|
| `src/gradewise/handwriting/quality.py` | Accepts or rejects a photo |
| `src/gradewise/handwriting/cleanup.py` | Straightens the photo and evens out the light |
| `src/gradewise/handwriting/lines.py` | Finds words and joins them into lines |
| `src/gradewise/handwriting/reader.py` | Runs all steps and reads with TrOCR |
| `scripts/read_photo.py` | Reads one photo and saves a picture of every stage |
| `notebooks/03b_photo_reader.ipynb` | The measurements |
| `tests/test_handwriting.py` | Tests with drawn pages, without the real models |
| `results/12_reading.csv`, `results/12_blur.csv` | What was read, and the errors |

The photos are private, so they are not on GitHub.

## How it works

```mermaid
flowchart LR
    A[Photo] --> B{Clear enough?}
    B -->|No| C[Reason for the teacher]
    B -->|Yes| D[Even out the light]
    D --> E[Straighten]
    E --> F[docTR finds words]
    F --> G[Leave out words cut off by the edge]
    G --> H[Join words into lines]
    H --> I[TrOCR reads each line]
    I --> J[Text with a confidence per line]
```

**Straightening.** When the lines are level, rows full of ink and empty rows follow each other suddenly. The code tries many angles and keeps the one where this is strongest. On copies of our photos that we turned ourselves, it found the angle to within about 0.1 degrees.

**Even light.** Every pixel is divided by the brightness of the paper around it. A shadow makes both darker, so it disappears.

**Joining words.** We go from left to right and compare each word with the *last* word of every line. This way, a line may slowly climb or fall.

## Which clean-up is best?

"Harder" photos are copies that we turned by 5 degrees and put a shadow on. **We decided before the final run:** the lowest error over all photos wins, and if a simpler option is less than 2 points worse, we take the simpler one.

| Clean-up | Normal photos | Harder photos | All |
|---|---|---|---|
| None | **5.5%** | 56.6% | 31.1% |
| Straightened | 10.7% | 26.6% | 18.6% |
| Even light | 6.1% | 55.8% | 30.9% |
| **Straightened and even light** | 9.0% | **10.4%** | **9.7%** |

The numbers are Character Error Rates, so lower is better. Both corrections together win clearly, and they are switched on in `configs/models.yaml`.

**But they are not free.** On good photos, no clean-up was better. The clean-up protects against bad photos, and good photos pay a small price for it.

### One page and six short photos

| Normal photos, with clean-up | Character errors | Lines |
|---|---|---|
| The new page with five lines | **0.5%** | 5 of 5 |
| The six short photos from step 3 | 18.8% | 5 extra lines in 6 photos |

On the short photos, the sentence itself was always found. The extra lines were **notebook rings and dots on the paper**, which docTR mistook for writing. TrOCR then invented text for them, such as "0-000".

We did not write a filter for this. A filter that removes small things could also remove a student's short word, and nobody would notice. In step 13 the teacher crops the photo to the answer instead.

## Other findings

**1. TrOCR sometimes corrects the student.** The writer wrote "involes", and TrOCR read "involves". In step 3 it kept "scrach". We cannot switch this off, so the teacher has to compare the text with the photo.

**2. Confidence does not find every mistake.** Of 16 lines, 11 had a mistake. Our limit of 80% marked 8 of them, and 3 were not marked. The line with "involves" had 90%.

**3. On unreadable lines, TrOCR invents text.** From one harder photo without straightening it wrote part of a Wikipedia menu ("What links here, Related changes, Upload file"). It has seen such text in training, and a decoder always writes something.

**4. The blur limit is careful.** Errors rose from 9% on sharp photos to 17% at the blur where the check starts to reject. They did not get much worse after that, so the check also rejects photos that could still be read. The teacher can insist on such a photo.

## A mistake we made and corrected

In our first run, straightening gave 44% errors on the six short photos, and no clean-up gave 5%. The photos show pieces of text cut off from the lines above and below. Our code left out words that touch the edge, but straightening makes the picture larger, so these words did not touch the edge any more. Now the code calculates where each word was in the original photo.

The first run also had no rule for straightening, and its harder copies contained cut-off text. We corrected both and ran everything again. The table above shows the second run.

## What this step cannot tell us

- **Seven photos from a few writers are not enough for a strong conclusion.** The page with five lines makes up more than half of all characters, and it was written clearly.
- We chose the clean-up on the same photos that we report. New photos may give a different result.
- The harder photos are artificial. Real bad photos have other problems too.
- Small changes matter: with boxes marked by hand, step 3 measured 4%. Now it was 8% with a slightly wider box around the same sentences.
- Slanted views from the side, crossed-out words, drawings and Arabic are not handled.
- How reading errors change the marks is measured in step 15.

## How to run it

```bash
pytest
python scripts/read_photo.py photo.jpg
python scripts/read_photo.py photo.jpg --stages
```

The first run downloads docTR (100 MB) and TrOCR (1.3 GB). `--stages` saves the photo, the cleaned photo, the marked lines and each line image in `data/processed/photo_stages/`, which is not on GitHub.

**Expected output:** `212 passed` from `pytest`, and one text line with a confidence for each written line.

## Questions to practise

1. Why do we need to find lines before TrOCR can read?
2. How does the code know that a photo is turned?
3. Why did we keep a clean-up that is worse on good photos?
4. Why is it a problem if the reader corrects a spelling mistake?
5. Why did we not remove small marks automatically?

## Next

Step 13 brings this to the website: the teacher uploads a photo, crops it, checks the text and sends it to the grading that already works.
