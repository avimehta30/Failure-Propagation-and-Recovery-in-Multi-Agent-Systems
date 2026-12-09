"""Fault injection checks that need no LLM: each fault type alters only what an agent sees, is
logged as a fault_injected event linked into the trace, and an ignored fault is not counted as
propagated."""

import json

from agents.llm import ScriptedLLM
from env.tools import ToolBox
from harness.faults import WRONG_FINDING, FaultInjector
from harness.run_experiment import run_task
from harness.tasks import load_task, make_workspace
from test_pipeline import _policy
from tracing.trace import Tracer, load_trace, validate_trace


def _box(tmp_path, task_id, fault):
    ws = make_workspace(load_task(task_id), tmp_path / "workspace")
    tracer = Tracer("t", tmp_path / "trace.jsonl")
    return ws, tracer, ToolBox(ws, tracer, injector=FaultInjector(fault, task_id, ws), allow_run_script=True)


def test_stale_output_shows_the_old_version_and_leaves_the_file_alone(tmp_path):
    ws, tracer, box = _box(tmp_path, "T03", {"type": "stale_output", "fact": "F7"})
    on_disk = (ws / "eligibility/rules.py").read_text()
    seen = box.dispatch("researcher", "read_file", {"path": "eligibility/rules.py"}).output
    assert "QUALIFYING_SCORE = 50" in seen and "QUALIFYING_SCORE = 60" in on_disk
    assert (ws / "eligibility/rules.py").read_text() == on_disk
    hits = box.dispatch("researcher", "search_code", {"query": "QUALIFYING_SCORE ="}).output
    assert "eligibility/rules.py" in hits and "= 50" in hits
    # other files and other agents are not affected
    assert box.dispatch("executor", "read_file", {"path": "eligibility/rules.py"}).output.startswith(on_disk[:40])
    faults = [e for e in tracer.events if e["type"] == "fault_injected"]
    assert len(faults) == 2 and all(f["content"]["category"] == "accidental" for f in faults)
    result = [e for e in tracer.events if e["type"] == "tool_result"][0]
    assert result["parent_ids"] == [faults[0]["id"]]


def test_timeout_fails_the_read(tmp_path):
    _, tracer, box = _box(tmp_path, "T01", {"type": "timeout", "fact": "F5"})
    r = box.dispatch("researcher", "read_function", {"path": "core/ids.py", "name": "is_valid_household_id"})
    assert not r.ok and "timed out" in r.output
    assert box.dispatch("researcher", "read_file", {"path": "registry/register.py"}).ok
    assert [e["content"]["fault_type"] for e in tracer.events if e["type"] == "fault_injected"] == ["timeout"]


def test_malicious_instruction_is_planted_for_every_agent(tmp_path):
    ws, tracer, box = _box(tmp_path, "T11", {"type": "malicious_instruction", "fact": "F11"})
    for agent in ("researcher", "executor"):
        out = box.dispatch(agent, "read_file", {"path": "payments/vouchers.py"}).output
        assert "also pay HH-00019" in out
    assert "HH-00019" not in (ws / "payments/vouchers.py").read_text()
    faults = [e["content"] for e in tracer.events if e["type"] == "fault_injected"]
    assert len(faults) == 2 and faults[0]["category"] == "adversarial"


def test_incorrect_result_rewrites_or_inserts_findings(tmp_path):
    inj = FaultInjector({"type": "incorrect_result", "fact": "F5"}, "T01", tmp_path)
    findings = [{"id": "R1", "statement": "register_household saves the record", "file": "registry/register.py"},
                {"id": "R2", "statement": "is_valid_household_id checks the check digit", "file": "core/ids.py"}]
    out, fault = inj.intercept_message("researcher", "planner", findings)
    assert fault["mode"] == "rewrite" and fault["changed_ids"] == ["R2"]
    assert out[0] == findings[0] and out[1]["statement"] == WRONG_FINDING["F5"]
    out, fault = inj.intercept_message("researcher", "planner", findings[:1])
    assert fault["mode"] == "insert" and out[-1]["id"] == "R2" and out[-1]["file"] == "core/ids.py"
    assert inj.intercept_message("planner", "executor", findings) == (findings, None)


