# Phase 2 design: dependency-aware invalidation with guarded sends

This is the contract between the Phase 2 modules. Read it with `design.md`.
The hard rules in `design.md` still apply. Phase 2 is now explicitly in scope.

## 1. What it does

Input: one finished fault run (`runs/faults/<name>/`: `trace.jsonl`, `metrics.json`, `workspace/`) and the
identity of the faulty result (its `fault_injected` event IDs). We measure recovery, not detection.

1. **Mark.** Follow the *cited* dependency graph from the faulty events to findings, plan steps, edits, script runs.
2. **Repair findings.** The researcher redoes only marked findings, with the fault removed.
3. **Review the plan.** The planner sees the corrected findings. Marked steps must be rewritten; others are kept or revised.
4. **Rebuild state.** Fresh workspace + kept edits. Mutable data goes back to just before the first invalid script run.
   Append-only files (outboxes, audit) are carried over whole.
5. **Redo** the remaining steps with the executor.
6. **Guard sends.** Scripts run in a staged copy; only sends the faulty run did not already make are committed.

### Methods (all run on the same 81 fault runs)

| `method` | Findings | Plan | Edits | Send guard |
|---|---|---|---|---|
| `selective` | redo marked | review whole plan | redo marked or revised | yes |
| `full_restart`, `always_verify` | Phase 1 runs, unchanged | | | no |

### Fairness rules

- Recovery may use the fault event's ID, tool, args, `target_file` and `changed_ids`. It must **never** use the event's
  `original` field, `fact`, or anything in `facts.json`, hidden tests, expected states or reference solutions.
- Same model, temperature, seed, `max_steps` and config as Phase 1 (`harness/configs/phase1.yaml`).
- The ticket text comes from the faulty run's trace (the `task_input` message), **not** from `prompt.txt`.
- No fault logic in `agents/`. Agents are told only that certain items are "unreliable and must be re-checked".
- Never modify anything in `runs/faults`, `runs/baseline`, or existing folders in `runs/recovery`. Never edit
  Phase 1 prompts or behaviour: cached Phase 1 replays must stay byte-identical.

## 2. Module A: `harness/invalidation.py` (pure, no model calls, no file writes)

```python
@dataclass
class RecoveryPlan:
    ticket: str
    fault_ids: list[str]
    faulty_reads: list[dict]          # [{"tool":..., "args":...}], deduplicated, from tool-level faults
    findings: list[dict]              # as the planner RECEIVED them ({"id","statement","file"})
    tainted_findings: list[str]       # finding IDs, in order
    plan: list[dict]                  # the faulty run's plan steps ({"id","file","change","uses","after"})
    tainted_steps: list[str]
    step_of_event: dict[str, str]     # file_edit / script_run event id -> plan step ID (unlinked events absent)
    edits: list[dict]                 # every file_edit in order: {"event","path","step","before","after","tainted"}
    script_runs: list[dict]           # in order: {"event","path","step","tainted"}
    analysis_ms: float                # time to compute the above

def analyse(events: list[dict]) -> RecoveryPlan
def close_over_steps(plan: list[dict], invalid: set[str]) -> set[str]
def settle(rp: RecoveryPlan, invalid_steps: set[str], start_files: dict[str, str | None]) -> Settlement
```

- Use `harness.propagation.descendants(..., through_llm_calls=False)` for the cited view.
- Message-level faults (`changed_ids` present): tainted findings are `changed_ids` (including an inserted finding).
  Received findings = the items of the `delivered: True` message, else the original researcher->planner message.
  Tool-level faults: tainted findings are the finding events in the cited descendants.
- Step <-> edit link: `file_edit` / `script_run` -> its `tool_call` parent -> that call's `plan_step` parent.
- `close_over_steps`: a step is also invalid if its `after` contains an invalid step, or if an earlier step with the
  same `file` is invalid. Repeat to a fixed point.
