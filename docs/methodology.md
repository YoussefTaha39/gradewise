# NLP methodology

**Status:** short answers ([steps 1 to 8](steps/)) and essays ([step 14](steps/step-14.md)) are built and measured. The final results are in [step 15](steps/step-15.md). Source: [project plan](GradeWise_Project_Plan.pdf), sections 5, 6, 11 and 13.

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
    E --> F[Logistic Regression or SVM]
    P --> T[DistilBERT encoder]
    F --> C[Correctness label]
    T --> C
    C --> M[Rubric and concept check]
    M --> G[Suggested marks]
    M --> D[Fixed sentences, or FLAN-T5 if switched on]
    D --> H[Feedback text]
```

| Technique | Role | Why it is considered |
|---|---|---|
| TF-IDF | Baseline representation | Shows how far word overlap alone can go |
| Sentence-BERT (`all-MiniLM-L6-v2`) | Semantic representation | Can match paraphrases that share few words |
| Cosine similarity | One input feature | Compares an answer with its reference |
| Logistic Regression or SVM | Correctness classifier | Quick to train on about 5,000 examples |
| DistilBERT, fine-tuned | Main correctness classifier | Attention can link words across both answers |
| Concept matching | Partial marks and feedback | Shows which expected ideas are missing |

Similarity is never used as the grade by itself. "The current increases" and "the current does not increase" look alike to many embedding models but deserve different marks.

## Transformers

### Encoder: understanding the answer

DistilBERT receives the two texts as one sequence:

```text
[CLS] reference answer [SEP] student answer [SEP]
```

1. The tokenizer splits the text into word pieces and maps them to token IDs.
2. Self-attention gives every token a vector that depends on all the others, in both answers.
3. A classification layer on the first token's vector produces five scores, one per label.
4. Softmax turns the scores into probabilities.

Sentence-BERT is also a Transformer encoder, but it reads each answer separately and compares the two vectors afterwards. DistilBERT reads them together, which should help with negation and contradiction. In [step 6](steps/step-06.md) this was true only when DistilBERT started from a model trained to recognize contradiction.

### Decoder: writing the feedback

FLAN-T5 is an encoder-decoder model. Its encoder reads a prompt with the question, covered concepts and missing concepts. Its decoder then generates the feedback one token at a time:

- **Masked self-attention** looks only at tokens already generated.
- **Cross-attention** looks back at the encoded prompt.

It is used with a prompt instead of fine-tuning because SciEntsBank and ASAP-AES contain no feedback text to train on.

**Result:** its best setup passed our written rules in 60% of the cases, below the 80% we had asked for. GradeWise therefore uses fixed sentences, and FLAN-T5 stays as an experiment. See [step 8](steps/step-08.md).

### Why these models

| Choice | Alternative | Reason |
|---|---|---|
| DistilBERT | BERT base | Smaller and faster, so experiments are cheaper |
| FLAN-T5 small | A decoder-only model such as GPT-2 | Trained to follow instructions, and shows cross-attention |
| Separate models | One generative model that also grades | A label can be measured against human labels; free text is harder to check |

### Experiments

| Question | Runs to compare | Kept the same |
|---|---|---|
| Does fine-tuning help? | TF-IDF, Sentence-BERT with a classifier, DistilBERT | Splits and metric |
| Does the question text help? | DistilBERT with and without the question | Model and training settings |
| Does beam search help? | `num_beams` 1 and 4 | Prompt and test cases |
| Is generated feedback better than a template? | FLAN-T5, fixed template | Test cases and scoring rules |

Settings are in [configs/models.yaml](../configs/models.yaml).

## Essays

| Feature group | Examples |
|---|---|
| Semantic | Essay embedding |
| Linguistic | Word count, sentence statistics, vocabulary |

Sentence-BERT `all-MiniLM-L6-v2` cuts off text after 256 word pieces. Longer essays are split into parts and their vectors are averaged.

Scores are put on one scale from 0 to 1, because each ASAP-AES prompt has its own range. XGBoost with embeddings reached a Kappa of 0.75 on known prompts, the same as two people, but only 0.46 on new ones. A teacher's own question is always new, so the website learns from the first 50 essays that the teacher marks. The dataset has no rubric concepts, so these are shown to the teacher but do not change the mark.

## Evaluation

| Task | Metrics | Why |
|---|---|---|
| Short answers | Macro-F1, precision, recall, accuracy | Macro-F1 gives rare classes equal weight |
| Essays | MAE, Quadratic Weighted Kappa, Pearson correlation | Measure error size and agreement with human markers |
| Feedback | Factual accuracy and concept coverage, scored with written rules | Fluent text can still be wrong |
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
| The decoder invents facts or concepts | Limit the prompt to checked concepts; fall back to the template |
| Human scores are inconsistent | Report agreement limits |
| The suggested grade is wrong or unfair | Never finalize a grade without a teacher |
