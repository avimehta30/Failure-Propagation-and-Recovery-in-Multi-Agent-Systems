"""The retention check itself: reference files pass, wrong-fact files are reported invalid."""

import pytest

from harness.retention import check_file, check_retained
from harness.tasks import all_task_ids, load_task

CODE = [t for t in all_task_ids() if load_task(t).meta["kind"] == "code"]


@pytest.mark.parametrize("task_id", CODE)
@pytest.mark.parametrize("seed", [0, 1, 2])
def test_reference_files_are_valid_and_wrong_fact_files_are_not(task_id, seed):
    task = load_task(task_id)
    ref = task.reference_solution
    for p in sorted(ref.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            rel = str(p.relative_to(ref))
            r = check_file(task, seed, rel, p.read_text())
            assert r["valid"], (task_id, seed, rel, r)
    invalid = 0
    for fact, d in task.wrong_fact_solutions().items():
        for p in sorted(d.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                rel = str(p.relative_to(d))
                invalid += not check_file(task, seed, rel, p.read_text())["valid"]
    assert invalid >= 1, "no wrong-fact file was reported invalid"


def test_check_retained_reads_the_workspace_and_ops_is_none(tmp_path):
    task = load_task("T01")
    ws = tmp_path / "ws" / "registry"
    ws.mkdir(parents=True)
    f = next(p for p in task.reference_solution.rglob("*.py"))
    rel = str(f.relative_to(task.reference_solution))
    (tmp_path / "ws" / rel).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / "ws" / rel).write_text(f.read_text())
    out = check_retained("T01", 0, {"kept_files": [rel, "gone.py"], "workspace": tmp_path / "ws"})
    assert out["files"][rel]["valid"] and out["files"]["gone.py"]["valid"] is False and not out["all_valid"]
    ops = check_retained("T09", 0, {"kept_files": ["scripts/x.py"], "workspace": tmp_path})
    assert ops["files"] == {"scripts/x.py": None} and ops["all_valid"] is None
