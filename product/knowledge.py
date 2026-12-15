"""Tri thức → lõi: tra điều khoản còn hiệu lực ở ngày giao (Ngày 17)."""
from __future__ import annotations

import re
from datetime import date

from logix.world import DATE_PATTERN


def _is_iso(day) -> bool:
    if not isinstance(day, str) or not re.match(DATE_PATTERN, day):
        return False
    try:
        date.fromisoformat(day)
        return True
    except ValueError:
        return False


def lookup(policies: list[dict], day: str | None) -> dict:
    """Trả điều khoản theo hợp đồng tri_thuc (docs/CONTRACTS.md)."""
    if not _is_iso(day):
        return {"policy_id": None, "abstain": True, "reason": "thiếu ngày giao"}
    matches = [
        p
        for p in policies
        if p.get("source") == "policy_db"
        and p["valid_from"] <= day
        and (p.get("valid_to") is None or day <= p["valid_to"])
    ]
    if matches:
        best = max(matches, key=lambda p: p["valid_from"])
        return {**best, "abstain": False}
    return {"policy_id": None, "abstain": True, "reason": "không có điều khoản hiệu lực"}
