"""Loads config/settings.toml."""
from __future__ import annotations

import tomllib
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PATH = ROOT / "config" / "settings.toml"


@lru_cache(maxsize=4)
def load(path: str | None = None) -> dict:
    with open(path or DEFAULT_PATH, "rb") as fh:
        return tomllib.load(fh)
