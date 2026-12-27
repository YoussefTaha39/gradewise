"""What the website tests share: a password, login and sign-up."""

PASSWORD = "a-long-password"


def log_in(client, role, password=PASSWORD, **options):
    data = {"email": f"{role}@gradewise.test", "password": password}
    return client.post("/login", data=data, **options)


def sign_up(client, **changes):
    data = {"role": "student", "name": "Mona", "email": "mona@example.com", "teacher_code": ""}
    data |= {"password": PASSWORD, "repeat": PASSWORD} | changes
    return client.post("/signup", data=data)
