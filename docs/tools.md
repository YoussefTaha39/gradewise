# Tools

**Status: selected, not yet used in code.** Each tool has one clear job. A new dependency should replace one of these or do something none of them can.

## Data

| Tool | What we will use it for |
|---|---|
| pandas | Load, clean and join the datasets |
| NumPy | Hold feature arrays and embeddings |
| Hugging Face Datasets | Download SciEntsBank with its official splits |
| Matplotlib, Seaborn | Plot label counts, score distributions and confusion matrices |
| Jupyter | Explore data and record experiments |

## Photo to text

| Tool | What we will use it for | Why this one |
|---|---|---|
| Pillow, OpenCV | Open photos, check quality, straighten and clean | Standard image tools that run on a CPU |
| docTR | Find words and group them into lines | TrOCR reads only one line at a time |
| TrOCR (`trocr-base-handwritten`) | Read handwriting | A pretrained encoder-decoder for English handwriting |
| jiwer | Character and word error rates | Standard measures of reading accuracy |

## NLP

| Tool | What we will use it for | Why this one |
|---|---|---|
| spaCy (`en_core_web_sm`) | Tokens, sentences, lemmas, negation and phrase matching for rubric concepts | One pipeline covers all five needs |
| Sentence Transformers (`all-MiniLM-L6-v2`) | Turn answers into meaning vectors | Small enough to run on a laptop CPU |
| Hugging Face Transformers | Fine-tune the DistilBERT encoder and run the FLAN-T5 decoder | One library for tokenizers, models and training |
| PyTorch | Runs both Transformer models | Required by the libraries above |
| Accelerate, SentencePiece | Training support and the T5 tokenizer | Needed by the Transformers trainer and T5 |

spaCy covers what NLTK was listed for in the original proposal, so NLTK is not needed.

## Machine learning

| Tool | What we will use it for | Why this one |
|---|---|---|
| scikit-learn | TF-IDF, Logistic Regression, SVM, baselines, splits and metrics | One consistent interface for training and evaluation |
| XGBoost | Essay score regression | Handles mixed numeric features well |
| joblib | Save and load trained models | Works directly with scikit-learn |
| PyYAML | Read `configs/models.yaml` | Keeps settings out of the code |

scikit-learn also provides Macro-F1 (`f1_score`), Quadratic Weighted Kappa (`cohen_kappa_score` with `weights="quadratic"`) and group-aware splits (`GroupKFold`).

## Web application

| Tool | What we will use it for |
|---|---|
| Flask | Pages and routes |
| Flask-SQLAlchemy, psycopg | Database models and the PostgreSQL connection |
| Flask-Login | Teacher and student sessions |
| Flask-WTF | Form validation and CSRF protection |
| Bootstrap | Page layout and styling |
| PostgreSQL | Exams, answers, suggested grades and reviews |
| python-dotenv | Load secrets from a local `.env` file |

## Quality

| Tool | What we will use it for |
|---|---|
| pytest | Automated tests |
| Ruff | Formatting and code checks |
| Git, GitHub | Branches, pull requests and reviews |

## Left out for now

| Tool | When it would be added |
|---|---|
| SymPy | If typed math answers are added |
| Arabic language models | If Arabic answers are added |
| Arabic handwriting model | If Arabic papers are added |
