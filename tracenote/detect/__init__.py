"""S5 Detect discrepancies. One rule module per check."""
from __future__ import annotations

from . import allergy, attribution, diagnosis, dosage, measurement, medication, negative_finding
from .base import DetectContext

# (name shown to the reviewer, module)
RULES = [
    ("medication", medication),
    ("dosage", dosage),
    ("allergy", allergy),
    ("attribution", attribution),
    ("diagnosis", diagnosis),
    ("measurement", measurement),
    ("negative finding", negative_finding),
]


def run_rules(ctx: DetectContext):
    """Run every rule. Return (flags, checked, not_checked).

    A rule that is not implemented yet is reported in not_checked so the review
    screen can say what was not checked (P2 NFR-08) instead of skipping silently.
    """
    flags, checked, not_checked = [], [], []
    for name, module in RULES:
        try:
            flags.extend(module.check(ctx))
            checked.append(name)
        except NotImplementedError:
            not_checked.append(name)
    return flags, checked, not_checked


__all__ = ["run_rules", "DetectContext", "RULES"]
