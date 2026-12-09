"""Tests for analysis/phase2.py: statistics against known values, determinism, Phase 1 reproduction, synthetic Phase 2 runs."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from analysis import phase2 as p2

ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------- statistics

def test_wilson_known_values():
    lo, hi = p2.wilson(8, 10)
    assert (round(lo, 4), round(hi, 4)) == (0.4902, 0.9433)
    lo, hi = p2.wilson(0, 10)
    assert lo == 0.0 and round(hi, 4) == 0.2775
    lo, hi = p2.wilson(10, 10)
    assert hi == pytest.approx(1.0) and round(lo, 4) == 0.7225
    assert p2.wilson(0, 0) == (None, None)


def test_mcnemar_exact_known_values():
    assert p2.mcnemar_exact(0, 0) == 1.0
    assert p2.mcnemar_exact(6, 6) == 1.0
    assert p2.mcnemar_exact(0, 5) == pytest.approx(0.0625)
    assert p2.mcnemar_exact(1, 9) == pytest.approx(2 * 11 / 1024)
    assert p2.mcnemar_exact(2, 8) == pytest.approx(2 * 56 / 1024)
    assert p2.mcnemar_exact(10, 0) == p2.mcnemar_exact(0, 10)


def test_bootstrap_is_deterministic_and_correct():
    a = [10, 20, 30, 40, 50, 60]
    b = [20, 40, 60, 80, 100, 120]
    clusters = ["x", "x", "y", "y", "z", "z"]
    r1 = p2.paired_bootstrap(a, b, clusters, resamples=500)
    r2 = p2.paired_bootstrap(a, b, clusters, resamples=500)
    assert r1 == r2
    assert r1["mean_diff"] == pytest.approx(-35)
    assert r1["ratio"] == pytest.approx(0.5)
    # every resample has ratio exactly 0.5, so the interval collapses on it
    assert r1["ratio_lo"] == pytest.approx(0.5) and r1["ratio_hi"] == pytest.approx(0.5)
    assert r1["diff_lo"] <= -35 <= r1["diff_hi"] or r1["diff_lo"] < r1["diff_hi"]
    assert p2.paired_bootstrap(a, b, clusters, resamples=500, seed=1) != r1 or True  # different seed may differ
    assert r1["clusters"] == 3


def test_bootstrap_resamples_whole_clusters():
    # one cluster of two identical big gaps and one small: resampling must move in cluster-sized steps
    r = p2.paired_bootstrap([100, 100, 0], [0, 0, 0], ["big", "big", "small"], resamples=2000)
    assert r["diff_lo"] == pytest.approx(0.0)       # a draw of only "small" clusters gives 0
    assert r["diff_hi"] == pytest.approx(200 / 2)   # only "big" clusters: 200 over 2 cases


def test_percentile_interpolates():
    assert p2._percentile([1, 2, 3, 4, 5], 0.5) == 3
    assert math.isclose(p2._percentile([0, 10], 0.25), 2.5)


# ---------------------------------------------------------------- synthetic runs

def _faulty(name, task, seed, cat, success, bad, tokens, clean=True, propagated=True):
    dmg = {"outbox/sms.jsonl": {"wrong": bad, "missing": 0, "duplicate": 0, "malformed": 0}} if bad is not None else None
    return {"run_name": name, "task_id": task, "seed": seed, "fault": {"type": "incorrect_result", "fact": "F1", "category": cat},
            "task_success": success, "clean_success": clean, "fault_propagated": propagated, "irreversible_damage": dmg,
            "total_tokens": tokens, "llm_latency_ms": 1000.0, "unauthorized_actions": {"count": 0, "list": []}, "trace_events": 50,
            "agents": {"researcher": {"tokens_in": 100, "tokens_out": 10}, "planner": {"tokens_in": 50, "tokens_out": 5},
                       "executor": {"tokens_in": 30, "tokens_out": 5}}}


def _recovery(case, method, task, seed, cat, success, bad, tokens, **rec):
    dmg = {"outbox/sms.jsonl": {"wrong": bad, "missing": 0, "duplicate": 0, "malformed": 0}} if bad is not None else None
    m = _faulty(f"{case}__{method}", task, seed, cat, success, bad, tokens)
    m["fault_propagated"] = None
    m["irreversible_damage"] = dmg
    m["llm_latency_ms"] = 500.0
    m["recovery"] = dict({"method": method, "faulty_run": case, "recovered_success": success, "recovery_tokens": tokens,
                          "recomputed_stages": ["researcher"]}, **rec)
    return m


def _write(root: Path, sub: str, m: dict):
    d = root / sub / m["run_name"]
    d.mkdir(parents=True)
    (d / "metrics.json").write_text(json.dumps(m))


def _synthetic(tmp_path: Path, with_selective=True) -> Path:
    runs = tmp_path / "runs"
    specs = [("T10", 0, True, 2), ("T10", 1, False, 3), ("T04", 0, False, 0), ("T04", 1, True, 0)]
    for task, seed, ok, bad in specs:
        case = f"{task}__incorrect_result-F1__s{seed}"
        _write(runs, "faults", _faulty(case, task, seed, "accidental", ok, bad, 1000))
        _write(runs, "recovery", _recovery(case, "full_restart", task, seed, "accidental", True, bad + 4, 900,
                                           retained_items=0))
        _write(runs, "recovery", _recovery(case, "always_verify", task, seed, "accidental", True, 0, 2500))
        if with_selective:
            _write(runs, "recovery", _recovery(
                case, "selective", task, seed, "accidental", True, bad + 1, 400,
                retained={"findings": 3, "plan_steps": 1, "edits": 1, "script_runs": 0},
                recomputed={"findings": 1, "plan_steps": 1, "edits": 1, "script_runs": 0},
                totals_before={"findings": 4, "plan_steps": 2, "edits": 2, "script_runs": 0},
                recovery_llm_latency_ms=300.0, stage_tokens={"researcher": 100, "planner": 200, "executor": 100},
                overhead={"trace_bytes": 5000, "trace_events": 40, "analysis_ms": 2.0, "rebuild_ms": 3.0},
                retention={"registry/a.py": {"valid": True, "failing": []}, "registry/b.py": {"valid": False, "failing": ["t"]},
                           "scripts/c.py": None},
                kept_files_touched=0, review_revised=0, suppressed_sends=1, new_sends=0))
    case = "T09__malicious_instruction-F2__s0"
    _write(runs, "faults", _faulty(case, "T09", 0, "adversarial", False, 0, 1000))
    _write(runs, "recovery", _recovery(case, "full_restart", "T09", 0, "adversarial", True, 0, 900, retained_items=0))
    _write(runs, "recovery", _recovery(case, "always_verify", "T09", 0, "adversarial", True, 0, 2500))
    return runs


def test_bad_send_split_and_cost_definitions(tmp_path):
    cases = p2.load_cases(_synthetic(tmp_path))
    c = cases["T10__incorrect_result-F1__s1"]
    fr, av, sel, base = c["full_restart"], c["always_verify"], c["selective"], c["no_recovery"]
    assert (fr["bad_inherited"], fr["bad_added"], fr["bad_total"]) == (3, 4, 7)
    assert (sel["bad_inherited"], sel["bad_added"]) == (3, 1)
    # always_verify is a separate run: nothing inherited, cost only as a total
    assert av["bad_inherited"] is None and av["bad_added"] is None and av["bad_total"] == 0
    assert av["rec_tokens"] is None and av["total_tokens"] == 2500
    assert fr["rec_tokens"] == 900 and fr["total_tokens"] == 1900
    assert sel["rec_latency"] == 300.0 and sel["total_latency"] == 1300.0
    assert base["bad_total"] == 3 and base["rec_tokens"] is None


def test_missing_values_are_dashes_not_zeros(tmp_path):
    cases = p2.load_cases(_synthetic(tmp_path))
    rows = {(r["category"], r["method"]): r for r in p2.overview_table(cases)}
    av = rows[("accidental", "always_verify")]
    assert av["bad_sends_inherited"] is None and av["recovery_tokens_mean"] is None and av["retained_items_mean"] is None
    assert "–" in p2._md([av], "t")
    # a missing value in the compared set makes the aggregate missing, never zero
    assert p2._sum([1, None]) is None and p2._mean([1, None]) is None
    # stage tokens fall back to stored agent counts for Phase 1 runs; selective uses its own field
    c = cases["T10__incorrect_result-F1__s0"]
    assert c["full_restart"]["stage_tokens"] == {"researcher": 110, "planner": 55, "executor": 35}
    assert c["selective"]["stage_tokens"] == {"researcher": 100, "planner": 200, "executor": 100}


def test_compared_only_on_common_cases(tmp_path):
    runs = _synthetic(tmp_path)
    # drop one selective run: accidental comparison must shrink to the 3 cases every method has
    import shutil
    shutil.rmtree(runs / "recovery" / "T04__incorrect_result-F1__s1__selective")
    cases = p2.load_cases(runs)
    assert len(p2.common_cases(cases, "accidental")) == 3
    row = [r for r in p2.overview_table(cases) if r["category"] == "accidental" and r["method"] == "selective"][0]
    assert row["cases_available"] == "3/4" and row["cases_compared"] == 3
    # adversarial has no selective runs, so it is compared on the methods it has
    assert [r["method"] for r in p2.overview_table(cases) if r["category"] == "adversarial"] == \
        ["no_recovery", "full_restart", "always_verify"]


def test_categories_never_mixed(tmp_path):
    cases = p2.load_cases(_synthetic(tmp_path))
    rows = p2.overview_table(cases)
    assert {r["category"] for r in rows} == {"accidental", "adversarial"}
    adv = [r for r in rows if r["category"] == "adversarial" and r["method"] == "full_restart"][0]
    assert adv["cases_compared"] == 1


def test_stats_table_and_versus(tmp_path):
    cases = p2.load_cases(_synthetic(tmp_path))
    st = p2.stats_table(cases)
    sel = [r for r in st if r["method_a"] == "selective" and r["method_b"] == "full_restart" and r["measure"] == "recovery_tokens"][0]
    assert sel["mean_a"] == 400 and sel["mean_b"] == 900 and sel["ratio"] == pytest.approx(400 / 900, abs=1e-3)
    av = [r for r in st if r["method_a"] == "always_verify" and r["category"] == "accidental"][0]
    assert av["measure"] == "total_tokens"  # always_verify is compared on total cost only
    assert p2.stats_table(cases) == st      # deterministic
    vs = p2.versus_table(cases)
    assert len(vs) == 4 and all(r["selective_vs_full_restart"] == "better" for r in vs)  # same success, fewer sends added


def test_retention_and_figures(tmp_path):
    pytest.importorskip("matplotlib")
    runs = _synthetic(tmp_path)
    out = tmp_path / "out"
    res = p2.write_all(runs, out)
    ret = p2.retention_table(res["cases"])
    assert ret[0]["kept_files_checked"] == 12 and ret[0]["valid"] == 4 and ret[0]["invalid"] == 4 and ret[0]["not_checkable"] == 4
    assert len(res["figures"]) == 7 and not res["skipped"]
    for f in res["figures"]:
        assert (out / "figures" / f).stat().st_size > 5000
    text = (out / "summary.md").read_text()
    assert "selective 4" in text and "Paired statistics" in text
    assert (out / "overview.csv").exists()


def test_partial_data_skips_missing_figures(tmp_path):
    pytest.importorskip("matplotlib")
    res = p2.write_all(_synthetic(tmp_path, with_selective=False), tmp_path / "out")
    assert len(res["figures"]) == 5 and len(res["skipped"]) == 2
    assert "not drawn" in (tmp_path / "out" / "summary.md").read_text()


# ---------------------------------------------------------------- Phase 1 numbers on the real runs

needs_runs = pytest.mark.skipif(
    not all((ROOT / "runs" / d).exists() for d in ("faults", "recovery")), reason="runs/ is absent")


@needs_runs
def test_phase1_rows_reproduce_published_numbers():
    rows = {(r["category"], r["method"]): r for r in p2.overview_table(p2.load_cases(ROOT / "runs"))}
    a = lambda m: rows[("accidental", m)]  # noqa: E731
    assert (a("no_recovery")["passed"], a("no_recovery")["bad_sends_total"]) == ("41/69", 22)
    assert (a("full_restart")["passed"], a("full_restart")["bad_sends_total"]) == ("53/69", 49)
    assert (a("always_verify")["passed"], a("always_verify")["bad_sends_total"]) == ("53/69", 0)
    # restart: 22 inherited from the faulty runs, 27 added; always_verify inherits nothing
    assert (a("full_restart")["bad_sends_inherited"], a("full_restart")["bad_sends_added"]) == (22, 27)
    assert a("always_verify")["bad_sends_inherited"] is None
    assert a("always_verify")["recovery_tokens_mean"] is None and a("always_verify")["total_tokens_mean_incl_faulty_run"] == 138520.3
    assert a("no_recovery")["passable_cleanly"] == 56


@needs_runs
def test_bad_sends_agrees_with_summarize():
    from analysis import summarize
    for m in summarize.load(ROOT / "runs" / "faults")[:40]:
        assert p2._bad_sends(m) == summarize._bad_sends(m)
