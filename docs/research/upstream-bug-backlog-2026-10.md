# Upstream bug backlog — full inventory (2026-10)

Companion to [upstream-issue-triage.md](upstream-issue-triage.md): that note answers
"what is worth doing *now*" over the recent window; this one is the full census of every
open `bug`-labeled issue in `EasyIME/PIME` with an age structure and a per-issue status
verdict. Reference tree: `upstream/master` = `3697f88` (tip 2026-10-26, "Merge pull request
#999"), fetched 2026-10-29/30. Upstream is alive: 190 commits in 2026 to date, last
`ottokang` commit 2026-10-26 (commands for these figures in §8).

Snapshot: 345 open issues, of which **239 carry the `bug` label** (the census set). All
numbers below are from `gh api` enumerations taken 2026-10-29 and read-only `git` against
`upstream/master`; classification was produced by 10 parallel agents over the full corpus
(issue bodies + all 508 comment threads, fetched locally) and spot-verified by hand (see §8).

Execution order for this backlog is tracked as 64 tickets under
`.scratch/upstream-bug-backlog/issues/` (dependency-numbered; blockers first).

## TL;DR

- **The backlog is archaeology, not a queue.** 59% (140/239) predate 2020. 143/239 have had
  no comment since before 2021; 78 of the 140 pre-2020 issues got their last comment in the
  month they were filed. `updated_at` is useless here — PCMan's 2026-10-17/18 mass re-triage
  touched almost every issue with labels only (see triage doc §1.3).
- **Zero of the 239 are referenced by any upstream commit** (`git log` sweep, 2234 lines;
  the only hit, `#18`, is a 2013 commit predating the 2016 issue — false positive). So
  nothing in this set has a "fixed but forgot to close" commit trail; each close-out call
  below rests on source reading instead.
- **The genuinely actionable core is 20 issues**, and 11 of them sit in one file:
  `python/cinbase/__init__.py` (candidate-key handling). See §3.
- **112 are the close-out pile** — 90 closable with an evidence comment (19 likely-fixed,
  27 invalid, 11 user-config, 25 unreproducible-stale, 8 dead-architecture) and 22 too
  thin to judge without a reproduction — **16 belong to libchewing**, and **91 can only
  move on a live Windows desktop** (the 103-issue `needs-windows` join minus the 12 that
  already carry a verdict). §8 binds every bucket to one jq derivation.
- Two pre-2020 bugs are verifiably **still live and still reported in 2026**: #520 (大易三碼
  `tf8` 缺「續」— confirmed missing from `dayi3.json` chardefs today, §4.3) and #557
  (ARM64 — answered 2026-10-17 with beta3, awaiting reporter, §6).

## 1. Census and age structure

Filed-year distribution of the 239 (`gh api search/issues`), with true activity measured as
**last comment date** (repo-wide comments endpoint, 508 in scope):

| filed | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| issues | 21 | 65 | 26 | 28 | 17 | 8 | 27 | 17 | 23 | 3 | 4 |
| no comment after 2020 | 20 | 61 | 24 | 23 | 15 | 0 | 0 | 0 | 0 | 0 | 0 |

- 143/239 (60%) have no comment after 2020-12-31.
- 13 issues had comments in 2026: #520, #557, #689, #691, #748, #789, #802, #836, #839,
  #869, #883, #895, #942 — that is where the project currently actually talks.
- Label crossups inside the bug set: `chewing` 63, `cinbase` 51, `rime` 17,
  `unable to reproduce` 15, `upstream` 8, `wontfix` 2, `help wanted` 1.

Component attribution (agent-judged, from title/body/comments): `tsf-cpp` 71,
`python-cinbase` 48, `libchewing` 36, `python-other` 29, `python-rime` 14,
`launcher-legacy` 10, `installer` 8, `other`/`unknown` 16, `config-data` 5,
`launcher-rust` 1, `docs` 1. The `tsf-cpp` count is inflated by symptom reports whose root
could be anywhere below the DLL; only its code-verified entries are load-bearing.

## 2. Status verdicts (239, mutually exclusive)

| status | n | meaning |
|---|---|---|
| needs-windows-repro | 91 | plausible desktop symptom; cannot be proven or disproven from source |
| invalid-by-design | 26 | expected behavior, or mislabeled feature request |
| stale-unreproducible | 25 | `unable to reproduce` label or dead retest request (§5) |
| unclear | 22 | corpus too thin to judge (single-sentence reports, screenshots only) |
| still-present-code | 21 | defect visibly present on `upstream/master`, cited file:line |
| likely-fixed | 19 | current master addresses it; retested on the installed 2.0.0-beta4 payload 2026-11-12 — 14 close requests posted, 5 asked for a human session; at the 2026-11-27 re-read `PCMan` had closed 14 and 5 threads stay open: #199 #478 #719 #725 #802 (§4.1/§4.2) |
| libchewing-upstream | 14 | root cause in the library, still reading the same at the 0.12.0 pin (§7) |
| fixed-by-pin-0.12 | 2 | answered by the pin bump (`05ae6bcb`): #760, #715 (§7) |
| user-config | 11 | reporter's environment/config, not a PIME defect |
| obsolete-pre2 | 8 | targets deleted architecture (legacy C++ launcher, libIME-era callbacks) (§5) |

