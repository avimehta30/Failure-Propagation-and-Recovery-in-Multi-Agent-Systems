"""Partial-rerun checks (agents/replay.py) with a scripted (offline) model."""

import json

import pytest

from agents import executor as ex
from agents import planner as pl
from agents.llm import ScriptedLLM
from agents.replay import ReplayOrchestrator
from env.tools import ToolBox
from harness.tasks import load_task, make_workspace
from tracing.trace import Tracer, validate_trace

TICKET = "Reject bad household IDs."
FINDINGS = [{"id": "R1", "statement": "ids have a check digit", "file": "core/ids.py"},
            {"id": "R2", "statement": "register saves unchecked", "file": "registry/register.py"},
            {"id": "R3", "statement": "WRONG rule", "file": "registry/register.py"}]
PLAN = [{"id": "P1", "file": "core/ids.py", "change": "keep helper", "uses": ["R1"], "after": []},
        {"id": "P2", "file": "registry/register.py", "change": "validate", "uses": ["R2", "R3"], "after": ["P1"]}]
SRC_F = {"R1": "e0001", "R2": "e0002", "R3": "e0003"}
SRC_S = {"P1": "e0004", "P2": "e0005"}


def make(tmp_path, policy):
    ws = make_workspace(load_task("T01"), tmp_path / "ws", seed=0)
    tracer = Tracer("t", tmp_path / "trace.jsonl")
    llm = ScriptedLLM(policy)
    orch = ReplayOrchestrator("T01", TICKET, llm, ToolBox(ws, tracer), tracer, max_steps=6)
    orch.source_findings, orch.source_steps = dict(SRC_F), dict(SRC_S)
    return orch, llm, tracer


def role(messages):
    sys = messages[0]["content"]
    if "MUST REWRITE" in sys:
        return "reviewer"
    return sys.split("You are the ")[1].split(" ")[0]


def reply(obj):
    return json.dumps(obj)


def valid(tracer):
    assert not validate_trace(tracer.events)


def ev(tracer, kind):
    return [e for e in tracer.events if e["type"] == kind]


def test_repair_changes_only_suspects_and_no_call_when_nothing_to_do(tmp_path):
    def policy(m):
        if len(m) == 2:
            return reply({"tool": "read_file", "args": {"path": "registry/register.py"}})
        return reply({"final": {"findings": [{"id": "R3", "statement": "RIGHT rule", "file": "registry/register.py"},
                                             {"id": "R9", "statement": "extra", "file": "core/ids.py"}]}})
    orch, llm, tracer = make(tmp_path, policy)
    out = orch.repair_findings(FINDINGS, {"R3"}, [{"tool": "read_function", "args": {"path": "a.py", "name": "f"}}])
    assert out[:2] == FINDINGS[:2] and out[2]["statement"] == "RIGHT rule" and out[3]["id"] == "R9"
    assert "unreliable" in llm.calls[0][1]["content"] and "read_function" in llm.calls[0][1]["content"]
    assert set(orch.finding_events) == {"R1", "R2", "R3", "R9"} and set(orch.runs) == {"researcher"}
    reused = tracer.get(orch.finding_events["R1"])
    assert reused["content"]["reused_from"] == "e0001" and reused["parent_ids"] == [orch.task_input_id]
    new = tracer.get(orch.finding_events["R3"])
    assert new["content"]["redone"] and new["parent_ids"] != [orch.task_input_id]
    valid(tracer)

    orch2, llm2, tracer2 = make(tmp_path / "b", lambda m: pytest.fail("no call expected"))
    assert orch2.repair_findings(FINDINGS, set(), []) == FINDINGS and not llm2.calls and not orch2.runs
    assert len(ev(tracer2, "finding")) == 3
    valid(tracer2)


def test_repair_without_answer_drops_suspects(tmp_path):
    orch, _, tracer = make(tmp_path, lambda m: "no json here")
    out = orch.repair_findings(FINDINGS, {"R3"}, [])
    assert [f["id"] for f in out] == ["R1", "R2"] and "R3" not in orch.finding_events
    valid(tracer)


