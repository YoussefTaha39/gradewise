"""What the website tests share: a password, login and sign-up."""

PASSWORD = "a-long-password"


class StandIn:
    """Takes the place of the trained model and gives every answer the same label."""

    label = "correct"

    def predict(self, table):
        return [self.label] * len(table)


def log_in(client, role, password=PASSWORD, **options):
    data = {"email": f"{role}@gradewise.test", "password": password}
    return client.post("/login", data=data, **options)


def sign_up(client, **changes):
    data = {"role": "student", "name": "Mona", "email": "mona@example.com", "teacher_code": ""}
    data |= {"password": PASSWORD, "repeat": PASSWORD} | changes
    return client.post("/signup", data=data)
