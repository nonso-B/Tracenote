"""The single language-model interface (P2 NFR-03).

Every language-model call in Tracenote goes through an adapter defined here, so
the model can be replaced and the evaluation rerun. The default adapter is
NoModel: rule-based checks run with no language model at all.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Protocol


@dataclass
class SupportJudgment:
    supported: bool
    quoted_passage: Optional[str]   # must be copied word for word from the source text
    model_version: str


class LanguageModelAdapter(Protocol):
    name: str

    def judge_support(self, statement: str, source_text: str) -> SupportJudgment:
        """Does source_text support the statement? Quote the supporting passage."""


class NoModel:
    """No language model configured. Returns no judgment, so nothing is asserted."""
    name = "none"

    def judge_support(self, statement: str, source_text: str) -> SupportJudgment:
        return SupportJudgment(supported=False, quoted_passage=None, model_version="none")


def quote_exists(passage: Optional[str], source_text: str) -> bool:
    """Deterministic safeguard (T3): the quoted evidence must exist word for word in the source."""
    if not passage:
        return False
    squash = lambda s: " ".join(s.split())
    return squash(passage) in squash(source_text)


def get_adapter(settings: dict) -> LanguageModelAdapter:
    name = settings.get("language_model", {}).get("adapter", "none")
    if name == "none":
        return NoModel()
    raise ValueError(f"unknown language-model adapter: {name!r}. Register it in tracenote/adapters/lm.py.")
