# NLP methodology

**Status: planned method.** No model has been trained and no result has been measured. Source: [project plan](GradeWise_Project_Plan.pdf), sections 5, 6, 11 and 13.

## Preprocessing

| Step | Decision | Reason |
|---|---|---|
| Normalization | Clean whitespace, encoding and case | Removes differences that carry no meaning |
| Negation | Keep words such as "not" and "never" | Removing them can reverse an answer's meaning |
| Domain terms | Keep them unchanged | They are often the concept being marked |
| Transformer input | Clean lightly, with no stemming or stop-word removal | Sentence-BERT was trained on natural sentences |

## Short answers

```mermaid
flowchart LR
    A[Student answer] --> P[Preprocess]
    B[Reference answer] --> P
    P --> E[TF-IDF or Sentence-BERT]
    E --> F[Similarity features]
    F --> C[Classifier]
    C --> M[Rubric and concept check]
    M --> G[Suggested marks and feedback]
```

| Technique | Role | Why it is considered |
|---|---|---|
| TF-IDF | Baseline representation | Shows how far word overlap alone can go |
| Sentence-BERT (`all-MiniLM-L6-v2`) | Semantic representation | Can match paraphrases that share few words |
| Cosine similarity | One input feature | Compares an answer with its reference |
| Logistic Regression or SVM | Correctness classifier | Quick to train on about 5,000 examples |
| Concept matching | Partial marks and feedback | Shows which expected ideas are missing |

Similarity is never used as the grade by itself. "The current increases" and "the current does not increase" look alike to many embedding models but deserve different marks.

## Essays

| Feature group | Examples |
|---|---|
| Semantic | Essay embedding, relevance to the prompt |
| Linguistic | Word count, sentence statistics, vocabulary |
| Rubric | Content relevance, concept coverage |

An XGBoost regressor will be compared with a simpler regression baseline. Scores will be normalized per prompt because each ASAP-AES prompt has its own range.

## Evaluation

| Task | Metrics | Why |
|---|---|---|
| Short answers | Macro-F1, precision, recall, accuracy | Macro-F1 gives rare classes equal weight |
| Essays | MAE, Quadratic Weighted Kappa, Pearson correlation | Measure error size and agreement with human markers |
| Workflow | Teacher override rate, processing time | Show whether the tool is practical |

Rules for a fair result:

1. Keep test data out of training, tuning and model selection.
2. Compare every model with a baseline on the same test cases. For short answers, include a majority-class baseline.
3. Report unseen answers, unseen questions and unseen domains separately.
4. Report essay results per prompt, and separate within-prompt from unseen-prompt results.
5. Change one design choice at a time and report both runs. Keeping or removing negation words is the first candidate.
6. Show real errors and explain the pattern behind them.

## Known risks

| Risk | Response |
|---|---|
| A similar but wrong answer scores well | Add concept checks and teacher review |
| Datasets contain school-level answers, not university exams | State the limit; collect a small teacher-graded sample if possible |
| Human scores are inconsistent | Report agreement limits |
| The suggested grade is wrong or unfair | Never finalize a grade without a teacher |
