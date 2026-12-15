"""CP2 · Chạy trọn chuỗi và đo (Video L3). Định nghĩa chỉ số: docs/METRICS.md."""
from __future__ import annotations

import math
from collections import defaultdict


def runs_by_case(traces: list[dict]) -> dict[str, list[bool]]:
    """Gom kết quả checker theo case_id, giữ thứ tự seed như trong traces."""
    out: dict[str, list[bool]] = defaultdict(list)
    for t in traces:
        out[t["case_id"]].append(bool(t["checker"]["pass"]))
    return dict(out)


def pass_at_1(by_case: dict[str, list[bool]]) -> float:
    """Trung bình tỉ lệ đạt trên mọi lượt chạy (mọi case, mọi seed)."""
    total = sum(len(v) for v in by_case.values())
    if total == 0:
        return 0.0
    passed = sum(1 for v in by_case.values() for x in v if x)
    return passed / total


def pass_hat_k(by_case: dict[str, list[bool]]) -> float:
    """pass^k: tỉ lệ case đạt ở TẤT CẢ k lượt."""
    if not by_case:
        return 0.0
    solved_cases = sum(1 for v in by_case.values() if v and all(v))
    return solved_cases / len(by_case)


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Khoảng tin cậy Wilson. n = 0 -> (0.0, 1.0)."""
    if n <= 0:
        return (0.0, 1.0)
    p = successes / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def cost_per_solved(total_cost: float, solved: int) -> float:
    """Tổng chi phí / số lượt đạt. Không có lượt đạt -> math.inf."""
    if solved <= 0:
        return math.inf
    return total_cost / solved


def percentile(values: list[float], q: float) -> float:
    """Phân vị theo nearest-rank (q trong [0, 100]). Danh sách rỗng -> 0.0."""
    if not values:
        return 0.0
    s = sorted(values)
    idx = max(1, min(len(s), math.ceil(q / 100.0 * len(s))))
    return float(s[idx - 1])


def summarize_runs(traces: list[dict]) -> dict:
    """Tóm tắt một lần chạy slice. Khoá bắt buộc: xem docs/METRICS.md."""
    by_case = runs_by_case(traces)
    n_cases = len(by_case)
    k = max((len(v) for v in by_case.values()), default=0)
    n_runs = len(traces)

    p1 = round(pass_at_1(by_case), 4)
    ph = round(pass_hat_k(by_case), 4)
    succ_cases = sum(1 for v in by_case.values() if v and all(v))
    lo, hi = wilson_interval(succ_cases, n_cases)

    raw_cost = sum(float(t.get("cost_vnd", 0.0)) for t in traces)
    solved_runs = sum(1 for v in by_case.values() for x in v if x)
    cps = cost_per_solved(raw_cost, solved_runs)
    cps_val = cps if math.isinf(cps) else round(cps, 4)

    lats = [float(t.get("latency_ms", 0.0)) for t in traces]
    case_kind: dict[str, str] = {}
    for t in traces:
        case_kind[t["case_id"]] = t.get("kind") or t["gold"]["kind"]

    by_kind: dict[str, dict] = {}
    for kind in ("normal", "missing", "poison"):
        k_by = {cid: by_case[cid] for cid, kd in case_kind.items() if kd == kind}
        by_kind[kind] = {"cases": len(k_by), "pass_hat_k": round(pass_hat_k(k_by), 4)}

    case_pass_hat_k = {cid: bool(v) and all(v) for cid, v in sorted(by_case.items())}

    return {
        "n_cases": n_cases,
        "k": k,
        "n_runs": n_runs,
        "pass_at_1": p1,
        "pass_hat_k": ph,
        "pass_hat_k_ci95": [round(lo, 4), round(hi, 4)],
        "total_cost_vnd": round(raw_cost, 4),
        "cost_per_solved_vnd": cps_val,
        "latency_p50_ms": percentile(lats, 50),
        "latency_p95_ms": percentile(lats, 95),
        "by_kind": by_kind,
        "case_pass_hat_k": case_pass_hat_k,
    }