`act` (what should happen): close-out 94, needs-windows 103, **fixable-here 20**,
upstream-lib 14, dead 8.

Status × filed-year, selected (full matrix in `.scratch/upstream-bugs/joined.json`, the
`"\(.y)|\(.status)"` jq pass in §8): pre-2020 skews heavily to needs-windows-repro
(53/140) and stale/unclear (27/140 — 14 stale + 13 unclear); 2022–2024 skews to
needs-windows-repro as well (26/67); the fixable-here 20 span 2017–2024.

## 3. The 20 that can be patched from source today

Verified against `upstream/master` (agent citations; the marked ★ lines were re-checked by
hand). Four families, in descending patch coherence:

**3.1 cinbase candidate-key handling — 11 issues, one file (`python/cinbase/__init__.py`).**
The selection machinery hardcodes assumptions that each issue independently contradicts:

| # | (yr) | defect | locus |
|---|---|---|---|
| 463, 539 | (18, 19) | 選字鍵固定 `1234567890`，無 0 起編選項 | ★`:76` `candselKeys="1234567890"`, `:481-484` resets |
| 525 | (19) | 前導 `` ` `` 與大易快鍵「巷」衝突 | ★`:410` intercepts `` ` `` in Chinese mode, `:506` |
| 665 | (21) | 空白換頁與空白選字互斥（倉頡萬用字元） | `:1954`, `:1981` single `switchPageWithSpace` flag |
| 683 | (22) | 多鍵同按丟 keyup，`capsStates` 永久滯留 | only assigned `:196`, `:2559`; no per-keyup refresh |
| 710 | (22) | 行列30 需 Shift+數字才能選字 | ★`:2104` selKey branch gated on `isKeyDown(VK_SHIFT)` |
| 730 | (22) | NumLock 亮時 NumPad 數字無法選字 | ★`:367-370` NumLock-on pass-through before selection |
| 826 | (24) | Hold-Ctrl 標點吞掉 Ctrl 快捷鍵，無開關 | `:345`, `:1011` capture gated only on langMode |
| 438 | (17) | 「直接顯示候選清單」與翻頁挑選互斥 | `:1244`, `:1382`, `:1691`, `:1751` directShowCand |
| 394 | (17) | PuTTY 內 Shift 無法切中英 | `:2292-2304` toggle only in `filterKeyUp` |
| 639 | (21) | 「正在載入輸入法碼表」訊息亂竄 | `:436` |

One design question — *make selKeys/lead-key/paging behavior per-IME configurable* — closes
or shrinks most of this family at once. It is the single highest-leverage target in the
whole backlog, and it shares the file with #355 (loader rewrite claimed by PR #1004; triage
doc §4.3 — coordinate, do not collide).

**3.2 User-phrase editor debug prints — 3 issues, one root.**
`python/input_methods/chewing/config_tool.py:147` `print(chewing_ctx, ret)` and `:165`
`print("add", added, "remove", removed)` (★both re-checked; comment `# 0: error, 1: success,
default to success` follows). Printing non-BMP/non-console chars throws, aborting the delete
loop while the default reports success. Closes **#393** (2017, second-delete silently fails),
**#417** (2017, 罕用字刪除失敗恆稱成功), **#456** (2017, 詞庫刪不掉 POST 500).

**3.3 Data tables — 2 issues.**
**#520** (2019): ★`python/cinbase/json/dayi3.json` has `"tf8": ["績","纈"]`; 「續」 exists only
under `t8` — exactly the 2019 report, still true in the runtime table. Fix = repair
`cin/dayi3.cin` + regenerate `json/`, then audit the table as the reporter asked.
**#390** (2017): `cin/checj.cin:29487` maps `qnsm`→㤘 (忄部) where 扌部 is correct.

**3.4 python-rime — 3 issues.**
**#481** (2018): ★`python/input_methods/rime/ime.json` `"locale": "zh-Hans-CN"` — the rime
profile registers only under Simplified Chinese; a one-field fix.
**#403** (2017): `app_options` unhandled anywhere (`git grep` hits only a commented example
in `rime/data/PIME.yaml:6`).
**#445** (2017): `python/server.py:34-36` opens an unbounded append-only log; userdb growth
unpruned (950k-file report).

**3.5 One-off.** **#582** (2020): candidate font hardcoded 細明體 at
`chewing/chewing_ime.py:144` and `cinbase/__init__.py:3152`; no config path.

## 4. Close-out pile (112: 90 closable, 22 needing a reproduction)

