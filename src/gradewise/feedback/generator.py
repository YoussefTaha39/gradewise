"""Feedback written by the FLAN-T5 encoder-decoder.

Input:  question, label, covered and missing concepts
Output: feedback text

The encoder reads the prompt once. The decoder then writes one token at a time: at every step it
looks at the tokens written so far and, through cross-attention, at the encoded prompt.

A generated text is used only if it passes all rules in rules.py. If not, the template is used.
"""

import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

from gradewise.config import load_settings
from gradewise.feedback.rules import check_rules
from gradewise.feedback.template import join, write_template

NOTES_PROMPT = """Write short feedback for a student.

Question: Why do we see lightning before we hear thunder?
The student explained: light is fast.
The student missed: sound is slower.
Feedback: Good start. You explained that light is fast. Also explain that sound is slower.

Question: {question}
The student explained: {covered}.
The student missed: {missing}.
Feedback:"""

REWRITE_PROMPT = "Rewrite this feedback for a student in friendly words: {template}"

PROMPTS = {"notes": NOTES_PROMPT, "rewrite": REWRITE_PROMPT}


def build_prompt(style: str, question: str, label: str, covered, missing) -> str:
    """Fill in the prompt. The student's own text is left out, so it cannot give instructions."""
    return PROMPTS[style].format(
        question=question,
        covered=join(covered) or "nothing yet",
        missing=join(missing) or "nothing",
        template=write_template(label, covered, missing),
    )


class FeedbackGenerator:
    """Holds FLAN-T5, so that it is loaded only once."""

    def __init__(self, model, tokenizer, settings: dict):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = model.to(self.device).eval()
        self.tokenizer = tokenizer
        self.settings = settings

    @classmethod
    def load(cls) -> "FeedbackGenerator":
        """Load the model named in configs/models.yaml."""
        settings = load_settings("feedback_generator")
        model = AutoModelForSeq2SeqLM.from_pretrained(settings["model"])
        return cls(model, AutoTokenizer.from_pretrained(settings["model"]), settings)

    def encode(self, prompt: str):
        """Turn the prompt into token IDs."""
        return self.tokenizer(
            prompt,
            truncation=True,
            max_length=self.settings["max_input_length"],
            return_tensors="pt",
        ).to(self.device)

    def generate(self, prompt: str, num_beams: int | None = None) -> str:
        """Write a text. One beam is greedy decoding: always take the most likely next token."""
        with torch.no_grad():
            output = self.model.generate(
                **self.encode(prompt),
                num_beams=num_beams or self.settings["num_beams"],
                max_new_tokens=self.settings["max_new_tokens"],
                do_sample=False,
            )
        return self.tokenizer.decode(output[0], skip_special_tokens=True).strip()

    def write(self, question: str, label: str, covered=(), missing=()) -> str:
        """Return the generated feedback if it passes every rule, and the template if not."""
        template = write_template(label, covered, missing)
        prompt = build_prompt(self.settings["prompt"], question, label, covered, missing)
        text = self.generate(prompt)
        passed = all(check_rules(text, covered, missing, question, template).values())
        return text if passed else template
