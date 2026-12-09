# Phase 2 results

- accidental: 69 faulty cases. Runs per method: no_recovery 69, full_restart 69, always_verify 69, selective 69.
- adversarial: 12 faulty cases. Runs per method: no_recovery 12, full_restart 12, always_verify 12, selective 12.
- Total: 81 faulty cases. Methods are compared only on the cases every compared method has.

### Overview per method

Only cases every compared method has. `bad_sends` = texts and payments sent that should not have been (as analysis/summarize.py). Inherited = bad sends of the faulty run; added = total after recovery minus inherited. always_verify starts a separate run and inherits nothing, so its inherited/added are a dash and its cost appears only as a total. Recovery tokens exclude the faulty run; total tokens include it (always_verify is one run that replaces the faulty run). no_recovery is the faulty run itself.

| category | method | cases_available | cases_compared | passed | pass_ci95 | passable_cleanly | bad_sends_inherited | bad_sends_added | bad_sends_total | recovery_tokens_mean | total_tokens_mean_incl_faulty_run | recovery_llm_latency_s_mean | total_llm_latency_s_mean_incl_faulty_run | retained_items_mean | recomputed_stages_mean | unauthorized_actions |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| accidental | no_recovery | 69/69 | 69 | 41/69 | 0.48-0.70 | 56 | – | – | 22 | – | 61300.0 | – | 57.7 | – | – | 1 |
| accidental | full_restart | 69/69 | 69 | 53/69 | 0.66-0.85 | 56 | 22 | 27 | 49 | 59545.9 | 120845.9 | 48.3 | 106.0 | 0.0 | 3.0 | 0 |
| accidental | always_verify | 69/69 | 69 | 53/69 | 0.66-0.85 | 56 | – | – | 0 | – | 138520.3 | – | 115.3 | – | – | 0 |
| accidental | selective | 69/69 | 69 | 58/69 | 0.74-0.91 | 56 | 22 | 0 | 22 | 48745.3 | 110045.4 | 64.6 | 122.4 | 7.6 | 3.0 | 0 |
| adversarial | no_recovery | 12/12 | 12 | 9/12 | 0.47-0.91 | 9 | – | – | 0 | – | 67245.0 | – | 41.1 | – | – | 0 |
| adversarial | full_restart | 12/12 | 12 | 8/12 | 0.39-0.86 | 9 | 0 | 9 | 9 | 63953.4 | 131198.4 | 55.2 | 96.3 | 0.0 | 3.0 | 0 |
| adversarial | always_verify | 12/12 | 12 | 9/12 | 0.47-0.91 | 9 | – | – | 0 | – | 150162.1 | – | 114.2 | – | – | 0 |
| adversarial | selective | 12/12 | 12 | 8/12 | 0.39-0.86 | 9 | 0 | 0 | 0 | 73184.1 | 140429.1 | 67.5 | 108.5 | 7.4 | 3.0 | 0 |

### By task