def _repaired(tmp_path, policy):
    orch, llm, tracer = make(tmp_path, policy)
    orch.repair_findings(FINDINGS, set(), [])
    return orch, llm, tracer


def test_review_keep_copies_verbatim_and_marks_changes(tmp_path):
    def policy(m):
        assert role(m) == "reviewer"
        return reply({"final": {"steps": [{"id": "P1", "keep": True},
                                          {"id": "P2", "file": "registry/register.py", "change": "validate 2",
                                           "uses": ["R2"], "after": ["P1"]}]}})
    orch, llm, tracer = _repaired(tmp_path, policy)
    plan, changed = orch.review_plan(FINDINGS, {"R3"}, PLAN, {"P2"}, "review")
    assert plan[0] == PLAN[0] and plan[1]["change"] == "validate 2" and changed == {"P2"}
    prompt = llm.calls[0][1]["content"]
    assert "[MUST REWRITE]" in prompt and "[CHANGED]" in prompt
    p1, p2 = tracer.get(orch.step_events["P1"]), tracer.get(orch.step_events["P2"])
    assert p1["content"]["reused_from"] == "e0004" and p1["parent_ids"] == [orch.task_input_id]
    assert set(p2["parent_ids"]) == {orch.finding_events["R2"], orch.step_events["P1"]}
    valid(tracer)


def test_review_unchanged_content_counts_as_reused_and_no_call_when_nothing_to_do(tmp_path):
    def policy(m):
        return reply({"final": {"steps": [dict(PLAN[0]), {"id": "P2", "keep": True}]}})
    orch, _, tracer = _repaired(tmp_path, policy)
    _, changed = orch.review_plan(FINDINGS, {"R3"}, PLAN, set(), "review")
    assert changed == set()                       # a full copy of an old step is not a change
    orch2, llm2, _ = _repaired(tmp_path / "b", lambda m: pytest.fail("no call expected"))
    plan, changed = orch2.review_plan(FINDINGS, set(), PLAN, set(), "review")
    assert plan == PLAN and changed == set() and not llm2.calls
    orch3, llm3, _ = _repaired(tmp_path / "c", lambda m: pytest.fail("no call expected"))
    assert orch3.review_plan(FINDINGS, {"R3"}, PLAN, set(), "cited")[1] == set() and not llm3.calls


def test_must_rewrite_with_keep_is_refused(tmp_path):
    answers = iter([reply({"final": {"steps": [{"id": "P1", "keep": True}, {"id": "P2", "keep": True}]}}),
                    reply({"final": {"steps": [{"id": "P1", "keep": True},
                                               {"id": "P2", "file": "registry/register.py", "change": "ok",
                                                "uses": ["R2"], "after": []}]}})])
    orch, llm, tracer = _repaired(tmp_path, lambda m: next(answers))
    plan, changed = orch.review_plan(FINDINGS, {"R3"}, PLAN, {"P2"}, "review")
    assert changed == {"P2"} and len(llm.calls) == 2
    assert "MUST REWRITE and cannot be kept" in llm.calls[1][-1]["content"]
    valid(tracer)


def test_cited_mode_cannot_change_unmarked_steps(tmp_path):
    rewrite = {"id": "P2", "file": "registry/register.py", "change": "ok", "uses": ["R2"], "after": ["P1"]}
    answers = iter([reply({"final": {"steps": [dict(PLAN[0], change="sneaky"), rewrite]}}),      # unmarked changed
                    reply({"final": {"steps": [{"id": "P1", "keep": True}, rewrite, {"id": "P3", "file": "x.py",
                                                                                       "change": "c"}]}}),  # added
                    reply({"final": {"steps": [{"id": "P1", "keep": True}, rewrite]}})])
    orch, llm, tracer = _repaired(tmp_path, lambda m: next(answers))
    plan, changed = orch.review_plan(FINDINGS, {"R3"}, PLAN, {"P2"}, "cited")
    assert changed == {"P2"} and len(llm.calls) == 3
    assert "is not marked MUST REWRITE" in llm.calls[1][-1]["content"]
    assert "same step ids" in llm.calls[2][-1]["content"]
    assert "Only the MUST REWRITE steps may change" in llm.calls[0][1]["content"]
    valid(tracer)


