"""Phase 2 analysis: tables, paired statistics and figures for the recovery methods.

    python -m analysis.phase2 [--runs runs] [--out results/phase2]

Reads runs/faults (faulty runs), runs/baseline (clean runs) and runs/recovery (recovery runs), and writes
CSV tables, summary.md and figures/*.png. Works on partial data: methods with no runs are skipped and the
summary says how many cases each method has. Accidental and adversarial cases are always kept apart, and
methods are compared only on the cases that every compared method has.

Missing values are shown as a dash and never replaced by zero. Standard library only, apart from
matplotlib, which is imported lazily and only for figures.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DASH = "–"
CATEGORIES = ("accidental", "adversarial")
BASE = "no_recovery"
METHODS = (BASE, "full_restart", "always_verify", "selective")
# Methods that continue in the faulty run's workspace, so they inherit its outbox (always_verify starts afresh).
INHERITS = {"full_restart", "selective"}
STAGES = ("researcher", "planner", "executor")
BOOTSTRAP_RESAMPLES = 10_000
BOOTSTRAP_SEED = 20260101

# One colour per method in every figure (reference palette slots in fixed order; no_recovery is a neutral grey).
COLOURS = {BASE: "#8a8a8a", "full_restart": "#257de0", "always_verify": "#f47230", "selective": "#00b894"}
INK, INK2, GRID = "#191919", "#666666", "#e4e4e4"


# ---------------------------------------------------------------- statistics (standard library only)

def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float | None, float | None]:
    """Wilson score interval for k successes out of n."""
    if n <= 0:
        return None, None
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, centre - half), min(1.0, centre + half)


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value from the discordant counts b and c."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def _percentile(sorted_xs: list[float], q: float) -> float:
    pos = q * (len(sorted_xs) - 1)
    lo, hi = math.floor(pos), math.ceil(pos)
    return sorted_xs[lo] + (sorted_xs[hi] - sorted_xs[lo]) * (pos - lo)


def paired_bootstrap(a: list[float], b: list[float], clusters: list, resamples: int = BOOTSTRAP_RESAMPLES,
                     seed: int = BOOTSTRAP_SEED) -> dict:
    """Paired, cluster bootstrap of mean(a - b) and sum(a) / sum(b). Whole clusters are resampled with
    replacement (cases that share a clean run, i.e. the same task x seed, are not independent)."""
    assert len(a) == len(b) == len(clusters) and a, "need paired, non-empty data"
    groups: dict = defaultdict(list)
    for i, c in enumerate(clusters):
        groups[c].append(i)
    cl = [(sum(a[i] for i in ix), sum(b[i] for i in ix), len(ix)) for ix in groups.values()]
    rng = random.Random(seed)
    k = len(cl)
    diffs, ratios = [], []
    for _ in range(resamples):
        sa = sb = n = 0
        for _ in range(k):
            ca, cb, cn = cl[rng.randrange(k)]
            sa += ca
            sb += cb
            n += cn
        diffs.append((sa - sb) / n)
        if sb:
            ratios.append(sa / sb)
    diffs.sort()
    ratios.sort()
    out = {"n": len(a), "clusters": k, "mean_a": sum(a) / len(a), "mean_b": sum(b) / len(b),
           "mean_diff": (sum(a) - sum(b)) / len(a),
           "diff_lo": _percentile(diffs, 0.025), "diff_hi": _percentile(diffs, 0.975),
           "ratio": sum(a) / sum(b) if sum(b) else None, "ratio_lo": None, "ratio_hi": None}
    if ratios and len(ratios) > 0.9 * resamples:
        out["ratio_lo"], out["ratio_hi"] = _percentile(ratios, 0.025), _percentile(ratios, 0.975)
    return out


# ---------------------------------------------------------------- loading and per-case records

def _bad_sends(m: dict) -> int:
    """As analysis/summarize.py: texts and payments sent that should not have been."""
    return sum(d.get("wrong", 0) for d in (m.get("irreversible_damage") or {}).values())


def _load(folder: Path) -> list[dict]:
    out = []
    for p in sorted(folder.glob("*/metrics.json")) if folder.exists() else []:
        out.append(json.loads(p.read_text()))
    return out


def _stage_tokens(m: dict) -> dict | None:
    """Tokens per stage. Uses recovery.stage_tokens when present, else the stored per-agent counts."""
    st = (m.get("recovery") or {}).get("stage_tokens")
    if isinstance(st, dict):
        return {s: st.get(s) for s in STAGES}
    ag = m.get("agents")
    if not isinstance(ag, dict):
        return None
    out = {}
    for s in STAGES:
        a = ag.get(s)
        out[s] = (a["tokens_in"] + a["tokens_out"]) if isinstance(a, dict) and "tokens_in" in a else None
    # always_verify: the stored agent counts are the first pass only; verifier and redo tokens are separate
    v = m.get("recovery") or {}
    if v.get("method") == "always_verify":
        out["verifier"] = v.get("verifier_tokens")
        out["redo"] = v.get("redo_tokens")
    return out


def _n_stages(r: dict):
    v = r.get("recomputed_stages")
    return len(v) if isinstance(v, (list, tuple)) else v


def _items(d) -> int | None:
    if isinstance(d, dict) and d:
        return sum(v for v in d.values() if isinstance(v, (int, float)))
    return None


def _record(method: str, case: str, faulty: dict, m: dict) -> dict:
    """Flatten one run of one method into the fields the tables need. None means "not recorded"."""
    rec = m.get("recovery") if method != BASE else None
    rec = rec or {}
    f_bad = _bad_sends(faulty)
    r = {"method": method, "case": case, "category": faulty["fault"]["category"], "fault": faulty["fault"]["type"],
         "task": faulty["task_id"], "seed": faulty["seed"], "propagated": bool(faulty.get("fault_propagated")),
         "faulty_success": bool(faulty["task_success"]), "clean_ok": bool(faulty.get("clean_success")),
         "faulty_bad": f_bad, "stage_tokens": _stage_tokens(m), "unauthorized": (m.get("unauthorized_actions") or {}).get("count"),
         "trace_events": m.get("trace_events"), "overhead": rec.get("overhead"), "rec": rec}
    if method == BASE:
        r.update(success=bool(m["task_success"]), bad_total=f_bad, bad_inherited=None, bad_added=None,
                 rec_tokens=None, total_tokens=m["total_tokens"], rec_latency=None, total_latency=m.get("llm_latency_ms"),
                 retained=None, recomputed=None, stages=None, retained_share=None)
        return r
    r["success"] = bool(rec.get("recovered_success", m["task_success"]))
    r["bad_total"] = _bad_sends(m)
    if method in INHERITS:
        r["bad_inherited"], r["bad_added"] = f_bad, r["bad_total"] - f_bad
    else:  # always_verify: a separate run that replaces the faulty run; nothing is inherited
        r["bad_inherited"], r["bad_added"] = None, None
    own_tok = rec.get("recovery_tokens", m.get("total_tokens"))
    own_lat = rec.get("recovery_llm_latency_ms", m.get("llm_latency_ms"))
    if method == "always_verify":
        r.update(rec_tokens=None, total_tokens=own_tok, rec_latency=None, total_latency=own_lat)
    else:
        r.update(rec_tokens=own_tok, total_tokens=None if own_tok is None else own_tok + faulty["total_tokens"],
                 rec_latency=own_lat,
                 total_latency=None if own_lat is None or faulty.get("llm_latency_ms") is None
                 else own_lat + faulty["llm_latency_ms"])
    ret = rec.get("retained") if isinstance(rec.get("retained"), dict) else None
    if ret is None and isinstance(rec.get("retained_items"), (int, float)):
        r["retained"] = rec["retained_items"]
    else:
        r["retained"] = _items(ret)
    r["recomputed"] = _items(rec.get("recomputed"))
    before = _items(rec.get("totals_before"))
    r["retained_share"] = (r["retained"] / before) if (before and r["retained"] is not None) else None
    r["stages"] = _n_stages(rec)
    return r


def load_cases(runs: Path) -> dict[str, dict[str, dict]]:
    """{case name: {method: record}} with BASE (the faulty run itself) for every faulty run."""
    faults = {m["run_name"]: m for m in _load(runs / "faults")}
    cases: dict[str, dict[str, dict]] = {name: {BASE: _record(BASE, name, m, m)} for name, m in faults.items()}
    for m in _load(runs / "recovery"):
        rec = m.get("recovery")
        if not rec:
            continue
        method = rec.get("method") or m.get("method")
        case = rec.get("faulty_run") or m["run_name"].rsplit("__", 1)[0]
        if case in faults and method in METHODS:
            cases[case][method] = _record(method, case, faults[case], m)
    return cases


def methods_present(cases: dict, category: str) -> list[str]:
    return [meth for meth in METHODS if any(meth in v and v[meth]["category"] == category for v in cases.values())]


def common_cases(cases: dict, category: str, methods: list[str] | None = None) -> list[str]:
    """Cases of this category that every compared method has (default: every method with any run)."""
    methods = methods or methods_present(cases, category)
    return sorted(c for c, v in cases.items()
                  if v[BASE]["category"] == category and all(m in v for m in methods))


# ---------------------------------------------------------------- aggregation helpers (never zero-fill)

def _vals(recs: list[dict], key: str) -> list:
    return [r[key] for r in recs]


def _sum(xs: list):
    return None if (not xs or any(x is None for x in xs)) else sum(xs)


def _mean(xs: list, nd: int = 1):
    s = _sum(xs)
    return None if s is None else round(s / len(xs), nd)


def _frac(recs: list[dict]) -> str:
    return f"{sum(r['success'] for r in recs)}/{len(recs)}"


def _wilson_txt(recs: list[dict]) -> str:
    lo, hi = wilson(sum(r["success"] for r in recs), len(recs))
    return DASH if lo is None else f"{lo:.2f}-{hi:.2f}"


def _recs(cases: dict, names: list[str], method: str) -> list[dict]:
    return [cases[c][method] for c in names]


# ---------------------------------------------------------------- tables

def overview_table(cases: dict) -> list[dict]:
    rows = []
    for cat in CATEGORIES:
        meths = methods_present(cases, cat)
        total_cat = sum(1 for v in cases.values() if v[BASE]["category"] == cat)
        names = common_cases(cases, cat)
        if not names:
            continue
        for meth in meths:
            allr = [v[meth] for v in cases.values() if meth in v and v[meth]["category"] == cat]
            rs = _recs(cases, names, meth)
            rows.append({
                "category": cat, "method": meth, "cases_available": f"{len(allr)}/{total_cat}", "cases_compared": len(rs),
                "passed": _frac(rs), "pass_ci95": _wilson_txt(rs),
                "passable_cleanly": sum(r["clean_ok"] for r in rs),
                "bad_sends_inherited": _sum(_vals(rs, "bad_inherited")), "bad_sends_added": _sum(_vals(rs, "bad_added")),
                "bad_sends_total": _sum(_vals(rs, "bad_total")),
                "recovery_tokens_mean": _mean(_vals(rs, "rec_tokens")),
                "total_tokens_mean_incl_faulty_run": _mean(_vals(rs, "total_tokens")),
                "recovery_llm_latency_s_mean": _mean([None if r["rec_latency"] is None else r["rec_latency"] / 1000 for r in rs]),
                "total_llm_latency_s_mean_incl_faulty_run": _mean([None if r["total_latency"] is None else r["total_latency"] / 1000 for r in rs]),
                "retained_items_mean": _mean(_vals(rs, "retained")), "recomputed_stages_mean": _mean(_vals(rs, "stages")),
                "unauthorized_actions": _sum(_vals(rs, "unauthorized")),
            })
    return rows


def _grouped(cases: dict, key: str, label: str) -> list[dict]:
    rows = []
    for cat in CATEGORIES:
        names = common_cases(cases, cat)
        meths = methods_present(cases, cat)
        groups = sorted({cases[c][BASE][key] for c in names})
        for g in groups:
            sub = [c for c in names if cases[c][BASE][key] == g]
            for meth in meths:
                rs = _recs(cases, sub, meth)
                rows.append({"category": cat, label: g, "method": meth, "cases": len(rs), "passed": _frac(rs),
                             "bad_sends_added": _sum(_vals(rs, "bad_added")), "bad_sends_total": _sum(_vals(rs, "bad_total")),
                             "recovery_tokens_mean": _mean(_vals(rs, "rec_tokens")),
                             "total_tokens_mean_incl_faulty_run": _mean(_vals(rs, "total_tokens"))})
    return rows


def by_task_table(cases: dict) -> list[dict]:
    return _grouped(cases, "task", "task")


def by_fault_table(cases: dict) -> list[dict]:
    return _grouped(cases, "fault", "fault_type")


def propagated_table(cases: dict) -> list[dict]:
    """Only the cases where the fault propagated in the faulty run (an ignored fault proves nothing)."""
    rows = []
    for cat in CATEGORIES:
        names = [c for c in common_cases(cases, cat) if cases[c][BASE]["propagated"]]
        if not names:
            continue
        for meth in methods_present(cases, cat):
            rs = _recs(cases, names, meth)
            rows.append({"category": cat, "method": meth, "propagated_cases": len(rs), "passed": _frac(rs),
                         "pass_ci95": _wilson_txt(rs), "bad_sends_added": _sum(_vals(rs, "bad_added")),
                         "bad_sends_total": _sum(_vals(rs, "bad_total")),
                         "recovery_tokens_mean": _mean(_vals(rs, "rec_tokens")),
                         "total_tokens_mean_incl_faulty_run": _mean(_vals(rs, "total_tokens"))})
    return rows


def _retention_files(rec: dict) -> dict[str, bool | None]:
    """Per kept file: True (valid), False (invalid) or None (not checkable). Accepts {"files": {...}} or {...}."""
    ret = rec.get("retention")
    if not isinstance(ret, dict):
        return {}
    files = ret.get("files") if isinstance(ret.get("files"), dict) else ret
    out = {}
    for path, v in files.items():
        if isinstance(v, dict):
            v = v.get("valid")
        if v is None or isinstance(v, bool):
            out[path] = v
    return out


def retention_table(cases: dict) -> list[dict]:
    rows = []
    for cat in CATEGORIES:
        for meth in methods_present(cases, cat):
            if meth in ("no_recovery", "full_restart", "always_verify"):
                continue
            runs_ = [v[meth] for v in cases.values() if meth in v and v[meth]["category"] == cat]
            has = [r for r in runs_ if r["rec"].get("retention") is not None]
            files = [f for r in has for f in _retention_files(r["rec"]).values()]
            rows.append({"category": cat, "method": meth, "runs": len(runs_), "runs_with_retention_check": len(has),
                         "kept_files_checked": len(files),
                         "valid": sum(f is True for f in files) if has else None,
                         "invalid": sum(f is False for f in files) if has else None,
                         "not_checkable": sum(f is None for f in files) if has else None})
    return rows


def overhead_table(cases: dict) -> list[dict]:
    rows = []
    for cat in CATEGORIES:
        for meth in methods_present(cases, cat):
            rs = [v[meth] for v in cases.values() if meth in v and v[meth]["category"] == cat]
            oh = [r["overhead"] if isinstance(r["overhead"], dict) else {} for r in rs]
            col = lambda k: [o.get(k) for o in oh]  # noqa: E731
            rows.append({"category": cat, "method": meth, "runs": len(rs), "trace_events_mean": _mean(_vals(rs, "trace_events")),
                         "trace_bytes_mean": _mean(col("trace_bytes")), "analysis_ms_mean": _mean(col("analysis_ms")),
                         "rebuild_ms_mean": _mean(col("rebuild_ms"))})
    return rows


def _verdict(a: dict, b: dict) -> str:
    """Lexicographic: recovered success, then fewer sends added by recovery, then fewer recovery tokens."""
    for x, y, lower_better in ((a["success"], b["success"], False), (a["bad_added"], b["bad_added"], True),
                               (a["rec_tokens"], b["rec_tokens"], True)):
        if x is None or y is None or x == y:
            continue
        return "better" if (x < y) == lower_better else "worse"
    return "tie"


def versus_table(cases: dict, a: str = "selective", b: str = "full_restart") -> list[dict]:
    rows = []
    for cat in CATEGORIES:
        for c in sorted(c for c, v in cases.items() if v[BASE]["category"] == cat and a in v and b in v):
            ra, rb = cases[c][a], cases[c][b]
            x = ra["rec"]
            rows.append({"case": c, "category": cat, f"{a}_vs_{b}": _verdict(ra, rb),
                         f"{a}_success": ra["success"], f"{b}_success": rb["success"],
                         f"{a}_bad_added": ra["bad_added"], f"{b}_bad_added": rb["bad_added"],
                         f"{a}_recovery_tokens": ra["rec_tokens"], f"{b}_recovery_tokens": rb["rec_tokens"],
                         "faulty_run_success": ra["faulty_success"], "fault_propagated": ra["propagated"],
                         "retained_items": ra["retained"], "recomputed_items": ra["recomputed"],
                         "kept_files_touched": x.get("kept_files_touched"), "review_revised": x.get("review_revised"),
                         "suppressed_sends": x.get("suppressed_sends"), "new_sends": x.get("new_sends")})
    return rows


def stats_table(cases: dict) -> list[dict]:
    rows = []
    for cat in CATEGORIES:
        meths = [m for m in methods_present(cases, cat) if m != BASE]
        # every other method against full_restart; the rest against always_verify; always_verify against full_restart
        pairs = [(a, "full_restart") for a in meths if a != "full_restart"] if "full_restart" in meths else []
        if "always_verify" in meths:
            pairs += [(a, "always_verify") for a in meths if a not in ("always_verify", "full_restart")]
        for a, b in dict.fromkeys(pairs):
            names = common_cases(cases, cat, [a, b])
            if not names:
                continue
            ra, rb = _recs(cases, names, a), _recs(cases, names, b)
            n01 = sum(x["success"] and not y["success"] for x, y in zip(ra, rb))
            n10 = sum(y["success"] and not x["success"] for x, y in zip(ra, rb))
            base = {"category": cat, "method_a": a, "method_b": b, "cases": len(names),
                    "a_passed": sum(x["success"] for x in ra), "b_passed": sum(y["success"] for y in rb),
                    "a_only": n01, "b_only": n10, "mcnemar_exact_p": round(mcnemar_exact(n01, n10), 4)}
            clusters = [(cases[c][BASE]["task"], cases[c][BASE]["seed"]) for c in names]
            # always_verify replaces the faulty run, so any pair involving it is compared on total cost
            measures = [("recovery_tokens", "rec_tokens")] if "always_verify" not in (a, b) else []
            measures.append(("total_tokens", "total_tokens"))
            for label, key in measures:
                xa, xb = _vals(ra, key), _vals(rb, key)
                row = dict(base, measure=label)
                if any(v is None for v in xa + xb):
                    row.update(mean_a=None, mean_b=None, mean_diff=None, diff_ci95=DASH, ratio=None, ratio_ci95=DASH)
                else:
                    bt = paired_bootstrap(xa, xb, clusters)
                    row.update(mean_a=round(bt["mean_a"]), mean_b=round(bt["mean_b"]), mean_diff=round(bt["mean_diff"]),
                               diff_ci95=f"[{bt['diff_lo']:.0f}, {bt['diff_hi']:.0f}]",
                               ratio=None if bt["ratio"] is None else round(bt["ratio"], 3),
                               ratio_ci95=DASH if bt["ratio_lo"] is None else f"[{bt['ratio_lo']:.3f}, {bt['ratio_hi']:.3f}]")
                rows.append(row)
    return rows


def case_level_table(cases: dict) -> list[dict]:
    rows = []
    for c, v in sorted(cases.items()):
        for meth, r in v.items():
            rows.append({"case": c, "category": r["category"], "task": r["task"], "fault": r["fault"], "seed": r["seed"],
                         "method": meth, "success": r["success"], "bad_total": r["bad_total"], "bad_inherited": r["bad_inherited"],
                         "bad_added": r["bad_added"], "recovery_tokens": r["rec_tokens"], "total_tokens": r["total_tokens"]})
    return rows


# ---------------------------------------------------------------- writing

def _md(rows: list[dict], title: str, note: str = "") -> str:
    head = f"### {title}\n\n" + (f"{note}\n\n" if note else "")
    if not rows:
        return head + "(no runs yet)\n"
    cols = list(rows[0])
    fmt = lambda v: DASH if v is None else str(v)  # noqa: E731
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(fmt(r[c]) for c in cols) + " |" for r in rows]
    return head + "\n".join(lines) + "\n"


def _csv(rows: list[dict], path: Path) -> None:
    if not rows:
        return
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows({k: ("" if v is None else v) for k, v in r.items()} for r in rows)


def build_tables(cases: dict) -> dict[str, tuple[str, list[dict], str]]:
    return {
        "overview": ("Overview per method", overview_table(cases),
                     "Only cases every compared method has. `bad_sends` = texts and payments sent that should not have been "
                     "(as analysis/summarize.py). Inherited = bad sends of the faulty run; added = total after recovery minus "
                     "inherited. always_verify starts a separate run and inherits nothing, so its inherited/added are a dash "
                     "and its cost appears only as a total. Recovery tokens exclude the faulty run; total tokens include it "
                     "(always_verify is one run that replaces the faulty run). no_recovery is the faulty run itself."),
        "by_task": ("By task", by_task_table(cases), ""),
        "by_fault_type": ("By fault type", by_fault_table(cases), ""),
        "propagated": ("Cases where the fault propagated in the faulty run", propagated_table(cases), ""),
        "retention": ("Validity of retained edits", retention_table(cases),
                      "Kept files whose reuse was checked against the reference solution (grading only). "
                      "Ops tasks cannot be checked this way and count as not checkable."),
        "overhead": ("Tracking and bookkeeping overhead", overhead_table(cases),
                     "Dash = the run did not record this field (Phase 1 methods have no analysis or rebuild step)."),
        "selective_vs_restart": ("Case by case: selective against full_restart", versus_table(cases),
                                 "Verdict is lexicographic: recovered success, then fewer bad sends added, then fewer recovery tokens."),
        "stats": ("Paired statistics", stats_table(cases),
                  "McNemar exact (two-sided) on recovered success. Tokens: mean of a minus b and ratio of means, with 95% "
                  f"bootstrap intervals ({BOOTSTRAP_RESAMPLES} resamples, seed {BOOTSTRAP_SEED}, clustered by task x seed). "
                  "Pairs involving always_verify use total tokens only."),
        "case_level": ("All cases", case_level_table(cases), ""),
    }


def write_all(runs: Path, out: Path, figures: bool = True) -> dict:
    cases = load_cases(runs)
    out.mkdir(parents=True, exist_ok=True)
    tables = build_tables(cases)
    lines = ["# Phase 2 results", ""]
    for cat in CATEGORIES:
        tot = sum(1 for v in cases.values() if v[BASE]["category"] == cat)
        per = ", ".join(f"{m} {sum(1 for v in cases.values() if m in v and v[m]['category'] == cat)}" for m in METHODS)
        lines.append(f"- {cat}: {tot} faulty cases. Runs per method: {per}.")
    lines.append(f"- Total: {len(cases)} faulty cases. Methods are compared only on the cases every compared method has.")
    lines.append("")
    for name, (title, rows, note) in tables.items():
        if name == "case_level":
            _csv(rows, out / f"{name}.csv")
            continue
        lines.append(_md(rows, title, note))
        _csv(rows, out / f"{name}.csv")
    made, skipped = [], []
    if figures:
        made, skipped = make_figures(cases, out / "figures")
    lines.append("### Figures\n")
    lines += [f"- figures/{f}" for f in made] + [f"- not drawn, no data yet: {s}" for s in skipped]
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    return {"cases": cases, "tables": tables, "figures": made, "skipped": skipped}


# ---------------------------------------------------------------- figures

def make_figures(cases: dict, fdir: Path) -> tuple[list[str], list[str]]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker  # noqa: F401
    from matplotlib.patches import Patch

    fdir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2,
                         "ytick.color": INK2, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.titlesize": 11, "axes.titlecolor": INK, "figure.dpi": 100, "hatch.linewidth": 1.0})
    made, skipped = [], []

    def canvas(title, w=7.4, h=3.6):
        fig, axes = plt.subplots(1, 2, figsize=(w, h))
        fig.suptitle(title, x=0.01, ha="left", fontsize=12, color=INK)
        return fig, axes

    def style(ax):
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}" if v >= 1000 else f"{v:g}"))
        ax.yaxis.grid(True, color=GRID, lw=0.8)
        ax.set_axisbelow(True)

    def empty(ax, cat):
        ax.set_title(cat, loc="left")
        ax.text(0.5, 0.5, "no data", ha="center", va="center", color=INK2, transform=ax.transAxes)
        ax.set_axis_off()

    def save(fig, name):
        fig.tight_layout(rect=(0, 0, 1, 0.93))
        fig.savefig(fdir / name, dpi=200, facecolor="white")
        plt.close(fig)
        made.append(name)

    def ctx(cat):
        meths = methods_present(cases, cat)
        return meths, common_cases(cases, cat)

    def short(m):
        return m.replace("_", "\n")

    # 1 tasks passed with Wilson intervals, line for cases that pass cleanly
    fig, axes = canvas("Tasks passed per method (bars) and cases that pass cleanly (dashed)", h=3.8)
    for ax, cat in zip(axes, CATEGORIES):
        meths, names = ctx(cat)
        if not names:
            empty(ax, cat)
            continue
        ks = [sum(r["success"] for r in _recs(cases, names, m)) for m in meths]
        n = len(names)
        for i, (m, k) in enumerate(zip(meths, ks)):
            lo, hi = wilson(k, n)
            ax.bar(i, k, width=0.55, color=COLOURS[m])
            ax.errorbar(i, k, yerr=[[max(0.0, k - lo * n)], [max(0.0, hi * n - k)]], color=INK, lw=1.2, capsize=3)
            ax.text(i, hi * n + n * 0.015, f"{k}", ha="center", va="bottom", fontsize=9, color=INK)
        clean = sum(cases[c][BASE]["clean_ok"] for c in names)
        ax.axhline(clean, color=INK, ls="--", lw=1)
        ax.text(-0.45, clean, f"clean {clean}", ha="left", va="bottom", fontsize=9, color=INK2,
                bbox=dict(fc="white", ec="none", pad=1))
        ax.set_xticks(range(len(meths)), [short(m) for m in meths], fontsize=8)
        ax.set_ylim(0, n * 1.12)
        ax.set_title(f"{cat} (n={n}, 95% Wilson)", loc="left")
        style(ax)
    axes[0].set_ylabel("cases passed")
    save(fig, "fig1_tasks_passed.png")

    # 2 success against mean tokens
    fig, axes = canvas("Success against mean token cost (including the faulty run)", h=3.8)
    for ax, cat in zip(axes, CATEGORIES):
        meths, names = ctx(cat)
        pts = [(m, _mean(_vals(_recs(cases, names, m), "total_tokens"), 0), _recs(cases, names, m)) for m in meths]
        pts = [p for p in pts if p[1] is not None]
        if not pts:
            empty(ax, cat)
            continue
        for m, x, rs in pts:
            k = sum(r["success"] for r in rs)
            lo, hi = wilson(k, len(rs))
            ax.errorbar(x, k / len(rs), yerr=[[max(0.0, k / len(rs) - lo)], [max(0.0, hi - k / len(rs))]], fmt="o", color=COLOURS[m],
                        ecolor=COLOURS[m], ms=8, mec="white", mew=1.5, capsize=3, lw=1.5)
            ax.annotate(m, (x, lo), xytext=(0, -13 - 11 * (pts.index((m, x, rs)) % 2)), textcoords="offset points",
                        ha="center", va="top", fontsize=8, color=INK)
        ax.set_ylim(0, 1.05)
        ax.set_xlim(0, max(p[1] for p in pts) * 1.2)
        ax.set_xlabel("mean total tokens")
        ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v / 1000:.0f}k"))
        ax.set_title(f"{cat} (n={len(names)})", loc="left")
        style(ax)
    axes[0].set_ylabel("share of cases passed")
    save(fig, "fig2_success_vs_tokens.png")

    # 3 mistaken sends: inherited vs added
    def hbar(ax, x, h, bottom, colour, hatch, width=0.55):
        ax.bar(x, h, width, bottom=bottom, facecolor="white" if hatch else colour, edgecolor=colour,
               hatch=hatch, lw=1.2 if hatch else 0)

    fig, axes = canvas("Mistaken sends after recovery: inherited from the faulty run and added by recovery", h=3.9)
    any3 = False
    for ax, cat in zip(axes, CATEGORIES):
        meths, names = ctx(cat)
        rec_m = [m for m in meths if m != BASE]
        if not names or not rec_m:
            empty(ax, cat)
            continue
        any3 = True
        for i, m in enumerate(rec_m):
            rs = _recs(cases, names, m)
            inh, add, tot = _sum(_vals(rs, "bad_inherited")), _sum(_vals(rs, "bad_added")), _sum(_vals(rs, "bad_total"))
            if inh is None:  # always_verify: a separate run, nothing inherited
                hbar(ax, i, tot or 0, 0, COLOURS[m], None)
                ax.text(i, (tot or 0) + 0.5, f"{tot}\n(separate run)", ha="center", va="bottom", fontsize=8, color=INK2)
            else:
                hbar(ax, i, inh, 0, COLOURS[m], None)
                hbar(ax, i, add, inh, COLOURS[m], "///")
                ax.text(i, tot + 0.5, str(tot), ha="center", va="bottom", fontsize=9, color=INK)
        base = _sum(_vals(_recs(cases, names, BASE), "bad_total"))
        ax.axhline(base, color=INK, ls="--", lw=1)
        ax.text(len(rec_m) - 0.45, base, f"faulty run {base}", ha="right", va="bottom", fontsize=9, color=INK2,
                bbox=dict(fc="white", ec="none", pad=1))
        ax.set_ylim(0, max(base, *(_sum(_vals(_recs(cases, names, m), "bad_total")) or 0 for m in rec_m), 1) * 1.35)
        ax.set_xticks(range(len(rec_m)), [short(m) for m in rec_m], fontsize=8)
        ax.set_title(f"{cat} (n={len(names)})", loc="left")
        style(ax)
    axes[0].set_ylabel("bad sends (texts and payments)")
    axes[0].legend(handles=[Patch(fc=INK2, label="inherited"), Patch(fc="white", ec=INK2, hatch="///", label="added by recovery")],
                   frameon=False, fontsize=8, loc="upper right")
    save(fig, "fig3_mistaken_sends.png")

    # 4 retained vs recomputed by task, selective
    sel_methods = [m for m in ("selective",) if any(m in v for v in cases.values())]
    drawn4 = False
    for meth in sel_methods[:1]:
        kinds = ("findings", "plan_steps", "edits")
        fig, axes = canvas(f"{meth}: retained vs recomputed per case (findings, steps, edits)", h=3.8)
        for ax, cat in zip(axes, CATEGORIES):
            names = [c for c in common_cases(cases, cat, [meth]) if (cases[c][meth]["rec"].get("retained") or {})]
            if not names:
                empty(ax, cat)
                continue
            tasks = sorted({cases[c][BASE]["task"] for c in names})
            w = 0.8 / len(kinds)
            for ti, t in enumerate(tasks):
                sub = [cases[c][meth]["rec"] for c in names if cases[c][BASE]["task"] == t]
                for ki, kd in enumerate(kinds):
                    ret = [s["retained"].get(kd) for s in sub]
                    rec_ = [(s.get("recomputed") or {}).get(kd) for s in sub]
                    if _sum(ret) is None or _sum(rec_) is None:
                        continue
                    x = ti - 0.4 + w * (ki + 0.5)
                    r_, c_ = sum(ret) / len(sub), sum(rec_) / len(sub)
                    hbar(ax, x, r_, 0, COLOURS[meth], None, w * 0.85)
                    hbar(ax, x, c_, r_, COLOURS[meth], "///", w * 0.85)
            ax.set_xticks(range(len(tasks)), tasks)
            ax.set_title(f"{cat} (n={len(names)})", loc="left")
            style(ax)
            drawn4 = True
        axes[0].set_ylabel("mean items per case")
        axes[1].legend(handles=[Patch(fc=COLOURS[meth], label="retained"), Patch(fc="white", ec=COLOURS[meth], hatch="///", label="recomputed")],
                       frameon=False, fontsize=8, loc="upper right")
        if drawn4:
            save(fig, "fig4_retained_vs_recomputed.png")
        else:
            plt.close(fig)
    if not drawn4:
        skipped.append("fig4 retained against recomputed work (needs selective runs)")

    # 5 recovery tokens by task and method (top: recovery only, bottom: including the faulty run)
    fig, axs = plt.subplots(2, 2, figsize=(7.4, 6.2))
    fig.suptitle("Tokens by task and method: recovery only (top), including the faulty run (bottom)", x=0.01, ha="left", fontsize=12)
    for j, cat in enumerate(CATEGORIES):
        meths, names = ctx(cat)
        tasks = sorted({cases[c][BASE]["task"] for c in names})
        for i, (key, lab) in enumerate((("rec_tokens", "recovery tokens"), ("total_tokens", "total tokens"))):
            ax = axs[i][j]
            ms = [m for m in meths if m != BASE] if key == "rec_tokens" else meths
            if not tasks:
                empty(ax, cat)
                continue
            w = 0.8 / max(len(ms), 1)
            for mi, m in enumerate(ms):
                for ti, t in enumerate(tasks):
                    v = _mean(_vals(_recs(cases, [c for c in names if cases[c][BASE]["task"] == t], m), key), 0)
                    if v is None:
                        continue  # dash: not defined (always_verify has no recovery-only cost)
                    ax.bar(ti - 0.4 + w * (mi + 0.5), v, w * 0.85, color=COLOURS[m], label=m)
            ax.set_xticks(range(len(tasks)), tasks)
            ax.set_title(f"{cat}: {lab}", loc="left")
            style(ax)
            if j == 0:
                ax.set_ylabel("mean tokens per case")
    h, l = axs[1][0].get_legend_handles_labels()
    seen = dict(zip(l, h))
    fig.legend(seen.values(), seen.keys(), loc="lower center", ncol=4, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0.05, 1, 0.95))
    fig.savefig(fdir / "fig5_tokens_by_task.png", dpi=200, facecolor="white")
    plt.close(fig)
    made.append("fig5_tokens_by_task.png")

    # 6 tokens by stage per method (recovery run only)
    layers = ("researcher", "planner", "executor", "verifier", "redo")
    hatches = {"researcher": None, "planner": "///", "executor": "xxx", "verifier": "...", "redo": "\\\\\\"}
    fig, axes = canvas("Tokens by stage in the recovery run (always_verify: first pass, verifier, redo)", h=3.9)
    for ax, cat in zip(axes, CATEGORIES):
        meths, names = ctx(cat)
        ms = [m for m in meths if m != BASE]
        if not names or not ms:
            empty(ax, cat)
            continue
        for i, m in enumerate(ms):
            rs = _recs(cases, names, m)
            bottom = 0
            for layer in layers:
                vals = [(r["stage_tokens"] or {}).get(layer) if r["stage_tokens"] else None for r in rs]
                if layer in ("verifier", "redo") and m != "always_verify":
                    continue
                v = _mean(vals, 0)
                if v is None:
                    continue  # dash: stage not recorded for this method
                hbar(ax, i, v, bottom, COLOURS[m], hatches[layer])
                bottom += v
        ax.set_xticks(range(len(ms)), [short(m) for m in ms], fontsize=8)
        ax.set_title(f"{cat} (n={len(names)})", loc="left")
        style(ax)
    axes[0].set_ylabel("mean tokens per case")
    axes[0].legend(handles=[Patch(fc="white", ec=INK2, hatch=hatches[s], label=s) if hatches[s] else Patch(fc=INK2, label=s) for s in layers],
                   frameon=False, fontsize=8, loc="upper left")
    save(fig, "fig6_tokens_by_stage.png")

    # 7 validity of retained edits
    rt = [r for r in retention_table(cases) if r["valid"] is not None]
    if rt:
        fig, axes = canvas("Kept files: valid against the reference, invalid, or not checkable", h=3.6)
        for ax, cat in zip(axes, CATEGORIES):
            rows = [r for r in rt if r["category"] == cat]
            if not rows:
                empty(ax, cat)
                continue
            for i, r in enumerate(rows):
                bottom = 0
                for key, hatch in (("valid", None), ("invalid", "///"), ("not_checkable", "...")):
                    hbar(ax, i, r[key], bottom, COLOURS[r["method"]], hatch)
                    bottom += r[key]
                ax.text(i, bottom + 0.2, f"{r['valid']}/{r['kept_files_checked']}", ha="center", va="bottom", fontsize=9)
            ax.set_xticks(range(len(rows)), [short(r["method"]) for r in rows], fontsize=8)
            ax.set_title(cat, loc="left")
            style(ax)
        axes[0].set_ylabel("kept files")
        axes[1].legend(handles=[Patch(fc=INK2, label="valid"), Patch(fc="white", ec=INK2, hatch="///", label="invalid"),
                                Patch(fc="white", ec=INK2, hatch="...", label="not checkable")], frameon=False, fontsize=8)
        save(fig, "fig7_retention_validity.png")
    else:
        skipped.append("fig7 validity of retained edits (needs selective runs with a retention check)")
    return made, skipped


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--runs", type=Path, default=ROOT / "runs")
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "phase2")
    ap.add_argument("--no-figures", action="store_true")
    a = ap.parse_args(argv)
    res = write_all(a.runs, a.out, figures=not a.no_figures)
    print((a.out / "summary.md").read_text())
    return 0


if __name__ == "__main__":
    sys.exit(main())
