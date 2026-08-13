"""Run the fixture-only evals against an already-running local API; no secrets are read or printed."""
from __future__ import annotations
import json
import time
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
API = "http://localhost:8000/api/chat/stream"


def run_case(case: dict) -> dict:
    start = time.perf_counter()
    request = Request(API, data=json.dumps({"message": case["question"]}).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(request, timeout=60) as response:
            body = response.read().decode()
        events = [json.loads(line[6:]) for block in body.split("\n\n") for line in block.splitlines() if line.startswith("data: ")]
        tools = [event["plugin"] for event in events if event.get("event") == "tool_completed" and event.get("ok")]
        final = next((event for event in reversed(events) if event.get("event") == "final_response"), {})
        actual_count = final.get("results", {}).get("query", {}).get("rows", [{}])[0].get("count")
        decline = final.get("message") == "I can't answer that from this dataset."
        route_ok = tools == case["expected_tools"]
        correctness = decline if case.get("expect_decline") else (actual_count == case["expected_count"] if "expected_count" in case else bool(final))
        failure = next((event.get("code") for event in events if event.get("event") == "error"), None)
    except Exception as exc:  # records runtime failures for evaluator diagnosis
        tools, route_ok, correctness, decline, failure = [], False, False, False, type(exc).__name__
    return {"id": case["id"], "category": case["category"], "expected_tools": case["expected_tools"], "selected_tools": tools, "routing_correct": route_ok, "correctness": correctness, "declined": decline, "latency_ms": round((time.perf_counter() - start) * 1000, 2), "token_cost": None, "failure_reason": failure}


def main() -> None:
    cases = json.loads((ROOT / "questions.json").read_text())
    results = [run_case(case) for case in cases]
    summary = {"evaluation_dataset": "local fixture/test dataset; official Kaggle dataset unavailable at supplied URL", "cases": results, "routing_score": sum(r["routing_correct"] for r in results) / len(results), "correctness_score": sum(r["correctness"] for r in results) / len(results)}
    (ROOT / "results.fixture.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({"cases": len(results), "routing_score": summary["routing_score"], "correctness_score": summary["correctness_score"]}))


if __name__ == "__main__": main()
