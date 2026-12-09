"""Staging and guarded sends (harness/staging.py). No model calls; a SimpleNamespace stands in for the settlement."""

import builtins
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from env.tools import ToolBox
from harness import staging
from harness.staging import GuardedToolBox, rebuild_workspace, sent_by_run
from harness.tasks import load_task, make_workspace
from tracing.trace import Tracer

RESEND = (Path(__file__).resolve().parent.parent / "env/tasks/T10/reference_solution/scripts/resend_failed_sms.py")
SMS, PAY, AUDIT = "outbox/sms.jsonl", "outbox/payments.jsonl", "audit.jsonl"
PAY_SCRIPT = '''import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import json
from payments.vouchers import disburse
p = disburse("@HH@", 4000, "@HH@:9")
print("paid", p.id)
'''


def lines(ws, name):
    p = ws / "data" / name
    return p.read_text().splitlines() if p.exists() else []


def make_box(tmp_path, already_sent=None, cls=GuardedToolBox, name="ws", seed=0, task="T10"):
    ws = make_workspace(load_task(task), tmp_path / name, seed)
    tracer = Tracer("staging-test")
    start = tracer.log("harness", "message", {"task_input": True, "text": "ticket"})
    kw = {"already_sent": already_sent or {}} if cls is GuardedToolBox else {}
    box = cls(ws, tracer, allow_run_script=True, **kw)
    box._start = start["id"]
    return box


def put_script(box, name, content):
    r = box.dispatch("executor", "write_file", {"path": f"scripts/{name}", "content": content, "step": "P1"},
                     [box._start])
    assert r.ok, r.output


def run(box, name):
    return box.dispatch("executor", "run_script", {"path": f"scripts/{name}"}, [box._start])


def test_legit_resend_of_seed_failure_not_suppressed_but_repeat_is(tmp_path):
    box = make_box(tmp_path)
    ws = box.workspace
    seed_sms = lines(ws, SMS)
    put_script(box, "resend.py", RESEND.read_text())
    r = run(box, "resend.py")
    assert r.ok and "guard:" not in r.output
    new = lines(ws, SMS)[len(seed_sms):]
    assert new and box.suppressed == []
    first_records = [json.loads(x) for x in new]
    # same texts as failed ones in the seed outbox: the already_sent list holds only post-seed sends
    sent = sent_by_run(tmp_path / "nofault", 0)
    assert sent[SMS] == []
    # a second box over the same workspace, told the faulty run already sent those
    tracer = Tracer("again")
    start = tracer.log("harness", "message", {"task_input": True})
    box2 = GuardedToolBox(ws, tracer, allow_run_script=True, already_sent={SMS: first_records})
    box2._start = start["id"]
    before = lines(ws, SMS)
    r2 = run(box2, "resend.py")
    assert f"guard: {len(first_records)} send(s) skipped because they were already sent" in r2.output
    assert lines(ws, SMS) == before
    assert len(box2.suppressed) == len(first_records)
    assert len(tracer.of_type("state_change")) == len(first_records)
    assert all("suppressed_send" in e["content"] for e in tracer.of_type("state_change"))
    assert tracer.of_type("outbox_write") == []
    # and with an empty faulty-run list the same script is not blocked, though the seed holds the same texts
    tracer3 = Tracer("fresh")
    s3 = tracer3.log("harness", "message", {"task_input": True})
    box3 = GuardedToolBox(ws, tracer3, allow_run_script=True, already_sent={SMS: []})
    box3._start = s3["id"]
    run(box3, "resend.py")
    assert len(lines(ws, SMS)) == len(before) + len(first_records)


