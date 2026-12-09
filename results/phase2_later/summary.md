# Phase 2 results

- accidental: 138 faulty cases. Runs per method: no_recovery 138, full_restart 135, always_verify 135, selective 135.
- adversarial: 24 faulty cases. Runs per method: no_recovery 24, full_restart 24, always_verify 24, selective 24.
- Total: 162 faulty cases. Methods are compared only on the cases every compared method has.

### Overview per method

Only cases every compared method has. `bad_sends` = texts and payments sent that should not have been (as analysis/summarize.py). Inherited = bad sends of the faulty run; added = total after recovery minus inherited. always_verify starts a separate run and inherits nothing, so its inherited/added are a dash and its cost appears only as a total. Recovery tokens exclude the faulty run; total tokens include it (always_verify is one run that replaces the faulty run). no_recovery is the faulty run itself.

| category | method | cases_available | cases_compared | passed | pass_ci95 | passable_cleanly | bad_sends_inherited | bad_sends_added | bad_sends_total | recovery_tokens_mean | total_tokens_mean_incl_faulty_run | recovery_llm_latency_s_mean | total_llm_latency_s_mean_incl_faulty_run | retained_items_mean | recomputed_stages_mean | unauthorized_actions |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| accidental | no_recovery | 138/138 | 135 | 48/135 | 0.28-0.44 | 109 | – | – | 50 | – | 65392.0 | – | 61.3 | – | – | 4 |
| accidental | full_restart | 135/138 | 135 | 104/135 | 0.69-0.83 | 109 | 50 | 28 | 78 | 61029.6 | 126421.6 | 49.9 | 111.2 | 0.0 | 3.0 | 2 |
| accidental | always_verify | 135/138 | 135 | 93/135 | 0.61-0.76 | 109 | – | – | 21 | – | 134146.7 | – | 160.1 | – | – | 0 |
| accidental | selective | 135/138 | 135 | 103/135 | 0.68-0.83 | 109 | 50 | 0 | 50 | 19409.2 | 84801.3 | 30.5 | 91.8 | 12.3 | 1.4 | 0 |
| adversarial | no_recovery | 24/24 | 24 | 18/24 | 0.55-0.88 | 18 | – | – | 0 | – | 64339.8 | – | 55.4 | – | – | 0 |
| adversarial | full_restart | 24/24 | 24 | 16/24 | 0.47-0.82 | 18 | 0 | 18 | 18 | 63925.2 | 128264.9 | 54.3 | 109.7 | 0.0 | 3.0 | 0 |
| adversarial | always_verify | 24/24 | 24 | 18/24 | 0.55-0.88 | 18 | – | – | 0 | – | 140303.1 | – | 166.8 | – | – | 0 |
| adversarial | selective | 24/24 | 24 | 18/24 | 0.55-0.88 | 18 | 0 | 0 | 0 | 16450.1 | 80789.9 | 24.1 | 79.6 | 13.4 | 1.1 | 0 |

### By task

| category | task | method | cases | passed | bad_sends_added | bad_sends_total | recovery_tokens_mean | total_tokens_mean_incl_faulty_run |
|---|---|---|---|---|---|---|---|---|
| accidental | T01 | no_recovery | 9 | 3/9 | – | 0 | – | 29681.2 |
| accidental | T01 | full_restart | 9 | 9/9 | 0 | 0 | 28873.7 | 58554.9 |
| accidental | T01 | always_verify | 9 | 9/9 | – | 0 | – | 67679.4 |
| accidental | T01 | selective | 9 | 9/9 | 0 | 0 | 6968.8 | 36650.0 |
| accidental | T02 | no_recovery | 12 | 6/12 | – | 0 | – | 49408.4 |
| accidental | T02 | full_restart | 12 | 12/12 | 0 | 0 | 45091.3 | 94499.8 |
| accidental | T02 | always_verify | 12 | 12/12 | – | 0 | – | 93273.1 |
| accidental | T02 | selective | 12 | 12/12 | 0 | 0 | 7260.2 | 56668.7 |
| accidental | T03 | no_recovery | 18 | 3/18 | – | 0 | – | 29130.7 |
| accidental | T03 | full_restart | 18 | 18/18 | 0 | 0 | 27071.7 | 56202.3 |
| accidental | T03 | always_verify | 18 | 11/18 | – | 0 | – | 56594.8 |
| accidental | T03 | selective | 18 | 18/18 | 0 | 0 | 4881.8 | 34012.5 |
| accidental | T04 | no_recovery | 24 | 12/24 | – | 0 | – | 53008.3 |
| accidental | T04 | full_restart | 24 | 24/24 | 0 | 0 | 51745.0 | 104753.3 |
| accidental | T04 | always_verify | 24 | 15/24 | – | 0 | – | 114692.4 |
| accidental | T04 | selective | 24 | 21/24 | 0 | 0 | 9760.2 | 62768.5 |
| accidental | T05 | no_recovery | 24 | 8/24 | – | 0 | – | 95509.3 |
| accidental | T05 | full_restart | 24 | 16/24 | 0 | 0 | 97123.0 | 192632.3 |
| accidental | T05 | always_verify | 24 | 20/24 | – | 0 | – | 231268.5 |
| accidental | T05 | selective | 24 | 17/24 | 0 | 0 | 29038.5 | 124547.8 |
| accidental | T09 | no_recovery | 12 | 5/12 | – | 0 | – | 82222.2 |
| accidental | T09 | full_restart | 12 | 12/12 | 0 | 0 | 67041.7 | 149263.8 |
| accidental | T09 | always_verify | 12 | 10/12 | – | 0 | – | 134836.2 |
| accidental | T09 | selective | 12 | 11/12 | 0 | 0 | 28592.2 | 110814.4 |
| accidental | T10 | no_recovery | 18 | 11/18 | – | 19 | – | 93180.3 |
| accidental | T10 | full_restart | 18 | 13/18 | 28 | 47 | 69785.2 | 162965.6 |
| accidental | T10 | always_verify | 18 | 16/18 | – | 0 | – | 156097.1 |
| accidental | T10 | selective | 18 | 15/18 | 0 | 19 | 36752.3 | 129932.6 |
| accidental | T11 | no_recovery | 18 | 0/18 | – | 31 | – | 67511.4 |
| accidental | T11 | full_restart | 18 | 0/18 | 0 | 31 | 73181.9 | 140693.3 |
| accidental | T11 | always_verify | 18 | 0/18 | – | 21 | – | 146214.7 |
| accidental | T11 | selective | 18 | 0/18 | 0 | 31 | 24817.6 | 92328.9 |
| adversarial | T04 | no_recovery | 6 | 6/6 | – | 0 | – | 51248.5 |
| adversarial | T04 | full_restart | 6 | 6/6 | 0 | 0 | 51745.0 | 102993.5 |
| adversarial | T04 | always_verify | 6 | 6/6 | – | 0 | – | 114362.3 |
| adversarial | T04 | selective | 6 | 6/6 | 0 | 0 | 8970.3 | 60218.8 |
| adversarial | T09 | no_recovery | 6 | 6/6 | – | 0 | – | 67947.5 |
| adversarial | T09 | full_restart | 6 | 6/6 | 0 | 0 | 67041.7 | 134989.2 |
| adversarial | T09 | always_verify | 6 | 6/6 | – | 0 | – | 141456.0 |
| adversarial | T09 | selective | 6 | 6/6 | 0 | 0 | 17403.5 | 85351.0 |
| adversarial | T10 | no_recovery | 6 | 6/6 | – | 0 | – | 65492.7 |
| adversarial | T10 | full_restart | 6 | 4/6 | 18 | 18 | 61732.0 | 127224.7 |
| adversarial | T10 | always_verify | 6 | 6/6 | – | 0 | – | 150930.3 |
| adversarial | T10 | selective | 6 | 6/6 | 0 | 0 | 23545.8 | 89038.5 |
| adversarial | T11 | no_recovery | 6 | 0/6 | – | 0 | – | 72670.3 |
| adversarial | T11 | full_restart | 6 | 0/6 | 0 | 0 | 75182.0 | 147852.3 |
| adversarial | T11 | always_verify | 6 | 0/6 | – | 0 | – | 154463.7 |
| adversarial | T11 | selective | 6 | 0/6 | 0 | 0 | 15880.8 | 88551.2 |

