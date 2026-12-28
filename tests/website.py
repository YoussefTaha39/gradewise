"""What the website tests share: a password, login and sign-up."""

from gradewise.handwriting.lines import Box
from gradewise.handwriting.reader import Line, PhotoText

PASSWORD = "a-long-password"


class StandIn:
    """Takes the place of the trained model and gives every answer the same label."""

    label = "correct"

    def predict(self, table):
        return [self.label] * len(table)


class StandInReader:
    """Takes the place of docTR and TrOCR. It reads two lines, or rejects the photo."""

    problem = ""

    def read(self, photo, check_quality=True):
        self.shape = photo.shape
        if self.problem and check_quality:
            return PhotoText(problem=self.problem)
        box = Box(0, 0, 10, 10)
        return PhotoText(
            lines=(
                Line("It becomes liquid", 0.95, box, uncertain=False),
                Line("becouse it is warm", 0.6, box, uncertain=True),
            )
        )


def log_in(client, role, password=PASSWORD, **options):
    data = {"email": f"{role}@gradewise.test", "password": password}
    return client.post("/login", data=data, **options)


def sign_up(client, **changes):
    data = {"role": "student", "name": "Mona", "email": "mona@example.com", "teacher_code": ""}
    data |= {"password": PASSWORD, "repeat": PASSWORD} | changes
    return client.post("/signup", data=data)
