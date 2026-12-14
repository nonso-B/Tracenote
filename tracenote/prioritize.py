"""S6 Assign review priority (T3 Section 4.4)."""
from __future__ import annotations

from .models import ERROR_TYPES, PRIORITIES, Claim, Flag
from .normalize import HIGH_ALERT


def _shift(priority: str, steps: int) -> str:
    i = PRIORITIES.index(priority) + steps
    return PRIORITIES[max(0, min(len(PRIORITIES) - 1, i))]


def assign(flags: list[Flag], claims_by_id: dict[str, Claim]) -> list[Flag]:
    for flag in flags:
        base = flag.base_priority or ERROR_TYPES[flag.error_type][2]
        priority, rules = base, [f"base {base}"]

        involved = [claims_by_id[c] for c in (flag.claim_id, flag.source_claim_id) if c in claims_by_id]
        if any(c.subject in HIGH_ALERT for c in involved):
            raised = _shift(priority, -1)
            if raised != priority:
                priority = raised
                rules.append("high-alert medication: raised one level")

        if flag.link_strength == "Weak":
            lowered = _shift(priority, +1)
            if base == "Critical" and PRIORITIES.index(lowered) > PRIORITIES.index("High"):
                lowered = "High"  # floor for safety-critical types
            if lowered != priority:
                priority = lowered
                rules.append("weak evidence link: lowered one level")

        flag.priority = priority
        flag.priority_rule = "; ".join(rules)
    return sorted(flags, key=lambda f: PRIORITIES.index(f.priority))
