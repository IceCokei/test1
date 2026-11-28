"""Persist the best score between runs. No display or tkinter dependency."""

import json
from pathlib import Path

DEFAULT_PATH = Path.home() / ".tetris-best.json"


def load_best(path=DEFAULT_PATH) -> int:
    """The stored best score, or 0 when the file is missing, unreadable or malformed."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        value = int(data["best"])
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return 0
    return value if value > 0 else 0


def save_best(score: int, path=DEFAULT_PATH) -> int:
    """Store `score` when it beats the stored best, then return the best now on record."""
    best = load_best(path)
    if score <= best:
        return best
    target = Path(path)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps({"best": int(score)}), encoding="utf-8")
    except OSError:
        return best
    return int(score)