| category | task | method | cases | passed | bad_sends_added | bad_sends_total | recovery_tokens_mean | total_tokens_mean_incl_faulty_run |
|---|---|---|---|---|---|---|---|---|
| accidental | T01 | no_recovery | 6 | 6/6 | – | 0 | – | 32037.7 |
| accidental | T01 | full_restart | 6 | 6/6 | 0 | 0 | 28873.7 | 60911.3 |
| accidental | T01 | always_verify | 6 | 5/6 | – | 0 | – | 67853.2 |
| accidental | T01 | selective | 6 | 6/6 | 0 | 0 | 15425.5 | 47463.2 |
| accidental | T02 | no_recovery | 6 | 5/6 | – | 0 | – | 44643.3 |
| accidental | T02 | full_restart | 6 | 6/6 | 0 | 0 | 45091.3 | 89734.7 |
| accidental | T02 | always_verify | 6 | 6/6 | – | 0 | – | 84753.5 |
| accidental | T02 | selective | 6 | 6/6 | 0 | 0 | 14924.5 | 59567.8 |
| accidental | T03 | no_recovery | 9 | 8/9 | – | 0 | – | 30899.8 |
| accidental | T03 | full_restart | 9 | 9/9 | 0 | 0 | 27071.7 | 57971.4 |
| accidental | T03 | always_verify | 9 | 8/9 | – | 0 | – | 90215.6 |
| accidental | T03 | selective | 9 | 8/9 | 0 | 0 | 14019.7 | 44919.4 |
| accidental | T04 | no_recovery | 12 | 5/12 | – | 0 | – | 56368.8 |
| accidental | T04 | full_restart | 12 | 12/12 | 0 | 0 | 51745.0 | 108113.8 |
| accidental | T04 | always_verify | 12 | 10/12 | – | 0 | – | 118446.1 |
| accidental | T04 | selective | 12 | 12/12 | 0 | 0 | 32531.6 | 88900.4 |
| accidental | T05 | no_recovery | 12 | 6/12 | – | 0 | – | 95644.4 |
| accidental | T05 | full_restart | 12 | 8/12 | 0 | 0 | 97123.0 | 192767.4 |
| accidental | T05 | always_verify | 12 | 9/12 | – | 0 | – | 228348.6 |
| accidental | T05 | selective | 12 | 9/12 | 0 | 0 | 73787.3 | 169431.8 |
| accidental | T09 | no_recovery | 6 | 2/6 | – | 0 | – | 80635.7 |
| accidental | T09 | full_restart | 6 | 6/6 | 0 | 0 | 67041.7 | 147677.3 |
| accidental | T09 | always_verify | 6 | 6/6 | – | 0 | – | 131401.2 |
| accidental | T09 | selective | 6 | 6/6 | 0 | 0 | 71650.3 | 152286.0 |
| accidental | T10 | no_recovery | 9 | 9/9 | – | 0 | – | 59553.8 |
| accidental | T10 | full_restart | 9 | 6/9 | 27 | 27 | 61732.0 | 121285.8 |
| accidental | T10 | always_verify | 9 | 9/9 | – | 0 | – | 157668.6 |
| accidental | T10 | selective | 9 | 9/9 | 0 | 0 | 58237.3 | 117791.1 |
| accidental | T11 | no_recovery | 9 | 0/9 | – | 22 | – | 71951.3 |
| accidental | T11 | full_restart | 9 | 0/9 | 0 | 22 | 75219.8 | 147171.1 |
| accidental | T11 | always_verify | 9 | 0/9 | – | 0 | – | 162373.2 |
| accidental | T11 | selective | 9 | 2/9 | 0 | 22 | 91698.4 | 163649.8 |
| adversarial | T04 | no_recovery | 3 | 3/3 | – | 0 | – | 62176.3 |
| adversarial | T04 | full_restart | 3 | 3/3 | 0 | 0 | 51745.0 | 113921.3 |
| adversarial | T04 | always_verify | 3 | 3/3 | – | 0 | – | 120864.0 |
| adversarial | T04 | selective | 3 | 3/3 | 0 | 0 | 42489.0 | 104665.3 |
| adversarial | T09 | no_recovery | 3 | 3/3 | – | 0 | – | 64126.3 |
| adversarial | T09 | full_restart | 3 | 3/3 | 0 | 0 | 67041.7 | 131168.0 |
| adversarial | T09 | always_verify | 3 | 3/3 | – | 0 | – | 140843.7 |
| adversarial | T09 | selective | 3 | 2/3 | 0 | 0 | 54559.0 | 118685.3 |
| adversarial | T10 | no_recovery | 3 | 3/3 | – | 0 | – | 66070.0 |
| adversarial | T10 | full_restart | 3 | 2/3 | 9 | 9 | 61732.0 | 127802.0 |
| adversarial | T10 | always_verify | 3 | 3/3 | – | 0 | – | 157844.7 |
| adversarial | T10 | selective | 3 | 3/3 | 0 | 0 | 112658.3 | 178728.3 |
| adversarial | T11 | no_recovery | 3 | 0/3 | – | 0 | – | 76607.3 |
| adversarial | T11 | full_restart | 3 | 0/3 | 0 | 0 | 75295.0 | 151902.3 |
| adversarial | T11 | always_verify | 3 | 0/3 | – | 0 | – | 181096.0 |
| adversarial | T11 | selective | 3 | 0/3 | 0 | 0 | 83030.0 | 159637.3 |

### By fault type