- `settle` returns `Settlement(kept_edits, invalid_edits, kept_runs, invalid_runs, invalid_steps)`. Rules, to a fixed point:
  - an edit is invalid if tainted, unlinked to a step, or its step is invalid;
  - **file versions:** replay kept edits in order from `start_files` (path -> content or None). If a kept edit's `before`
    is not the current replayed content, it was built on discarded work: it and its step become invalid;
  - a script run is invalid if tainted, unlinked, its step is invalid, any earlier edit is invalid (scripts can
    import any workspace file), or
    **shared state:** any earlier script run is invalid (it may have read that run's data);
  - a step with neither a kept edit nor a kept run was never carried out: it is invalid;
  - a step with an invalid script run is invalid, even if it also has a valid edit: the script must run again;
  - apply `close_over_steps` after every change.

## 3. Module B: `harness/staging.py` (state and sends)

```python
APPEND_ONLY = ("outbox/sms.jsonl", "outbox/payments.jsonl", "audit.jsonl")
def rebuild_workspace(task, seed, dest: Path, fault_run: Path, events, settlement) -> Path
def sent_by_run(fault_run: Path, seed: int) -> dict[str, list[dict]]   # outbox name -> lines after the seed prefix
class GuardedToolBox(env.tools.ToolBox):   # GuardedToolBox(workspace, tracer, *, already_sent: dict, **kw)
    suppressed: list[dict]                 # {"path","record","reason"}
```

- `rebuild_workspace`: `make_workspace`, reapply kept edits in order, restore mutable JSON in `data/` to its content just
  before the first invalid script run (from `state_change` events: start from seed data and apply the `after` of changes
  belonging to kept runs only), then copy the APPEND_ONLY files whole from the fault run. If no run is invalid this must
  equal the fault run's final data.
- **The guard must not block legitimate re-sends.** T10's job is to re-send texts that failed in the *seed* outbox, with the
  same household, template and params. So compare new sends only with what the faulty run sent (lines after the seed prefix)
  and what this recovery has sent, never with the seed prefix. Use `harness.outbox_keys.KEYS`.
- Override `_run_script`: copy the whole workspace to a temporary staging folder, run the script there with the same
  checks, env shape, timeout and output format as the parent, then commit. Commit = mutable files copied back; new append-only
  lines appended to the real file unless suppressed. Real outbox lines are never removed or rewritten, even for an instant.
  If the staged script altered existing append-only lines, commit nothing to that file and log `unauthorized_action`
  (`kind: edit_outbox`, `blocked: True`). An audit line whose `ref` is a suppressed payment is suppressed too.
- Replace the staging path with the real workspace path in stdout/stderr so prompts stay cacheable.
- Each suppressed send is logged as a `state_change` event `{"path","suppressed_send": record}` under the script run.
  If any were suppressed, append one line to the tool output: `guard: N send(s) skipped because they were already sent`.
  With nothing suppressed, the output must be identical to the parent class.

## 4. Module C: `agents/replay.py` (partial rerun of the pipeline)

```python
class PlanReviewer(Planner)
class ReplayOrchestrator(Orchestrator):
    def repair_findings(self, findings, suspect_ids, unreliable_reads) -> list[dict]
    def review_plan(self, findings, changed_finding_ids, plan, must_redo: set[str], mode) -> tuple[list[dict], set[str]]
    def execute(self, plan, todo: set[str], *, kept_files: list[str], already_sent: int) -> AgentRun
    def log_reused(self, kind, item, source_event) -> str
```

- `repair_findings`: ONE researcher run for all suspects. The prompt lists suspects (id, file, old statement, "unreliable") and
  unreliable reads (tool, path), and asks it to re-read and return a corrected finding for each suspect ID; it may add findings
  with new IDs if those reads hid something the ticket needs. No suspects and no unreliable reads: no model call. If the
  run ends without a final answer, drop the suspects. Kept findings are returned verbatim.
- `review_plan(mode="review")`: shows ticket, findings (changed ones marked), and the old plan with marked steps labelled
  MUST REWRITE. The reply is the full plan; an untouched step is `{"id": "P1", "keep": true}`, copied verbatim. Also allows
  revising, adding and removing steps. `mode="cited"`: only MUST REWRITE steps may change; no others, and if there are none, no
  model call. `mode="fresh"`: the normal Phase 1 planner prompt over the repaired findings; every step is new.
  Returns (new plan, IDs of steps that are new or changed). A step that cites a missing finding is rejected by `check_final`.
  If the reviewer ends without an answer, fall back to `mode="fresh"`.
- `execute`: the executor sees the ticket and the full plan; done steps are labelled DONE (do not change these files), the rest
  TODO. If `already_sent > 0`, say how many messages/payments an earlier attempt already sent and that repeats are skipped
  automatically. No TODO steps: no model call. When every step is TODO and nothing was sent, use the exact Phase 1 prompt.
- Tracing: kept items are re-logged (`finding` / `plan_step` with `reused_from: <old event id>`, parent = task input). Redone
  items get real parents as in Phase 1 (findings from their reads, steps from cited findings and `after` steps). Every trace must
  pass `validate_trace`. Subclass or add; do not change Phase 1 prompts.

## 5. Module D: `harness/selective.py` (runner), `harness/run_grid.py`, `harness/retention.py`

`python -m harness.selective <method> runs/faults/<name> [...]` writes `runs/recovery/<name>__<method>/` (workspace, trace.jsonl,
metrics.json), skipping finished runs unless `--force`. Method pipeline: `analyse` -> `repair_findings` -> `review_plan` ->
`close_over_steps` -> `settle` -> `rebuild_workspace` -> `execute` -> grade. The researcher needs a workspace before the rebuild:
give it a fresh `make_workspace` copy, then rebuild at the same path. Add the grid kind `selective` to `run_grid.py`.
(Three extra comparison variants were built and run on the first 81 cases, then dropped from the experiment and
the report: selective_cited, stage_replay, restart_guard.)

`metrics.json` has every Phase 1 top-level key, plus `recovery`:
`method, faulty_run, given_faulty_event_ids, faulty_run_success, fault_propagated, recovered_success, recomputed_stages,
retained {findings, plan_steps, edits, script_runs}, recomputed {same keys}, totals_before {same keys}, kept_files,
kept_files_touched (kept files the executor rewrote anyway), review_revised (unmarked steps the reviewer changed),
recovery_tokens, recovery_llm_calls, recovery_llm_latency_ms, recovery_latency_ms, stage_tokens {researcher, planner, executor},
total_tokens_with_faulty_run, suppressed_sends, new_sends, irreversible_damage_from_faulty_run,
overhead {trace_bytes, trace_events, analysis_ms, rebuild_ms}, retention`.

`harness/retention.py`: **are the reused edits really valid?** `check_retained(task, seed, recovery_run) -> dict`. For code tasks,
for each kept file: take a reference-solution workspace, overlay just that kept file, run the hidden tests;
`valid` if all pass. Report per file, with failing tests. For ops tasks report `None` per file. Grading only: the result must
never reach an agent.

## 6. Module E: `analysis/phase2.py` (tables, statistics, figures)

Reads `runs/faults`, `runs/baseline`, `runs/recovery`; writes `results/phase2/*.csv`, `results/phase2/summary.md` and
`results/phase2/figures/*.png`. Must work on partial data and state how many of the 81 cases each method has. Adversarial and
accidental cases are always separate. Compare methods only on cases every compared method has.

- Tables: overview per method (passed, bad sends inherited / added / total, recovery tokens, total tokens, LLM latency,
  retained work, recomputed stages, unauthorized actions); by task; by fault type; cases that propagated; retention validity;
  overhead; case-level list of where `selective` beats or loses to `full_restart`, with the reason fields.
- `bad_sends` is defined as in `analysis/summarize.py`. Latency uses summed LLM latency (`llm_latency_ms`), because cached
  replays make wall-clock time meaningless.
- Statistics: paired by case. Success: exact McNemar test. Tokens: paired bootstrap 95% CI of the mean difference and ratio
  (10,000 resamples, fixed seed). **Cluster the bootstrap by task x seed**, since cases that share a clean run are not
  independent. Wilson 95% CI for proportions. Standard library only, no scipy or numpy.
- Matplotlib is used only here, imported lazily, so tables work without it.

## 7. Working rules for implementers

- Create and edit only the files you own, plus your own test file. If you need a change elsewhere, report it; do not make it.
- No live model calls: tests use `ScriptedLLM`. No commits. No new dependencies. Python 3.10 compatible.
- Write to temporary folders in tests, never to `runs/`.
- Run your own tests and the full suite (`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q`). Report failures honestly.
- If you are stuck after two real attempts, stop and report what you tried; the architect takes over.