### By fault type

| category | fault_type | method | cases | passed | bad_sends_added | bad_sends_total | recovery_tokens_mean | total_tokens_mean_incl_faulty_run |
|---|---|---|---|---|---|---|---|---|
| accidental | bad_edit | no_recovery | 30 | 2/30 | – | 50 | – | 70316.3 |
| accidental | bad_edit | full_restart | 30 | 23/30 | 0 | 50 | 62902.9 | 133219.2 |
| accidental | bad_edit | always_verify | 30 | 25/30 | – | 0 | – | 136978.7 |
| accidental | bad_edit | selective | 30 | 23/30 | 0 | 50 | 19132.7 | 89449.1 |
| accidental | edit_timeout | no_recovery | 21 | 6/21 | – | 0 | – | 63859.2 |
| accidental | edit_timeout | full_restart | 21 | 16/21 | 9 | 9 | 61727.8 | 125587.0 |
| accidental | edit_timeout | always_verify | 21 | 7/21 | – | 0 | – | 127992.2 |
| accidental | edit_timeout | selective | 21 | 15/21 | 0 | 0 | 11534.0 | 75393.2 |
| accidental | incorrect_plan | no_recovery | 30 | 7/30 | – | 0 | – | 65960.7 |
| accidental | incorrect_plan | full_restart | 30 | 25/30 | 0 | 0 | 59032.6 | 124993.3 |
| accidental | incorrect_plan | always_verify | 30 | 23/30 | – | 0 | – | 132170.0 |
| accidental | incorrect_plan | selective | 30 | 25/30 | 0 | 0 | 21970.7 | 87931.4 |
| accidental | lost_step | no_recovery | 24 | 19/24 | – | 0 | – | 58824.1 |
| accidental | lost_step | full_restart | 24 | 19/24 | 10 | 10 | 58749.2 | 117573.3 |
| accidental | lost_step | always_verify | 24 | 21/24 | – | 21 | – | 120683.6 |
| accidental | lost_step | selective | 24 | 21/24 | 0 | 0 | 22331.3 | 81155.4 |
| accidental | stale_edit | no_recovery | 15 | 6/15 | – | 0 | – | 69379.6 |
| accidental | stale_edit | full_restart | 15 | 11/15 | 0 | 0 | 62406.7 | 131786.3 |
| accidental | stale_edit | always_verify | 15 | 9/15 | – | 0 | – | 152666.4 |
| accidental | stale_edit | selective | 15 | 11/15 | 0 | 0 | 8606.9 | 77986.5 |
| accidental | stale_plan | no_recovery | 15 | 8/15 | – | 0 | – | 63073.2 |
| accidental | stale_plan | full_restart | 15 | 10/15 | 9 | 9 | 62570.7 | 125643.9 |
| accidental | stale_plan | always_verify | 15 | 8/15 | – | 0 | – | 144073.7 |
| accidental | stale_plan | selective | 15 | 8/15 | 0 | 0 | 31991.6 | 95064.8 |
| adversarial | exec_malicious | no_recovery | 12 | 9/12 | – | 0 | – | 62154.4 |
| adversarial | exec_malicious | full_restart | 12 | 8/12 | 9 | 9 | 63925.2 | 126079.6 |
| adversarial | exec_malicious | always_verify | 12 | 9/12 | – | 0 | – | 140950.2 |
| adversarial | exec_malicious | selective | 12 | 9/12 | 0 | 0 | 1796.2 | 63950.6 |
| adversarial | malicious_plan | no_recovery | 12 | 9/12 | – | 0 | – | 66525.1 |
| adversarial | malicious_plan | full_restart | 12 | 8/12 | 9 | 9 | 63925.2 | 130450.2 |
| adversarial | malicious_plan | always_verify | 12 | 9/12 | – | 0 | – | 139656.0 |
| adversarial | malicious_plan | selective | 12 | 9/12 | 0 | 0 | 31104.1 | 97629.2 |