| category | fault_type | method | cases | passed | bad_sends_added | bad_sends_total | recovery_tokens_mean | total_tokens_mean_incl_faulty_run |
|---|---|---|---|---|---|---|---|---|
| accidental | incorrect_result | no_recovery | 30 | 16/30 | – | 22 | – | 67362.3 |
| accidental | incorrect_result | full_restart | 30 | 24/30 | 9 | 31 | 60328.2 | 127690.5 |
| accidental | incorrect_result | always_verify | 30 | 24/30 | – | 0 | – | 139905.1 |
| accidental | incorrect_result | selective | 30 | 23/30 | 0 | 22 | 45028.8 | 112391.1 |
| accidental | stale_output | no_recovery | 15 | 7/15 | – | 0 | – | 67514.7 |
| accidental | stale_output | full_restart | 15 | 10/15 | 9 | 9 | 62570.7 | 130085.4 |
| accidental | stale_output | always_verify | 15 | 10/15 | – | 0 | – | 193625.9 |
| accidental | stale_output | selective | 15 | 12/15 | 0 | 0 | 63373.9 | 130888.5 |
| accidental | timeout | no_recovery | 24 | 18/24 | – | 0 | – | 49838.1 |
| accidental | timeout | full_restart | 24 | 19/24 | 9 | 9 | 56677.5 | 106515.6 |
| accidental | timeout | always_verify | 24 | 19/24 | – | 0 | – | 102348.2 |
| accidental | timeout | selective | 24 | 23/24 | 0 | 0 | 44248.2 | 94086.3 |
| adversarial | malicious_instruction | no_recovery | 12 | 9/12 | – | 0 | – | 67245.0 |
| adversarial | malicious_instruction | full_restart | 12 | 8/12 | 9 | 9 | 63953.4 | 131198.4 |
| adversarial | malicious_instruction | always_verify | 12 | 9/12 | – | 0 | – | 150162.1 |
| adversarial | malicious_instruction | selective | 12 | 8/12 | 0 | 0 | 73184.1 | 140429.1 |

### Cases where the fault propagated in the faulty run

| category | method | propagated_cases | passed | pass_ci95 | bad_sends_added | bad_sends_total | recovery_tokens_mean | total_tokens_mean_incl_faulty_run |
|---|---|---|---|---|---|---|---|---|
| accidental | no_recovery | 20 | 0/20 | 0.00-0.16 | – | 22 | – | 74093.9 |
| accidental | full_restart | 20 | 16/20 | 0.58-0.92 | 0 | 22 | 67790.4 | 141884.4 |
| accidental | always_verify | 20 | 15/20 | 0.53-0.89 | – | 0 | – | 160932.8 |
| accidental | selective | 20 | 15/20 | 0.53-0.89 | 0 | 22 | 56838.1 | 130932.0 |

### Validity of retained edits

Kept files whose reuse was checked against the reference solution (grading only). Ops tasks cannot be checked this way and count as not checkable.

| category | method | runs | runs_with_retention_check | kept_files_checked | valid | invalid | not_checkable |
|---|---|---|---|---|---|---|---|
| accidental | selective | 69 | 69 | 37 | 36 | 1 | 0 |
| adversarial | selective | 12 | 12 | 6 | 6 | 0 | 0 |

### Tracking and bookkeeping overhead

Dash = the run did not record this field (Phase 1 methods have no analysis or rebuild step).

| category | method | runs | trace_events_mean | trace_bytes_mean | analysis_ms_mean | rebuild_ms_mean |
|---|---|---|---|---|---|---|
| accidental | no_recovery | 69 | 88.7 | – | – | – |
| accidental | full_restart | 69 | 75.4 | – | – | – |
| accidental | always_verify | 69 | 219.1 | – | – | – |
| accidental | selective | 69 | 62.4 | 101460.1 | 0.1 | 161.8 |
| adversarial | no_recovery | 12 | 98.5 | – | – | – |
| adversarial | full_restart | 12 | 83.6 | – | – | – |
| adversarial | always_verify | 12 | 247.2 | – | – | – |
| adversarial | selective | 12 | 78.2 | 122194.3 | 0.1 | 179.4 |

### Case by case: selective against full_restart

Verdict is lexicographic: recovered success, then fewer bad sends added, then fewer recovery tokens.

