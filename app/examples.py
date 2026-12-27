"""Real results shown on the front page, copied from results/07_samples.csv.

A test compares them with that file, so the front page cannot promise more than we measured.
"""

QUESTION = "What happens to ice when it is heated, and why?"
MAX_MARKS = 2

ANSWERS = [
    {
        "text": "It becomes liquid.",
        "marks": 1,
        "covered": ["ice melts"],
        "missing": ["particles gain energy"],
        "feedback": "You are on the right track. You explained this: ice melts. "
        "Review this: particles gain energy.",
    },
    {
        "text": "The ice melts because its particles gain energy.",
        "marks": 2,
        "covered": ["ice melts", "particles gain energy"],
        "missing": [],
        "feedback": "Well done, your answer is correct. "
        "You explained this: ice melts and particles gain energy.",
    },
    {
        "text": "The ice does not melt because it is too cold.",
        "marks": 0,
        "covered": [],
        "missing": ["ice melts", "particles gain energy"],
        "feedback": "Your answer does not agree with the expected answer. "
        "Review this: ice melts and particles gain energy.",
    },
]

# Wrong answers that the system gave marks to, with the warning for the teacher.
WARNINGS = [
    {
        "text": "The salt evaporates and the water is left.",
        "marks": "1 of 2",
        "warning": "It gets marks, but no expected concept was found.",
    },
    {
        "text": "They take water from the soil and carbon dioxide from the air. "
        "They do not need light.",
        "marks": "2.5 of 3",
        "warning": "The answer seems to say the opposite of: sunlight.",
    },
    {
        "text": "Idk",
        "marks": "0.5 of 2",
        "warning": "It gets marks, but no expected concept was found.",
    },
]
