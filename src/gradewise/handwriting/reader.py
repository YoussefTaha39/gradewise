"""Read a photo: check it, clean it, find the lines and read each one with TrOCR.

Input:  photo, as an RGB array (see load_photo in cleanup.py)
Output: the text line by line with a confidence, or the reason why the photo was rejected

TrOCR has an encoder and a decoder. The encoder looks at one line image, and the decoder writes its
text one token at a time. The text is never corrected, because a spelling mistake belongs to the
student. The teacher confirms the text before it is graded.
"""

from dataclasses import dataclass

import numpy as np

from gradewise.config import load_settings
from gradewise.handwriting.cleanup import Cleaned, clean_photo
from gradewise.handwriting.lines import Box, LineFinder, cut_out
from gradewise.handwriting.quality import find_problem

BATCH = 4


@dataclass(frozen=True)
class Line:
    text: str
    confidence: float  # from 0 to 1
    box: Box
    uncertain: bool


@dataclass(frozen=True)
class PhotoText:
    """What was read from one photo."""

    lines: tuple[Line, ...] = ()
    problem: str = ""  # why there is no text
    note: str = ""  # something the teacher should look at

    @property
    def text(self) -> str:
        return "\n".join(line.text for line in self.lines)


class LineReader:
    """Holds TrOCR."""

    def __init__(self, model, processor, settings: dict):
        self.model, self.processor, self.settings = model, processor, settings

    @classmethod
    def load(cls, settings: dict) -> "LineReader":
        import torch
        from transformers import TrOCRProcessor, VisionEncoderDecoderModel

        model = VisionEncoderDecoderModel.from_pretrained(settings["model"]).eval()
        model = model.to("cuda" if torch.cuda.is_available() else "cpu")
        return cls(model, TrOCRProcessor.from_pretrained(settings["model"]), settings)

    def read(self, images: list[np.ndarray]) -> list[tuple[str, float]]:
        """Return the text and the average confidence per token of every line image."""
        import torch

        results = []
        for start in range(0, len(images), BATCH):
            pixels = self.processor(
                images=images[start : start + BATCH], return_tensors="pt"
            ).pixel_values.to(self.model.device)
            with torch.no_grad():
                output = self.model.generate(
                    pixels,
                    max_new_tokens=self.settings["max_new_tokens"],
                    num_beams=self.settings["num_beams"],
                    return_dict_in_generate=True,
                    output_scores=True,
                )
            texts = self.processor.batch_decode(output.sequences, skip_special_tokens=True)
            scores = output.sequences_scores.exp().tolist()
            results += [(text.strip(), score) for text, score in zip(texts, scores, strict=True)]
        return results


class PhotoReader:
    """Runs all steps. The models are loaded once, or replaced by stand-ins in tests."""

    def __init__(self, finder=None, reader=None, settings: dict | None = None):
        self.settings = settings or load_settings("handwriting_reader")
        self.finder = finder or LineFinder.load(self.settings["line_detector"])
        self.reader = reader or LineReader.load(self.settings)

    def clean(self, photo: np.ndarray) -> Cleaned:
        """Clean the photo the way configs/models.yaml says."""
        return clean_photo(photo, self.settings["straighten"], self.settings["even_light"])

    def read(self, photo: np.ndarray, check_quality: bool = True) -> PhotoText:
        """Read one photo. With check_quality=False, the teacher insists on a rejected photo."""
        problem = find_problem(photo) if check_quality else ""
        if problem:
            return PhotoText(problem=problem)

        cleaned = self.clean(photo)
        boxes, cut = self.finder.find(cleaned)
        if not boxes:
            return PhotoText(problem="No writing was found. Type the answer, or take a new photo.")

        limit = self.settings["uncertain_below"]
        read = self.reader.read([cut_out(cleaned.image, box) for box in boxes])
        lines = tuple(
            Line(text, confidence, box, uncertain=confidence < limit)
            for box, (text, confidence) in zip(boxes, read, strict=True)
        )
        note = f"Words cut off at the edge of the photo, and not read: {cut}." if cut else ""
        return PhotoText(lines=lines, note=note)