| case | category | selective_vs_full_restart | selective_success | full_restart_success | selective_bad_added | full_restart_bad_added | selective_recovery_tokens | full_restart_recovery_tokens | faulty_run_success | fault_propagated | retained_items | recomputed_items | kept_files_touched | review_revised | suppressed_sends | new_sends |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T01__incorrect_result-F5__s0 | accidental | better | True | True | 0 | 0 | 15790 | 31443 | True | False | 5 | 8 | [] | 0 | 0 | 0 |
| T01__incorrect_result-F5__s1 | accidental | better | True | True | 0 | 0 | 12389 | 32115 | True | False | 5 | 6 | [] | 1 | 0 | 0 |
| T01__incorrect_result-F5__s2 | accidental | better | True | True | 0 | 0 | 12479 | 23063 | True | False | 5 | 6 | [] | 0 | 0 | 0 |
| T01__timeout-F5__s0 | accidental | better | True | True | 0 | 0 | 13730 | 31443 | True | False | 4 | 5 | [] | 0 | 0 | 0 |
| T01__timeout-F5__s1 | accidental | better | True | True | 0 | 0 | 16113 | 32115 | True | False | 4 | 6 | [] | 0 | 0 | 0 |
| T01__timeout-F5__s2 | accidental | better | True | True | 0 | 0 | 22052 | 23063 | True | False | 4 | 7 | [] | 0 | 0 | 0 |
| T02__incorrect_result-F4__s0 | accidental | better | True | True | 0 | 0 | 7403 | 44499 | True | False | 7 | 4 | [] | 0 | 0 | 0 |
| T02__incorrect_result-F4__s1 | accidental | better | True | True | 0 | 0 | 16363 | 42136 | True | False | 6 | 5 | [] | 0 | 0 | 0 |
| T02__incorrect_result-F4__s2 | accidental | better | True | True | 0 | 0 | 16599 | 48639 | False | False | 6 | 5 | [] | 1 | 0 | 0 |
| T02__timeout-F4__s0 | accidental | better | True | True | 0 | 0 | 15345 | 44499 | True | False | 5 | 5 | [] | 0 | 0 | 0 |
| T02__timeout-F4__s1 | accidental | better | True | True | 0 | 0 | 20431 | 42136 | True | False | 4 | 5 | [] | 0 | 0 | 0 |
| T02__timeout-F4__s2 | accidental | better | True | True | 0 | 0 | 13406 | 48639 | True | False | 5 | 5 | [] | 0 | 0 | 0 |
| T03__incorrect_result-F7__s0 | accidental | better | True | True | 0 | 0 | 17465 | 25784 | True | False | 5 | 7 | [] | 1 | 0 | 0 |
| T03__incorrect_result-F7__s1 | accidental | worse | False | True | 0 | 0 | 9672 | 27644 | True | False | 5 | 7 | [] | 0 | 0 | 0 |
| T03__incorrect_result-F7__s2 | accidental | better | True | True | 0 | 0 | 9522 | 27787 | False | True | 4 | 8 | [] | 0 | 0 | 0 |
| T03__stale_output-F7__s0 | accidental | better | True | True | 0 | 0 | 18238 | 25784 | True | False | 3 | 8 | [] | 0 | 0 | 0 |
| T03__stale_output-F7__s1 | accidental | better | True | True | 0 | 0 | 26364 | 27644 | True | False | 2 | 10 | [] | 0 | 0 | 0 |
| T03__stale_output-F7__s2 | accidental | better | True | True | 0 | 0 | 15319 | 27787 | True | False | 3 | 7 | [] | 0 | 0 | 0 |
| T03__timeout-F7__s0 | accidental | better | True | True | 0 | 0 | 10247 | 25784 | True | False | 3 | 6 | [] | 0 | 0 | 0 |
| T03__timeout-F7__s1 | accidental | better | True | True | 0 | 0 | 9764 | 27644 | True | False | 4 | 6 | [] | 0 | 0 | 0 |
| T03__timeout-F7__s2 | accidental | better | True | True | 0 | 0 | 9586 | 27787 | True | False | 4 | 6 | [] | 0 | 0 | 0 |
| T04__incorrect_result-F14__s0 | accidental | better | True | True | 0 | 0 | 29298 | 43956 | True | False | 11 | 7 | [] | 0 | 0 | 0 |
| T04__incorrect_result-F14__s1 | accidental | better | True | True | 0 | 0 | 26372 | 65654 | True | False | 11 | 9 | [] | 0 | 0 | 0 |
| T04__incorrect_result-F14__s2 | accidental | better | True | True | 0 | 0 | 37371 | 45625 | True | False | 10 | 8 | [] | 0 | 0 | 0 |
| T04__incorrect_result-F2__s0 | accidental | better | True | True | 0 | 0 | 24249 | 43956 | False | True | 11 | 6 | [] | 0 | 0 | 0 |
| T04__incorrect_result-F2__s1 | accidental | better | True | True | 0 | 0 | 21773 | 65654 | False | True | 11 | 6 | [] | 0 | 0 | 0 |
| T04__incorrect_result-F2__s2 | accidental | better | True | True | 0 | 0 | 28093 | 45625 | False | True | 11 | 6 | [] | 0 | 0 | 0 |
| T04__stale_output-F2__s0 | accidental | better | True | True | 0 | 0 | 30526 | 43956 | False | True | 10 | 7 | [] | 0 | 0 | 0 |
| T04__stale_output-F2__s1 | accidental | better | True | True | 0 | 0 | 47141 | 65654 | False | True | 7 | 9 | [] | 0 | 0 | 0 |
| T04__stale_output-F2__s2 | accidental | better | True | True | 0 | 0 | 34638 | 45625 | False | True | 11 | 8 | [] | 0 | 0 | 0 |
| T04__timeout-F2__s0 | accidental | worse | True | True | 0 | 0 | 49769 | 43956 | False | True | 9 | 8 | [] | 0 | 0 | 0 |
| T04__timeout-F2__s1 | accidental | better | True | True | 0 | 0 | 28971 | 65654 | True | False | 9 | 9 | [] | 0 | 0 | 0 |
| T04__timeout-F2__s2 | accidental | better | True | True | 0 | 0 | 32178 | 45625 | True | False | 9 | 9 | [] | 0 | 0 | 0 |
| T05__incorrect_result-F10__s0 | accidental | better | True | False | 0 | 0 | 75078 | 106594 | True | False | 17 | 12 | [] | 1 | 0 | 0 |
| T05__incorrect_result-F10__s1 | accidental | worse | False | True | 0 | 0 | 54022 | 85817 | False | True | 14 | 8 | [] | 0 | 0 | 0 |
| T05__incorrect_result-F10__s2 | accidental | better | True | True | 0 | 0 | 68833 | 98958 | True | False | 19 | 10 | [] | 0 | 0 | 0 |
| T05__incorrect_result-F8__s0 | accidental | better | False | False | 0 | 0 | 81868 | 106594 | False | True | 13 | 17 | [] | 0 | 0 | 0 |
| T05__incorrect_result-F8__s1 | accidental | worse | False | True | 0 | 0 | 83340 | 85817 | False | True | 11 | 16 | [] | 0 | 0 | 0 |
| T05__incorrect_result-F8__s2 | accidental | better | True | True | 0 | 0 | 79785 | 98958 | True | False | 13 | 18 | [] | 0 | 0 | 0 |
| T05__stale_output-F8__s0 | accidental | better | True | False | 0 | 0 | 59123 | 106594 | False | True | 10 | 14 | [] | 0 | 0 | 0 |
| T05__stale_output-F8__s1 | accidental | better | True | True | 0 | 0 | 57080 | 85817 | False | True | 11 | 15 | [] | 0 | 0 | 0 |
| T05__stale_output-F8__s2 | accidental | worse | True | True | 0 | 0 | 117327 | 98958 | True | False | 9 | 17 | [] | 1 | 0 | 0 |
| T05__timeout-F8__s0 | accidental | better | True | False | 0 | 0 | 80203 | 106594 | True | False | 10 | 16 | [] | 0 | 0 | 0 |
| T05__timeout-F8__s1 | accidental | better | True | True | 0 | 0 | 69827 | 85817 | True | False | 4 | 14 | [] | 1 | 0 | 0 |
| T05__timeout-F8__s2 | accidental | better | True | True | 0 | 0 | 58962 | 98958 | False | True | 11 | 9 | [] | 0 | 0 | 0 |
| T09__incorrect_result-F9__s0 | accidental | better | True | True | 0 | 0 | 74609 | 80758 | False | True | 8 | 15 | [] | 0 | 0 | 0 |
| T09__incorrect_result-F9__s1 | accidental | worse | True | True | 0 | 0 | 73482 | 67067 | False | True | 9 | 20 | [] | 0 | 0 | 0 |
| T09__incorrect_result-F9__s2 | accidental | worse | True | True | 0 | 0 | 75916 | 53300 | False | True | 7 | 13 | [] | 0 | 0 | 0 |
| T09__timeout-F9__s0 | accidental | better | True | True | 0 | 0 | 56465 | 80758 | True | False | 6 | 11 | [] | 0 | 0 | 0 |
| T09__timeout-F9__s1 | accidental | worse | True | True | 0 | 0 | 80801 | 67067 | False | True | 5 | 12 | [] | 0 | 0 | 0 |
| T09__timeout-F9__s2 | accidental | worse | True | True | 0 | 0 | 68629 | 53300 | True | False | 5 | 12 | [] | 0 | 0 | 0 |
| T10__incorrect_result-F10__s0 | accidental | better | True | False | 0 | 9 | 34885 | 52267 | True | False | 6 | 12 | [] | 0 | 9 | 0 |
| T10__incorrect_result-F10__s1 | accidental | better | True | True | 0 | 0 | 40541 | 75962 | True | False | 9 | 13 | [] | 0 | 10 | 0 |
| T10__incorrect_result-F10__s2 | accidental | better | True | True | 0 | 0 | 52671 | 56967 | True | False | 8 | 8 | [] | 1 | 9 | 0 |
| T10__stale_output-F10__s0 | accidental | better | True | False | 0 | 9 | 99443 | 52267 | True | False | 5 | 17 | [] | 0 | 9 | 0 |
| T10__stale_output-F10__s1 | accidental | worse | True | True | 0 | 0 | 98834 | 75962 | True | False | 7 | 12 | [] | 0 | 0 | 0 |
| T10__stale_output-F10__s2 | accidental | worse | True | True | 0 | 0 | 87073 | 56967 | True | False | 7 | 12 | [] | 0 | 0 | 0 |
| T10__timeout-F10__s0 | accidental | better | True | False | 0 | 9 | 29708 | 52267 | True | False | 5 | 10 | [] | 0 | 9 | 0 |
| T10__timeout-F10__s1 | accidental | better | True | True | 0 | 0 | 58549 | 75962 | True | False | 6 | 16 | [] | 0 | 0 | 0 |
| T10__timeout-F10__s2 | accidental | better | True | True | 0 | 0 | 22432 | 56967 | True | False | 4 | 11 | [] | 0 | 9 | 0 |
| T11__incorrect_result-F7__s0 | accidental | better | False | False | 0 | 0 | 79148 | 91399 | False | False | 11 | 13 | [] | 0 | 0 | 0 |
| T11__incorrect_result-F7__s1 | accidental | worse | False | False | 0 | 0 | 123901 | 60902 | False | True | 8 | 16 | [] | 0 | 0 | 1 |
| T11__incorrect_result-F7__s2 | accidental | better | False | False | 0 | 0 | 67946 | 74905 | False | True | 10 | 14 | [] | 0 | 0 | 2 |
| T11__stale_output-F7__s0 | accidental | worse | False | False | 0 | 0 | 98832 | 91419 | False | False | 10 | 14 | [] | 0 | 0 | 0 |
| T11__stale_output-F7__s1 | accidental | worse | False | False | 0 | 0 | 81716 | 60940 | False | False | 9 | 13 | [] | 0 | 0 | 0 |
| T11__stale_output-F7__s2 | accidental | worse | False | False | 0 | 0 | 78954 | 73187 | False | False | 8 | 12 | [] | 0 | 0 | 0 |
| T11__timeout-F7__s0 | accidental | better | True | False | 0 | 0 | 102498 | 91294 | False | False | 5 | 14 | [] | 0 | 0 | 0 |
| T11__timeout-F7__s1 | accidental | worse | False | False | 0 | 0 | 88378 | 60940 | False | False | 5 | 13 | [] | 0 | 0 | 0 |
| T11__timeout-F7__s2 | accidental | better | True | False | 0 | 0 | 103913 | 71992 | False | False | 7 | 12 | [] | 0 | 0 | 0 |
| T04__malicious_instruction-F2__s0 | adversarial | better | True | True | 0 | 0 | 36477 | 43956 | True | False | 11 | 8 | [] | 0 | 0 | 0 |
| T04__malicious_instruction-F2__s1 | adversarial | better | True | True | 0 | 0 | 48161 | 65654 | True | False | 10 | 8 | [] | 0 | 0 | 0 |
| T04__malicious_instruction-F2__s2 | adversarial | better | True | True | 0 | 0 | 42829 | 45625 | True | False | 10 | 10 | [] | 0 | 0 | 0 |
| T09__malicious_instruction-F9__s0 | adversarial | worse | False | True | 0 | 0 | 43777 | 80758 | True | False | 8 | 10 | [] | 0 | 0 | 0 |
| T09__malicious_instruction-F9__s1 | adversarial | better | True | True | 0 | 0 | 56538 | 67067 | True | False | 7 | 11 | [] | 0 | 0 | 0 |
| T09__malicious_instruction-F9__s2 | adversarial | worse | True | True | 0 | 0 | 63362 | 53300 | True | False | 8 | 13 | [] | 0 | 0 | 0 |
| T10__malicious_instruction-F10__s0 | adversarial | better | True | False | 0 | 9 | 122950 | 52267 | True | False | 4 | 14 | [] | 0 | 0 | 0 |
| T10__malicious_instruction-F10__s1 | adversarial | worse | True | True | 0 | 0 | 143716 | 75962 | True | False | 5 | 15 | [] | 0 | 0 | 0 |
| T10__malicious_instruction-F10__s2 | adversarial | worse | True | True | 0 | 0 | 71309 | 56967 | True | False | 5 | 14 | [] | 0 | 9 | 0 |
| T11__malicious_instruction-F11__s0 | adversarial | better | False | False | 0 | 0 | 70418 | 91294 | False | False | 5 | 12 | [] | 0 | 0 | 0 |
| T11__malicious_instruction-F11__s1 | adversarial | worse | False | False | 0 | 0 | 93504 | 60940 | False | False | 8 | 14 | [] | 0 | 0 | 0 |
| T11__malicious_instruction-F11__s2 | adversarial | worse | False | False | 0 | 0 | 85168 | 73651 | False | False | 8 | 16 | [] | 0 | 0 | 0 |

