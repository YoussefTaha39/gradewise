"""Find which rubric concepts appear in the answer.

Input:  answer text and expected concepts
Output: covered and missing concepts

A concept is a short phrase. Other wordings can follow it, separated by " | ". A wording is found
when its words appear in one sentence of the answer in the same order. Word endings do not matter,
and small spelling mistakes in long words are accepted.

The words must belong to one statement. "Wood is denser and the stone is less dense" does not
cover "wood is less dense".

"The ice does not melt" does not cover "ice melts": both must have a negation, or neither.
"""

from difflib import SequenceMatcher
from functools import lru_cache
from itertools import pairwise

import spacy

from gradewise.preprocessing.text import clean_text

NEGATIVE = {"no", "never", "without", "cannot", "neither", "nor"}
SMALL_WORDS = {"DET", "PUNCT", "SPACE", "PART", "AUX"}


@lru_cache(maxsize=1)
def load_language():
    """Load spaCy once."""
    return spacy.load("en_core_web_sm")


def is_negative(token) -> bool:
    """True for words such as not, no and never."""
    return token.dep_ == "neg" or token.lower_ in NEGATIVE


def is_negated(token) -> bool:
    """True when a negation belongs to this word or to the verb it depends on."""
    current = token
    while True:
        if is_negative(current) or any(is_negative(child) for child in current.children):
            return True
        if current.pos_ in {"VERB", "AUX"} or current.head == current:
            return False
        current = current.head


def key_words(tokens) -> list:
    """Drop words that carry little meaning, such as "the" and "is"."""
    kept = [t for t in tokens if t.pos_ not in SMALL_WORDS and not is_negative(t)]
    return kept or [t for t in tokens if not t.is_punct]


def same_word(first, second) -> bool:
    """Compare two words, ignoring endings and small spelling mistakes in long words."""
    a, b = first.lemma_.lower(), second.lemma_.lower()
    if a == b or first.lower_ == second.lower_:
        return True
    if min(len(a), len(b)) < 6 or a[0] != b[0]:
        return False
    return SequenceMatcher(None, a, b).ratio() >= 0.9


def find(wanted: list, sentence: list) -> list:
    """Return the words of the sentence that match the wanted words in order, or nothing."""
    found, start = [], 0
    for word in wanted:
        for position in range(start, len(sentence)):
            if same_word(word, sentence[position]):
                found.append(sentence[position])
                start = position + 1
                break
        else:
            return []
    return found


def new_statements(tokens) -> int:
    """Count signs that another statement starts after the first word.

    The signs are a new subject, or a joined verb that comes right after a noun, as in
    "wood is denser and the stone IS less dense". Two signs are used because spaCy sometimes
    misses the subject.
    """
    count = 0
    for before, token in pairwise(tokens):
        subject = token.dep_ in {"nsubj", "nsubjpass"}
        joined_verb = token.dep_ == "conj" and token.pos_ in {"VERB", "AUX"}
        after_noun = before.pos_ in {"NOUN", "PROPN", "PRON"} and before.dep_ == "conj"
        count += subject or (joined_verb and after_noun)
    return count


def compare_concept(concept: str, answer) -> str:
    """Return "covered", "denied" (found with the opposite negation) or "missing"."""
    denied = False
    language = load_language()
    for wording in concept.split("|"):
        phrase = language(clean_text(wording))
        wanted = key_words(phrase)
        negative = any(is_negative(t) for t in phrase)
        for sentence in answer.sents:
            found = find(wanted, list(sentence))
            if not found:
                continue
            span = answer[found[0].i : found[-1].i + 1]
            if new_statements(span) > new_statements(phrase):
                continue  # the words come from two different statements
            if any(is_negated(t) for t in found) == negative:
                return "covered"
            denied = True
    return "denied" if denied else "missing"


def check_concepts(answer: str, concepts) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Return the covered and the missing concepts, each by its first wording."""
    document = load_language()(clean_text(answer))
    covered, missing = [], []
    for concept in concepts:
        name = concept.split("|")[0].strip()
        (covered if compare_concept(concept, document) == "covered" else missing).append(name)
    return tuple(covered), tuple(missing)


def find_denied(answer: str, concepts) -> tuple[str, ...]:
    """Return concepts that the answer seems to say the opposite of. They also count as missing."""
    document = load_language()(clean_text(answer))
    return tuple(
        concept.split("|")[0].strip()
        for concept in concepts
        if compare_concept(concept, document) == "denied"
    )
