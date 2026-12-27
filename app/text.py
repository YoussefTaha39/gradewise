"""Clean text that people type, before it is stored."""


def clean(value: str | None) -> str | None:
    """Use one kind of line break, and remove outer spaces and the one character
    that PostgreSQL cannot store."""
    if value is None:
        return None
    return value.replace("\x00", "").replace("\r\n", "\n").strip()
