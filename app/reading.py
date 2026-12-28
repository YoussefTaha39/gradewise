"""Read uploaded photos in the background, and store photos safely.

Input:  the ID of an uploaded photo
Output: its lines in the database, and the text added to the answer for the teacher to check
"""

import uuid
from pathlib import Path

from flask import current_app

from app.background import BackgroundDesk
from app.extensions import db
from app.models import AnswerImage, PhotoLine
from app.text import clean

MAX_PIXELS = 100_000_000
MAX_TEXT = 20000


class ReadingDesk(BackgroundDesk):
    """Reads photos with docTR and TrOCR."""

    name = "reading"
    missing_message = "The photo file was not found. Upload it again."
    problem_message = "The photo was not read because of a problem. Try again, or type the answer."

    def load_model(self):
        # Imported here, because PyTorch would make every start of the website slow.
        from gradewise.handwriting.reader import PhotoReader

        return PhotoReader()

    def handle(self, image_id: int) -> None:
        from gradewise.handwriting.cleanup import load_photo
        from gradewise.handwriting.quality import PROBLEMS

        image = db.session.get(AnswerImage, image_id)
        if image is None or not image.is_waiting:
            return
        insist = image.quality == "insist"
        photo = load_photo(folder() / image.file_path)
        result = self.load().read(photo, check_quality=not insist)
        # Reading takes a moment. The teacher may have deleted the photo or sent the paper.
        db.session.rollback()
        image = db.session.get(AnswerImage, image_id, with_for_update=True)
        if image is None or image.answer.submission.status != "draft":
            return
        if result.problem:
            image.quality = next(code for code, text in PROBLEMS.items() if text == result.problem)
        else:
            image.quality = "read"
            image.lines = [
                PhotoLine(
                    position=position,
                    text=line.text,
                    confidence=line.confidence,
                    is_uncertain=line.uncertain,
                )
                for position, line in enumerate(result.lines, start=1)
            ]
            answer = image.answer
            answer.photo_text = add_text(answer.photo_text, result.text)
            answer.text = add_text(answer.text, result.text)
        db.session.commit()

    def failed(self, image_id: int) -> None:
        image = db.session.get(AnswerImage, image_id)
        if image is not None and image.is_waiting:
            image.quality = "failed"
            db.session.commit()


def add_text(before: str | None, new: str) -> str:
    """Put the text of the next photo below the text that is already there."""
    return "\n".join(part for part in (before, clean(new)) if part)[:MAX_TEXT]


def folder() -> Path:
    """Return the private folder for photos. Git ignores it."""
    path = Path(current_app.config["UPLOAD_FOLDER"])
    path.mkdir(parents=True, exist_ok=True)
    return path


def store_photo(file, crop: tuple[float, float, float, float]) -> str:
    """Check, crop and store an uploaded photo, and return its new file name.

    The picture is written again from its pixels. This leaves out hidden data, such as the place
    where the photo was taken, and anything in the file that is not a picture.
    """
    from PIL import Image, UnidentifiedImageError

    from gradewise.handwriting.cleanup import load_photo

    try:
        with Image.open(file, formats=("JPEG", "PNG")) as image:
            if image.width * image.height > MAX_PIXELS:
                raise ValueError("This picture is too large. Send a normal photo from a phone.")
        file.seek(0)
        photo = load_photo(file)
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError):
        raise ValueError(
            "This file cannot be opened as a photo. Use a JPG or PNG file. "
            "iPhone photos in HEIC format must be saved as JPG first."
        ) from None

    height, width = photo.shape[:2]
    left, top, right, bottom = crop
    part = photo[
        round(top * height) : round(bottom * height), round(left * width) : round(right * width)
    ]
    name = f"{uuid.uuid4().hex}.jpg"
    Image.fromarray(part).save(folder() / name, "JPEG", quality=92)
    return name


def delete_files(names) -> None:
    """Remove photos from the disk. Call this after the database commit."""
    for name in names:
        (folder() / name).unlink(missing_ok=True)


def desk() -> ReadingDesk:
    return current_app.extensions["reading"]
