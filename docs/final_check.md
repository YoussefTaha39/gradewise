# Final check

Run through this list on the computer that you will use in the discussion. The automated tests use stand-ins for the large models, so only this check shows that everything works with the **real** ones.

## Before you start

- [ ] `pytest` passes
- [ ] `python scripts/grade_example.py --question melting --answer "It becomes liquid." --steps` shows seven steps and **1 of 2**
- [ ] `python -m flask --app app init-db` lists `photo_lines`
- [ ] The website starts and the front page opens

## Online exam (step 11)

- [ ] Student hands in "It becomes liquid." for question 1 of Science sample A
- [ ] The suggestions appear after a short wait
- [ ] Question 1 gets **1 of 2**
- [ ] "They take water from the soil and carbon dioxide from the air. They do not need light." gets **2.5 of 3** and a warning about sunlight
- [ ] The teacher lowers the mark, corrects the feedback and approves all answers
- [ ] The student sees the marks only after the exam is closed

## Paper exam (step 13)

- [ ] A photo is uploaded and cropped, and its text appears
- [ ] A blurred photo is rejected with a reason
- [ ] The teacher corrects the text and sends it
- [ ] The suggestions appear, and the photo is shown beside the answer
- [ ] The student sees the marks and the photo

## Essays (step 14)

- [ ] `add-essay-demo` has been run once
- [ ] A student hands in one essay from `data/processed/essay_demo.txt` in the exam "Essay sample"
- [ ] A suggestion with a warning appears, close to the score in that file

## For the discussion

- [ ] The computer works without internet, because the models are already downloaded
- [ ] Both windows are ready: teacher in a normal window, student in a private one
- [ ] The demo photos are in a folder that is easy to find