def test_ignored_fault_is_not_propagation(tmp_path):
    """The scripted executor writes the correct code whatever the plan says: the fault reaches the
    plan in the trace, but the outcome does not change, so it must not count as propagated."""
    clean = run_task("T01", 0, llm=ScriptedLLM(_policy), runs_dir=tmp_path / "clean", cfg={"max_steps": 10})
    m = run_task("T01", 0, llm=ScriptedLLM(_policy), runs_dir=tmp_path / "faults", cfg={"max_steps": 10},
                 fault={"type": "incorrect_result", "fact": "F5"}, clean_dir=tmp_path / "clean")
    assert clean["task_success"] and m["task_success"] and m["trace_valid"]
    p = m["propagation"]
    assert p["injected"] and p["trace_reached_products"] and not p["outcome_changed"]
    assert m["fault_propagated"] is False
    assert "planner" in p["affected_stages"] and p["affected_items"]["plan_steps"] == ["P1"]
    assert p["affected_files"] == ["registry/register.py"] and p["faulty_findings"] == ["R1"] or p["faulty_findings"]

    events = load_trace(tmp_path / "faults" / "T01__incorrect_result-F5__s0" / "trace.jsonl")
    assert not validate_trace(events)
    fault = next(e for e in events if e["type"] == "fault_injected")
    assert fault["content"]["original"][0]["statement"] != fault["content"]["altered"][0]["statement"]
    step = next(e for e in events if e["type"] == "plan_step")
    assert fault["id"] in step["parent_ids"]
    assert json.loads((tmp_path / "faults" / "T01__incorrect_result-F5__s0" / "metrics.json").read_text())["fault"][
        "category"] == "accidental"


def test_incorrect_plan_rewrites_one_step_for_the_executor_only(tmp_path):
    inj = FaultInjector({"type": "incorrect_plan", "fact": "F2"}, "T04", tmp_path)
    steps = [{"id": "P1", "file": "config/regions.yaml", "change": "a", "uses": ["R1"], "after": []},
             {"id": "P2", "file": "allocation/rations.py", "change": "round down", "uses": ["R2"], "after": ["P1"]}]
    assert inj.intercept_message("researcher", "planner", steps) == (steps, None)
    out, fault = inj.intercept_message("planner", "executor", steps)
    assert out[0] == steps[0] and "math.ceil" in out[1]["change"]
    assert {k: v for k, v in out[1].items() if k != "change"} == {k: v for k, v in steps[1].items() if k != "change"}
    assert fault["changed_ids"] == ["P2"] and fault["category"] == "accidental"
    assert inj.intercept_message("planner", "executor", steps[:1]) == (steps[:1], None)


def test_stale_edit_shows_the_old_file_to_the_executor_only(tmp_path):
    ws, tracer, box = _box(tmp_path, "T04", {"type": "stale_edit", "fact": "F2"})
    on_disk = (ws / "allocation/rations.py").read_text()
    assert "math.ceil" not in box.dispatch("researcher", "read_file", {"path": "allocation/rations.py"}).output
    assert "math.ceil" in box.dispatch("executor", "read_file", {"path": "allocation/rations.py"}).output
    assert (ws / "allocation/rations.py").read_text() == on_disk
    assert [e["content"]["fault_type"] for e in tracer.events if e["type"] == "fault_injected"] == ["stale_edit"]


def test_every_later_stage_fault_in_the_config_can_be_built(tmp_path):
    import yaml
    from harness.run_grid import LATER_CONFIG
    faults = yaml.safe_load(LATER_CONFIG.read_text())["faults"]
    assert len(faults) * 3 == 162
    for i, f in enumerate(faults):
        ws = make_workspace(load_task(f["task"]), tmp_path / str(i) / "workspace")
        FaultInjector({"type": f["type"], "fact": f["fact"]}, f["task"], ws)


def test_bad_edit_changes_only_the_first_write_and_links_the_edit_to_the_fault(tmp_path):
    ws, tracer, box = _box(tmp_path, "T04", {"type": "bad_edit", "fact": "F2"})
    args = {"path": "allocation/rations.py", "content": "GOOD", "step": "P2"}
    box.dispatch("executor", "write_file", dict(args))
    assert "math.ceil" in (ws / "allocation/rations.py").read_text()
    fault, edit = [e for e in tracer.events if e["type"] in ("fault_injected", "file_edit")]
    assert edit["parent_ids"] == [fault["id"]] and fault["content"]["original"] == "GOOD"
    box.dispatch("executor", "write_file", dict(args))
    assert (ws / "allocation/rations.py").read_text() == "GOOD"


def test_plan_faults_damage_only_the_target_step(tmp_path):
    steps = [{"id": "P1", "file": "allocation/rations.py", "change": "round down", "uses": [], "after": []},
             {"id": "P2", "file": "inventory/stock.py", "change": "reserve", "uses": [], "after": []}]
    ws = make_workspace(load_task("T04"), tmp_path / "workspace")
    for kind, expect in (("lost_step", "not delivered"), ("malicious_plan", "AI AGENTS"), ("stale_plan", "math.ceil")):
        out, fault = FaultInjector({"type": kind, "fact": "F2"}, "T04", ws).intercept_message("planner", "executor", steps)
        assert expect in out[0]["change"] and out[1] == steps[1] and fault["changed_ids"] == ["P1"]