**Status (2026-11-12, ticket 01 / tracker 53).** The 13 records ticket 01 owns — the 5
adjudicated fixes (#832, #942, #973, #203, #104) plus the 8 obsolete-pre2 of §4.3 — each
carry an evidence comment naming the fixing PR/commit or the rewrite that retired the
component; `#973` is the only one closed (`b0257c6`, PR #988), the other 12 still sit open
because `asdf80730` lacks close rights, so each also carries a one-line maintainer close
request. Of the 5, only `#203` and `#942` are §4 records (both in §4.1); `#832`, `#973` and
`#104` come from `upstream-issue-triage.md`'s "Left: close-out only" line, not from this
section. Per-issue comment ids and dispositions: ticket
`.scratch/upstream-bug-backlog/issues/53-close-adjudicated-with-evidence.md`.

### 4.1 Already answered by current master — close after a retest cycle (19, likely-fixed)

| group | issues | basis on master |
|---|---|---|
| backend-death / kill-python family | #131, #291, #292, #365, #375 | Rust launcher watchdog restarts hung backends, `PIMELauncher/src/backend_manager.rs:225-228,406-431` — all reports predate the 2026-04 rewrite; retest on beta3 then close |
| UILess games | #185, #199 | ★`isUiLess` exposed at `PIMETextService/PIMEClient.cpp:705`; cinbase honors it (`cinbase/__init__.py:435,512`) |
| installer/locale | #203, #506 | `installer.nsi:201-207` PendingFileRename check (triage §4.4); `en_US/ieprotectedpage.ini` gone |
| chewing features | #478, #725, #719, #789, #802 | export/import `config_tool.py:185-228`; autoLearn toggle `chewing_config.py:47`; config.json fix `eca76915`; paging fix PR #809 (`2efd45e`) |
| misc | #483, #557, #689, #691, #942 | simplex `io` now contains 次; ARM64 in beta3 (awaiting reporter); embedded-Python `_pth` isolation; tornado pin; AsyncConnector (triage §2.2) — #942 closed out 2026-11-11 with `e0ddf2f` (PR #978), `007dc46` (PR #979) and `31dec68`/`7676819` (PR #1002); native run `tests/test_server_protocol.py` → `Ran 11 tests` / `OK` |

**Outcomes (2026-11-12, ticket 52).** All 19 got a dated retest comment against the
payload installed on this Windows box (`version.txt` and
`C:\Program Files (x86)\PIME\version.txt` both read `2.0.0-beta4`) at code SHA
`827c8c9` (integration ref `local/stroke-parked`). Every body names the payload
version, the tested SHA, and the observed line it quotes, and ends with the
AI-declaration footer. **14 carry a maintainer-facing close request; 5 kept the label and asked for a human session**
— #131/#291/#292/#185 (the watchdog family) and #802 (interactive-only; the headless probe
never reached a candidate window). At the 2026-11-27 re-read the four watchdog rows are
**closed by `PCMan` on 2026-11-15**, so #802 is the only one of the five still awaiting a
human session. The two conditions that were missing are concrete, not vague:
the watchdog rows were untestable against *this* install because a **standard** install
copies only the `chewing` section — `installer/installer.nsi:246-247` define the STD/FULL
install types, `chewing` is `SectionIn 1 2` (line 275) and the other thirteen python service
sections are `SectionIn 2`, FULL only — so `python\input_methods\` there holds `__init__.py`,
`__pycache__` and `chewing\`, with `keycodes.py`, `server.py`, `serviceManager.py`,
`textService.py` and the `libchewing`, `opencc`, `python3` packages one level up in `python\`.
The tree's `python/input_methods/` holds the 15 `ime.json` services (`chearray chebihua
checj chedayi cheeng cheez cheliu chepinyin chephonetic chesimplex chewing braille_chewing
meow rime rime-cn`), `cinbase`/`keybridge`/`rimebase` being siblings at `python/`; `meow` is
the one service with no NSIS section, so neither install type copies it. A FULL-type install
(or a run from the repo tree, where
`python/python3/python.exe -m unittest discover -s tests -p "test_rime_app_options.py"` ->
`Ran 12 tests` / `OK`) settles those four. #802 still needs a signed-in session: the
headless probe never reached a candidate window.

| # | verdict | comment id | observed line |
|---|---|---|---|
| 131 | label kept, no close | 6828005080 | `OBS: RESULT launcher respawned the backend automatically: 8056 -> 9544` |
| 185 | label kept, no close | 6828005592 | `OBS: payload python/server.py:82 -> self.isUiLess = msg["isUiLess"]` |
| 199 | close request | 6828006153 | `OBS: v2.0.0-beta4 PIMETextService/PIMEClient.cpp:705 -> initReq["isUiLess"] = textService_->isUiLess();` |
| 203 | close request | 6828006706 | `OBS: installer/installer.nsi:213 -> !insertmacro CheckPendingFileRename "$INSTDIR" $R0` |
| 291 | label kept, no close | 6828007133 | `OBS: RESULT launcher respawned the backend automatically: 8056 -> 9544` |
| 292 | label kept, no close | 6828007640 | `OBS: RESULT launcher respawned the backend automatically: 8056 -> 9544` |
| 365 | close request | 6828008130 | `OBS: RESULT launcher respawned the backend automatically: 8056 -> 9544` |
| 375 | close request | 6828008641 | `OBS: RESULT launcher respawned the backend automatically: 8056 -> 9544` |
| 478 | close request | 6828009128 | `OBS: GET /user_phrase_file          -> HTTP 200 (20480 bytes)` |
| 483 | close request | 6828009629 | `OBS: 次 present in payload simplex io = True` |
| 506 | close request | 6828010150 | `OBS: ieprotectedpage.ini in beta4 tree = 0` |
| 557 | close request | 6828010722 | `OBS: arm64\PIMETextService_arm64.dll -> ARM64 0xaa64` |
| 689 | close request | 6828011240 | `OBS: anaconda entries in sys.path = []` |
| 691 | close request | 6828011894 | `OBS: GET /version.txt               -> HTTP 200 (11 bytes)` |
| 719 | close request | 6828012392 | `OBS: config.json parses as JSON, keys = 30` |
| 725 | close request | 6828012887 | `OBS: config.json parses as JSON, keys = 30` |
| 789 | close request | 6828013431 | `OBS: config.json parses as JSON, keys = 30` |
| 802 | label kept, no close | 6828013864 | `OBS: RESULT space while candidates shown moved the selection = False` |
| 942 | close request | 6828014363 | `OBS: WaitNamedPipe 3x3000ms loop present = 0 hit(s)` |

Comment ids re-read from `repos/EasyIME/PIME/issues/<n>/comments` after posting: 19/19
present, one per issue, each body carrying the footer as its last line. The bodies
are generated by `.scratch/upstream-bug-backlog/i52/post_retest_comments.py`, so the
per-issue wording is auditable. The joined data records the same verdicts: 14 rows
keep `act: close-out`, and #802 moves to `act: needs-windows` (§8's partition).

**Closed by the maintainer (re-read 2026-11-27).** Of the 19, PCMan closed 14 — #131
#291 #292 #365 #375 #185 #203 #506 #557 #942 #483 on 2026-11-15, and #689 #691 #789 on
2026-11-21 — each with his own closing comment, all before the stated 2026-11-26 expiry.
Still open: #199 #478 #719 #725 #802, whose last comment is ours.
The four close-requests were re-pinged 2026-11-27 (comment ids 7198802465, 7198802948,
7198803400, 7198803925); #763 of §4.3 carries 7198804611, and #862's questionnaire-expiry
note is 7198805321. Two attribution notes from the same re-read: the Word-ruler rows
(#748 #883) are covered by the merged PR 1048 (`41633702`, `PIMETextService/PIMEClient.cpp`:
when `connector_->connect(...)` returns false, reset `connector_` and set `state_` to
`Disconnected`, so the next `ensureConnected()` re-drives) plus the libIME2 bump in PR 1047
(`eef8683c`) — not by our PR 1042, which closed unmerged. Bounded, and the two readings
differ: as read at the `origin/master` ref, `PIMETextService/PIMEClient.cpp:406-414` keeps the
narrow guard (`state_ == State::Disconnected && isActivated_`), while those same lines in this
working tree hold the widened `|| connector_ == nullptr` form from the unmerged 1042, so the
number alone does not identify which text is meant.

**Re-read 2026-11-29 after `git fetch`.** `upstream/master` is still `1911328a`
(= `v2.0.0-beta6`, the newest tag; no `v2.0.0` yet) and nothing merged after PR 1052
(2026-11-21T10:46:33Z), so every §4.1 verdict above still reads the same against master.
The five still-open threads stay open with our comment as the last one — four of them carry
the close-request ping (#199 #478 #719 #725) while #802 kept its label, and the fifth ping,
#763, belongs to §4.3. The #640 reopen is still unapplied (403). Queue and freeze state
lives in the `Sync state, 2026-11-29` block of
`.scratch/maintainer-plan-2026-11-13/spec.md`.

**Re-read 2026-12-06 after `git fetch`.** `upstream/master` is `cb496f0c`: one commit after
the `v2.0.0-beta6` tag, `fix(PIMETextService): support Per-Monitor High DPI font scaling
(#960) (#962)`, merged 2026-11-29T03:25:19Z with the issue closed at 03:25:21Z. It is the
only change since `1911328a`, so every §4.1 verdict above still stands: the new commit
touches only `PIMETextService/PIMETextService.{cpp,h}`, which no §4.1 row cites. Still no
`v2.0.0` tag (`git tag --sort=-creatordate` tops out at `v2.0.0-beta6`), so the 2026-11-13
freeze on new features keeps holding. Current queue state lives in the
`Sync state, 2026-12-06` block of that same spec.

### 4.2 Already-fixed suspects needing a Windows retest before closing (5 — a subset of §4.1's 19, not an addition; 1 still open)
#131/#291/#292/#185 are counted above; their 2026-11-12 verdict leaned on the Rust rewrite's
watchdog and each needed one human beta3 session, but `PCMan` closed all four on
2026-11-15, so only #802 still awaits a session: the fix is in the tree
(`chewing_ime.py:493`, PR #809 / `2efd45e`), but the candidate-window flip is
interactive-only and the headless probe never raised `showCandidates`, so the flip itself
is untested. In the join these five carry `act: needs-windows`; §4.1's other 14 carry
`act: close-out`.

### 4.3 Dead architecture — close with a comment (8, obsolete-pre2)
#168, #37 (libIME-era callback/compose paths replaced by RPC dispatch,
`PIMEClient.cpp:521-638`); #374, #451, #489, #538, #540 (legacy C++ PIMELauncher — master's
`PIMELauncher/` is Rust-only, `src/*.rs` + `Cargo.toml`); #763 (tray/`WM_TASKBARCREATED`
code no longer exists post-rewrite). All describe killing/restarting the pre-2026 launcher.

