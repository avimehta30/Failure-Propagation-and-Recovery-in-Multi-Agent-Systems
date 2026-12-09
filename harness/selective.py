"""Phase 2 runner: recover a finished fault run by redoing only what the dependency graph marks.

    python -m harness.selective selective runs/faults/T04__incorrect_result-F2__s0 [...]
    python -m harness.selective selective runs/faults/... --force

Method: selective, i.e. dependency-aware invalidation (see design_phase2.md).
Each writes runs/recovery/<faulty run>__<method>/{workspace/, trace.jsonl, metrics.json}.

The faulty run is read, never changed. The fault is removed (no FaultInjector). The ticket comes from the
faulty run's trace. Recovery never reads the fault event's `original` or `fact`, nor facts.json, hidden tests
or reference solutions; the retention check at the end is grading only and its result goes to metrics.json.
metrics.json is written last and atomically, so a half-finished run is never mistaken for a finished one.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import yaml

from agents.base import AgentRun
from agents.llm import LLM, RateLimitExhausted
from agents.orchestrator import Orchestrator
from agents.replay import ReplayOrchestrator
from harness.grading import run_hidden_tests
from harness.invalidation import analyse, close_over_steps, settle
from harness.ops import grade_ops
from harness.retention import check_retained
from harness.run_experiment import CONFIG, RUNS, metrics as phase1_metrics
from harness.staging import APPEND_ONLY, GuardedToolBox, rebuild_workspace, sent_by_run
from harness.tasks import load_task, make_workspace
from tracing.trace import Tracer, load_trace

METHODS = ("selective",)
STAGES = ["researcher", "planner", "executor"]
SENDS = ("outbox/sms.jsonl", "outbox/payments.jsonl")
KINDS = ("findings", "plan_steps", "edits", "script_runs")


def _write_json_atomic(path: Path, data: dict) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2))
    os.replace(tmp, path)


def _n_lines(path: Path) -> int:
    return len([l for l in path.read_text().splitlines() if l.strip()]) if path.exists() else 0


def _read(path: Path) -> str | None:
    return path.read_text() if path.is_file() else None


def run_selective(method: str, fault_run: Path, *, cfg: dict | None = None, llm=None,
                  runs_dir: Path = RUNS / "recovery", force: bool = False) -> dict:
    if method not in METHODS:
        raise ValueError(f"unknown method {method!r}; choose from {METHODS}")
    fault_run = Path(fault_run)
    faulty = json.loads((fault_run / "metrics.json").read_text())
    run_name = f"{faulty['run_name']}__{method}"
    run_dir = Path(runs_dir) / run_name
    if (run_dir / "metrics.json").exists() and not force:
        return json.loads((run_dir / "metrics.json").read_text())
    if run_dir.exists():
        shutil.rmtree(run_dir)                     # an unfinished earlier attempt (no metrics.json)

    cfg = cfg or yaml.safe_load(CONFIG.read_text())
    llm = llm or LLM(**cfg["llm"])
    task = load_task(faulty["task_id"])
    seed = faulty["seed"]
    ops = task.meta["kind"] == "ops"
    events = load_trace(fault_run / "trace.jsonl")
    start = time.perf_counter()

    rp = analyse(events)                           # ticket, marks, edits: all from the trace
    sent = sent_by_run(fault_run, seed)
    workspace = make_workspace(task, run_dir / "workspace", seed=seed)
    tracer = Tracer(run_name, run_dir / "trace.jsonl")
    tool_kw = dict(allow_run_script=ops, allow_visible_tests=cfg.get("run_visible_tests", False))
    orch_kw = dict(max_steps=cfg.get("max_steps", 10), seed=seed, ops=ops,
                   keep_full_results=cfg.get("keep_full_results", 2))

    info = {"kept_files": [], "kept_edits": 0, "kept_runs": 0, "review_revised": 0, "rebuild_ms": 0.0}
    tools = GuardedToolBox(workspace, tracer, already_sent=sent, **tool_kw)
    orch = ReplayOrchestrator(faulty["task_id"], rp.ticket, llm, tools, tracer, **orch_kw)
    latest = {}
    for e in events:
        if e["type"] in ("finding", "plan_step"):
            latest[(e["type"], e["content"]["id"])] = e["id"]
    orch.source_findings = {k[1]: v for k, v in latest.items() if k[0] == "finding"}
    orch.source_steps = {k[1]: v for k, v in latest.items() if k[0] == "plan_step"}
    result, task_input = _replay(method, task, seed, rp, orch, tools, tracer, fault_run, events, sent,
                                 workspace, tool_kw, info)
    grade = grade_ops(task, workspace, seed) if ops else run_hidden_tests(task, workspace)
    edits = [e["id"] for e in tracer.of_type("file_edit", "executor")]
    tracer.log("harness", "test_result", {k: grade[k] for k in ("passed", "test_results", "n_passed", "n_failed")},
               edits or [task_input])
    wall_ms = (time.perf_counter() - start) * 1000

    m = phase1_metrics(task, seed, run_name, cfg, tracer, result, grade, wall_ms, getattr(llm, "model", None))
    for stage in STAGES:                           # same shape as Phase 1, even for a stage that did not run
        m["agents"].setdefault(stage, {"steps": 0, "exhausted": False, "tokens_in": 0, "tokens_out": 0,
                                       "llm_latency_ms": 0.0, "tool_calls": 0})
    m["method"], m["fault"] = method, faulty.get("fault")
    m["recovery"] = _recovery_block(method, faulty, rp, tracer, m, workspace, tools, info, task, seed, run_dir,
                                    fault_run, rebuild_ms=info["rebuild_ms"])
    _write_json_atomic(run_dir / "metrics.json", m)
    return m


def _replay(method, task, seed, rp, orch, tools, tracer, fault_run, events, sent, workspace, tool_kw, info):
    mode = "review"
    start_files = {e["path"]: _read(workspace / e["path"]) for e in rp.edits}
    received = {f["id"]: f for f in rp.findings}

    findings = orch.repair_findings(rp.findings, set(rp.tainted_findings), rp.faulty_reads)
    changed_findings = {f["id"] for f in findings if received.get(f["id"]) != f}
    old_ids = [s["id"] for s in rp.plan]
    must_redo = set(rp.tainted_steps)
    plan, changed = orch.review_plan(findings, changed_findings, rp.plan, must_redo, mode)
    new_ids = [s["id"] for s in plan]
    info["review_revised"] = len(set(changed) & (set(old_ids) - must_redo)) if mode != "fresh" else 0

    if mode == "fresh":                            # every step is new: nothing from the faulty run is kept
        base = set(old_ids) | set(new_ids)
    else:
        base = set(changed) | must_redo | (set(old_ids) - set(new_ids))
    invalid = close_over_steps(plan, base)
    while True:                                    # fixed point: settle may invalidate more steps
        settlement = settle(rp, invalid, start_files)
        grown = close_over_steps(plan, invalid | settlement.invalid_steps)
        if grown == invalid:
            break
        invalid = grown
    todo = {i for i in new_ids if i in invalid}
    kept_files = list(dict.fromkeys(e["path"] for e in settlement.kept_edits))

    t0 = time.perf_counter()
    rebuild_workspace(task, seed, workspace, fault_run, events, settlement)
    info["rebuild_ms"] = (time.perf_counter() - t0) * 1000
    tools = GuardedToolBox(workspace, tracer, already_sent=sent, **tool_kw)   # the workspace was rebuilt
    orch.tools = tools
    already = sum(len(sent.get(n, [])) for n in SENDS)
    run = orch.execute(plan, todo, kept_files=kept_files, already_sent=already)
    info.update(kept_files=kept_files, kept_edits=len(settlement.kept_edits), kept_runs=len(settlement.kept_runs),
                tools=tools)
    result = SimpleNamespace(findings=findings, plan=plan, runs=orch.runs)
    return result, orch.task_input_id


def _recovery_block(method, faulty, rp, tracer, m, workspace, tools, info, task, seed, run_dir, fault_run,
                    rebuild_ms) -> dict:
    tools = info.get("tools", tools)
    events = tracer.events
    calls = [e for e in events if e["type"] == "llm_call"]
    stage_tokens = {s: sum(e["tokens_in"] + e["tokens_out"] for e in calls if e["agent"] == s) for s in STAGES}
    tokens = sum(stage_tokens.values())

    def fresh(kind):
        return sum(1 for e in events if e["type"] == kind and not e["content"].get("reused_from"))

    def reused(kind):
        return sum(1 for e in events if e["type"] == kind and e["content"].get("reused_from"))

    recomputed = {"findings": fresh("finding"), "plan_steps": fresh("plan_step"),
                  "edits": len(tracer.of_type("file_edit")), "script_runs": len(tracer.of_type("script_run"))}
    retained = {"findings": reused("finding"), "plan_steps": reused("plan_step"),
                "edits": info["kept_edits"], "script_runs": info["kept_runs"]}
    totals_before = {"findings": len(rp.findings), "plan_steps": len(rp.plan), "edits": len(rp.edits),
                     "script_runs": len(rp.script_runs)}
    rewritten = {e["content"]["path"] for e in tracer.of_type("file_edit")}
    new_sends = sum(_n_lines(workspace / "data" / n) for n in SENDS) - \
        sum(_n_lines(fault_run / "workspace" / "data" / n) for n in SENDS)
    retention = check_retained(task, seed, {"kept_files": info["kept_files"], "workspace": workspace})
    return {
        "method": method, "faulty_run": faulty["run_name"], "given_faulty_event_ids": rp.fault_ids,
        "faulty_run_success": faulty["task_success"], "fault_propagated": faulty.get("fault_propagated"),
        "recovered_success": m["task_success"],
        "recomputed_stages": [s for s in STAGES if any(e["agent"] == s for e in calls)],
        "retained": retained, "recomputed": recomputed, "totals_before": totals_before,
        "kept_files": info["kept_files"], "kept_files_touched": sorted(set(info["kept_files"]) & rewritten),
        "review_revised": info["review_revised"],
        "recovery_tokens": tokens, "recovery_llm_calls": len(calls),
        "recovery_llm_latency_ms": round(sum(e["latency_ms"] for e in calls), 1),
        "recovery_latency_ms": m["end_to_end_latency_ms"],
        "stage_tokens": stage_tokens, "total_tokens_with_faulty_run": faulty["total_tokens"] + tokens,
        # texts and payments only; a skipped payment's audit line is not a send
        "suppressed_sends": sum(x["path"] in {f"data/{n}" for n in SENDS} for x in tools.suppressed),
        "new_sends": new_sends,
        "irreversible_damage_from_faulty_run": faulty.get("irreversible_damage"),
        "overhead": {"trace_bytes": (run_dir / "trace.jsonl").stat().st_size, "trace_events": len(events),
                     "analysis_ms": round(rp.analysis_ms, 2), "rebuild_ms": round(rebuild_ms, 2)},
        "retention": retention,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("method", choices=METHODS)
    ap.add_argument("runs", nargs="+", type=Path, help="fault run folders, e.g. runs/faults/T04__...")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--runs-dir", type=Path, default=RUNS / "recovery")
    args = ap.parse_args(argv)
    cfg = yaml.safe_load(CONFIG.read_text())
    for run in args.runs:
        try:
            m = run_selective(args.method, run, cfg=cfg, runs_dir=args.runs_dir, force=args.force)
        except RateLimitExhausted as e:
            print(f"stopping: {e}. Rerun the same command later; finished model calls are cached.")
            return 2
        r = m["recovery"]
        print(f"{m['run_name']}: recovered={r['recovered_success']} tokens={r['recovery_tokens']} "
              f"recomputed={r['recomputed_stages']} kept_files={len(r['kept_files'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
