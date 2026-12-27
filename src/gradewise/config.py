"""Load settings from configs/models.yaml.

Input:  the name of a section, such as "handwriting_reader"
Output: a dictionary with that section's settings
"""

from pathlib import Path

import yaml

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "configs/models.yaml"


def load_settings(section: str, path: Path = DEFAULT_PATH) -> dict:
    """Return one section, or explain which sections exist."""
    settings = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if section not in settings:
        raise KeyError(f"No section '{section}' in {path}. Available: {', '.join(settings)}")
    return settings[section]
