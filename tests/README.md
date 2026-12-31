# Tests

Tests are added in the same step as the code they check. Run them with `pytest`.

| File to add | Step | Checks |
|---|---|---|
| `test_data.py` | 1 | No answer appears in both training and test data |
| `test_text.py` | 2 | "not" is kept; empty text does not crash |
| `test_schema.py` | 2 | Marks and labels outside the agreed values are rejected |
| `test_config.py` | 3 | Settings load, and handwriting is never autocorrected |
| `test_metrics.py` | 4 | Scores match small examples worked out by hand |
| `test_baseline.py` | 4 | A negation is noticed, a blank answer is accepted, and a simple pattern is learned |
| `test_embeddings.py` | 5 | Texts keep their order, and equal answers have similarity 1 |
| `test_encoder.py` | 6 | The student's answer is never cut, rare labels weigh more, and a saved model gives the same labels |
| `test_concepts.py` | 7 | A negated concept is not covered; words from two statements are not joined |
| `test_marks.py` | 7 | Marks stay between 0 and the maximum; disagreements give a warning |
| `test_pipeline.py` | 7 | The full path works; a blank answer gets 0 |
| `test_feedback.py` | 8 | The template passes every rule; bad generated text is replaced by the template |
| `test_app.py` | 9 | Login, roles, and who may open which page |
| `test_exams.py` | 10 | Exams and rubrics are saved; answers cannot change after handing in; students never see each other's answers |
| `test_review.py` | 11 | Suggestions never reach students; marks appear only when all are approved; a missing model stops nothing |
| `test_handwriting.py` | 12 | Bad photos are rejected with a reason; turned photos are straightened; lines keep their order; cut-off words are left out |
| `test_paper.py` | 13 | Only confirmed text is graded; photos are private; files that are not photos are refused |
| `test_essays.py` | 14 | Kappa matches a hand calculation; no suggestion before 50 marked essays; every essay suggestion has a warning |
| `test_evaluation.py` | 15 | Errors are grouped correctly; a better model wins; test essays never influence a model |
| `test_train_script.py` | 16 | A fresh copy can create the grading model; a tested model is never replaced |
| `test_ai_exams.py` | after 16 | The five AI exams are complete; old exams are deleted only after a yes |
