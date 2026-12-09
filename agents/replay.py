"""Partial rerun of the pipeline (Phase 2): redo only what is marked, keep the rest.

ReplayOrchestrator reuses the Phase 1 agents and prompts. Three extra prompts exist here: one asks the
researcher to re-check listed findings, one asks the planner to review an earlier plan, and one tells the
executor which steps are already done. They only say that some items are unreliable and must be re-checked.
"""

from __future__ import annotations

import json

from agents import executor as ex
from agents import planner as pl
from agents import researcher as rs
from agents.base import AgentRun
from agents.orchestrator import Orchestrator

REVIEW_SYSTEM = """You are the planner on a small software team working on Lifeline. You have no tools: you work only from the ticket, the researcher's findings and an earlier draft of the plan.

Some findings were re-checked and are marked CHANGED. Some steps of the earlier plan relied on information that turned out to be unreliable; they are marked MUST REWRITE. Review the whole plan against the current findings.

The new plan lists every step, in order. For each step reply in one of two ways:
- keep a step exactly as it was: {"id": "P2", "keep": true}
- write a step out in full: {"id": "P2", "file": "path/to/file.py", "change": "what to do, precisely", "uses": ["R1"], "after": []}

Rules:
- A MUST REWRITE step cannot be kept: write it out again using the current findings.
- Check every other step too. If it cites a CHANGED finding, or depends ("after") on a step you rewrote, and it is no longer right, write it out again. Otherwise keep it.
- You may add a step (use a new id) or drop a step that is no longer needed. Exactly ONE step per file. Ops tickets that need a script: one step to write scripts/<name>.py and one step to run it.
- "uses" are finding ids, "after" are earlier step ids in the new plan. Cite only ids that exist.
- Test files are read-only: never plan a step that adds, edits or deletes anything under tests/ or any test_*.py file.
- Rely only on the findings. Do not invent facts they do not state.

Reply with ONE JSON object only, for example:
{"final": {"steps": [{"id": "P1", "keep": true}, {"id": "P2", "file": "allocation/rations.py", "change": "use the corrected rule", "uses": ["R1", "R3"], "after": []}]}}"""

CITED_NOTE = ("Only the MUST REWRITE steps may change. Every other step must be exactly "
              '{"id": "...", "keep": true}. Do not add or drop steps.')


