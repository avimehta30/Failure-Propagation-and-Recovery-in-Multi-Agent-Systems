"""Dependency-aware invalidation: which parts of a faulty run can be kept?

Pure functions over a finished run's trace events: no model calls, no file writes.

analyse() marks everything the cited dependency graph (see harness.propagation) says came from the faulty
result. settle() then decides, edit by edit and script run by script run, what is still valid, because
marking alone is not enough:
  * a kept edit may have been written on top of an edit we now discard (file versions);
  * a script reads shared data that earlier scripts wrote, so one invalid run poisons every later run;
  * a plan step whose work is all discarded was never carried out and must be redone.
Recovery uses only the fault event's tool, args, target_file and changed_ids, never its `original` or `fact`.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from harness.propagation import descendants


@dataclass
class RecoveryPlan:
    ticket: str
    fault_ids: list[str]
    faulty_reads: list[dict]          # [{"tool", "args"}] from tool-level faults, deduplicated
    findings: list[dict]              # as the planner received them
    tainted_findings: list[str]
    plan: list[dict]                  # the faulty run's plan steps
    tainted_steps: list[str]
    step_of_event: dict[str, str]     # file_edit / script_run event id -> plan step id
    edits: list[dict]                 # {"event", "path", "step", "before", "after", "tainted"}
    script_runs: list[dict]           # {"event", "path", "step", "tainted"}
    analysis_ms: float = 0.0


@dataclass
class Settlement:
    kept_edits: list[dict] = field(default_factory=list)
    invalid_edits: list[dict] = field(default_factory=list)
    kept_runs: list[dict] = field(default_factory=list)
    invalid_runs: list[dict] = field(default_factory=list)
    invalid_steps: set[str] = field(default_factory=set)


def _faulty_step_ids(fault: dict, by_id: dict[str, dict]) -> list[str]:
    """Plan steps changed by a fault in the planner -> executor message, else []."""
    sent = [by_id[p]["content"] for p in fault["parent_ids"] if by_id.get(p, {}).get("type") == "message"]
    return list(fault["content"].get("changed_ids") or []) if any(m.get("from") == "planner" for m in sent) else []


def _step_of(e: dict, by_id: dict[str, dict]) -> str | None:
    """A file_edit / script_run was made by one tool call, which cites the plan step it carries out. If that
    step was altered on its way to the executor, the call cites the fault event that stands for it."""
    for call_id in e["parent_ids"]:
        call = by_id.get(call_id)
        if call and call["type"] == "fault_injected":        # an altered write hangs from the fault event
            call = by_id.get(call["parent_ids"][0])
        if call and call["type"] == "tool_call":
            for pid in call["parent_ids"]:
                parent = by_id.get(pid, {})
                if parent.get("type") == "plan_step":
                    return parent["content"].get("id")
                if parent.get("type") == "fault_injected":
                    ids = _faulty_step_ids(parent, by_id)
                    if len(ids) == 1:
                        return ids[0]
    return None


def analyse(events: list[dict]) -> RecoveryPlan:
    t0 = time.perf_counter()
    by_id = {e["id"]: e for e in events}
    faults = [e for e in events if e["type"] == "fault_injected"]
    fault_ids = [e["id"] for e in faults]
    cited = descendants(events, set(fault_ids), through_llm_calls=False)

    ticket = next((e["content"].get("text", "") for e in events
                   if e["type"] == "message" and e["content"].get("task_input")), "")

    # Findings as the planner received them: the altered message if there was one, else the original.
    msgs = [e for e in events if e["type"] == "message" and e["content"].get("from") == "researcher"
            and e["content"].get("to") == "planner"]
    delivered = [m for m in msgs if m["content"].get("delivered")]
    chosen = (delivered or msgs or [None])[-1 if delivered else 0]
    findings = [dict(f) for f in chosen["content"]["items"]] if chosen else []

    # Message-level faults name the changed items; tool-level faults taint the findings built on the read.
    faulty_steps = {i for f in faults for i in _faulty_step_ids(f, by_id)}
    tainted = {i for f in faults if not _faulty_step_ids(f, by_id) for i in f["content"].get("changed_ids") or []}
    tainted |= {e["content"]["id"] for e in events if e["id"] in cited and e["type"] == "finding"}
    order = [f["id"] for f in findings]
    tainted_findings = [i for i in order if i in tainted] + sorted(tainted - set(order))

    # Bad reads for the researcher to repeat. If only the executor saw bad reads, the research is sound.
    research_stage = any(by_id[p]["agent"] != "executor" for f in faults for p in f["parent_ids"])
    reads, seen = [], set()
    for f in faults:
        c = f["content"]
        if "changed_ids" in c or not research_stage:
            continue
        key = (c.get("tool"), repr(sorted((c.get("args") or {}).items())))
        if key not in seen:
            seen.add(key)
            reads.append({"tool": c.get("tool"), "args": c.get("args")})

    plan_events: dict[str, dict] = {}                 # a redone step replaces its earlier version
    for e in events:
        if e["type"] == "plan_step":
            plan_events[e["content"]["id"]] = e
    plan = [dict(e["content"]) for e in plan_events.values()]
    if faulty_steps:                                  # the plan as the executor received it
        received = next(e["content"]["items"] for e in events if e["type"] == "message"
                        and e["content"].get("from") == "planner" and e["content"].get("delivered"))
        plan = [dict(s) for s in received]
    tainted_steps = [i for i, e in plan_events.items() if e["id"] in cited or i in faulty_steps]

    step_of_event, edits, runs = {}, [], []
    for e in events:
        if e["type"] not in ("file_edit", "script_run"):
            continue
        step = _step_of(e, by_id)
        if step is not None:
            step_of_event[e["id"]] = step
        c = e["content"]
        if e["type"] == "file_edit":
            edits.append({"event": e["id"], "path": c["path"], "step": step, "before": c.get("before"),
                          "after": c.get("after"), "tainted": e["id"] in cited})
        else:
            runs.append({"event": e["id"], "path": c["path"], "step": step, "tainted": e["id"] in cited})

    return RecoveryPlan(ticket, fault_ids, reads, findings, tainted_findings, plan, tainted_steps,
                        step_of_event, edits, runs, (time.perf_counter() - t0) * 1000)


def close_over_steps(plan: list[dict], invalid: set[str]) -> set[str]:
    """Add every step that depends on an invalid one (through `after`) or that edits the same file
    after an invalid step did, until nothing changes."""
    out = set(invalid)
    changed = True
    while changed:
        changed = False
        for i, s in enumerate(plan):
            if s["id"] in out:
                continue
            same_file = any(p["id"] in out and p.get("file") == s.get("file") for p in plan[:i])
            if same_file or any(a in out for a in s.get("after") or []):
                out.add(s["id"])
                changed = True
    return out


def _order(event_id: str) -> int:
    return int(event_id.lstrip("e"))


def _classify(rp: RecoveryPlan, invalid: set[str], start_files: dict) -> tuple[set[str], set[str], set[str]]:
    """One pass: (invalid edit events, invalid script-run events, steps whose edit sat on discarded work)."""
    edit_bad = {e["event"] for e in rp.edits if e["tainted"] or e["step"] is None or e["step"] in invalid}
    files, conflicts = dict(start_files), set()
    for e in rp.edits:
        if e["event"] in edit_bad:
            continue
        if files.get(e["path"]) == e["before"]:
            files[e["path"]] = e["after"]
        else:
            edit_bad.add(e["event"])
            conflicts.add(e["step"])
    # A script can import any workspace file, so an invalid edit made before a run invalidates that run.
    first_bad = min((_order(e["event"]) for e in rp.edits if e["event"] in edit_bad), default=None)
    run_bad, poisoned = set(), False
    for r in rp.script_runs:                         # later runs may have read an invalid run's data
        after_bad_edit = first_bad is not None and first_bad < _order(r["event"])
        if poisoned or r["tainted"] or r["step"] is None or r["step"] in invalid or after_bad_edit:
            run_bad.add(r["event"])
            poisoned = True
    return edit_bad, run_bad, conflicts


def settle(rp: RecoveryPlan, invalid_steps: set[str], start_files: dict[str, str | None]) -> Settlement:
    """Split edits and script runs into kept and invalid, repeating until stable. Steps only ever get
    added to the invalid set, so the loop ends."""
    invalid = close_over_steps(rp.plan, set(invalid_steps))
    while True:
        edit_bad, run_bad, conflicts = _classify(rp, invalid, start_files)
        done = {e["step"] for e in rp.edits if e["event"] not in edit_bad}
        done |= {r["step"] for r in rp.script_runs if r["event"] not in run_bad}
        # A step whose script run was discarded has to run it again, even if it also has a valid edit.
        rerun = {r["step"] for r in rp.script_runs if r["event"] in run_bad and r["step"] is not None}
        undone = {s["id"] for s in rp.plan if s["id"] not in done}
        grown = close_over_steps(rp.plan, invalid | conflicts | rerun | undone)
        if grown == invalid:
            break
        invalid = grown
    return Settlement([e for e in rp.edits if e["event"] not in edit_bad],
                      [e for e in rp.edits if e["event"] in edit_bad],
                      [r for r in rp.script_runs if r["event"] not in run_bad],
                      [r for r in rp.script_runs if r["event"] in run_bad], invalid)