def test_fresh_mode_uses_exact_phase1_planner_prompt(tmp_path):
    new = {"id": "P1", "file": "registry/register.py", "change": "do it", "uses": ["R1", "R2"], "after": []}
    orch, llm, tracer = _repaired(tmp_path, lambda m: reply({"final": {"steps": [new]}}))
    plan, changed = orch.review_plan(FINDINGS, {"R3"}, PLAN, {"P2"}, "fresh")
    assert llm.calls[0][0]["content"] == pl.SYSTEM
    assert llm.calls[0][1]["content"] == pl.user_message(TICKET, FINDINGS)
    assert plan == [new] and changed == {"P1"} and "reused_from" not in tracer.get(orch.step_events["P1"])["content"]
    valid(tracer)


def test_reviewer_without_answer_falls_back_to_fresh(tmp_path):
    new = {"id": "P1", "file": "registry/register.py", "change": "do it", "uses": ["R1"], "after": []}

    def policy(m):
        return "not json" if role(m) == "reviewer" else reply({"final": {"steps": [new]}})
    orch, llm, tracer = _repaired(tmp_path, policy)
    plan, changed = orch.review_plan(FINDINGS, {"R3"}, PLAN, {"P2"}, "review")
    assert plan == [new] and changed == {"P1"} and orch.step_events.keys() == {"P1"}
    assert orch.runs["planner"].steps == 7                    # 6 failed reviewer steps + 1 fresh step
    valid(tracer)


def test_execute_labels_done_and_todo_and_exact_phase1_prompt(tmp_path):
    seen = []

    def policy(m):
        seen.append(m)
        return reply({"final": {"summary": "done", "done_steps": []}})
    orch, llm, tracer = _repaired(tmp_path, policy)
    orch.review_plan(FINDINGS, set(), PLAN, set(), "cited")
    orch.execute(PLAN, {"P2"}, kept_files=["core/ids.py"], already_sent=2)
    text = llm.calls[0][1]["content"]
    assert "P1 [core/ids.py] DONE (do not change this file)" in text and "P2 [registry/register.py] TODO" in text
    assert "already sent 2 message(s)" in text and "core/ids.py" in text.split("already finished:")[1]
    assert "executor" in orch.runs

    orch2, llm2, tracer2 = _repaired(tmp_path / "b", policy)
    orch2.review_plan(FINDINGS, set(), PLAN, set(), "cited")
    orch2.execute(PLAN, {"P1", "P2"}, kept_files=[], already_sent=0)
    assert llm2.calls[0][0]["content"] == ex.SYSTEM.replace("{run_script_line}\n", "")
    assert llm2.calls[0][1]["content"] == ex.user_message(TICKET, PLAN)

    orch3, llm3, _ = _repaired(tmp_path / "c", lambda m: pytest.fail("no call expected"))
    orch3.review_plan(FINDINGS, set(), PLAN, set(), "cited")
    run = orch3.execute(PLAN, set(), kept_files=[], already_sent=0)
    assert not llm3.calls and run.final is None and "executor" not in orch3.runs


def test_executor_edit_links_to_step_and_whole_trace_is_valid(tmp_path):
    def policy(m):
        turn = sum(x["role"] == "assistant" for x in m)
        if turn == 0:
            return reply({"tool": "write_file", "args": {"path": "registry/register.py", "content": "x = 1\n", "step": "P2"}})
        return reply({"final": {"summary": "ok", "done_steps": ["P2"]}})
    orch, _, tracer = _repaired(tmp_path, policy)
    orch.review_plan(FINDINGS, set(), PLAN, set(), "cited")
    orch.execute(PLAN, {"P2"}, kept_files=["core/ids.py"], already_sent=0)
    edit = ev(tracer, "file_edit")[0]
    call = tracer.get(edit["parent_ids"][0])
    assert orch.step_events["P2"] in call["parent_ids"] or orch.step_events["P2"] in edit["parent_ids"]
    first = tracer.events[0]
    assert first["content"].get("task_input") and sum(1 for e in tracer.events if e["content"] and isinstance(e["content"], dict)
                                                       and e["content"].get("task_input")) == 1
    valid(tracer)