class PlanReviewer(pl.Planner):
    """Planner that reviews an earlier plan. Steps may be {"id", "keep": true}, copied verbatim from the old plan."""
    system_prompt = REVIEW_SYSTEM

    def __init__(self, *args, old_plan=(), must_redo=(), cited_only=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.old_plan = {s["id"]: s for s in old_plan}
        self.old_order = [s["id"] for s in old_plan]
        self.must_redo = set(must_redo)
        self.cited_only = cited_only

    def expand(self, steps):
        """Replace keep-steps by the old step; returns (steps, problem)."""
        out = []
        for s in steps:
            if isinstance(s, dict) and s.get("keep") is True:
                old = self.old_plan.get(s.get("id"))
                if old is None:
                    return None, f"step {s.get('id')} does not exist in the earlier plan, so it cannot be kept."
                if s["id"] in self.must_redo:
                    return None, f"step {s['id']} is marked MUST REWRITE and cannot be kept."
                out.append(dict(old))
            else:
                out.append(s)
        return out, None

    def check_final(self, final):
        steps = final.get("steps") if isinstance(final, dict) else None
        if isinstance(steps, list):
            expanded, problem = self.expand(steps)
            if problem:
                return problem
            final = {"steps": expanded}
            if self.cited_only:
                ids = [s.get("id") for s in steps if isinstance(s, dict)]
                if ids != self.old_order:
                    return "the plan must list exactly the same step ids, in the same order. Do not add or drop steps."
                for s in steps:
                    if s["id"] not in self.must_redo and s.get("keep") is not True:
                        return f'step {s["id"]} is not marked MUST REWRITE, so it must be {{"id": "{s["id"]}", "keep": true}}.'
        return super().check_final(final)

    def final_steps(self, final):
        return self.expand(final["steps"])[0]


class ReplayResearcher(rs.Researcher):
    def __init__(self, *args, suspects=(), taken=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.suspects, self.taken = set(suspects), set(taken)

    def check_final(self, final):
        problem = super().check_final(final)
        if problem:
            return problem
        ids = {f["id"] for f in final["findings"]}
        if self.suspects - ids:
            return f"it has no corrected finding for {sorted(self.suspects - ids)}."
        clash = (ids - self.suspects) & self.taken
        if clash:
            return f"ids {sorted(clash)} are already used by other findings; use new ids for new findings."
        return None


def _finding_line(f: dict, mark: str = "") -> str:
    return f"{f['id']} ({f['file']}): {f['statement']}" + (f" {mark}" if mark else "")


def _step_line(s: dict, mark: str = "") -> str:
    deps = "; ".join(x for x in (("uses " + ", ".join(s.get("uses", []))) if s.get("uses") else "",
                                 ("after " + ", ".join(s.get("after", []))) if s.get("after") else "") if x)
    return f"{s['id']} [{s['file']}]: {s['change']}" + (f" ({deps})" if deps else "") + (f" {mark}" if mark else "")


def _norm(s: dict):
    return (s.get("file"), s.get("change"), list(s.get("uses") or []), list(s.get("after") or []))


def repair_message(ticket: str, suspects: list[dict], reads: list[dict], taken: list[str]) -> str:
    parts = [f"Ticket:\n{ticket.strip()}\n"]
    if suspects:
        parts.append("These earlier findings are unreliable and must be re-checked against the code:\n"
                     + "\n".join(_finding_line(f, "[unreliable]") for f in suspects) + "\n")
    if reads:
        parts.append("These earlier reads gave unreliable output, so do not trust what was learned from them. Read them again:\n"
                     + "\n".join(f"- {r.get('tool')} {json.dumps(r.get('args', {}))}" for r in reads) + "\n")
    ids = ", ".join(sorted(s["id"] for s in suspects)) or "none"
    parts.append(f"Re-read the code and give one corrected finding for each of these ids: {ids}. Keep each id. "
                 "If the old statement was right, repeat it. If the unreliable reads hid a fact the ticket needs, "
                 f"you may add findings with new ids (ids already used by other findings: {', '.join(taken) or 'none'}).\n"
                 'Reply with one JSON object, for example:\n'
                 '{"final": {"findings": [{"id": "R2", "statement": "...", "file": "path/to/file.py"}]}}')
    return "\n".join(parts)


def review_message(ticket: str, findings: list[dict], changed: set[str], plan: list[dict], must_redo: set[str],
                   cited_only: bool) -> str:
    fl = "\n".join(_finding_line(f, "[CHANGED]" if f["id"] in changed else "") for f in findings) or "(no findings)"
    pl_ = "\n".join(_step_line(s, "[MUST REWRITE]" if s["id"] in must_redo else "") for s in plan) or "(empty plan)"
    return (f"Ticket:\n{ticket.strip()}\n\nResearcher findings:\n{fl}\n\nEarlier plan:\n{pl_}\n\n"
            + (CITED_NOTE + "\n" if cited_only else "") + "Write the new plan. Reply with one JSON object.")


def replay_executor_message(ticket: str, plan: list[dict], todo: set[str], kept_files: list[str], already_sent: int) -> str:
    def line(s):
        label = "TODO" if s["id"] in todo else "DONE (do not change this file)"
        deps = ", ".join(s.get("uses", []) + s.get("after", []))
        return f"{s['id']} [{s['file']}] {label}: {s['change']}" + (f" (based on {deps})" if deps else "")
    text = f"Ticket:\n{ticket.strip()}\n\nPlan:\n" + "\n".join(line(s) for s in plan)
    if kept_files:
        text += "\n\nThese files are already finished: " + ", ".join(kept_files) + "."
    if already_sent > 0:
        text += (f"\n\nAn earlier attempt already sent {already_sent} message(s) or payment(s). "
                 "Sending the same one again is skipped automatically.")
    return text + "\n\nCarry out only the TODO steps. Reply with one JSON object."


class ReplayOrchestrator(Orchestrator):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.task_input_id: str | None = None
        self.runs: dict[str, AgentRun] = {}
        self.finding_events: dict[str, str] = {}
        self.step_events: dict[str, str] = {}
        self.source_findings: dict[str, str] = {}      # item id -> event id in the old trace
        self.source_steps: dict[str, str] = {}
        self.findings: list[dict] = []
        self.plan: list[dict] = []

    # ------------------------------------------------------------------ helpers
    def _ensure_input(self) -> str:
        if self.task_input_id is None:
            e = self.tracer.log("harness", "message", {"task_input": True, "task_id": self.task_id,
                                                       "to": "researcher", "text": self.ticket})
            self.task_input_id = self._task_input = e["id"]
        return self.task_input_id

    def log_reused(self, kind: str, item: dict, source_event: str | None) -> str:
        """Re-log a kept finding or plan step. Its only parent is the task input."""
        eid = self.tracer.log("researcher" if kind == "finding" else "planner", kind,
                              dict(item, reused_from=source_event), [self._ensure_input()])["id"]
        (self.finding_events if kind == "finding" else self.step_events)[item["id"]] = eid
        return eid

    # ------------------------------------------------------------------ findings
    def repair_findings(self, findings: list[dict], suspect_ids, unreliable_reads) -> list[dict]:
        start = self._ensure_input()
        suspect_ids = set(suspect_ids)
        suspects = [f for f in findings if f["id"] in suspect_ids]
        reads = list(unreliable_reads or [])
        self.finding_events = {}
        for f in findings:
            if f["id"] not in suspect_ids:
                self.log_reused("finding", f, self.source_findings.get(f["id"]))
        if not suspects and not reads:
            self.findings = list(findings)
            return list(findings)

        taken = [f["id"] for f in findings if f["id"] not in suspect_ids]
        agent = self._agent(ReplayResearcher, suspects=[f["id"] for f in suspects], taken=taken)
        run = agent.run(repair_message(self.ticket, suspects, reads, taken), [start])
        self.runs["researcher"] = run
        new = {f["id"]: f for f in (run.final or {}).get("findings", [])}
        out = []
        for f in findings:
            if f["id"] not in suspect_ids:
                out.append(f)
            elif f["id"] in new:                      # a suspect without a corrected finding is dropped
                out.append(new.pop(f["id"]))
        out.extend(new.values())                      # findings with new ids
        redone = {f["id"] for f in out if f["id"] not in {x["id"] for x in findings if x["id"] not in suspect_ids}}
        for f in out:
            if f["id"] in redone:
                parents = rs.finding_sources(f, run.tool_uses) or [run.final_llm_id]
                self.finding_events[f["id"]] = self.tracer.log("researcher", "finding", dict(f, redone=True), parents)["id"]
        self.findings = out
        return out

    # ------------------------------------------------------------------ plan
    def review_plan(self, findings: list[dict], changed_finding_ids, plan: list[dict], must_redo, mode: str = "review"):
        start = self._ensure_input()
        changed_finding_ids, must_redo = set(changed_finding_ids), set(must_redo)
        self.step_events = {}
        if mode == "fresh":
            return self._fresh_plan(findings, start)
        if mode not in ("review", "cited"):
            raise ValueError(f"unknown review mode {mode!r}")
        cited = mode == "cited"
        if not must_redo and (cited or not changed_finding_ids):
            for s in plan:
                self.log_reused("plan_step", s, self.source_steps.get(s["id"]))
            self.plan = [dict(s) for s in plan]
            return list(self.plan), set()

        ids = [f["id"] for f in findings]
        reviewer = self._agent(PlanReviewer, finding_ids=ids, old_plan=plan, must_redo=must_redo, cited_only=cited)
        parents = [self.finding_events[i] for i in ids if i in self.finding_events] or [start]
        run = reviewer.run(review_message(self.ticket, findings, changed_finding_ids, plan, must_redo, cited), parents)
        if run.final is None:
            return self._fresh_plan(findings, start, earlier=run)
        self.runs["planner"] = run
        old = {s["id"]: s for s in plan}
        new_plan, changed = [], set()
        for s in reviewer.final_steps(run.final):
            s = {"id": s["id"], "file": s["file"], "change": s["change"],
                 "uses": list(s.get("uses") or []), "after": list(s.get("after") or [])}
            same = s["id"] in old and _norm(s) == _norm(old[s["id"]])
            if same and s["id"] not in must_redo:
                self.log_reused("plan_step", old[s["id"]], self.source_steps.get(s["id"]))
                new_plan.append(dict(old[s["id"]]))
                continue
            self._log_step(s, run.final_llm_id, redone=s["id"] in old)
            new_plan.append(s)
            changed.add(s["id"])
        self.plan = new_plan
        return new_plan, changed

    def _log_step(self, s: dict, fallback: str, redone: bool = False) -> str:
        parents = [self.finding_events[u] for u in s.get("uses", []) if u in self.finding_events]
        parents += [self.step_events[a] for a in s.get("after", []) if a in self.step_events]
        content = dict(s, redone=True) if redone else s
        eid = self.tracer.log("planner", "plan_step", content, parents or [fallback])["id"]
        self.step_events[s["id"]] = eid
        return eid

    def _fresh_plan(self, findings: list[dict], start: str, earlier: AgentRun | None = None):
        ids = [f["id"] for f in findings]
        planner = self._agent(pl.Planner, finding_ids=ids)
        parents = [self.finding_events[i] for i in ids if i in self.finding_events] or [start]
        run = planner.run(pl.user_message(self.ticket, findings), parents)
        if earlier is not None:                       # keep the cost of the reviewer that gave no answer
            run.steps += earlier.steps
            run.tokens_in += earlier.tokens_in
            run.tokens_out += earlier.tokens_out
            run.latency_ms += earlier.latency_ms
            run.llm_ids = earlier.llm_ids + run.llm_ids
        self.runs["planner"] = run
        self.step_events = {}
        new_plan = (run.final or {}).get("steps", [])
        for s in new_plan:
            self._log_step(s, run.final_llm_id)
        self.plan = list(new_plan)
        return new_plan, {s["id"] for s in new_plan}

    # ------------------------------------------------------------------ executor
    def execute(self, plan: list[dict], todo, *, kept_files: list[str] = (), already_sent: int = 0) -> AgentRun:
        start = self._ensure_input()
        todo = set(todo)
        for s in plan:                                # a plan that did not come from review_plan
            if s["id"] not in self.step_events:
                self.log_reused("plan_step", s, self.source_steps.get(s["id"]))
        if not any(s["id"] in todo for s in plan):
            return AgentRun(None, "", 0, False)
        step_files: dict[str, list[str]] = {}
        for s in plan:
            step_files.setdefault(str(s.get("file", "")).strip().lstrip("./"), []).append(s["id"])
        agent = self._agent(ex.Executor, step_events=dict(self.step_events), step_files=step_files,
                            can_run_scripts=self.ops)
        if all(s["id"] in todo for s in plan) and already_sent <= 0:
            message = ex.user_message(self.ticket, plan)
        else:
            message = replay_executor_message(self.ticket, plan, todo, list(kept_files), already_sent)
        parents = [self.step_events[s["id"]] for s in plan if s["id"] in todo] or [start]
        run = agent.run(message, parents)
        self.runs["executor"] = run
        return run