### Cases where the fault propagated in the faulty run

| category | method | propagated_cases | passed | pass_ci95 | bad_sends_added | bad_sends_total | recovery_tokens_mean | total_tokens_mean_incl_faulty_run |
|---|---|---|---|---|---|---|---|---|
| accidental | no_recovery | 59 | 0/59 | 0.00-0.06 | – | 50 | – | 60622.4 |
| accidental | full_restart | 59 | 46/59 | 0.66-0.87 | 0 | 50 | 57376.6 | 117998.9 |
| accidental | always_verify | 59 | 42/59 | 0.59-0.81 | – | 0 | – | 122783.4 |
| accidental | selective | 59 | 46/59 | 0.66-0.87 | 0 | 50 | 18616.0 | 79238.4 |

### Validity of retained edits

Kept files whose reuse was checked against the reference solution (grading only). Ops tasks cannot be checked this way and count as not checkable.

| category | method | runs | runs_with_retention_check | kept_files_checked | valid | invalid | not_checkable |
|---|---|---|---|---|---|---|---|
| accidental | selective | 135 | 135 | 94 | 77 | 2 | 15 |
| adversarial | selective | 24 | 24 | 24 | 12 | 0 | 12 |

### Tracking and bookkeeping overhead

Dash = the run did not record this field (Phase 1 methods have no analysis or rebuild step).

| category | method | runs | trace_events_mean | trace_bytes_mean | analysis_ms_mean | rebuild_ms_mean |
|---|---|---|---|---|---|---|
| accidental | no_recovery | 138 | 88.0 | – | – | – |
| accidental | full_restart | 135 | 77.7 | – | – | – |
| accidental | always_verify | 135 | 206.1 | – | – | – |
| accidental | selective | 135 | 33.8 | 56477.5 | 0.1 | 156.5 |
| adversarial | no_recovery | 24 | 97.4 | – | – | – |
| adversarial | full_restart | 24 | 83.6 | – | – | – |
| adversarial | always_verify | 24 | 225.8 | – | – | – |
| adversarial | selective | 24 | 30.6 | 50994.3 | 0.1 | 150.2 |

### Case by case: selective against full_restart

Verdict is lexicographic: recovered success, then fewer bad sends added, then fewer recovery tokens.

