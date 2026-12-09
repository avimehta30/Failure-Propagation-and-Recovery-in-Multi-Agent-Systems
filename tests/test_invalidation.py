"""Invalidation rules, on small hand-built traces (no model, no files)."""

from harness.invalidation import analyse, close_over_steps, settle


class T:
    """Tiny trace builder: each call appends one event and returns its id."""

    def __init__(self):
        self.events = []

    def add(self, type_, content, parents=(), agent="x"):
        eid = f"e{len(self.events) + 1:04d}"
        self.events.append({"id": eid, "parent_ids": list(parents), "agent": agent, "type": type_, "content": content})
        return eid

    def start(self):
        return self.add("message", {"task_input": True, "text": "ticket"})

    def read(self, parents, path="a.py"):
        call = self.add("tool_call", {"tool": "read_file", "args": {"path": path}}, parents)
        return self.add("tool_result", {"tool": "read_file", "output": "x"}, [call])

    def finding(self, fid, parents, file="a.py"):
        return self.add("finding", {"id": fid, "statement": "s", "file": file}, parents)

    def handoff(self, items, parents, delivered=False):
        c = {"from": "researcher", "to": "planner", "items": items}
        return self.add("message", dict(c, delivered=True) if delivered else c, parents)

    def step(self, sid, parents, file, after=()):
        return self.add("plan_step", {"id": sid, "file": file, "change": "c", "uses": [], "after": list(after)}, parents)

    def edit(self, step_event, parents, path, before, after, step=None):
        call = self.add("tool_call", {"tool": "write_file", "args": {"path": path}}, [step_event, *parents])
        return self.add("file_edit", {"path": path, "step": step, "before": before, "after": after}, [call])

    def run(self, step_event, parents, path="scripts/s.py"):
        call = self.add("tool_call", {"tool": "run_script", "args": {"path": path}}, [step_event, *parents])
        return self.add("script_run", {"path": path}, [call])


def items(*ids):
    return [{"id": i, "statement": f"s{i}", "file": "a.py"} for i in ids]


def message_fault(changed, insert=False):
    """R1..R3 -> planner; changed ids are replaced by the fault event. P1 uses R1, P2 uses R2, P3 uses R3."""
    t = T()
    s = t.start()
    f = {i: t.finding(i, [s]) for i in ("R1", "R2", "R3")}
    m = t.handoff(items("R1", "R2", "R3"), list(f.values()))
    fe = t.add("fault_injected", {"changed_ids": changed, "original": "SECRET", "fact": "F"}, [m])
    t.handoff(items("R1", "R2", "R3", *(["R4"] if insert else [])), [fe], delivered=True)
    seen = {k: (fe if k in changed else v) for k, v in f.items()}
    p = {"P1": t.step("P1", [seen["R1"]], "a.py"), "P2": t.step("P2", [seen["R2"]], "b.py"),
         "P3": t.step("P3", [seen["R3"]], "c.py")}
    return t, p


def test_message_level_fault_marks_changed_finding_and_its_step_only():
    t, p = message_fault(["R2"])
    e1 = t.edit(p["P1"], [], "a.py", None, "A")
    e2 = t.edit(p["P2"], [], "b.py", None, "B")
    e3 = t.edit(p["P3"], [], "c.py", None, "C")
    rp = analyse(t.events)
    assert rp.tainted_findings == ["R2"] and rp.tainted_steps == ["P2"]
    assert [e["tainted"] for e in rp.edits] == [False, True, False]
    assert rp.step_of_event == {e1: "P1", e2: "P2", e3: "P3"}
    assert [f["id"] for f in rp.findings] == ["R1", "R2", "R3"] and rp.faulty_reads == []
    assert rp.ticket == "ticket" and rp.analysis_ms >= 0
    s = settle(rp, set(rp.tainted_steps), {})
    assert [e["path"] for e in s.kept_edits] == ["a.py", "c.py"]
    assert [e["path"] for e in s.invalid_edits] == ["b.py"] and s.invalid_steps == {"P2"}


def test_inserted_finding_is_tainted_and_received_findings_come_from_delivered_message():
    t, _ = message_fault(["R4"], insert=True)
    rp = analyse(t.events)
    assert [f["id"] for f in rp.findings] == ["R1", "R2", "R3", "R4"]
    assert rp.tainted_findings == ["R4"] and rp.tainted_steps == []


def test_tool_level_fault_taints_findings_steps_and_reads():
    t = T()
    s = t.start()
    ok = t.read([s], "a.py")
    call = t.add("tool_call", {"tool": "read_file", "args": {"path": "b.py"}}, [s])
    fe = t.add("fault_injected", {"tool": "read_file", "args": {"path": "b.py"}, "target_file": "b.py"}, [call])
    bad = t.add("tool_result", {"tool": "read_file", "output": "wrong"}, [fe])
    f1, f2 = t.finding("R1", [ok]), t.finding("R2", [bad])
    t.handoff(items("R1", "R2"), [f1, f2])
    p1, p2 = t.step("P1", [f1], "a.py"), t.step("P2", [f2], "b.py")
    t.edit(p1, [], "a.py", None, "A")
    t.edit(p2, [], "b.py", None, "B")
    rp = analyse(t.events)
    assert rp.faulty_reads == [{"tool": "read_file", "args": {"path": "b.py"}}]
    assert rp.tainted_findings == ["R2"] and rp.tainted_steps == ["P2"]
    assert [e["tainted"] for e in rp.edits] == [False, True]


