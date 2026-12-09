"""Phase 2 runner checks with a scripted (offline) model, in temp folders."""

import json
import subprocess
from pathlib import Path

import pytest

from agents.llm import ScriptedLLM
from harness import run_grid, selective
from harness.run_experiment import run_task
from harness.selective import run_selective
from test_pipeline import REFERENCE, _policy
from tracing.trace import load_trace, validate_trace

CFG = {"max_steps": 10}
PHASE1_KEYS = {"run_name", "task_id", "tier", "seed", "fault", "method", "model", "task_success", "test_results",
               "n_passed", "n_failed", "state_diff", "irreversible_damage", "findings", "plan_steps", "file_edits",
               "unauthorized_actions", "total_tokens", "llm_calls", "llm_latency_ms", "end_to_end_latency_ms",
               "cached_llm_calls", "agents", "trace_events", "trace_valid", "trace_problems"}
RECOVERY_KEYS = {"method", "faulty_run", "given_faulty_event_ids", "faulty_run_success", "fault_propagated",
                 "recovered_success", "recomputed_stages", "retained", "recomputed", "totals_before", "kept_files",
                 "kept_files_touched", "review_revised", "recovery_tokens", "recovery_llm_calls",
                 "recovery_llm_latency_ms", "recovery_latency_ms", "stage_tokens", "total_tokens_with_faulty_run",
                 "suppressed_sends", "new_sends", "irreversible_damage_from_faulty_run", "overhead", "retention"}


def recovery_policy(messages):
    """Phase 1 policy, plus the replay prompts: the planner rewrites P1, the researcher repeats its findings."""
    role = messages[0]["content"].split("You are the ")[1].split(" ")[0]
    user = messages[1]["content"]
    turn = sum(m["role"] == "assistant" for m in messages)
    if role == "planner" and "Earlier plan" in user:
        return json.dumps({"final": {"steps": [{"id": "P1", "file": "registry/register.py", "change": "validate the ID",
                                               "uses": ["R1", "R2"], "after": []}]}})
    if role == "researcher" and "unreliable" in user and turn == 2:
        ids = user.split("for each of these ids:")[1].split(".")[0].replace(" ", "").split(",")
        good = {"R1": {"id": "R1", "statement": "core/ids.py has is_valid_household_id(household_id) -> bool (check digit).",
                       "file": "core/ids.py"},
                "R2": {"id": "R2", "statement": "register_household(record) saves without checking the ID.",
                       "file": "registry/register.py"}}
        return json.dumps({"final": {"findings": [good[i] for i in ids]}})
    return _policy(messages)


@pytest.fixture
def fault_run(tmp_path):
    run_task("T01", 0, llm=ScriptedLLM(_policy), runs_dir=tmp_path / "clean", cfg=CFG)
    run_task("T01", 0, llm=ScriptedLLM(_policy), runs_dir=tmp_path / "faults", cfg=CFG,
             fault={"type": "incorrect_result", "fact": "F5"}, clean_dir=tmp_path / "clean")
    return tmp_path / "faults" / "T01__incorrect_result-F5__s0"


def _run(method, fault_run, tmp_path, llm=None, **kw):
    return run_selective(method, fault_run, cfg=CFG, llm=llm or ScriptedLLM(recovery_policy),
                         runs_dir=tmp_path / "recovery", **kw)


def test_selective_redoes_marked_items_and_records_everything(fault_run, tmp_path):
    llm = ScriptedLLM(recovery_policy)
    m = _run("selective", fault_run, tmp_path, llm)
    r = m["recovery"]
    assert PHASE1_KEYS <= set(m) and RECOVERY_KEYS <= set(r)
    assert m["method"] == "selective" and r["recovered_success"] and m["trace_valid"]
    assert r["given_faulty_event_ids"] and r["recomputed_stages"] == ["researcher", "planner", "executor"]
    assert r["totals_before"] == {"findings": 2, "plan_steps": 1, "edits": 1, "script_runs": 0}
    assert r["recomputed"]["plan_steps"] == 1 and r["recomputed"]["edits"] == 1
    assert r["recovery_tokens"] == sum(r["stage_tokens"].values()) > 0
    assert r["total_tokens_with_faulty_run"] == json.loads((fault_run / "metrics.json").read_text())["total_tokens"] + r["recovery_tokens"]
    assert r["retention"]["kind"] == "code" and r["retention"]["files"] == {}
    run = tmp_path / "recovery" / m["run_name"]
    events = load_trace(run / "trace.jsonl")
    assert not validate_trace(events)
    assert not any(e["type"] == "fault_injected" for e in events)           # the fault is removed
    assert r["overhead"]["trace_events"] == len(events) and r["overhead"]["trace_bytes"] > 0
    assert not list(run.glob("*.tmp"))
    # the ticket given to the researcher is the one in the faulty run's trace
    ticket = next(e["content"]["text"] for e in load_trace(fault_run / "trace.jsonl") if e["content"].get("task_input"))
    assert ticket.strip() in llm.calls[0][1]["content"]


def test_finished_runs_are_skipped_and_force_redoes(fault_run, tmp_path):
    m = _run("selective", fault_run, tmp_path)
    again = _run("selective", fault_run, tmp_path, llm=ScriptedLLM(lambda _: 1 / 0))   # would crash if it ran
    assert again == m
    stale = tmp_path / "recovery" / m["run_name"] / "metrics.json"
    stale.unlink()                                                  # an interrupted run has no metrics.json
    assert _run("selective", fault_run, tmp_path)["recovery"]["recovered_success"]
    assert _run("selective", fault_run, tmp_path, force=True)["recovery"]["method"] == "selective"


def test_nothing_invalid_means_no_executor_and_same_result(fault_run, tmp_path, monkeypatch):
    real = selective.analyse

    def clean_view(events):
        rp = real(events)
        rp.tainted_findings, rp.tainted_steps, rp.faulty_reads = [], [], []
        rp.edits = [dict(e, tainted=False) for e in rp.edits]
        return rp
    monkeypatch.setattr(selective, "analyse", clean_view)
    llm = ScriptedLLM(lambda _: 1 / 0)                              # any model call fails the test
    m = _run("selective", fault_run, tmp_path, llm)
    r = m["recovery"]
    assert llm.calls == [] and r["recomputed_stages"] == [] and r["recovery_tokens"] == 0
    assert r["kept_files"] == ["registry/register.py"] and r["retained"]["edits"] == 1 and r["recomputed"]["edits"] == 0
    assert r["retention"]["files"]["registry/register.py"]["valid"] is True
    assert r["recovered_success"] == r["faulty_run_success"] and m["trace_valid"]
    a = (fault_run / "workspace" / "registry" / "register.py").read_text()
    b = (tmp_path / "recovery" / m["run_name"] / "workspace" / "registry" / "register.py").read_text()
    assert a == b == REFERENCE


def test_run_grid_skips_finished_runs_and_survives_failures(tmp_path, monkeypatch):
    runs_dir = tmp_path / "recovery"
    done = runs_dir / "A__selective"
    done.mkdir(parents=True)
    (done / "metrics.json").write_text(json.dumps({"run_name": "A__selective"}))

    def boom(*a, **k):
        raise AssertionError("must not start a process for a finished run")
    monkeypatch.setattr(subprocess, "run", boom)
    assert run_grid.run_phase2("selective", tmp_path / "A", runs_dir) == {"run_name": "A__selective"}

    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 1, "", "Traceback: bad"))
    out = run_grid.run_phase2("selective", tmp_path / "B", runs_dir)
    assert out["run_name"] == "B__selective" and "Traceback" in out["error"]
    assert "ERROR" in run_grid.line(out)