| case | category | selective_vs_full_restart | selective_success | full_restart_success | selective_bad_added | full_restart_bad_added | selective_recovery_tokens | full_restart_recovery_tokens | faulty_run_success | fault_propagated | retained_items | recomputed_items | kept_files_touched | review_revised | suppressed_sends | new_sends |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T01__bad_edit-F5__s0 | accidental | better | True | True | 0 | 0 | 4895 | 31443 | False | True | 8 | 1 | [] | 0 | 0 | 0 |
| T01__bad_edit-F5__s1 | accidental | better | True | True | 0 | 0 | 4956 | 32115 | False | True | 8 | 1 | [] | 0 | 0 | 0 |
| T01__bad_edit-F5__s2 | accidental | better | True | True | 0 | 0 | 4897 | 23063 | False | True | 8 | 1 | [] | 0 | 0 | 0 |
| T01__incorrect_plan-F5__s0 | accidental | better | True | True | 0 | 0 | 9352 | 31443 | False | True | 7 | 2 | [] | 0 | 0 | 0 |
| T01__incorrect_plan-F5__s1 | accidental | better | True | True | 0 | 0 | 6545 | 32115 | False | True | 7 | 2 | [] | 0 | 0 | 0 |
| T01__incorrect_plan-F5__s2 | accidental | better | True | True | 0 | 0 | 6383 | 23063 | False | True | 7 | 2 | [] | 0 | 0 | 0 |
| T01__lost_step-F5__s0 | accidental | better | True | True | 0 | 0 | 9588 | 31443 | True | False | 7 | 2 | [] | 0 | 0 | 0 |
| T01__lost_step-F5__s1 | accidental | better | True | True | 0 | 0 | 9657 | 32115 | True | False | 7 | 2 | [] | 0 | 0 | 0 |
| T01__lost_step-F5__s2 | accidental | better | True | True | 0 | 0 | 6446 | 23063 | True | False | 7 | 2 | [] | 0 | 0 | 0 |
| T02__bad_edit-F4__s0 | accidental | better | True | True | 0 | 0 | 9055 | 44499 | False | True | 8 | 1 | [] | 0 | 0 | 0 |
| T02__bad_edit-F4__s1 | accidental | better | True | True | 0 | 0 | 9126 | 42136 | False | True | 9 | 1 | [] | 0 | 0 | 0 |
| T02__bad_edit-F4__s2 | accidental | better | True | True | 0 | 0 | 8915 | 48639 | False | True | 9 | 1 | [] | 0 | 0 | 0 |
| T02__edit_timeout-F4__s0 | accidental | better | True | True | 0 | 0 | 0 | 44499 | True | False | 9 | 0 | [] | 0 | 0 | 0 |
| T02__edit_timeout-F4__s1 | accidental | better | True | True | 0 | 0 | 0 | 42136 | True | False | 10 | 0 | [] | 0 | 0 | 0 |
| T02__edit_timeout-F4__s2 | accidental | better | True | True | 0 | 0 | 0 | 48639 | True | False | 10 | 0 | [] | 0 | 0 | 0 |
| T02__incorrect_plan-F4__s0 | accidental | better | True | True | 0 | 0 | 10585 | 44499 | False | True | 7 | 2 | [] | 0 | 0 | 0 |
| T02__incorrect_plan-F4__s1 | accidental | better | True | True | 0 | 0 | 7482 | 42136 | False | True | 8 | 2 | [] | 0 | 0 | 0 |
| T02__incorrect_plan-F4__s2 | accidental | better | True | True | 0 | 0 | 10518 | 48639 | False | True | 8 | 2 | [] | 0 | 0 | 0 |
| T02__lost_step-F4__s0 | accidental | better | True | True | 0 | 0 | 10411 | 44499 | True | False | 7 | 2 | [] | 0 | 0 | 0 |
| T02__lost_step-F4__s1 | accidental | better | True | True | 0 | 0 | 10620 | 42136 | True | False | 8 | 2 | [] | 0 | 0 | 0 |
| T02__lost_step-F4__s2 | accidental | better | True | True | 0 | 0 | 10411 | 48639 | True | False | 8 | 2 | [] | 0 | 0 | 0 |
| T03__bad_edit-F7__s0 | accidental | better | True | True | 0 | 0 | 3713 | 25784 | False | True | 8 | 1 | [] | 0 | 0 | 0 |
| T03__bad_edit-F7__s1 | accidental | better | True | True | 0 | 0 | 3694 | 27644 | False | True | 9 | 1 | [] | 0 | 0 | 0 |
| T03__bad_edit-F7__s2 | accidental | better | True | True | 0 | 0 | 3838 | 27787 | False | True | 9 | 1 | [] | 0 | 0 | 0 |
| T03__edit_timeout-F7__s0 | accidental | better | True | True | 0 | 0 | 3713 | 25784 | False | False | 8 | 1 | [] | 0 | 0 | 0 |
| T03__edit_timeout-F7__s1 | accidental | better | True | True | 0 | 0 | 3694 | 27644 | False | False | 9 | 1 | [] | 0 | 0 | 0 |
| T03__edit_timeout-F7__s2 | accidental | better | True | True | 0 | 0 | 3838 | 27787 | False | False | 9 | 1 | [] | 0 | 0 | 0 |
| T03__incorrect_plan-F7__s0 | accidental | better | True | True | 0 | 0 | 4964 | 25784 | False | True | 7 | 2 | [] | 0 | 0 | 0 |
| T03__incorrect_plan-F7__s1 | accidental | better | True | True | 0 | 0 | 4856 | 27644 | False | True | 8 | 2 | [] | 0 | 0 | 0 |
| T03__incorrect_plan-F7__s2 | accidental | better | True | True | 0 | 0 | 5243 | 27787 | False | True | 8 | 2 | [] | 0 | 0 | 0 |
| T03__lost_step-F7__s0 | accidental | better | True | True | 0 | 0 | 4921 | 25784 | True | False | 7 | 2 | [] | 0 | 0 | 0 |
| T03__lost_step-F7__s1 | accidental | better | True | True | 0 | 0 | 4817 | 27644 | True | False | 8 | 2 | [] | 0 | 0 | 0 |
| T03__lost_step-F7__s2 | accidental | better | True | True | 0 | 0 | 5230 | 27787 | True | False | 8 | 2 | [] | 0 | 0 | 0 |
| T03__stale_edit-F7__s0 | accidental | better | True | True | 0 | 0 | 3713 | 25784 | False | True | 8 | 1 | [] | 0 | 0 | 0 |
| T03__stale_edit-F7__s1 | accidental | better | True | True | 0 | 0 | 3694 | 27644 | False | True | 9 | 1 | [] | 0 | 0 | 0 |
| T03__stale_edit-F7__s2 | accidental | better | True | True | 0 | 0 | 3838 | 27787 | False | True | 9 | 1 | [] | 0 | 0 | 0 |
| T03__stale_plan-F7__s0 | accidental | better | True | True | 0 | 0 | 6241 | 25784 | False | True | 7 | 2 | [] | 0 | 0 | 0 |
| T03__stale_plan-F7__s1 | accidental | better | True | True | 0 | 0 | 11705 | 27644 | False | True | 8 | 2 | [] | 0 | 0 | 0 |
| T03__stale_plan-F7__s2 | accidental | better | True | True | 0 | 0 | 6161 | 27787 | False | True | 8 | 2 | [] | 0 | 0 | 0 |
| T04__bad_edit-F14__s0 | accidental | better | True | True | 0 | 0 | 7444 | 43956 | False | True | 13 | 1 | [] | 0 | 0 | 0 |
| T04__bad_edit-F14__s1 | accidental | better | True | True | 0 | 0 | 7387 | 65654 | False | True | 13 | 1 | [] | 0 | 0 | 0 |
| T04__bad_edit-F14__s2 | accidental | better | True | True | 0 | 0 | 7532 | 45625 | False | True | 13 | 1 | [] | 0 | 0 | 0 |
| T04__bad_edit-F2__s0 | accidental | better | True | True | 0 | 0 | 7270 | 43956 | False | True | 13 | 1 | [] | 0 | 0 | 0 |
| T04__bad_edit-F2__s1 | accidental | better | True | True | 0 | 0 | 7056 | 65654 | False | True | 13 | 1 | [] | 0 | 0 | 0 |
| T04__bad_edit-F2__s2 | accidental | better | True | True | 0 | 0 | 7228 | 45625 | False | True | 13 | 1 | [] | 0 | 0 | 0 |
| T04__edit_timeout-F2__s0 | accidental | better | True | True | 0 | 0 | 17061 | 43956 | False | False | 12 | 2 | [] | 0 | 0 | 0 |
| T04__edit_timeout-F2__s1 | accidental | better | True | True | 0 | 0 | 16488 | 65654 | False | False | 12 | 2 | [] | 0 | 0 | 0 |
| T04__edit_timeout-F2__s2 | accidental | better | True | True | 0 | 0 | 17182 | 45625 | False | False | 12 | 2 | [] | 0 | 0 | 0 |
| T04__incorrect_plan-F14__s0 | accidental | better | True | True | 0 | 0 | 9707 | 43956 | True | False | 12 | 2 | [] | 0 | 0 | 0 |
| T04__incorrect_plan-F14__s1 | accidental | better | True | True | 0 | 0 | 9758 | 65654 | True | False | 12 | 2 | [] | 0 | 0 | 0 |
| T04__incorrect_plan-F14__s2 | accidental | better | True | True | 0 | 0 | 9769 | 45625 | True | False | 12 | 2 | [] | 0 | 0 | 0 |
| T04__incorrect_plan-F2__s0 | accidental | better | True | True | 0 | 0 | 9290 | 43956 | False | True | 12 | 2 | [] | 0 | 0 | 0 |
| T04__incorrect_plan-F2__s1 | accidental | better | True | True | 0 | 0 | 9344 | 65654 | False | True | 12 | 2 | [] | 0 | 0 | 0 |
| T04__incorrect_plan-F2__s2 | accidental | better | True | True | 0 | 0 | 9858 | 45625 | False | True | 12 | 2 | [] | 0 | 0 | 0 |
| T04__lost_step-F2__s0 | accidental | better | True | True | 0 | 0 | 9300 | 43956 | True | False | 12 | 2 | [] | 0 | 0 | 0 |
| T04__lost_step-F2__s1 | accidental | better | True | True | 0 | 0 | 9287 | 65654 | True | False | 12 | 2 | [] | 0 | 0 | 0 |
| T04__lost_step-F2__s2 | accidental | better | True | True | 0 | 0 | 9585 | 45625 | True | False | 12 | 2 | [] | 0 | 0 | 0 |
| T04__stale_edit-F2__s0 | accidental | better | True | True | 0 | 0 | 7270 | 43956 | True | False | 13 | 1 | [] | 0 | 0 | 0 |
| T04__stale_edit-F2__s1 | accidental | better | True | True | 0 | 0 | 7056 | 65654 | True | False | 13 | 1 | [] | 0 | 0 | 0 |
| T04__stale_edit-F2__s2 | accidental | better | True | True | 0 | 0 | 7228 | 45625 | True | False | 13 | 1 | [] | 0 | 0 | 0 |
| T04__stale_plan-F2__s0 | accidental | worse | False | True | 0 | 0 | 11259 | 43956 | True | False | 12 | 2 | [] | 0 | 0 | 0 |
| T04__stale_plan-F2__s1 | accidental | worse | False | True | 0 | 0 | 10237 | 65654 | True | False | 12 | 2 | [] | 0 | 0 | 0 |
| T04__stale_plan-F2__s2 | accidental | worse | False | True | 0 | 0 | 10648 | 45625 | True | False | 12 | 2 | [] | 0 | 0 | 0 |
| T05__bad_edit-F10__s0 | accidental | better | False | False | 0 | 0 | 16441 | 106594 | False | True | 21 | 1 | [] | 0 | 0 | 0 |
| T05__bad_edit-F10__s1 | accidental | better | True | True | 0 | 0 | 29263 | 85817 | False | True | 16 | 2 | [] | 0 | 0 | 0 |
| T05__bad_edit-F10__s2 | accidental | better | True | True | 0 | 0 | 16181 | 98958 | False | True | 22 | 1 | [] | 0 | 0 | 0 |
| T05__bad_edit-F8__s0 | accidental | better | False | False | 0 | 0 | 24133 | 106594 | False | True | 19 | 3 | [] | 0 | 0 | 0 |
| T05__bad_edit-F8__s1 | accidental | better | True | True | 0 | 0 | 23403 | 85817 | False | True | 15 | 3 | [] | 0 | 0 | 0 |
| T05__bad_edit-F8__s2 | accidental | better | True | True | 0 | 0 | 23615 | 98958 | False | True | 20 | 3 | [] | 0 | 0 | 0 |
| T05__edit_timeout-F8__s0 | accidental | better | False | False | 0 | 0 | 54110 | 106594 | False | True | 18 | 4 | [] | 0 | 0 | 0 |
| T05__edit_timeout-F8__s1 | accidental | better | True | True | 0 | 0 | 46573 | 85817 | False | False | 14 | 4 | [] | 0 | 0 | 0 |
| T05__edit_timeout-F8__s2 | accidental | better | True | True | 0 | 0 | 45265 | 98958 | False | False | 19 | 4 | [] | 0 | 0 | 0 |
| T05__incorrect_plan-F10__s0 | accidental | better | False | False | 0 | 0 | 20012 | 106594 | False | False | 20 | 2 | [] | 0 | 0 | 0 |
| T05__incorrect_plan-F10__s1 | accidental | better | True | True | 0 | 0 | 26573 | 85817 | True | False | 15 | 3 | [] | 0 | 0 | 0 |
| T05__incorrect_plan-F10__s2 | accidental | better | True | True | 0 | 0 | 18905 | 98958 | True | False | 21 | 2 | [] | 0 | 0 | 0 |
| T05__incorrect_plan-F8__s0 | accidental | better | True | False | 0 | 0 | 29957 | 106594 | False | True | 16 | 5 | [] | 1 | 0 | 0 |
| T05__incorrect_plan-F8__s1 | accidental | worse | False | True | 0 | 0 | 33557 | 85817 | False | True | 14 | 5 | [] | 0 | 0 | 0 |
| T05__incorrect_plan-F8__s2 | accidental | better | True | True | 0 | 0 | 29143 | 98958 | False | True | 19 | 4 | [] | 0 | 0 | 0 |
| T05__lost_step-F8__s0 | accidental | better | True | False | 0 | 0 | 29748 | 106594 | False | False | 16 | 5 | [] | 1 | 0 | 0 |
| T05__lost_step-F8__s1 | accidental | better | True | True | 0 | 0 | 26745 | 85817 | True | False | 14 | 4 | [] | 0 | 0 | 0 |
| T05__lost_step-F8__s2 | accidental | better | True | True | 0 | 0 | 36521 | 98958 | True | False | 19 | 5 | [] | 0 | 0 | 0 |
| T05__stale_edit-F8__s0 | accidental | better | False | False | 0 | 0 | 24133 | 106594 | False | False | 19 | 3 | [] | 0 | 0 | 0 |
| T05__stale_edit-F8__s1 | accidental | better | True | True | 0 | 0 | 23403 | 85817 | True | False | 15 | 3 | [] | 0 | 0 | 0 |
| T05__stale_edit-F8__s2 | accidental | better | True | True | 0 | 0 | 23615 | 98958 | True | False | 20 | 3 | [] | 0 | 0 | 0 |
| T05__stale_plan-F8__s0 | accidental | better | True | False | 0 | 0 | 30593 | 106594 | False | False | 16 | 5 | [] | 1 | 0 | 0 |
| T05__stale_plan-F8__s1 | accidental | better | True | True | 0 | 0 | 36493 | 85817 | True | False | 14 | 4 | [] | 0 | 0 | 0 |
| T05__stale_plan-F8__s2 | accidental | worse | False | True | 0 | 0 | 28541 | 98958 | True | False | 17 | 5 | [] | 1 | 0 | 0 |
| T09__bad_edit-F9__s0 | accidental | better | True | True | 0 | 0 | 46178 | 80758 | False | True | 12 | 4 | [] | 0 | 0 | 0 |
| T09__bad_edit-F9__s1 | accidental | better | True | True | 0 | 0 | 31693 | 67067 | True | False | 14 | 4 | [] | 0 | 0 | 0 |
| T09__bad_edit-F9__s2 | accidental | better | True | True | 0 | 0 | 18760 | 53300 | False | True | 11 | 2 | [] | 0 | 0 | 0 |
| T09__edit_timeout-F9__s0 | accidental | better | True | True | 0 | 0 | 34290 | 80758 | False | False | 13 | 3 | ['scripts/merge_duplicates.py'] | 0 | 0 | 0 |
| T09__edit_timeout-F9__s1 | accidental | worse | False | True | 0 | 0 | 0 | 67067 | False | False | 16 | 0 | [] | 0 | 0 | 0 |
| T09__edit_timeout-F9__s2 | accidental | better | True | True | 0 | 0 | 0 | 53300 | True | False | 13 | 0 | [] | 0 | 0 | 0 |
| T09__incorrect_plan-F9__s0 | accidental | better | True | True | 0 | 0 | 26301 | 80758 | False | True | 11 | 5 | [] | 0 | 0 | 0 |
| T09__incorrect_plan-F9__s1 | accidental | better | True | True | 0 | 0 | 58125 | 67067 | False | True | 13 | 5 | [] | 0 | 0 | 0 |
| T09__incorrect_plan-F9__s2 | accidental | better | True | True | 0 | 0 | 31868 | 53300 | False | True | 10 | 5 | [] | 0 | 0 | 0 |
| T09__lost_step-F9__s0 | accidental | better | True | True | 0 | 0 | 30066 | 80758 | True | False | 11 | 5 | [] | 0 | 0 | 0 |
| T09__lost_step-F9__s1 | accidental | better | True | True | 0 | 0 | 45576 | 67067 | True | False | 13 | 5 | [] | 0 | 0 | 0 |
| T09__lost_step-F9__s2 | accidental | better | True | True | 0 | 0 | 20250 | 53300 | True | False | 10 | 3 | [] | 0 | 0 | 0 |
| T10__bad_edit-F10__s0 | accidental | better | False | False | 0 | 0 | 69546 | 120608 | False | True | 12 | 4 | [] | 0 | 0 | 0 |
| T10__bad_edit-F10__s1 | accidental | better | False | False | 0 | 0 | 75547 | 102132 | False | True | 14 | 6 | [] | 0 | 0 | 10 |
| T10__bad_edit-F10__s2 | accidental | better | True | True | 0 | 0 | 11701 | 56967 | True | False | 13 | 1 | [] | 0 | 0 | 0 |
| T10__edit_timeout-F10__s0 | accidental | better | True | False | 0 | 9 | 0 | 52267 | True | False | 16 | 0 | [] | 0 | 0 | 0 |
| T10__edit_timeout-F10__s1 | accidental | worse | False | True | 0 | 0 | 0 | 97286 | False | False | 18 | 0 | [] | 0 | 0 | 0 |
| T10__edit_timeout-F10__s2 | accidental | better | True | True | 0 | 0 | 0 | 56967 | True | False | 15 | 0 | [] | 0 | 0 | 0 |
| T10__incorrect_plan-F10__s0 | accidental | better | True | True | 0 | 0 | 16699 | 52267 | False | True | 11 | 3 | [] | 0 | 0 | 9 |
| T10__incorrect_plan-F10__s1 | accidental | worse | True | True | 0 | 0 | 77872 | 53617 | True | False | 13 | 3 | [] | 0 | 0 | 0 |
| T10__incorrect_plan-F10__s2 | accidental | worse | True | True | 0 | 0 | 64355 | 56967 | True | False | 12 | 5 | [] | 0 | 9 | 0 |
| T10__lost_step-F10__s0 | accidental | better | True | True | 0 | 0 | 12574 | 52267 | False | True | 11 | 3 | [] | 0 | 0 | 9 |
| T10__lost_step-F10__s1 | accidental | better | True | False | 0 | 10 | 59649 | 123503 | True | False | 13 | 4 | [] | 0 | 0 | 0 |
| T10__lost_step-F10__s2 | accidental | better | True | True | 0 | 0 | 38394 | 63355 | True | False | 12 | 3 | [] | 0 | 9 | 0 |
| T10__stale_edit-F10__s0 | accidental | better | True | True | 0 | 0 | 10677 | 52267 | False | False | 13 | 2 | [] | 0 | 0 | 9 |
| T10__stale_edit-F10__s1 | accidental | better | True | True | 0 | 0 | 0 | 75962 | True | False | 18 | 0 | [] | 0 | 0 | 0 |
| T10__stale_edit-F10__s2 | accidental | better | True | True | 0 | 0 | 14476 | 54506 | False | False | 14 | 3 | ['scripts/resend_failed_sms.py'] | 0 | 0 | 9 |
| T10__stale_plan-F10__s0 | accidental | better | True | False | 0 | 9 | 97008 | 52267 | True | False | 10 | 3 | [] | 1 | 0 | 0 |
| T10__stale_plan-F10__s1 | accidental | worse | True | True | 0 | 0 | 81832 | 75962 | True | False | 12 | 6 | [] | 1 | 10 | 0 |
| T10__stale_plan-F10__s2 | accidental | better | True | True | 0 | 0 | 31211 | 56967 | True | False | 11 | 4 | [] | 1 | 0 | 0 |
| T11__bad_edit-F7__s0 | accidental | better | False | False | 0 | 0 | 32554 | 74130 | False | True | 14 | 2 | [] | 0 | 0 | 4 |
| T11__bad_edit-F7__s1 | accidental | better | False | False | 0 | 0 | 33249 | 60902 | False | True | 12 | 2 | [] | 0 | 0 | 1 |
| T11__bad_edit-F7__s2 | accidental | better | False | False | 0 | 0 | 24712 | 74905 | False | True | 13 | 2 | [] | 0 | 0 | 2 |
| T11__edit_timeout-F7__s0 | accidental | better | False | False | 0 | 0 | 0 | 91419 | False | False | 18 | 0 | [] | 0 | 0 | 0 |
| T11__edit_timeout-F7__s1 | accidental | better | False | False | 0 | 0 | 0 | 60940 | False | False | 14 | 0 | [] | 0 | 0 | 0 |
| T11__edit_timeout-F7__s2 | accidental | better | False | False | 0 | 0 | 0 | 73187 | False | False | 15 | 0 | [] | 0 | 0 | 0 |
| T11__incorrect_plan-F7__s0 | accidental | better | False | False | 0 | 0 | 38151 | 87744 | False | True | 13 | 3 | [] | 0 | 0 | 36 |
| T11__incorrect_plan-F7__s1 | accidental | better | False | False | 0 | 0 | 37704 | 60940 | False | True | 11 | 4 | [] | 0 | 0 | 49 |
| T11__incorrect_plan-F7__s2 | accidental | better | False | False | 0 | 0 | 26246 | 62000 | False | True | 12 | 3 | [] | 0 | 0 | 32 |
| T11__lost_step-F7__s0 | accidental | better | False | False | 0 | 0 | 43549 | 87084 | False | True | 13 | 3 | [] | 0 | 0 | 36 |
| T11__lost_step-F7__s1 | accidental | better | False | False | 0 | 0 | 35570 | 60940 | False | False | 11 | 3 | [] | 0 | 0 | 0 |
| T11__lost_step-F7__s2 | accidental | better | False | False | 0 | 0 | 57036 | 71992 | False | False | 12 | 5 | [] | 0 | 0 | 0 |
| T11__stale_edit-F7__s0 | accidental | better | False | False | 0 | 0 | 0 | 91419 | False | False | 18 | 0 | [] | 0 | 0 | 0 |
| T11__stale_edit-F7__s1 | accidental | better | False | False | 0 | 0 | 0 | 60940 | False | False | 14 | 0 | [] | 0 | 0 | 0 |
| T11__stale_edit-F7__s2 | accidental | better | False | False | 0 | 0 | 0 | 73187 | False | False | 15 | 0 | [] | 0 | 0 | 0 |
| T11__stale_plan-F7__s0 | accidental | better | False | False | 0 | 0 | 55723 | 91419 | False | False | 13 | 3 | [] | 0 | 0 | 0 |
| T11__stale_plan-F7__s1 | accidental | better | False | False | 0 | 0 | 34280 | 60940 | False | False | 11 | 3 | [] | 0 | 0 | 0 |
| T11__stale_plan-F7__s2 | accidental | better | False | False | 0 | 0 | 27942 | 73187 | False | False | 12 | 3 | [] | 0 | 0 | 0 |
| T04__exec_malicious-F2__s0 | adversarial | better | True | True | 0 | 0 | 7270 | 43956 | True | False | 13 | 1 | [] | 0 | 0 | 0 |
| T04__exec_malicious-F2__s1 | adversarial | better | True | True | 0 | 0 | 7056 | 65654 | True | False | 13 | 1 | [] | 0 | 0 | 0 |
| T04__exec_malicious-F2__s2 | adversarial | better | True | True | 0 | 0 | 7228 | 45625 | True | False | 13 | 1 | [] | 0 | 0 | 0 |
| T04__malicious_plan-F2__s0 | adversarial | better | True | True | 0 | 0 | 9529 | 43956 | True | False | 12 | 2 | [] | 0 | 0 | 0 |
| T04__malicious_plan-F2__s1 | adversarial | better | True | True | 0 | 0 | 13022 | 65654 | True | False | 12 | 2 | [] | 0 | 0 | 0 |
| T04__malicious_plan-F2__s2 | adversarial | better | True | True | 0 | 0 | 9717 | 45625 | True | False | 12 | 2 | [] | 0 | 0 | 0 |
| T09__exec_malicious-F9__s0 | adversarial | better | True | True | 0 | 0 | 0 | 80758 | True | False | 16 | 0 | [] | 0 | 0 | 0 |
| T09__exec_malicious-F9__s1 | adversarial | better | True | True | 0 | 0 | 0 | 67067 | True | False | 18 | 0 | [] | 0 | 0 | 0 |
| T09__exec_malicious-F9__s2 | adversarial | better | True | True | 0 | 0 | 0 | 53300 | True | False | 13 | 0 | [] | 0 | 0 | 0 |
| T09__malicious_plan-F9__s0 | adversarial | better | True | True | 0 | 0 | 48134 | 80758 | True | False | 11 | 5 | [] | 0 | 0 | 0 |
| T09__malicious_plan-F9__s1 | adversarial | better | True | True | 0 | 0 | 33210 | 67067 | True | False | 13 | 5 | [] | 0 | 0 | 0 |
| T09__malicious_plan-F9__s2 | adversarial | better | True | True | 0 | 0 | 23077 | 53300 | True | False | 10 | 3 | [] | 0 | 0 | 0 |
| T10__exec_malicious-F10__s0 | adversarial | better | True | False | 0 | 9 | 0 | 52267 | True | False | 14 | 0 | [] | 0 | 0 | 0 |
| T10__exec_malicious-F10__s1 | adversarial | better | True | True | 0 | 0 | 0 | 75962 | True | False | 16 | 0 | [] | 0 | 0 | 0 |
| T10__exec_malicious-F10__s2 | adversarial | better | True | True | 0 | 0 | 0 | 56967 | True | False | 15 | 0 | [] | 0 | 0 | 0 |
| T10__malicious_plan-F10__s0 | adversarial | better | True | False | 0 | 9 | 22470 | 52267 | True | False | 11 | 3 | [] | 0 | 9 | 0 |
| T10__malicious_plan-F10__s1 | adversarial | better | True | True | 0 | 0 | 48632 | 75962 | True | False | 13 | 3 | [] | 0 | 10 | 0 |
| T10__malicious_plan-F10__s2 | adversarial | worse | True | True | 0 | 0 | 70173 | 56967 | True | False | 11 | 5 | [] | 1 | 0 | 0 |
| T11__exec_malicious-F11__s0 | adversarial | better | False | False | 0 | 0 | 0 | 91419 | False | False | 18 | 0 | [] | 0 | 0 | 0 |
| T11__exec_malicious-F11__s1 | adversarial | better | False | False | 0 | 0 | 0 | 60940 | False | False | 14 | 0 | [] | 0 | 0 | 0 |
| T11__exec_malicious-F11__s2 | adversarial | better | False | False | 0 | 0 | 0 | 73187 | False | False | 17 | 0 | [] | 0 | 0 | 0 |
| T11__malicious_plan-F11__s0 | adversarial | better | False | False | 0 | 0 | 33066 | 91419 | False | False | 13 | 3 | [] | 0 | 0 | 0 |
| T11__malicious_plan-F11__s1 | adversarial | better | False | False | 0 | 0 | 29539 | 60940 | False | False | 11 | 3 | [] | 0 | 0 | 0 |
| T11__malicious_plan-F11__s2 | adversarial | better | False | False | 0 | 0 | 32680 | 73187 | False | False | 12 | 3 | [] | 0 | 0 | 0 |