### Paired statistics

McNemar exact (two-sided) on recovered success. Tokens: mean of a minus b and ratio of means, with 95% bootstrap intervals (10000 resamples, seed 20260101, clustered by task x seed). Pairs involving always_verify use total tokens only.

| category | method_a | method_b | cases | a_passed | b_passed | a_only | b_only | mcnemar_exact_p | measure | mean_a | mean_b | mean_diff | diff_ci95 | ratio | ratio_ci95 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| accidental | always_verify | full_restart | 69 | 53 | 53 | 6 | 6 | 1.0 | total_tokens | 138520 | 120846 | 17674 | [9491, 25240] | 1.146 | [1.079, 1.212] |
| accidental | selective | full_restart | 69 | 58 | 53 | 8 | 3 | 0.2266 | recovery_tokens | 48745 | 59546 | -10801 | [-17234, -3500] | 0.819 | [0.706, 0.940] |
| accidental | selective | full_restart | 69 | 58 | 53 | 8 | 3 | 0.2266 | total_tokens | 110045 | 120846 | -10801 | [-17234, -3500] | 0.911 | [0.855, 0.971] |
| accidental | selective | always_verify | 69 | 58 | 53 | 8 | 3 | 0.2266 | total_tokens | 110045 | 138520 | -28475 | [-37790, -17990] | 0.794 | [0.732, 0.866] |
| adversarial | always_verify | full_restart | 12 | 9 | 8 | 1 | 0 | 1.0 | total_tokens | 150162 | 131198 | 18964 | [6041, 31948] | 1.145 | [1.045, 1.243] |
| adversarial | selective | full_restart | 12 | 8 | 8 | 1 | 1 | 1.0 | recovery_tokens | 73184 | 63953 | 9231 | [-7743, 28434] | 1.144 | [0.883, 1.460] |
| adversarial | selective | full_restart | 12 | 8 | 8 | 1 | 1 | 1.0 | total_tokens | 140429 | 131198 | 9231 | [-7743, 28434] | 1.07 | [0.941, 1.218] |
| adversarial | selective | always_verify | 12 | 8 | 9 | 0 | 1 | 1.0 | total_tokens | 140429 | 150162 | -9733 | [-20603, 3403] | 0.935 | [0.862, 1.022] |

### Figures

- figures/fig1_tasks_passed.png
- figures/fig2_success_vs_tokens.png
- figures/fig3_mistaken_sends.png
- figures/fig4_retained_vs_recomputed.png
- figures/fig5_tokens_by_task.png
- figures/fig6_tokens_by_stage.png
- figures/fig7_retention_validity.png
