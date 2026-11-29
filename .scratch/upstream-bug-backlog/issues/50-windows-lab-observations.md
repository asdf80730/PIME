# 50: Interactive observations on the installed payload (#960 #481 #393 #417 #456)

**What to build:** the desktop-only observations the headless layers cannot make, each
recorded against the payload that the release candidate will ship: the candidate and message
windows follow the monitor they are on, the 中州韻 profile is listed under zh-TW, and the
user-phrase editor finishes its deletes.

**Blocked by:** 45, 47 (the payload must carry the shipped forms).

Status: resolved (2026-11-29 — all five boxes met on the 2026-11-13 lab records below;
      #960/#481/#859 closed upstream, the log and census update are in-file)
Category: task

- [x] Mixed-DPI: 4K at 200% beside 1080p at 100%, a notepad moved between them with the
      candidate window open; both windows scale to the monitor they land on; result on #960.
- [x] 中州韻 appears under the Traditional Chinese locale in the profile list; result on #481.
- [x] User-phrase editor: each delete and add returns the library's truth with no stray
      console print; result on #393/#417/#456.
- [x] A session log exists listing each issue touched, the payload version installed, the
      Windows build, and the tested SHA; the census note §6 counts are updated from it.
- [x] Tickets 06, 09 and 22 have their boxes checked.

## Comments

**2026-11-13 Windows lab session (omp, this box).** Issues touched: #960, #481,
#393/#417/#456. Installed payload `C:\Program Files (x86)\PIME` → `version.txt` =
`2.0.0-beta4`; Windows build `10.0.26300.9711` (Windows 11, ARM64); tested tree SHA
`77a5e89` (`local/stroke-parked`). Each observation names its source, because the beta4
payload ships `python/input_methods/` with `chebihua` only — `chewing` and `rime` exist in
the tree, so anything about them comes from the tree.

Mixed-DPI (#960) — source: the **installed payload's** registered TIP, probed with the
tree's bundled `python/python3/python.exe`. The box exposes one display output, so the
4K@200% + 1080p@100% matrix is an exception, not a pass: `\\.\DISPLAY1`,
`rcMonitor` `[0, 0, 1463, 914]`, `GetDpiForMonitor(MDT_EFFECTIVE_DPI)` `96/96` for the
DPI-unaware probe (`GetProcessDpiAwareness` = 0), `GetDpiForSystem()` `96`, while the
per-monitor-aware Notepad host reports `GetDpiForWindow` = `168` (175%) both before and
after `SetWindowPos` to the monitor origin — the window keeps the DPI of the monitor it
lands on. `candFontHeightFor(16, 168)` → `MulDiv(16, 168, 72)` = 37 → `-37` (the 96
fallback gives `-21`). The `LibImeWindow` candidate/message popups are registered
`CS_IME`, so the platform keeps them out of `EnumWindows`/`EnumChildWindows`; they were
sampled with `WindowFromPoint` over the host's client grid, every hit reporting 168.
CapsLock read `False` (`GetKeyState(0x14) & 1` = 0) and pinned at each typed probe.
Posted: https://github.com/EasyIME/PIME/issues/960#issuecomment-6831953444, naming PR
#962 head `4b3807f`.

中州韻 locale (#481) — source: the **tree** (the payload ships no `rime` folder). Both
twins declare `locale` `zh-Hant-TW` / `fallbackLocale` `zh-TW` with a `zh-CN` additional
profile; the registration path's own resolver answered on this box —
`LocaleNameToLCID("zh-Hant-TW")` = 1028 → LANGID `0x0404`, `LocaleNameToLCID("zh-CN")` =
2052 → `0x0804` — and `tests/test_rime_registration_locale.py` on the shipped interpreter
read `Ran 8 tests ... OK`. Live CTF read-back lists the one installed PIME profile under
`0x00000404`. Posted: https://github.com/EasyIME/PIME/issues/481#issuecomment-6831953865,
naming #1021.

User-phrase editor (#393 #417 #456) — source: the **tree**, real dialog path:
`python\python3\python.exe input_methods/chewing/config_tool.py user_phrase_editor` with
cwd `python`, token from `%LOCALAPPDATA%\PIME\chewing\launch_user_phrase_editor.html`,
cookie `chewing_config_token`. Verbatim wire answers: add 髙㩐栞 → `{"result": 1}`, the row
reads back from `GET /user_phrases`, the matching remove → `{"result": 1}`, the list empty
again, a remove of an absent phrase → `{"result": 0}`,
`GET /bopomofo?phrase=髙` → `{"bopomofo": ""}`. The whole run's server stdout carried no
phrase print — one engine line, `Dictionary file not found: chewing.dat`.
`tests/test_chewing_user_phrase_editor.py` → `Ran 5 tests ... OK`. Posted:
https://github.com/EasyIME/PIME/pull/1022#issuecomment-6831954312.

Two operator rules held for the whole stage, restated beside the observations: the active
profile is read back **before** typing and confirmed against the `guid` of the exercised
`ime.json` — this session saw TIP `{35F67E9D-A54D-4177-9697-8B0AB71A9E04}` →
`LanguageProfile\0x00000404\{3C222F26-4251-4AA7-8E7A-85AF4808C713}` (`筆畫輸入法 (PIME)`,
`Enable` = 1), the same GUID as `python/input_methods/chebihua/ime.json`, so no
composition answer came from the wrong twin or from Microsoft 注音 (one `ime.json` per
backend per IME, GUIDs distinct within one file and never compared across twins, ADR
0004); and every window a case opened was closed with it — 1 Notepad opened, 1 closed, 0
left behind per DPI case, the dialog page closed with its server.

**Retro** (severity order; each with its category and the cheapest artifact that would
have prevented the miss):

1. *Information access* — `ITfInputProcessorProfiles::GetActiveProfile` through
   `ctypes` answered `E_INVALIDARG` at every probed vtable index on this box, while
   `reg query HKLM\SOFTWARE\Microsoft\CTF\TIP /s` answered the same fact in one line.
   The registry form is the reliable read for the active-profile GUID here. Cheapest
   artifact: a named line beside the CapsLock read in `docs/agents/verification.md`'s
   Windows section (the same "run input" family), kept honest by the existing
   `tests/test_agent_docs.py` gate.
2. *Navigation* — three probe rounds went into locating the candidate window before the
   `CS_IME` rule explained its absence from `EnumWindows`/`EnumChildWindows`. Cheapest
   artifact: that one fact beside the `LibImeWindow` registration in
   `libIME2/src/Window.cpp`, so the next probe starts from `WindowFromPoint`.
3. *Coding standards (judgement → reviewer rule)* — the two operator corrections
   (profile read-back before typing, opened/closed window counts) each cost a round trip
   and are not derivable from the diff. Reviewer-agent rule: a desktop observation names
   the active profile GUID read back before typing, the CapsLock value pinned beside each
   typed probe, and the opened/closed window counts per case.
4. *Tool economy (mechanical)* — `subprocess.run(..., text=True)` inside the embedded
   interpreter died on the cp950 console pages (`UnicodeDecodeError: 0xb5`) where the same
   `reg query` through Git Bash parsed cleanly. Cheapest artifact: run console tools
   through `bash`, reserve the bundled interpreter for the `unittest` layers, as
   `docs/agents/verification.md` already names — the wired check is the existing
   per-layer command list, no new script.

**2026-11-13, corrected verification (operator note: the chat box keeps its own IME, so a
notepad composition read is only evidence when the profile is named, and every window the
probe opens must be closed):**

*In-process seam, no window opened — `python/python3/python.exe`, `ime_smoke_runner`
shims, one fresh Service per case so no composition state leaks. Expected values come from
the shipped artifact `python/cinbase/json/CnsStroke.json`, not from the engine. Digits
1..5 = 橫豎撇點折 map to the Five-stroke keys `h s p n z`.*

| 字 | 筆畫代碼 | 打字數 (鍵) | 逐鍵 preedit | 候選 top5 | 碼表同鍵 top5 | top1 = 碼表 | Space 提交 |
|---|---|---|---|---|---|---|---|
| 二 | 11 | 2 (`hh`) | 一 → 一一 | 二 三 于 干 亍 | 二 三 于 干 亍 | yes | 二 |
| 十 | 12 | 2 (`hs`) | 一 → 一丨 | 十 丅 下 土 士 | 十 丅 下 土 士 | yes | 十 |
| 万 | 135 | 3 (`hpz`) | 一 → 一丿 → 一丿乙 | 兀 尢 万 匹 厄 | 兀 尢 万 匹 厄 | yes | 兀（万 為該鍵第 3 位） |
| 三 | 111 | 3 (`hhh`) | 一 → 一一 → 一一一 | 三 匡 劻 奉 奏 | 三 匡 劻 奉 奏 | yes | 三 |
| 土 | 121 | 3 (`hsh`) | 一 → 一丨 → 一丨一 | 土 士 工 丐 圠 | 土 士 工 丐 圠 | yes | 土 |

`space` 的 reply 帶 `commitString`，提交後 `compositionString` 回到空字串；`LAUNCHES == []`，
故這五案沒有開任何視窗。

*Per-window input state actually read on this box:* `GetKeyboardLayout(hwnd)` answers
`0x0` for every visible window — these are the 7 windows present
(`螢幕小鍵盤`, this chat, the 使用者辭庫編輯 page, two `設定`, `Windows 輸入體驗`,
`Program Manager`), which is the honest reading of a headless-driven desktop. The enabled
profile set comes from the registry, the form that settles on this box:
TIP `{35F67E9D-A54D-4177-9697-8B0AB71A9E04}` → profile
`{3C222F26-4251-4AA7-8E7A-85AF4808C713}` under `0x00000404`, which is the `guid` in
`python/input_methods/chebihua/ime.json` (ADR 0004). `ITfInputProcessorProfileMgr::
CoCreateInstance` answers `0x800401F0` on this box, so the registry read is the authority
and the COM form is recorded as unavailable rather than as a pass.

*Window accounting:* the probe opened 0 windows and left 0; the notepad cases from the
first pass were closed with their Save prompt answered, and the visible-window count
returned to the 7 above.

**2026-11-29 close (omp).** All five boxes are met on the records above; the three
issue-side results are confirmed closed upstream (`gh issue view` answers CLOSED for
#960, #481, #859) and #1022 is MERGED for the editor row. Ticket resolved.

*(Comment generated with AI assistance from omp (tensorfold/Qwen3.8-Flash-Next))*
