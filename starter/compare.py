"""CP4 · So có cặp trước và sau khi sửa, trên CÙNG manifest (Video L3, N20, N23)."""
from __future__ import annotations

import math
from math import comb


def paired_table(before: dict[str, bool], after: dict[str, bool]) -> dict[str, int]:
    """Bảng 2×2 theo case (pass^k). Chỉ xét case có ở cả hai bên.

    Khoá: both_pass, both_fail, fixed (trượt -> đạt), broken (đạt -> trượt).
    """
    out = {"both_pass": 0, "both_fail": 0, "fixed": 0, "broken": 0}
    for cid in set(before) & set(after):
        b, a = bool(before[cid]), bool(after[cid])
        if b and a:
            out["both_pass"] += 1
        elif not b and not a:
            out["both_fail"] += 1
        elif not b and a:
            out["fixed"] += 1
        else:
            out["broken"] += 1
    return out


def mcnemar_exact_p(fixed: int, broken: int) -> float:
    """p-value hai phía của kiểm định McNemar chính xác (nhị thức, p = 0,5). Không có cặp lệch -> 1.0."""
    n = fixed + broken
    if n == 0:
        return 1.0
    m = min(fixed, broken)
    tail = sum(comb(n, i) for i in range(m + 1)) / (2 ** n)
    return min(1.0, 2.0 * tail)


def same_manifest(sha_before: str, sha_after: str, frozen_sha: str) -> bool:
    """Luật "không dời cột gôn": cả hai lần chạy dùng đúng manifest đã đóng băng."""
    b = (sha_before or "").strip()
    a = (sha_after or "").strip()
    f = (frozen_sha or "").strip()
    return bool(f) and b == a == f


def compare_runs(before: dict, after: dict, sha_before: str, sha_after: str, frozen_sha: str) -> dict:
    """before/after: kết quả summarize_runs. Trả bảng so sánh cho results/cp4_compare.json."""
    b_cases = before["case_pass_hat_k"]
    a_cases = after["case_pass_hat_k"]
    pt = paired_table(b_cases, a_cases)
    mp = round(mcnemar_exact_p(pt["fixed"], pt["broken"]), 6)
    d_ph = round(after["pass_hat_k"] - before["pass_hat_k"], 4)
    c_b = before["cost_per_solved_vnd"]
    c_a = after["cost_per_solved_vnd"]
    if math.isinf(c_b) or math.isinf(c_a):
        d_cps = 0.0 if c_b == c_a else (c_a - c_b)
    else:
        d_cps = round(c_a - c_b, 4)
    regressed = sorted(cid for cid in set(b_cases) & set(a_cases) if b_cases[cid] and not a_cases[cid])
    return {
        "same_manifest": same_manifest(sha_before, sha_after, frozen_sha),
        "paired": pt,
        "mcnemar_p": mp,
        "delta_pass_hat_k": d_ph,
        "delta_cost_per_solved_vnd": d_cps,
        "regressed_cases": regressed,
    }
