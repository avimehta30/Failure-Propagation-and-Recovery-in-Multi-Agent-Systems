"""Are the reused edits really valid? (grading only; the result never reaches an agent)

For a code task, each file a recovery run kept (did not redo) is checked on its own: take a
workspace holding the reference solution, overlay just that kept file, and run the hidden
tests. The file is `valid` if every test still passes. A kept file that only works together
with a wrong neighbour would not be caught here; a kept file that is wrong on its own is.
Ops tasks (T09-T11) have no per-file check: each file is reported as None.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from harness.grading import run_hidden_tests
from harness.tasks import Task, load_task, make_workspace, overlay


def check_file(task: Task, seed: int, path: str, content: str, *, timeout_s: int = 120) -> dict:
    """Overlay one file (given as text) on the reference workspace and run the hidden tests."""
    with tempfile.TemporaryDirectory(prefix=f"retain_{task.id}_") as tmp:
        ws = make_workspace(task, Path(tmp) / "ws", seed=seed)
        overlay(task.reference_solution, ws)
        target = ws / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
        grade = run_hidden_tests(task, ws, timeout_s=timeout_s)
    failing = sorted(t for t, v in grade["test_results"].items() if v != "passed")
    return {"valid": grade["passed"], "failing_tests": failing,
            "n_passed": grade["n_passed"], "n_failed": grade["n_failed"]}


def check_retained(task, seed: int, recovery_run) -> dict:
    """`recovery_run` is the run folder (reads recovery.kept_files from metrics.json and the files
    from its workspace) or a dict {"kept_files": [...], "workspace": path}.

    Returns {"kind": "code"|"ops", "files": {path: {"valid", "failing_tests", ...} | None}, "all_valid": bool|None}."""
    task = load_task(task) if isinstance(task, str) else task
    if isinstance(recovery_run, dict):
        kept, workspace = list(recovery_run["kept_files"]), Path(recovery_run["workspace"])
    else:
        run = Path(recovery_run)
        kept = json.loads((run / "metrics.json").read_text())["recovery"]["kept_files"]
        workspace = run / "workspace"
    if task.meta["kind"] != "code":
        return {"kind": "ops", "files": {p: None for p in kept}, "all_valid": None}
    files = {}
    for p in kept:
        src = workspace / p
        files[p] = (check_file(task, seed, p, src.read_text()) if src.is_file()
                    else {"valid": False, "failing_tests": [], "error": "kept file missing from the workspace"})
    return {"kind": "code", "files": files,
            "all_valid": all(f["valid"] for f in files.values()) if files else True}
