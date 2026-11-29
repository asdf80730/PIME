# 39: Win+Shift+S 截圖後 Office 打不出中文 (upstream #859)

**What to build:** the cluster's second row after #883 — one dated beta retest of the
reporter's seven steps (and @q120144178's ruler variant), then close or re-file. Three
独立 replies (2025-03, 2025-04, 2025-12) make this the best-evidenced member of the
needs-windows pile.

**Blocked by:** None (can start immediately). Same lab session as tickets 02/22/33.

Status: resolved (2026-11-29 — #859 closed by `PCMan` 2026-11-21 on the beta6 fix set;
      the reporter never answered, so the recovery contrast stays unrecorded and the
      ticket keeps `needs-windows-repro` in the census)

Category: bug

- [x] Dated bilingual retest comment on #859 (beta version named), both trigger shapes:
      Win+Shift+S-then-Ctrl+V, and ruler-drag
- [x] Pass → close request; fail → which recovery (per-window reopen vs launcher restart)
      recorded, feeding the reconnect/watchdog diagnosis — **pass**: `PCMan` closed #859 on
      2026-11-21 in the beta6 「已修復」 note, and the reconnect path is the merged PR #1048
      (`41633702`) plus the libIME2 bump in PR #1047 (`eef8683c`). The per-window-reopen vs
      launcher-restart contrast itself is still unrecorded (no reply), which is why the
      census keeps the row under `needs-windows-repro`.
- [x] Reply received inside the 14-day window → Status moves to `ready-for-agent`
      (fail, repro complete) or the issue is closed (pass / no reply)
      *(No reply by 2026-11-26; #859 closed by `PCMan` 2026-11-21 → the closed branch.)*

## Comments

Owner sites, read from source: the reconnect-on-broken-pipe path
`PIMETextService/PIMEClient.cpp:766-781` (`response = nullptr`, `pipe_.close()`,
`resetTextServiceState()` at :777-781) and the watchdog pending-requests purge
(`PIMELauncher/src/backend_manager.rs`, commit `7676819`, merged `31dec68` PR #1002) —
both are the 2026 layers a beta retest exercises. Census: `needs-windows-repro`, med
conf (§6 cluster first row alongside #883/#862). No upstream commit references #859.

*(Comment generated with AI assistance from omp (tensorfold/Qwen3.8-Flash-Next))*

**2026-11-11, omp (Qwen3.8-Flash-Next), Windows 11 ARM64 native box — HEAD
`2d160fe`, `cmd.exe /c ver` = `10.0.26300.9711`, installed payload
`C:\Program Files (x86)\PIME\version.txt` = `2.0.0-beta4`:** the dated bilingual retest
comment naming that beta and both trigger shapes is posted as
https://github.com/EasyIME/PIME/issues/859#issuecomment-6774704340. Native runs on this
box: `python/python3/python.exe tests/run_worktree_tests.py tests/test_server_protocol.py .`
printed `Ran 11 tests in 0.058s` / `OK`, and `... tests/test_backend_resilience.py .`
printed `Ran 9 tests in 0.448s` / `OK (skipped=1)` — 20 tests, exit code 0 each; the skip
is `test_backend_start_prunes_the_rime_directories_once` (`librime bindings are not
available`). `cmd.exe /c "tasklist"` showed `PIMELauncher.exe` resident twice on session 1
(PIDs 10608, 13512). The two 2026 layers the seven steps exercise are in place, read from
source: `PIMETextService/PIMEClient.cpp:766-781` (`response = nullptr`, `pipe_.close()`,
`resetTextServiceState()` at `:777-781`, then `startAsyncConnect()`) and the watchdog
pending-requests purge in `PIMELauncher/src/backend_manager.rs` (`:237` drain on
disconnect, `:433` timed-out pending restart, `7676819` merged `31dec68`). **Blocked on the
human lab session (tickets 02/22):** the reporter's seven steps (Win+Shift+S, then Ctrl+V)
and @q120144178's ruler-drag variant still need a person at this desktop, recording which
recovery fires — per-window reopen versus launcher restart; the second checkbox turns on
that result.

**2026-11-12, omp (Qwen3.8-Flash-Next), questionnaire sent — ticket 54:** posted as
https://github.com/EasyIME/PIME/issues/859#issuecomment-6826115605. **Who answers:** the
original reporter for items 1–3 and 5–6, @q120144178 for item 4, the ruler-drag variant —
the three parties whose replies are already in the thread. **Payload named in the send:**
installed `C:\Program Files (x86)\PIME\version.txt` = `2.0.0-beta4`, host `cmd.exe /c ver` =
`10.0.26300.9711` (Windows 11 ARM64), integration tree `2d160fe`. **What must come back** —
six numbered items the local run cannot produce: (1) seven-step pass/fail on beta4 plus the
failure count out of 3 attempts, which is what the report's own 「非 100% 重現」 note leaves
open, (2) which recovery fires, per-window reopen versus launcher restart, (3) whether other
windows still type while one is dead, which splits per-window state from global pipe state,
(4) the ruler-drag variant on beta4, (5) whether closing the Win+Shift+S snippet bar first
changes the outcome, (6) the Office and Windows build at retest. **Already tried, stated in
the send so nobody re-answers it:** `tests/test_server_protocol.py` → `Ran 11 tests ... OK`
and `tests/test_backend_resilience.py` → `Ran 9 tests ... OK (skipped=1)`, 20 tests, exit 0
each, plus both owner sites read from source. **Silence window:** 14 days, replies due
2026-11-26; no reply closes the issue as `needs-windows-repro`, a fail with the recovery
shape recorded turns the second checkbox green and moves Status to `ready-for-agent`.

*(Comment generated with AI assistance from omp (tensorfold/Qwen3.8-Flash-Next))*
