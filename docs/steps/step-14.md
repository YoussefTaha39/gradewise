# Step 14: Score essays

**Result:** a computer agrees with people about as well as people agree with each other, but only on topics it has learned. On a new topic it is not good enough. So GradeWise learns from the teacher: after the teacher has marked 50 essays of a question, it suggests marks for the others.

## What we did

1. Loaded ASAP-AES: 12,972 different school essays on eight topics, scored by people.
2. Described each essay with 14 numbers, and with its meaning from Sentence-BERT.
3. Compared four kinds of models on known and on new topics.
4. Measured how many essays a teacher must mark before the suggestions are useful.
5. Tried to fool the scorer.
6. Connected the result to the website.

| File | What it does |
|---|---|
| `src/gradewise/data/asap.py` | Loads the essays and puts all scores on one scale |
| `src/gradewise/essay/features.py` | Describes an essay with numbers |
| `src/gradewise/essay/scorer.py` | The models, Kappa, and learning from the teacher |
| `src/gradewise/pipeline.py` | `grade_essay` suggests marks and warnings |
| `notebooks/06_essay_scoring.ipynb` | The measurements |
| `tests/test_essays.py` | Tests with made-up essays |
| `results/14_scores.csv`, `14_learning.csv`, `14_fooled.csv` | The results |

20% of the essays (2,595) were kept for the final test in step 15 and not used.

## What is Kappa?

Kappa measures how well two scorers agree. 1 is perfect, and 0 is what chance would give. **Large errors count much more than small ones.**

Four essays have the scores 0, 1, 2 and 3:

| Scorer | Scores | Average error | Exactly right | Kappa |
|---|---|---|---|---|
| Four small errors | 1, 0, 3, 2 | 1.0 | 0% | **0.60** |
| Two large errors | 2, 1, 0, 3 | 1.0 | 50% | **0.20** |
| Always the same score | 1, 1, 1, 1 | 1.0 | 25% | **0.00** |

The average error is the same for all three. Kappa shows the difference: the first scorer knows which essays are better, and the last one knows nothing.

## Results

**Decided before we saw any result:** the website suggests marks only where the average Kappa is at least 0.60 and no topic is below 0.40.

| Model | Known topics | New topics |
|---|---|---|
| Average score | 0.00 | 0.00 |
| Number of words only | 0.63 | 0.32 |
| Regression, 14 features | 0.71 | 0.45 |
| XGBoost, 14 features | 0.71 | 0.46 |
| Regression with meaning | 0.73 | 0.38 |
| **XGBoost with meaning** | **0.75** | 0.46 |
| *Two people* | *0.75* | |

- **Known topic:** the model has learned from other essays on the same topic.
- **New topic:** the model has only seen the seven other topics. This is what happens when a teacher writes a new question.

**1. On known topics, the best model agrees with people as well as they agree with each other.**

**2. On new topics, no model passes the rule.** The best average is 0.46, and one topic is as low as 0.21. A good result on known topics says nothing about a teacher's own question.

**3. The number of words alone reaches 0.63.** Longer essays usually get better scores, so much of the "intelligence" is counting.

**4. Meaning helps only on known topics.** It tells the model what good essays on *this* topic are about. That does not help with another topic.

### Learning from the teacher

A new topic becomes a known one when the teacher marks some essays. We trained on a few essays of one topic and tested on 300 others, 20 times for each topic.

| Marked essays | Average Kappa | Lowest topic |
|---|---|---|
| 10 | 0.44 | 0.33 |
| 20 | 0.56 | 0.45 |
| 30 | 0.60 | 0.48 |
| **50** | **0.63** | **0.51** |
| 100 | 0.66 | 0.52 |
| 200 | 0.68 | 0.56 |

30 essays reach the limit exactly, which could be luck. We chose **50**. The single worst case with 50 was still only 0.22, so bad luck with the first 50 essays is possible.

### Can it be fooled?

We changed 60 essays of each topic. A person would give both changed versions less.

| Version | Average score |
|---|---|
| As written | 58% |
| **All words in random order** | **59%** |
| **The whole essay twice** | **73%** |

Yes, easily. The 14 features see length, vocabulary and sentences, but not whether the text makes sense.

## What the website does

1. The teacher marks the first 50 essays of a question by hand. The page shows how many are missing.
2. After that, GradeWise suggests marks for the others.
3. **Every essay suggestion has a warning** that it comes from the form of the essay and not from its truth.
4. An essay that repeats its sentences gets a second warning.

The website uses the regression with 14 features. It learns in a few seconds, and we measured it with small numbers of essays.

## Why we made these choices

**Why not suggest marks for every essay?** The rule was set first, and new topics failed it. A wrong suggestion can influence the teacher.

**Why suggest marks at all, if it can be fooled?** On honest essays the agreement is useful, and a teacher reads every essay before approving. The warning says what the mark is based on.

**Why not use the best model on the website?** XGBoost with meaning needs many more essays than one teacher marks. We did not test it with 50.

**Why is the feedback empty?** The scorer cannot explain what is good or bad about the content, so the teacher writes it.

## What this step cannot tell us

- The essays are by students in grades 7 to 10. University essays are different.
- Each score comes from trained scorers with fixed rules. One teacher may be less consistent.
- Spelling mistakes are not counted, because we have no word list for it.
- We tested shuffled words only on the 14 features, not on the models with meaning.
- Few teachers have more than 50 essays on one question, so this helps mainly large courses.

## How to run it

Put `training_set_rel3.tsv` from [Kaggle](https://www.kaggle.com/c/asap-aes) in `data/raw/asap-aes/`. We do not share the essays, because everyone has to accept the rules of Kaggle first.

```bash
pytest
python -m flask --app app add-essay-demo
```

The second command adds an exam with 50 marked essays to your own website. Three new essays with their real scores are saved in `data/processed/essay_demo.txt`.

**Expected output:** `255 passed`. In our run, the three new essays had 2, 1 and 2 points from people, and GradeWise suggested 2, 1 and 2.5.

## Questions to practise

1. Explain Kappa with the example of the four essays.
2. Why is a new topic harder than a known one?
3. Why did we choose 50 essays and not 30?
4. Why does an essay with shuffled words keep its score?
5. Would you let this system grade without a teacher? Why not?

## Next

Step 15 runs the final evaluation, once, on the essays and answers that no model has seen.
