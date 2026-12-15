"""Live Web Demo cho sản phẩm LogiX-VN Capstone C-M3 (Day 28 Track 3)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import uvicorn

LAB = Path(__file__).resolve().parent.parent
if str(LAB) not in sys.path:
    sys.path.insert(0, str(LAB))

from logix.gen import load_slice  # noqa: E402
from logix.harness import load_parts, run_case  # noqa: E402

SLICE = load_slice(LAB / "data" / "my_slice")
CASES_BY_ID = {c["case_id"]: c for c in SLICE["cases"]}
PARTS = {
    "product": load_parts("product"),
    "v0": load_parts("baseline.product_v0"),
}

app = FastAPI(title="LogiX-VN · Capstone C-M3 Live Demo")


class RunCaseRequest(BaseModel):
    case_id: str = "C-028"
    version: str = "product"
    seed: int = 11


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return (Path(__file__).resolve().parent / "index.html").read_text(encoding="utf-8")


@app.get("/api/overview")
def overview() -> dict:
    res_dir = LAB / "results"
    sha = (LAB / "data" / "my_slice" / "manifest.sha256").read_text(encoding="utf-8").strip()
    return {
        "manifest": SLICE["manifest"],
        "manifest_sha256": sha,
        "cp1": _read_json(res_dir / "cp1_contracts.json"),
        "cp2": _read_json(res_dir / "cp2_chain.json"),
        "cp3": _read_json(res_dir / "cp3_attribution.json"),
        "cp4": _read_json(res_dir / "cp4_compare.json"),
        "cp5": _read_json(res_dir / "cp5_readiness.json"),
    }


@app.get("/api/cases")
def list_cases() -> list[dict]:
    return [
        {
            "case_id": c["case_id"],
            "kind": c["gold"]["kind"],
            "order_id": c["gold"]["order_id"],
            "outcome": c["gold"]["outcome"],
            "amount": c["gold"]["amount"],
            "tags": c["gold"]["tags"],
            "fault": c.get("fault"),
        }
        for c in SLICE["cases"]
    ]


@app.post("/api/run-case")
def execute_case(req: RunCaseRequest) -> dict:
    case = CASES_BY_ID.get(req.case_id)
    if case is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy ca {req.case_id}")
    if req.version not in PARTS:
        raise HTTPException(status_code=400, detail=f"Phiên bản không hợp lệ: {req.version}")
    trace = run_case(case, SLICE["world"], req.seed, PARTS[req.version])
    return {
        "version": req.version,
        "input": {
            "case_id": case["case_id"],
            "customer_id": case["customer_id"],
            "transcript": case["voice"]["transcript"],
            "blocks": case["receipt"]["blocks"],
            "fault": case.get("fault"),
        },
        "trace": trace,
    }


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8765, log_level="warning")