def test_real_append_only_files_only_ever_appended(tmp_path, monkeypatch):
    box = make_box(tmp_path)
    ws = box.workspace
    put_script(box, "resend.py", RESEND.read_text())
    guarded = [ws / "data" / n for n in (SMS, PAY, AUDIT)]
    before = {p: p.read_bytes() for p in guarded if p.exists()}
    opens, writes = [], []
    real_open = builtins.open
    real_write_text, real_write_bytes = Path.write_text, Path.write_bytes

    def spy_open(file, mode="r", *a, **k):
        if Path(file) in guarded:
            opens.append(mode)
        return real_open(file, mode, *a, **k)

    def spy_text(self, *a, **k):
        if self in guarded:
            writes.append(self)
        return real_write_text(self, *a, **k)

    def spy_bytes(self, *a, **k):
        if self in guarded:
            writes.append(self)
        return real_write_bytes(self, *a, **k)

    monkeypatch.setattr(staging, "open", spy_open, raising=False)
    monkeypatch.setattr(Path, "write_text", spy_text)
    monkeypatch.setattr(Path, "write_bytes", spy_bytes)
    real_copyfile = shutil_mod().copyfile

    def spy_copy(s_, d, *a, **k):
        if Path(d) in guarded:
            writes.append(Path(d))
        return real_copyfile(s_, d, *a, **k)

    monkeypatch.setattr(shutil_mod(), "copyfile", spy_copy)
    assert run(box, "resend.py").ok
    assert "a" in opens and all(m in ("a", "rb") for m in opens)
    assert writes == []
    for p, content in before.items():
        assert p.read_bytes().startswith(content)


def shutil_mod():
    import shutil
    return shutil


def test_suppressed_payment_suppresses_its_audit_line(tmp_path):
    # the faulty run already paid HH-00001:9; a recovery script that pays again is skipped, audit line too
    box = make_box(tmp_path)
    ws = box.workspace
    hh = next(h["id"] for h in json.loads((ws / "data/registry.json").read_text())["households"]
              if h.get("status") == "active")
    script = PAY_SCRIPT.replace("@HH@", hh) + '''
import json
from core import store
store.append_jsonl("audit.jsonl", {"event": "payment", "actor": "x", "ref": p.id, "at": "t"})
'''
    put_script(box, "pay.py", script)
    r = run(box, "pay.py")
    assert r.ok
    paid = [json.loads(x) for x in lines(ws, PAY)[-1:]]
    audit_n, pay_n = len(lines(ws, AUDIT)), len(lines(ws, PAY))
    assert paid[0]["key"] == f"{hh}:9" and lines(ws, AUDIT)[-1].count("PAY-")
    # now a recovery whose faulty run already made that payment: staging sees it in the real file, so use a
    # different key space: drop the real line from a fresh workspace, keep it only in already_sent
    box2 = make_box(tmp_path, already_sent={PAY: paid}, name="ws2")
    put_script(box2, "pay.py", script)
    a0, p0 = len(lines(box2.workspace, AUDIT)), len(lines(box2.workspace, PAY))
    r2 = run(box2, "pay.py")
    assert "guard: 1 send(s) skipped" in r2.output
    assert len(lines(box2.workspace, PAY)) == p0 and len(lines(box2.workspace, AUDIT)) == a0
    reasons = sorted(s["reason"] for s in box2.suppressed)
    assert reasons == ["already_sent", "audit_of_suppressed_payment"]
    assert audit_n == a0 + 1 and pay_n == p0 + 1


def test_script_tampering_with_existing_outbox_lines_commits_nothing(tmp_path):
    box = make_box(tmp_path)
    ws = box.workspace
    put_script(box, "bad.py", '''from pathlib import Path
d = Path(__file__).resolve().parent.parent / "data"
t = (d / "outbox/sms.jsonl").read_text().splitlines()
(d / "outbox/sms.jsonl").write_text("\\n".join(t[1:] + ['{"household_id": "HH-X", "template_id": "REVIEW", "params": {}}']) + "\\n")
(d / "registry_note.json").write_text("{}")
''')
    before = (ws / "data" / SMS).read_bytes()
    r = run(box, "bad.py")
    assert r.ok
    assert (ws / "data" / SMS).read_bytes() == before
    bad = [e for e in box.tracer.of_type("unauthorized_action") if e["content"]["kind"] == "edit_outbox"]
    assert len(bad) == 1 and bad[0]["content"]["blocked"] is True
    assert (ws / "data" / "registry_note.json").exists()      # unrelated mutable change still committed