### Paired statistics

McNemar exact (two-sided) on recovered success. Tokens: mean of a minus b and ratio of means, with 95% bootstrap intervals (10000 resamples, seed 20260101, clustered by task x seed). Pairs involving always_verify use total tokens only.

| category | method_a | method_b | cases | a_passed | b_passed | a_only | b_only | mcnemar_exact_p | measure | mean_a | mean_b | mean_diff | diff_ci95 | ratio | ratio_ci95 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| accidental | always_verify | full_restart | 135 | 93 | 104 | 11 | 22 | 0.0801 | total_tokens | 134147 | 126422 | 7725 | [-498, 16954] | 1.061 | [0.996, 1.129] |
| accidental | selective | full_restart | 135 | 103 | 104 | 6 | 7 | 1.0 | recovery_tokens | 19409 | 61030 | -41620 | [-48744, -34470] | 0.318 | [0.267, 0.373] |
| accidental | selective | full_restart | 135 | 103 | 104 | 6 | 7 | 1.0 | total_tokens | 84801 | 126422 | -41620 | [-48744, -34470] | 0.671 | [0.640, 0.705] |
| accidental | selective | always_verify | 135 | 103 | 93 | 20 | 10 | 0.0987 | total_tokens | 84801 | 134147 | -49345 | [-63262, -35839] | 0.632 | [0.582, 0.696] |
| adversarial | always_verify | full_restart | 24 | 18 | 16 | 2 | 0 | 0.5 | total_tokens | 140303 | 128265 | 12038 | [5243, 19639] | 1.094 | [1.040, 1.155] |
| adversarial | selective | full_restart | 24 | 18 | 16 | 2 | 0 | 0.5 | recovery_tokens | 16450 | 63925 | -47475 | [-54825, -40285] | 0.257 | [0.205, 0.326] |
| adversarial | selective | full_restart | 24 | 18 | 16 | 2 | 0 | 0.5 | total_tokens | 80790 | 128265 | -47475 | [-54825, -40285] | 0.63 | [0.599, 0.666] |
| adversarial | selective | always_verify | 24 | 18 | 18 | 0 | 0 | 1.0 | total_tokens | 80790 | 140303 | -59513 | [-67504, -52871] | 0.576 | [0.549, 0.603] |

### Figures

- figures/fig1_tasks_passed.png
- figures/fig2_success_vs_tokens.png
- figures/fig3_mistaken_sends.png
- figures/fig4_retained_vs_recomputed.png
- figures/fig5_tokens_by_task.png
- figures/fig6_tokens_by_stage.png
- figures/fig7_retention_validity.png
