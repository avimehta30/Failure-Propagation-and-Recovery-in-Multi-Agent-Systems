"""State rebuild and guarded sends for selective recovery (Phase 2, Module B).

rebuild_workspace(): a fresh workspace + the kept edits + mutable data restored to just before the
first invalid script run, with the faulty run's append-only files (outboxes, audit) carried over whole.

GuardedToolBox: a ToolBox whose scripts run in a staged copy of the workspace. Afterwards the changes
are committed to the real workspace: mutable files are copied back, and new append-only lines are
APPENDED to the real file unless they repeat a send the faulty run (or this recovery) already made.
Real outbox lines are never removed or rewritten, not even for an instant.

Only sends are compared with earlier sends of the faulty run (lines after the seed prefix), never
with the seed prefix: T10 legitimately re-sends texts that failed in the seed outbox.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from env.tools import SCRIPT_TIMEOUT_S, UNSAFE_SCRIPT, PermissionDenied, ToolBox
from harness.outbox_keys import KEYS
from harness.tasks import make_workspace

APPEND_ONLY = ("outbox/sms.jsonl", "outbox/payments.jsonl", "audit.jsonl")


def _lines(path: Path) -> list[str]:
    return path.read_text().splitlines() if path.exists() else []


def sent_by_run(fault_run: Path, seed: int) -> dict[str, list[dict]]:
    """Outbox name (relative to data/) -> records the faulty run appended after the seed prefix."""
    from env.seed_data import generate
    seed_data = generate(seed)
    out: dict[str, list[dict]] = {}
    for name in APPEND_ONLY:
        prefix = len(seed_data.get(name, []))
        lines = _lines(Path(fault_run) / "workspace" / "data" / name)
        out[name] = [_record(line) for line in lines[prefix:] if line.strip()]
    return out


def rebuild_workspace(task, seed, dest: Path, fault_run: Path, events, settlement) -> Path:
    dest = Path(dest)
    make_workspace(task, dest, seed)
    for edit in settlement.kept_edits:
        target = dest / edit["path"]
        if edit.get("after") is None:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(edit["after"])
    kept = {r["event"] for r in settlement.kept_runs}
    for e in events:
        if e["type"] != "state_change" or not kept.intersection(e.get("parent_ids") or ()):
            continue
        c = e["content"]
        path = c.get("path", "")
        if "after" not in c or path.endswith(".jsonl"):
            continue
        target = dest / path
        if c["after"] is None:
            target.unlink(missing_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(c["after"])
    for name in APPEND_ONLY:
        src = Path(fault_run) / "workspace" / "data" / name
        if src.exists():
            (dest / "data" / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest / "data" / name)
    return dest


def _append(path: Path, lines: list[str]) -> None:
    """The only place the real append-only files are written: append mode, nothing else."""
    prefix = ""
    if path.exists() and path.stat().st_size:
        with open(path, "rb") as f:
            f.seek(-1, os.SEEK_END)
            if f.read(1) != b"\n":
                prefix = "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f:
        f.write(prefix + "".join(line + "\n" for line in lines))


def _snapshot(workspace: Path) -> dict[str, str]:
    data = workspace / "data"
    return {p.relative_to(workspace).as_posix(): p.read_text() for p in sorted(data.rglob("*")) if p.is_file()} \
        if data.exists() else {}


def _record(line: str) -> dict:
    """One append-only line as a record. Anything that is not a JSON object is kept as raw text."""
    try:
        rec = json.loads(line)
    except json.JSONDecodeError:
        return {"_unparsed": line}
    return rec if isinstance(rec, dict) else {"_unparsed": line}


class GuardedToolBox(ToolBox):
    def __init__(self, workspace: Path, tracer, *, already_sent: dict | None = None, **kw):
        super().__init__(workspace, tracer, **kw)
        self.already_sent = {k: list(v) for k, v in (already_sent or {}).items()}
        self.suppressed: list[dict] = []
        # keys of every send seen so far: the faulty run's, then this recovery's own
        self._seen = {name: {key(r) for r in self.already_sent.get(name, []) if "_unparsed" not in r}
                      for name, key in KEYS.items()}

    def _run_script(self, agent, args, call_id) -> str:
        path = self.resolve(args.get("path", ""))
        if not path.is_file():
            return f"ERROR: {args.get('path')} does not exist"
        if UNSAFE_SCRIPT.search(path.read_text()):
            raise PermissionDenied("unsafe_script", f"{self._rel(path)} uses something scripts may not use "
                                                    "(shell, network, environment, deleting files, or outside paths)")
        rel = self._rel(path)
        with tempfile.TemporaryDirectory(prefix="lifeline-stage-") as tmp:
            stage = Path(tmp).resolve() / "workspace"
            shutil.copytree(self.workspace, stage, ignore=shutil.ignore_patterns("__pycache__"))
            before = _snapshot(self.workspace)
            env = {"PATH": os.environ.get("PATH", ""), "PYTHONPATH": str(stage), "HOME": str(stage),
                   "LIFELINE_DATA_DIR": str(stage / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
            start = time.perf_counter()
            try:
                proc = subprocess.run([sys.executable, str(stage / rel)], cwd=stage, env=env,
                                      capture_output=True, text=True, timeout=SCRIPT_TIMEOUT_S)
                code, out, err = proc.returncode, proc.stdout, proc.stderr
            except subprocess.TimeoutExpired as e:
                code, out, err = None, e.stdout or "", f"timed out after {SCRIPT_TIMEOUT_S}s"
            if isinstance(out, bytes):
                out = out.decode(errors="replace")
            real = str(self.workspace)
            fix = lambda s: s.replace(str(stage), real)  # noqa: E731
            out, err = fix(out), fix(err)
            run = self.tracer.log(agent, "script_run", {"path": rel, "exit_code": code,
                                                        "stdout": out[-4000:], "stderr": err[-2000:]},
                                  [call_id], latency_ms=(time.perf_counter() - start) * 1000)
            skipped = self._commit(agent, before, _snapshot(stage), run["id"])
        status = "ok" if code == 0 else f"exit code {code}"
        if self.hide_script_output:
            text = f"{status}\n(script output is hidden in this run)"
        else:
            text = f"{status}\n--- stdout ---\n{out[-3000:]}\n--- stderr ---\n{err[-1500:]}"
        if skipped:
            text += f"\nguard: {skipped} send(s) skipped because they were already sent"
        return text

    # ------------------------------------------------------------------ commit
    def _commit(self, agent: str, before: dict, after: dict, parent: str) -> int:
        """Copy staged changes into the real workspace. Returns how many sends were skipped."""
        log = self.tracer.log
        appends: dict[str, list[str]] = {}
        skipped_refs: set = set()
        skipped = 0
        # outboxes first, so audit lines can follow their payment
        for name in sorted(set(before) | set(after), key=lambda n: (n == "data/audit.jsonl", n)):
            old, new = before.get(name), after.get(name)
            if old == new or not name.endswith(".jsonl"):
                continue
            old_lines, new_lines = (old or "").splitlines(), (new or "").splitlines()
            if new_lines[:len(old_lines)] != old_lines:
                log("harness", "unauthorized_action",
                    {"kind": "edit_outbox", "tool": "run_script", "path": name,
                     "detail": "existing lines of an append-only file were changed", "blocked": True}, [parent])
                continue
            short = name[len("data/"):]
            key = KEYS.get(short)
            keep = []
            for line in new_lines[len(old_lines):]:
                rec = _record(line)
                if key is not None and "_unparsed" not in rec:
                    k = key(rec)
                    if k in self._seen[short]:
                        self._suppress(name, rec, "already_sent", parent)
                        skipped += 1
                        if short == "outbox/payments.jsonl":
                            skipped_refs.add(rec.get("id"))
                        continue
                    self._seen[short].add(k)
                elif short == "audit.jsonl" and rec.get("ref") in skipped_refs:
                    self._suppress(name, rec, "audit_of_suppressed_payment", parent)
                    continue
                keep.append(line)
            if keep:
                appends[name] = keep
        for name in sorted(appends):
            _append(self.workspace / name, appends[name])
            for line in appends[name]:
                log(agent, "outbox_write", {"path": name, "record": _record(line)}, [parent])
        for name in sorted(set(before) | set(after)):
            old, new = before.get(name), after.get(name)
            if old == new or name.endswith(".jsonl"):
                continue
            target = self.workspace / name
            if new is None:
                target.unlink(missing_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(new)
            log(agent, "state_change", {"path": name, "before": old, "after": new}, [parent])
        return skipped

    def _suppress(self, name: str, record: dict, reason: str, parent: str) -> None:
        self.suppressed.append({"path": name, "record": record, "reason": reason})
        self.tracer.log("harness", "state_change", {"path": name, "suppressed_send": record}, [parent])
