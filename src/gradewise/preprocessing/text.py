"""Clean text while keeping negation words and domain terms.

Input:  raw answer text
Output: clean_text gives natural text for the Transformers,
        simplify_text gives lowercase text for TF-IDF
"""

STRAIGHT_QUOTES = {"’": "'", "‘": "'", "“": '"', "”": '"'}

# Order matters: "won't" and "can't" must be replaced before the general "n't".
NEGATIONS = {"won't": "will not", "can't": "can not", "cannot": "can not", "n't": " not"}


def replace_all(text: str, replacements: dict[str, str]) -> str:
    """Apply every replacement in order."""
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def clean_text(text: str) -> str:
    """Straighten quotes and fix spaces. The student's words, case and punctuation stay."""
    return " ".join(replace_all(text, STRAIGHT_QUOTES).split())


def simplify_text(text: str) -> str:
    """Clean, lowercase and write negations out in full, so that "not" is never lost."""
    return replace_all(clean_text(text).lower(), NEGATIONS)
