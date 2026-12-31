# Results

Every result added here must state:

- the model and its settings
- the dataset split it was tested on
- the metric
- the baseline score on the same split

| Step | Model | Split | Metric | Score | Baseline |
|---|---|---|---|---|---|
| 3 | TrOCR base handwritten, one line per image | Our 6 photos, 3 writers | Character Error Rate, lower is better | 4% | 22% (full photo) |
| 4 | TF-IDF, answer only, Logistic Regression | Validation | Macro-F1 | 0.254 | 0.110 (majority class) |
| 4 | TF-IDF, answer only, SVM | Validation | Macro-F1 | 0.260 | 0.110 (majority class) |
| 4 | TF-IDF with reference, Logistic Regression | Validation | Macro-F1 | 0.277 | 0.110 (majority class) |
| 4 | TF-IDF with reference, SVM | Validation | Macro-F1 | 0.351 | 0.110 (majority class) |
| 5 | Sentence-BERT answer only, Logistic Regression | Validation | Macro-F1 | 0.305 | 0.351 (TF-IDF with reference, SVM) |
| 5 | Sentence-BERT answer only, SVM | Validation | Macro-F1 | 0.332 | 0.351 (TF-IDF with reference, SVM) |
| 5 | Sentence-BERT with reference, Logistic Regression | Validation | Macro-F1 | 0.299 | 0.351 (TF-IDF with reference, SVM) |
| 5 | Sentence-BERT with reference, SVM | Validation | Macro-F1 | 0.286 | 0.351 (TF-IDF with reference, SVM) |
| 6 | DistilBERT, average of 3 runs | Validation | Macro-F1 | 0.309 | 0.351 (TF-IDF with reference, SVM) |
| 6 | DistilBERT with question, average of 3 runs | Validation | Macro-F1 | 0.262 | 0.351 (TF-IDF with reference, SVM) |
| 6 | DistilBERT, balanced labels, average of 3 runs | Validation | Macro-F1 | 0.316 | 0.351 (TF-IDF with reference, SVM) |
| 6 | DistilBERT, NLI start, average of 3 runs | Validation | Macro-F1 | 0.383 | 0.351 (TF-IDF with reference, SVM) |
| 7 | Label and rubric together | Our first 24 sample answers | Average difference in marks, lower is better | 0.35 | None |
| 7 | Label and rubric together | 24 new sample answers, written after the code | Average difference in marks, lower is better | 0.40 | None |
| 8 | FLAN-T5 small, notes prompt, greedy | Our 48 sample answers | Texts that pass all rules | 44% | 100% (template) |
| 8 | FLAN-T5 small, notes prompt, 4 beams | Our 48 sample answers | Texts that pass all rules | 33% | 100% (template) |
| 8 | FLAN-T5 small, rewrite prompt, greedy | Our 48 sample answers | Texts that pass all rules | 25% | 100% (template) |
| 8 | FLAN-T5 small, rewrite prompt, 4 beams | Our 48 sample answers | Texts that pass all rules | 60% | 100% (template) |
| 12 | Photo reader without clean-up | Our 7 photos | Character Error Rate, lower is better | 5.5% | 8.1% (boxes by hand, 6 photos) |
| 12 | Photo reader, straightened and even light | Our 7 photos | Character Error Rate, lower is better | 9.0% | 8.1% (boxes by hand, 6 photos) |
| 12 | Photo reader without clean-up | 7 harder copies | Character Error Rate, lower is better | 56.6% | None |
| 12 | Photo reader, straightened and even light | 7 harder copies | Character Error Rate, lower is better | 10.4% | 56.6% (no clean-up) |
| 14 | Essays, regression with 14 features | Known topics, 5-fold | Average Kappa | 0.71 | 0.63 (number of words) |
| 14 | Essays, XGBoost with meaning | Known topics, 5-fold | Average Kappa | 0.75 | 0.75 (two people) |
| 14 | Essays, XGBoost with meaning | New topics, one left out each time | Average Kappa | 0.46 | 0.32 (number of words) |
| 14 | Essays, regression after 50 marked essays | 300 essays of the same topic, 20 draws | Average Kappa | 0.63 | None |
| **15** | **DistilBERT, NLI start** | **Final test, new answers** | **Macro-F1** | **0.511** | 0.432 (TF-IDF with reference, SVM) |
| **15** | **DistilBERT, NLI start** | **Final test, new questions** | **Macro-F1** | **0.514** | 0.351 (TF-IDF with reference, SVM) |
| **15** | **DistilBERT, NLI start** | **Final test, new subjects** | **Macro-F1** | **0.437** | 0.442 (TF-IDF with reference, SVM) |
| 15 | Essays, XGBoost with meaning | Final test, known topics | Average Kappa | 0.75 | 0.76 (two people) |
| 15 | Essays, XGBoost with meaning | Final test, new topics | Average Kappa | 0.45 | 0.30 (number of words) |
| 15 | Essays, regression after 50 marked essays | Final test | Average Kappa | 0.63 | 0.76 (two people) |

`16_ai_exams.csv` holds the marks for 150 answers of our [test exams about AI](../docs/ai_exams.md). It is an extra check, not a final test.

`06_predictions.csv` and `15_predictions.csv` contain answers from [SciEntsBank](https://github.com/myrosia/semeval-2013-task7), which is shared under a Creative Commons Attribution-ShareAlike license.
