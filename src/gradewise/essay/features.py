"""Describe an essay with numbers.

Input:  essay texts
Output: a table with one row for each essay

The features describe length, vocabulary, sentences and kinds of words. None of them says whether
the essay is true or answers the question. That is why a person must read it.
"""

import numpy as np
import pandas as pd

from gradewise.preprocessing.text import clean_text
from gradewise.short_answer.concepts import load_language

CONNECTING = {
    "also", "although", "another", "because", "besides", "but", "consequently", "conclusion",
    "example", "finally", "first", "furthermore", "hence", "however", "instead", "last", "moreover",
    "nevertheless", "next", "second", "since", "so", "then", "therefore", "third", "though", "thus",
    "unless", "until", "when", "whereas", "while", "yet",
}  # fmt: skip
WORD_KINDS = {
    "nouns": {"NOUN", "PROPN"},
    "verbs": {"VERB", "AUX"},
    "adjectives": {"ADJ"},
    "adverbs": {"ADV"},
    "pronouns": {"PRON"},
}
NAMES = [
    "words", "sentences", "words per sentence", "letters per word", "different words",
    "word variety", "long words", "commas", "connecting words", *WORD_KINDS,
]  # fmt: skip


def describe(document) -> list[float]:
    """Return the features of one essay, in the order of NAMES."""
    words = [token for token in document if token.is_alpha]
    count = max(1, len(words))
    sentences = max(1, sum(1 for _ in document.sents))
    different = len({token.lemma_.lower() for token in words})
    return [
        len(words),
        sentences if words else 0,
        len(words) / sentences,
        sum(len(token) for token in words) / count,
        different,
        different / np.sqrt(2 * count),  # does not simply fall when an essay gets longer
        sum(len(token) >= 7 for token in words) / count,
        sum(token.text == "," for token in document) / count,
        sum(token.lower_ in CONNECTING for token in words) / count,
        *(sum(token.pos_ in kinds for token in words) / count for kinds in WORD_KINDS.values()),
    ]


def essay_features(essays) -> pd.DataFrame:
    """Describe many essays."""
    language = load_language()
    documents = language.pipe((clean_text(essay) for essay in essays), batch_size=64)
    return pd.DataFrame([describe(document) for document in documents], columns=NAMES)


def essay_vectors(essays, encoder, words_per_part: int = 150) -> np.ndarray:
    """Return the meaning of each essay as one Sentence-BERT vector.

    The model reads at most 256 word pieces, so longer essays are cut into parts and averaged.
    """
    parts, owners = [], []
    for number, essay in enumerate(essays):
        words = clean_text(essay).split() or [""]
        for start in range(0, len(words), words_per_part):
            parts.append(" ".join(words[start : start + words_per_part]))
            owners.append(number)
    vectors = np.asarray(encoder.encode(parts, normalize_embeddings=True, show_progress_bar=False))
    return pd.DataFrame(vectors).groupby(np.array(owners)).mean().to_numpy()