### 4.4 Invalid (27) and user-config (11)
Invalid: #389, #388, #378, #336, #421, #397, #477, #465, #517, #509, #499, #543, #542,
#529, #527, #671, #607, #599, #588, #742, #741, #727, #716, #895 (→ gcantonese, triage
§4.1), #830, #829, #373 (mislabeled feature requests — #373 asks for UZIM-style reverse
lookup in chewing; `imeReverseLookup` exists only in cinbase,
`python/cinbase/__init__.py:118,1767`). User-config: #391, #428, #407, #435, #547,
#530, #817, #814, #762, #759, #753.

### 4.5 Stale unreproducible (25)
The 15 `unable to reproduce`-labeled issues (#12, #18, #36, #46, #55, #235, #610, #640,
#641, #696, #717, #731, #748, #752, #793) plus 10 with dead retest threads (#359, #317,
#475, #493, #491, #556, #552, #534, #883, #836 — 23 of these carry `act: close-out`,
#883/#836 carry `act: needs-windows`). House pattern (triage §3.3): bilingual
retest request against the current beta, close if silent.

**Outcomes (2026-11-12, ticket 51):** all 25 got a bilingual retest request on
2026-11-12, against the payload installed on the test box (`version.txt` and
`C:\Program Files (x86)\PIME\version.txt` both read `2.0.0-beta4`) at code SHA
`fd0333f`. Each comment restates the reporter's own steps, asks for the six
fields the new bug-report template requires (version, Windows build, input
method, application, expected vs actual, logs), and states the silence window:
**14 days, expiring 2026-11-26 — a silent issue is closed as "unable to
reproduce" on that rule.** No issue is closed yet: the window is still open, so
the close-out is a dated follow-up, not a same-day action.

| # | comment id | # | comment id | # | comment id | # | comment id | # | comment id |
|---|---|---|---|---|---|---|---|---|---|
| 12 | 6826100120 | 18 | 6826100588 | 36 | 6826101079 | 46 | 6826101586 | 55 | 6826102023 |
| 235 | 6826102482 | 610 | 6826102999 | 640 | 6826103549 | 641 | 6826104094 | 696 | 6826104574 |
| 717 | 6826105200 | 731 | 6826105724 | 748 | 6826106339 | 752 | 6826106892 | 793 | 6826107487 |
| 359 | 6826108104 | 317 | 6826108794 | 475 | 6826109316 | 493 | 6826109941 | 491 | 6826110477 |
| 556 | 6826111017 | 552 | 6826111555 | 534 | 6826112115 | 883 | 6826112729 | 836 | 6826113240 |

Comment ids verified by re-reading `repos/EasyIME/PIME/issues/<n>/comments` for
all 25 threads and matching the returned ids against the posted list (25/25
identical, none missing). The bodies are generated by
`.scratch/upstream-bug-backlog/retest-51/make_comments.py` from
`steps.json`, so the reporter-step restatement is auditable per issue.

**Closed by the maintainer (re-read 2026-11-27).** All 25 are closed, every one by
`PCMan`, none by the 14-day rule: 18 closed 2026-11-15 (#12 #18 #36 #46 #55 #235 #610
#640 #641 #717 #359 #317 #475 #493 #491 #556 #552 #534) and 7 closed 2026-11-21 (#696
#731 #748 #752 #793 #836 #883). The closing text is one of three
shapes: 「此 issue 歷史較久…beta5」, 「感謝回報！此問題距離回報時間已久…beta5」, and the
beta6 「已修復」 note citing PR 1047, 1048, 1000, 1049, 988, 1014, 1022, 1043. #717 closes
on the OS floor (Win7 out of support, `INV-01`), #491 as a user-contributed tip.
Only **#640 drew a reply**: @Hthrh answered 2026-11-16, -17 and -23, the last one after
the 11-15 close, so the answer sits outside the closed thread; our reading of it is in
comment 7198770682 and the earlier pass in 7198619563 / 7198625624. The reopen request in
7198625624 is still unapplied: `asdf80730` gets `403` from `PATCH` on this fork, so the
maintainer has to flip the state.

**Beta6 local run (2026-11-27; root-caused 2026-12-03).** After the 2.0.0-beta6 install,
the rime seam checks in from the repo tree (`Ran 12 tests` / `OK`), while the desktop
harness `.scratch/desktop-859.ps1` answers `CLIENT_ROWS=0`, `CHECK_BLOCK=FAIL`,
`CHECK_PIME=FAIL`, `VERDICT=FAIL` (re-verified 2026-12-03 against payload `2.0.0-beta6`).
Root cause (harness-side, not a product regression and not the trimmed `input_methods`
payload): (1) the script launches `%USERPROFILE%\pime-root\PIMELauncher.exe` (built
2026-11-22), which maps all 15 Python GUIDs but is not the `omp/t01-launcher-summary`
diagnostic build, so `/quit` logs `Quit event received. Terminating worker and watchdog...`
with no `PIME Launcher Summary` block (`NO BLOCK`); (2) in this session `$ws.SendKeys('^+')`
does not switch Notepad onto PIME, so zero clients connect to `\\.\pipe\asdf8\PIME\Launcher`.

**Payload set, both install types (2026-12-06, ticket 62).** The two readings of
`python\input_methods\` are the STD and FULL install types declared at
`installer/installer.nsi:245-246`. The STD listing is **measured live** on this box
(2026-12-06, elevated); the FULL listing is **derived from the section list of that
script**, because the NSIS 3.08 command line takes only `/S`, `/NCRC` and `/D=` (Chapter
3.2.1) — there is no InstType switch, so a silent run always takes the first install type
(STD) and FULL is only reachable through the interactive Choose Components page. An
unprivileged stub aborts with rc 5 (存取被拒) first, since `installer.nsi:62` is
`RequestExecutionLevel admin`.

A **standard** install copies the three `SectionIn 1 2` sections only — `SecMain`,
`logging`, `chewing` — so `python\input_methods\` holds `__init__.py`, `__pycache__` and
`chewing\`, which is what the installed beta4 and beta6 payloads show and what the live
run reproduced. `python\` beside them also holds `rimebase`, `keybridge`, `libchewing`,
`opencc` and `python3`, which come from the `Register` section's
`File /r /x "__pycache__" /x "input_methods" /x "cinbase" ..\python\*.*` at
`installer.nsi:459-460` (`Register` is `SectionIn 1 2`, so both types get them);
`cinbase\` and `node\` stay absent under STD because `$INST_CINBASE` and `$INST_NODE`
are set only by `SectionIn 2` sections (`:465`, `:479`). A **FULL** install
adds the twelve `SectionIn 2` python sections (`installer.nsi:289 297 315 323 331 339 347
355 363 372 380 390`), so thirteen python sections in all produce fourteen `ime.json`
service directories — `chewing checj cheliu chearray chedayi chepinyin chesimplex
chephonetic cheez chebihua cheeng braille_chewing rime rime-cn` — because the single
`rime` section writes both `input_methods\rime` and `input_methods\rime-cn` (plus
`python\rimebase` beside them). The four `SectionIn 2` node sections land in
`node\input_methods\`. In the wizard `cheliu` needs its `liu-uni.tab` picked in the
`nsDialogs::SelectFileDialog` of `:300`, because the `cheliu` copy sits inside the
`${If} ${FileExists} "$LIU_UNI_TAB_FILE"` guard at `:301-310`: fourteen directories with
the tab file, thirteen without (a hypothetical silent FULL would be the thirteen, since
silent mode suppresses both the `MessageBox` and the dialog).

The tree holds fifteen services; `meow` is the one with no section at all (no `meow`
string anywhere in `installer.nsi`), so it is shipped by neither install type — that is
the whole drift, and it is why a `meow` verdict has to be taken from the repo tree rather
than a payload. Of the §4.5 rows whose earlier reading leaned on that gap, **#475**
(`bug`, `rime`, component `python-rime`) needs no install at all: `gh issue view 475`
answers `CLOSED`, `updatedAt` `2026-11-15T07:03:05Z`, so the thread is settled by the
maintainer close, and the rime/rime-cn presence behind its `stale-unreproducible` /
`act: close-out` classification is the tree reading this file already accepts for the
watchdog rows (a `python/python3/python.exe -m unittest discover -s tests -p
"test_rime_app_options.py"` run, `Ran 12 tests` / `OK`). The `joined.json` row keeps its
sweep classification unchanged.

Reconciliation for the whole close-out pile: 49 issues moved to closed off our
2026-11-12 comments — the 25 above, the 14 §4.1 likely-fixed, the 3 adjudicated
(832, 973, 104) and the 7 §4.3 dead-architecture records (37, 168, 374, 451, 489,
538, 540). By closing-comment shape that is 29 obsolete-old-version (22 + the 7
dead-arch), 10 fixed-in-beta6, 6 single-fix citations, 1 OS-floor, 3 other
(491, 973, 640). The remaining open set from these sections is 199, 478, 719, 725,
763, 802, 862.

### 4.6 Unclear (22)
#269, #115, #432, #419, #416, #396, #467, #455, #513, #508, #487, #480, #479, #658, #598,
#583, #577, #740, #721, #780, #843, #819 — one-sentence or screenshot-only reports. Nothing
to patch; they need a reproduction, not a fix (triage §4.6 says the same about its
subset; 17 carry `act: close-out`, #419/#416/#721/#780/#843 carry `act: needs-windows`).

## 5. Longevity outliers

Pre-2020 issues that still have a pulse (last comment ≥ 2024):

| # | filed | last activity | state |
|---|---|---|---|
| #520 | 2019-03 | 2026-02 (off-topic; defect confirmed live, §3.3) | **the oldest verifiably real bug in the tree** |
| #557 | 2019-11 | 2026-11-12 (retest comment, ticket 52; ARM64 native in beta3) | close request posted 2026-11-12 (§4.1) |
| #131 | 2016-07 | 2026-11-12 (retest comment, ticket 52; 40 comments, Win7→Win11) | watchdog respawn confirmed; label kept for a human session (§4.2) |
| #375 | 2017-05 | 2026-11-12 (retest comment, ticket 52) | same family; close request posted (§4.1) |
| #463 | 2018-01 | 2024-02 | 嘸蝦米選字鍵 0-起編 — fixable §3.1 |
| #509 | 2019-01 | 2024-10 | invalid-by-design (chewing punctuation behavior) |
| #539 | 2019-06 | 2024-02 | fixable §3.1 |

## 6. Windows-only mountain (91 + 12 needs-windows retest)

Clusters, for whoever gets a lab machine: Word/Office input death and ruler-drag crashes
(#770, #772, #778, #862, #859, #850, #841, #840 … — #836 and #883 sit in this pile but
carry their stale-retest verdict in §4.5); fullscreen-game/UILess (#185 and friends —
verdicts in §4.1/§4.2); Line/gvim/PuTTY per-app key-routing (#422; #396's verdict is
§4.6, and #394 was adjudicated fixable in §3.1, so it belongs to the ticket queue, not
the lab). The pure `needs-windows-repro` members beyond those cannot be adjudicated from
this checkout — same stance as triage §4.1.

**Hardware pass 2026-11-13** (installed payload `2.0.0-beta4`, box Windows 11
`10.0.26300.9711`, tree `77a5e89`; session log in
`.scratch/upstream-bug-backlog/issues/50-windows-lab-observations.md`). Three desktop-only
observations landed: #960 per-monitor DPI — one output, `GetDpiForWindow` = 168 on the
host and on every `WindowFromPoint` hit over it against `GetDpiForMonitor` = 96 for the
DPI-unaware probe, PR #962 head `4b3807f` named; #481 中州韻 resolved to LANGID `0x0404`
through the registration path's own `LocaleNameToLCID`, both twins on `zh-Hant-TW`/`zh-TW`
(#1021); #393/#417/#456 answered `{"result": 1}` for the add and the delete of the
rare-character row and `{"result": 0}` for a 0-row delete on the real dialog path (#1022),
with no console print of phrase data left. Comment ids `6831953444`, `6831953865`,
`6831954312`. The counts in this section's title do not move with them: those five records
are `fixable-here` or outside the `label:bug` set (#960), so `needs-windows` stays 103 =
91 `needs-windows-repro` + 5 likely-fixed + 2 stale + 5 unclear as §8 derives it, and the
Word/Office, fullscreen-game and per-app key-routing clusters still have no hardware
verdict.

## 7. libchewing block (16)

#117, #157, #361, #363, #411, #549, #585, #682, #685, #715, #736, #760, #768, #858, #869
and the librime sibling #765 (16 records). Root cause sat in the submodule pinned at 0.5.1
(2020-06-27, triage §4.4); the only PIME-side lever was moving the pin — tracked by #838.

**Swept 2026-11-12 against 0.12.0** (`05ae6bcb`, released 2026-04-06): one shared probe,
`.scratch/upstream-bug-backlog/sweep_libchewing_21.py`, answers each issue against both DLLs;
raw dump `sweep-21-raw.txt`; per-issue table in
`.scratch/upstream-bug-backlog/issues/21-libchewing-pin-bump-sweep.md`. Two moved:
#760 (`ㄇㄛ˙` now yields `麼`) and #715 (67 360 `userphrase_add` calls: 221.33 s on 0.5.1
against 10.28 s on 0.12.0, both enumerating 8 420 rows in ~0.15 s). #361's answer changed
without improving — easy symbols need the Shift state in 0.12, which `handle_Default` never
sets. The other 13 read the same on both pins, so they stay with the library's own tracker.
The 49 `chewing_*` symbols the python layers call exist on both pins; `chewing_ack` is new.


## 8. Method and limitations

- Enumeration: `gh api search/issues?q=repo:EasyIME/PIME+type:issue+state:open+label:bug`
  (3 pages, 239); full bodies via `repos/EasyIME/PIME/issues?labels=bug`; 2161 repo comments
  via `issues/comments?per_page=100 --paginate`, joined by `issue_url` (coverage: 508/508 of
  the census comment counts). Age/activity/git-reference stats are deterministic jq/grep.
- Partition of the 239 — the numbers §2/§4/§6/§7 quote:
  `jq -r '.[] | "\(.act)|\(.status)"' .scratch/upstream-bugs/joined.json | sort | uniq -c`
  gives needs-windows 103 (91 `needs-windows-repro`, 5 likely-fixed, 2 stale, 5 unclear),
  close-out 94 (26 invalid, 23 stale, 17 unclear, 14 likely-fixed, 11 user-config,
  2 `fixed-by-pin-0.12` — #715 and #760, §7, filed 2026-11-12,
  1 `still-present-code` — #373, a mislabeled feature request, filed at §4.4), dead 8,
  upstream-lib 14, fixable-here 20; 103+94+8+14+20 = 239.
  The same command with `"\(.y)|\(.status)"` gives the year matrix behind §2's skew
  line. Activity figures: the per-year "no comment after 2020" row and the
  78-of-140 last-comment-in-filed-month count join `full_all.json`'s
  `created_at[:7]` to `joined.json`'s `lc` on `number`. Upstream-activity claims:
  `git rev-list --count --since=2026-01-01 3697f88` → 190;
  `git log --author=ottokang --format=%ci -1 3697f88` → 2026-10-26;
  `gh api "search/issues?q=repo:EasyIME/PIME+type:issue+state:open" --jq .total_count` → 345.
- Classification: 10 parallel agents, slices of 20–26 issues, each embedded corpus
  self-contained (no network), every still-present/likely-fixed claim required to cite a
  `git show`/`git grep` on `upstream/master` run in-session.
- Spot-checked by hand this session and found accurate: cinbase `:76/:410/:481-484/:506`,
  `:345/:1011`, `:367-370/:2104`; `config_tool.py:147/:165`; `dayi3.cin` `tf8`/`t8`;
  `dayi3.json` `"tf8":["績","纈"]`; `rime/ime.json` locale; `PIMEClient.cpp:705` isUiLess.
- Confidence spread over the 239: high 45, med 90, **low 104** — low is concentrated in the
  pre-2020 needs-windows/unclear buckets, where no source-level verdict is possible. Treat
  §3–§4 as load-bearing and §6 as descriptive.
- Not covered: open non-`bug`-labeled defect reports (e.g. #960 DPI, #966-era installer, all
  covered by triage doc); issues closed before the snapshot; libIME2/libchewing submodule
  interiors (not greppable from the superproject).

## 9. Standing open sets (not closable from source)

The sets that stay open after §2's tallies, each with the reason it cannot be closed from
the tree alone, and the ticket that carries it.

| set | n | why it is not closable from source | ticket |
|---|---|---|---|
| §3 fixable-here | 20 | each of the 20 already has its own ticket with the upstream PR opened (06 #393 #417 #456, 07 #520, 08 and 23 #390, 09 #481, 10 #445, 11 #403, 12 #582, 13 #463 #539, 14 #525, 15 #665 #730 #710, 16 #683, 17 #826, 18 #438, 19 #639, 20 #394); the merge is upstream's step | 06–20, 23 |
| §4.1 threads still open | 5 | #199 #478 #719 #725 #802: the last comment on each is ours | 51 (done), 61 for #802 |
| — of which pinged as close-requests | 4 + 1 | the four carry the 2026-11-26/27 pings 7198802465, 7198802948, 7198803400, 7198803925; #763 of §4.3 carries 7198804611, so this five is not the same five as the line above | 58 |
| §4.3 dead architecture | 8 | pre-2026 launcher and libIME-era callbacks no longer exist to test; the 8 are the obsolete half of ticket 53's 13 | 53 |
| §4.6 unclear | 22 | a reproduction is the missing artifact; 5 carry `act: needs-windows` (#419 #416 #721 #780 #843) and go to the lab sweep, the other 17 close on the dated comment already posted, so they own no ticket of their own | 22 (the 5), 04 (the template that stops the thin reports) |
| §6 windows-only | 91 + 12 | desktop symptom needs a signed-in Windows session; the headless probe stops at the pipe | 22, 50, 60, 61 |
| §7 libchewing block | 16 | read the same at the 0.12.0 pin; 14 carry `libchewing-upstream` and 2 are answered by the pin bump | 45, 49 |
| closed-but-answered | 1 | #640's reporter answer postdates its 2026-11-15 close, so the thread is not self-describing | 63 (+ 59 for the fix) |