def test_duplicate_faulty_reads_are_listed_once():
    t = T()
    s = t.start()
    for _ in range(2):
        call = t.add("tool_call", {"tool": "read_file", "args": {"path": "b.py"}}, [s])
        t.add("fault_injected", {"tool": "read_file", "args": {"path": "b.py"}}, [call])
    assert len(analyse(t.events).faulty_reads) == 1


def test_unlinked_edit_is_invalid():
    t, p = message_fault(["R2"])
    call = t.add("tool_call", {"tool": "write_file", "args": {}}, [])      # cites no plan step
    t.add("file_edit", {"path": "z.py", "step": None, "before": None, "after": "Z"}, [call])
    t.edit(p["P1"], [], "a.py", None, "A")
    rp = analyse(t.events)
    assert rp.edits[0]["step"] is None and len(rp.step_of_event) == 1
    s = settle(rp, set(), {})
    assert [e["path"] for e in s.invalid_edits] == ["z.py"] and [e["path"] for e in s.kept_edits] == ["a.py"]


def test_file_version_conflict_discards_edit_built_on_discarded_work():
    t, p = message_fault(["R1"])
    t.edit(p["P1"], [], "a.py", "v0", "v1")
    # P2 later edits the same file, starting from P1's output; it did not cite P1 itself
    t.edit(p["P2"], [], "a.py", "v1", "v2")
    t.edit(p["P3"], [], "c.py", None, "C")
    rp = analyse(t.events)
    s = settle(rp, set(rp.tainted_steps), {"a.py": "v0", "c.py": None})
    assert s.invalid_steps == {"P1", "P2"}
    assert [e["path"] for e in s.kept_edits] == ["c.py"]


def test_edit_whose_before_does_not_match_start_files_is_invalid():
    t, p = message_fault(["R3"])
    t.edit(p["P1"], [], "a.py", "other", "A")
    s = settle(analyse(t.events), set(), {"a.py": "v0"})
    assert s.invalid_steps >= {"P1"} and not s.kept_edits


def test_shared_state_invalid_run_poisons_later_runs():
    t = T()
    s = t.start()
    f = t.finding("R1", [s])
    m = t.handoff(items("R1"), [f])
    fe = t.add("fault_injected", {"changed_ids": ["R1"]}, [m])
    p1 = t.step("P1", [fe], "scripts/s1.py")
    p2 = t.step("P2", [f], "scripts/s2.py")
    p3 = t.step("P3", [f], "scripts/s3.py")
    for pe, name in ((p1, "s1"), (p2, "s2"), (p3, "s3")):
        t.edit(pe, [], f"scripts/{name}.py", None, name)
    r1, r2, r3 = (t.run(pe, [], f"scripts/{n}.py") for pe, n in ((p1, "s1"), (p2, "s2"), (p3, "s3")))
    rp = analyse(t.events)
    assert [r["tainted"] for r in rp.script_runs] == [True, False, False]
    st = settle(rp, set(rp.tainted_steps), {})
    assert [r["event"] for r in st.invalid_runs] == [r1, r2, r3] and not st.kept_runs
    # the later scripts must run again, so their steps are redone too
    assert st.invalid_steps == {"P1", "P2", "P3"} and not st.kept_edits


def test_earlier_valid_run_is_kept_when_only_later_one_is_invalid():
    t = T()
    s = t.start()
    f = t.finding("R1", [s])
    m = t.handoff(items("R1"), [f])
    fe = t.add("fault_injected", {"changed_ids": ["R1"]}, [m])
    p1, p2 = t.step("P1", [f], "scripts/s1.py"), t.step("P2", [fe], "scripts/s2.py")
    t.edit(p1, [], "scripts/s1.py", None, "a")
    r1 = t.run(p1, [], "scripts/s1.py")              # ran before the bad edit existed
    t.edit(p2, [], "scripts/s2.py", None, "b")
    t.run(p2, [], "scripts/s2.py")
    st = settle(analyse(t.events), {"P2"}, {})
    assert [r["event"] for r in st.kept_runs] == [r1] and len(st.invalid_runs) == 1
    assert [e["path"] for e in st.kept_edits] == ["scripts/s1.py"]


def test_step_never_carried_out_is_invalid():
    t, p = message_fault(["R3"])
    t.edit(p["P1"], [], "a.py", None, "A")                 # P2 has no edit at all
    s = settle(analyse(t.events), set(), {})
    assert s.invalid_steps >= {"P2", "P3"} and "P1" not in s.invalid_steps


