"""Read JSON fixtures for cross-model policy and evidence tests only."""
import json
from pathlib import Path


def read_cross_model_json(path: Path, *, encoding: str = "utf-8"):
    """Read the current source each time; preserve JSON and filesystem errors."""
    return json.loads(path.read_text(encoding=encoding))
