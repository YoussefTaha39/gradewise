"""Written rules that every feedback text must pass.

Input:  feedback text, and what the grader found
Output: one True or False for each rule

The rules catch missing concepts, invented words and broken text. They cannot tell whether a
sentence is true, so a person must also read the texts.
"""

import re

from gradewise.data.checks import normalize
from gradewise.short_answer.concepts import check_concepts, load_language

# Words that any feedback may use without adding a new fact.
COMMON_WORDS = """
    able about add address again agree also answer be ask because check clear clearly complete concept consider
    correct cover describe detail do dont example expect expected explain explanation feedback forget full
    fully get give go good great have help idea improve include incomplete incorrect job keep know
    lack learn like look make mention miss missing more need next nice note part partially point
    question read reason remember review right say see sentence should show start state still
    student sure teacher tell thing think time topic track true try understand use very way well
    what why work write wrong yes yet your you
"""
COMMON = set(COMMON_WORDS.split())
MEANINGFUL = {"NOUN", "PROPN", "VERB", "ADJ", "ADV", "NUM"}


def words(text: str) -> set[str]:
    """Return the base form of every word that carries meaning."""
    document = load_language()(text)
    return {t.lemma_.lower() for t in document if t.pos_ in MEANINGFUL and t.is_alpha}


def new_words(text: str, *sources: str) -> set[str]:
    """Return words that are in the feedback but not in the material it was based on."""
    known = COMMON | words(" ".join(sources))
    known |= {word.lower() for source in sources for word in re.findall(r"\w+", source)}
    return words(text) - known


def names_all(text: str, concepts) -> bool:
    """True when every concept is in the text, word for word or in a close form."""
    plain = f" {normalize(text)} "
    return all(
        f" {normalize(concept)} " in plain or check_concepts(text, [concept])[0]
        for concept in concepts
    )


def is_clear(text: str) -> bool:
    """True for one to four full sentences without a repeated phrase."""
    tokens = re.findall(r"\w+", text.lower())
    phrases = [tuple(tokens[i : i + 4]) for i in range(len(tokens) - 3)]
    ends_well = text.strip().endswith((".", "!", "?"))
    return ends_well and 4 <= len(tokens) <= 80 and len(phrases) == len(set(phrases))


def check_rules(text: str, covered, missing, *sources: str) -> dict[str, bool]:
    """Check the text against every rule."""
    return {
        "names missing": names_all(text, missing),
        "names covered": names_all(text, covered),
        "no new words": not new_words(text, *covered, *missing, *sources),
        "clear text": is_clear(text),
    }