def test_close_over_steps_follows_after_and_same_file():
    plan = [{"id": "P1", "file": "a.py"}, {"id": "P2", "file": "b.py", "after": ["P1"]},
            {"id": "P3", "file": "a.py"}, {"id": "P4", "file": "c.py", "after": ["P3"]},
            {"id": "P5", "file": "d.py"}]
    assert close_over_steps(plan, {"P1"}) == {"P1", "P2", "P3", "P4"}
    assert close_over_steps(plan, {"P3"}) == {"P3", "P4"}      # an earlier same-file step does not depend on a later one
    assert close_over_steps(plan, set()) == set()


def test_nothing_tainted_keeps_everything():
    t = T()
    s = t.start()
    f = t.finding("R1", [s])
    t.handoff(items("R1"), [f])
    p = t.step("P1", [f], "a.py")
    t.edit(p, [], "a.py", None, "A")
    rp = analyse(t.events)
    assert rp.fault_ids == [] and rp.tainted_findings == [] and rp.tainted_steps == []
    st = settle(rp, set(), {})
    assert len(st.kept_edits) == 1 and not st.invalid_edits and st.invalid_steps == set()


def _two_runs_trace(second_edit_path):
    """P1 writes and runs one script; P2 makes an edit and runs its own script. Nothing is tainted."""
    t = T()
    s = t.start()
    t.handoff(items("R1"), [t.finding("R1", [s])])
    p1, p2 = t.step("P1", [s], "scripts/a.py"), t.step("P2", [s], "scripts/b.py")
    e1 = t.edit(p1, [], "scripts/a.py", None, "A")
    t.run(p1, [], "scripts/a.py")
    t.edit(p2, [], second_edit_path, None, "B")
    r2 = t.run(p2, [], "scripts/b.py")
    return t, e1, r2


def test_step_with_a_discarded_run_must_be_redone_even_if_its_edit_is_valid():
    t, _, r2 = _two_runs_trace("scripts/b.py")
    out = settle(analyse(t.events), {"P1"}, {})
    assert r2 in [r["event"] for r in out.invalid_runs]      # poisoned by P1's run
    assert out.invalid_steps == {"P1", "P2"}


def test_invalid_edit_to_another_file_invalidates_a_later_run():
    t, e1, r2 = _two_runs_trace("core/x.py")
    rp = analyse(t.events)
    next(e for e in rp.edits if e["path"] == "core/x.py")["step"] = None      # an unlinked, so invalid, edit
    out = settle(rp, set(), {})
    assert [r["event"] for r in out.invalid_runs] == [r2]
    assert [e["event"] for e in out.kept_edits] == [e1] and out.invalid_steps == {"P2"}


def test_step_altered_on_its_way_to_the_executor_keeps_every_finding():
    t = T()
    s = t.start()
    f1, f2 = t.finding("R1", [s]), t.finding("R2", [s])
    t.handoff(items("R1", "R2"), [f1, f2])
    p1, p2 = t.step("P1", [f1], "a.py"), t.step("P2", [f2], "b.py")
    good = [{"id": "P1", "file": "a.py", "change": "c"}, {"id": "P2", "file": "b.py", "change": "c"}]
    m = t.add("message", {"from": "planner", "to": "executor", "items": good}, [p1, p2])
    fe = t.add("fault_injected", {"changed_ids": ["P2"], "original": "SECRET"}, [m])
    bad = [good[0], dict(good[1], change="wrong")]
    t.add("message", {"from": "planner", "to": "executor", "items": bad, "delivered": True}, [fe])
    e1 = t.edit(p1, [], "a.py", None, "A")
    e2 = t.edit(fe, [], "b.py", None, "B")               # the altered step is cited through the fault event
    rp = analyse(t.events)
    assert rp.tainted_findings == [] and rp.faulty_reads == [] and rp.tainted_steps == ["P2"]
    assert rp.plan[1]["change"] == "wrong"               # as received; the correct original is not used
    assert rp.step_of_event == {e1: "P1", e2: "P2"}
    out = settle(rp, set(rp.tainted_steps), {})
    assert [e["event"] for e in out.kept_edits] == [e1] and out.invalid_steps == {"P2"}


def test_bad_read_by_the_executor_redoes_only_its_edit():
    t = T()
    s = t.start()
    f1, f2 = t.finding("R1", [s]), t.finding("R2", [s])
    t.handoff(items("R1", "R2"), [f1, f2])
    p1, p2 = t.step("P1", [f1], "a.py"), t.step("P2", [f2], "b.py")
    e1 = t.edit(p1, [], "a.py", None, "A")
    call = t.add("tool_call", {"tool": "read_file", "args": {"path": "b.py"}}, [s], agent="executor")
    fe = t.add("fault_injected", {"tool": "read_file", "args": {"path": "b.py"}}, [call])
    r = t.add("tool_result", {"tool": "read_file", "output": "old"}, [fe], agent="executor")
    t.edit(p2, [r], "b.py", "B0", "B")
    rp = analyse(t.events)
    assert rp.tainted_findings == [] and rp.tainted_steps == [] and rp.faulty_reads == []
    out = settle(rp, set(), {"b.py": "B0"})
    assert [e["event"] for e in out.kept_edits] == [e1] and out.invalid_steps == {"P2"}