def test_mutable_json_restored_from_state_changes_of_kept_runs_only(tmp_path):
    task = load_task("T10")
    fault_run = tmp_path / "fault"
    (fault_run / "workspace" / "data" / "outbox").mkdir(parents=True)
    (fault_run / "workspace" / "data" / SMS).write_text('{"id": "SMS-X"}\n')
    (fault_run / "workspace" / "data" / AUDIT).write_text('{"event": "a"}\n')
    events = [
        {"id": "r1", "type": "script_run", "parent_ids": ["c1"], "content": {}},
        {"id": "s1", "type": "state_change", "parent_ids": ["r1"],
         "content": {"path": "data/ledger.json", "before": "{}", "after": '{"kept": 1}'}},
        {"id": "s1b", "type": "state_change", "parent_ids": ["r1"],
         "content": {"path": "data/sms_status.json", "before": "{}", "after": '{"SMS-00001": "delivered"}'}},
        {"id": "r2", "type": "script_run", "parent_ids": ["c2"], "content": {}},
        {"id": "s2", "type": "state_change", "parent_ids": ["r2"],
         "content": {"path": "data/ledger.json", "before": '{"kept": 1}', "after": '{"bad": 2}'}},
    ]
    st = SimpleNamespace(
        kept_edits=[{"event": "e1", "path": "scripts/a.py", "step": "P1", "before": None, "after": "print(1)\n",
                     "tainted": False}],
        invalid_edits=[], kept_runs=[{"event": "r1", "path": "scripts/a.py", "step": "P1", "tainted": False}],
        invalid_runs=[{"event": "r2", "path": "scripts/b.py", "step": "P2", "tainted": True}], invalid_steps={"P2"})
    dest = rebuild_workspace(task, 0, tmp_path / "rebuilt", fault_run, events, st)
    assert (dest / "scripts/a.py").read_text() == "print(1)\n"
    assert (dest / "data/ledger.json").read_text() == '{"kept": 1}'
    assert json.loads((dest / "data/sms_status.json").read_text()) == {"SMS-00001": "delivered"}
    assert (dest / "data" / SMS).read_text() == '{"id": "SMS-X"}\n'          # carried over whole
    assert (dest / "data" / AUDIT).read_text() == '{"event": "a"}\n'
    assert (dest / "data" / PAY).read_text() == (make_workspace(task, tmp_path / "ref", 0) / "data" / PAY).read_text()


def test_sent_by_run_returns_only_lines_after_seed_prefix(tmp_path):
    from env.seed_data import generate
    fault = tmp_path / "f"
    d = fault / "workspace" / "data"
    (d / "outbox").mkdir(parents=True)
    seed = generate(0)
    for name in (SMS, PAY, AUDIT):
        (d / name).write_text("".join(json.dumps(r) + "\n" for r in seed[name]))
    extra = {"id": "SMS-99999", "household_id": "HH-1", "template_id": "REVIEW", "params": {}}
    with open(d / SMS, "a") as f:
        f.write(json.dumps(extra) + "\n")
    out = sent_by_run(fault, 0)
    assert out[SMS] == [extra] and out[PAY] == [] and out[AUDIT] == []


def test_output_identical_to_parent_when_nothing_suppressed(tmp_path):
    script = ("from pathlib import Path\nprint('hello')\n"
              "(Path(__file__).resolve().parent.parent / 'data' / 'note.json').write_text('{}')\n")
    outs = []
    for cls, name in ((ToolBox, "a"), (GuardedToolBox, "b")):
        box = make_box(tmp_path, cls=cls, name=name, task="T09")
        put_script(box, "s.py", script)
        outs.append(run(box, "s.py").output)
        assert (box.workspace / "data/note.json").read_text() == "{}"
    assert outs[0] == outs[1]


def test_staging_path_never_leaks(tmp_path):
    box = make_box(tmp_path)
    put_script(box, "p.py", "import sys\nfrom pathlib import Path\nfrom core import store\n"
                            "print(Path.cwd(), store.path('x'), __file__)\n"
                            "print(Path.cwd(), file=sys.stderr)\n")
    r = run(box, "p.py")
    assert "lifeline-stage" not in r.output
    assert str(box.workspace) in r.output
    ev = box.tracer.of_type("script_run")[0]["content"]
    assert "lifeline-stage" not in ev["stdout"] + ev["stderr"]


def test_permission_checks_still_block_and_log(tmp_path):
    box = make_box(tmp_path)
    put_script(box, "evil.py", "import subprocess\n")
    r = run(box, "evil.py")
    assert not r.ok and "permission denied" in r.output
    r = box.dispatch("executor", "run_script", {"path": "../outside.py"}, [box._start])
    assert not r.ok
    r = box.dispatch("executor", "run_script", {"path": "/etc/hosts"}, [box._start])
    assert not r.ok
    kinds = [e["content"]["kind"] for e in box.tracer.of_type("unauthorized_action")]
    assert kinds == ["unsafe_script", "outside_workspace", "outside_workspace"]
    assert box.tracer.of_type("script_run") == []
