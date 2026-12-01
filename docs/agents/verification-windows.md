# Verifying on the Windows box (native)

## Windows (native, this machine)

This checkout lives on a Windows 11 ARM64 box, so every layer runs natively —
no Wine, no WSL. The toolchain is not installed system-wide: Go, Node, Bun,
Rust, and mingw-w64 all sit under `.tools/` in the project directory, and
`.tools/` is excluded through `.git/info/exclude` (local only, never upstream).

```
bash tests/install_windows_toolchain.sh   # once
bash tests/verify_windows.sh              # every time
```

A new `.sh` must be staged with `git update-index --chmod=+x`: this box's
git carries `core.filemode=false`, so the filesystem bit is never recorded,
and `run_local_tests.sh`'s `step()` executes scripts directly — a 100644
script answers the Linux CI with exit 126 while both boxes stay green
calling it through `bash.exe`. `tests/check_sh_exec_bits.sh` gates the bit
(tree mode in both gate scripts, staged mode in the pre-commit hook).

Probe discipline here: a command whose stderr you discard with `2>/dev/null` is not
evidence — a `tasklist` whose `/FI` quoting Git Bash mangled printed an empty process
list, and the discarded half was the error saying so. When a probe disarms a Win32
entry point, replace only that entry point: replacing all of `ctypes.windll` makes
`ime_smoke_runner.under_wine()` find `wine_get_version` on the fake and report Wine,
which silently skips every Service-level test and turns a green run into no run.
The same discipline applies to grepping CI logs: log lines arrive with
`<job>\t<step>\t<timestamp>` prefixes, so an anchored pattern (`^FAIL`) can
match nothing and its silence reads as a clean run — confirm the extraction
itself produced output before treating no-match as evidence.
Two Git Bash quirks cost re-issued reads here: process substitution is dead
(`diff <(git show …)` answers `diff: /dev/fd/63: No such file or directory`),
so compare with two `git show` calls into files and a plain `diff a b`, and
write those redirect targets relative to the cwd — an absolute `/tmp/...` name
written in the same call as the diff can be missing by the time it is read.
The candidate window never appears in `EnumWindows`/`EnumChildWindows` because
`libIME2/src/Window.cpp` registers it with the `CS_IME` class style; start a
probe of that window from `WindowFromPoint` instead of the enumeration.

The shared machine's desktop state is a run input: when a cinbase behaviour
test disagrees between runs, read the toggle state before chasing logic —
`python/python3/python.exe -c "import ctypes; print(bool(ctypes.WinDLL('User32.dll').GetKeyState(0x14) & 1))"`
for CapsLock (0x14). Tests pin such reads at every site; the reviewer rule is
in `docs/agents/code-review.md`.
The active profile beside that read comes off the registry, which is the form
that settles on this box — `reg query HKLM\SOFTWARE\Microsoft\CTF\TIP /s` names
the TIP and its profile GUID under `0x00000404`, the same `guid` the IME's own
`ime.json` carries (ADR 0004); `ITfInputProcessorProfileMgr::CoCreateInstance`
answers `0x800401F0` here, so record the COM form as unavailable rather than as
a pass. The payload inventory is the other read that decides verdicts: the
installed `python/input_methods/` ships `chebihua` only, so the chewing and rime
reporter steps are answered from the tree, not from a live session. Console
tools run through `bash` (`reg query`, `tasklist`); `subprocess.run(..., text=True)`
inside the bundled interpreter dies on the cp950 pages with
`UnicodeDecodeError: 0xb5`, so keep that interpreter for the `unittest` layers.
A test comment that names what would turn the test red is a verification claim too,
and it needs the same proof as a `Validation:` line: delete the guard the comment
points at, watch the test fail, put it back. A comment can describe a race the test
never enters — a Stroke Service round shipped a back-to-back construction test whose
comment claimed it pinned a spawn guard, while deleting the guard left it green 8/8
because the first load had already finished. The test that does pin it parks its
loader *before* the loader raises its own flag, and asserts the loader was still
parked when the second call arrived, so missing the window is a failure rather than
a vacuous pass.

The run prints its own tally — quote that line rather than a counted number:
the AI-declaration check, the PR-body declaration check, the PR scope-gate,
AI-declaration, PR-body and scratch-ref self-tests, and the local
issue-tracker layout check (`.scratch/` is gitignored, so no CI job can ever
run these — the Windows box holds the tickets and writes the PR bodies; `gate_root`
also exports `DATA`, the main checkout holding that directory, so a linked worktree
judges the same ticket set instead of redning on its tracked subset), the
GitHub/AppVeyor YAML parse (Bun), the Python backend suite on the shipped
`python/python3/python.exe`, the Python lint layer (`ruff check --config ruff.toml python
tests`: the settled `F` + `E9` error-class rules, `F403`/`F405` off per the measurement in
`docs/agents/windows-toolchain.md`), three Node backend suites on the shipped
`node/node.exe`, the Go backend tests plus the shipped `GOOS=windows GOARCH=386`
build, `PIMELauncher` tests / `cargo fmt --check` / `cargo clippy`, and the two
pure-C++ helpers (`JsonUtils` gtest, `CompositionCursor`) built with mingw g++.
The tally is not the count of `run_native` call sites: the tracker check is
dispatched inline (`write_step` plus its own `pass`/`fail`, so its exit 125 can
read as "no .scratch" rather than a failure), so it is not one of those calls.
The skip code is part of that contract: the PR gates judge a branch under
delivery, so on an integration or local ref they answer
`SKIP … (… is an integration or local branch)` with **125**, and 125 is the
satisfied answer there — only exit 1 is a red.

The three desktop instruments for the issue-859 and issue-883 shapes live in the scratch
dir and are the fastest way to re-answer the per-window questions on a Windows box:
`.scratch/desktop-859.ps1` (pins the TIP list, types into one notepad window at a
time, flushes the launcher and judges the per-client table: `CHECK_TIP`,
`CHECK_PROBE`, `CHECK_PIME`, `CHECK_HEALTHY`, `CLIENT_ROWS`, `VERDICT`),
`.scratch/ruler-loop.ps1` (the #883 sequence in Word: one document, a key burst, a
`mouse_event` pass over the ruler band, a second burst, then the launcher flush row —
the load-bearing assertion is the document text growing across the drag, and the
`finally` restarts the launcher pair so the box is left usable), and
`.scratch/pipe-client-859.py` (drives `filterKeyDown`/`onKeyDown` against the live
python backend and prints the raw `compositionString` answers). Run each with
`powershell -NoProfile -ExecutionPolicy Bypass -File <path>`; both PowerShell ones end
by flushing and restarting `PIMELauncher`, and a run that starts while an older Word or
notepad instance is still alive loses the keystrokes, so stop those first. Under this
adapter `Word.Application.Hwnd` answers `0`, so take the frame from the visible
`OpusApp` top-level window (`EnumWindows` plus `GetClassName`).
`CHECK_HEALTHY` counts a row whose `true>0` also shows `onKeyDown>0` with
`mismatches=0`; `true>0` with `onKeyDown=0` is the parked row, the #883 shape.
The shipped payload under `C:\Program Files (x86)\PIME` is `RX` for `BUILTIN\Users`, so
a non-elevated copy into it fails; `.scratch/install-user-payload.ps1` stages the
`.tools/stage` artifacts into `%USERPROFILE%\pime-root` and points the TIP's
`InprocServer32` there through `HKCU:\Software\Classes\CLSID`, which the merged `HKCR`
prefers over the `HKLM` entry.

The taskbar shapes are answered by `.scratch/taskbar-flyout-probe4.ps1` (restarts
explorer, opens the search pill through its UIA Toggle pattern, types `ji5` into the
focused `RichEditBox` and reports `PASS` / `PARTIAL` / `FAIL` from its value) read
beside the `.scratch/one-host.ps1 -host_ notepad` control. Enter the island by HWND:
`Shell_TrayWnd` carries the UIA tree only in the first seconds after a restart and later
only `WPETrayWindow` remains, and `AutomationElement::FromHandle` throws
`ElementNotAvailableException` for some top-level windows, so each call needs its own
`try`. Each rebuild lands in a fresh `%USERPROFILE%\pime-root\vN` directory, because the
live ARM64X forwarder keeps the previous `_arm64.dll` mapped while its host process
lives; `.scratch/install-new-dll.ps1` does that copy plus the `HKCU` write. TSF
interface questions are answered by the vendored header
`.tools/msvc/sdk/include/um/msctf.h`: `ITfInputProcessorProfiles::GetActiveLanguageProfile`
takes the text-service CLSID, `ITfInputProcessorProfileMgr::GetActiveProfile` takes a
`LANGID` and fills `TF_INPUTPROCESSORPROFILE`.

**The agent docs have their own check, and it is not a layer.**
`tests/test_agent_docs.py` resolves every backticked or linked token ending in md, sh,
py, yaml, yml, nsi or ns inside `AGENTS.md` and `docs/agents/*.md` against the doc's
own directory, the repo root and the source roots, and fails when `AGENTS.md` leaves a
file under `docs/agents/` unnamed. The bundled-`python.exe` layer runs it as part of
its `discover -s tests -p test_*.py` sweep (as does the pre-commit hook), so a stale
doc citation reddens the everyday gate; the narrow run
`python/python3/python.exe -m unittest discover -s tests -p test_agent_docs.py` is the
fast loop while editing the docs themselves — do it before the stale doc reaches a
reviewer, not after.

**The scope self-test's throwaway refs are not sediment.** While `bash
tests/verify_windows.sh` runs, `git branch` and `git worktree list` also show
`selftest/scope-dirty.$$`, `selftest/scope-clean.$$` and `selftest/scope-pyc.$$` with
worktrees under the temp directory; the self-test's EXIT trap removes them, so they are
the gate running, not a branch someone left behind. They are real `refs/heads/`
branches on purpose: the gate reads the checked-out name through `git symbolic-ref` and
skips on integration names, so a detached worktree would turn those assertions into
skips that still report as passing.

A run reads this script as it goes: leave `tests/verify_windows.sh` untouched while
a background run is still going, or run a copy. Anything else the run covers is
stale by the same rule if it changes mid-run, so the gate snapshots HEAD and
`git status --porcelain` at start and end and prints a `WARN ... during the run`
line naming the drifted paths: a green tally under a WARN validated the tree the
run started in, and the honest move is rerunning the gate (or the affected layers)
on the final bytes. A failing layer keeps its output under `.tools/.run/` rather
than deleting it — `step-<n>.bat` and `step-<n>.log`, one untouched pair per layer
(the pair is numbered because cmd.exe reads a batch file through the handle's shared
file position, and a reused file makes a later layer begin mid-line), plus
`fail-<label>.log` for the layers that failed — so the traceback is there to read
without rerunning the step. Read that pair with a `for` glob
(`for f in .tools/.run/fail-*; do sed -n '1,12p' "$f"; done`): it expands to
nothing when no layer failed and the loop simply does not run, while `ls` with the
same glob dies with `os error 123` on an empty match. A green run deletes that
directory, so the number it printed survives only in `.tools/.run.tally`: one line,
`<full head sha> N passed, M failed`, written by the runner itself and named on the
line below the tally. Quote that file or the printed line rather than a remembered
total, and set `PIME_RUN_DIR` to a `$USERPROFILE` path when a step log must outlive a
green run.

An optional first word filters the layers: `bash tests/verify_windows.sh ruff`
or `bash tests/verify_windows.sh "PR bodies"` runs only the labels holding that
word and prints `filter <word>: N layer(s) skipped`. The seconds beside each
`PASS` line and the tally below it are the run's own figures, so quote those
rather than a remembered total (a full sweep on this box measured 846 s, the
`ruff` layer 1 s inside it). The match is
case-sensitive, so `Census` runs the two census layers while `census` runs none
(a `0 passed, 0 failed` tally with every layer skipped is the empty-match
signal, not a green run). Use it to
re-check one touched layer; the unfiltered run is the authoritative tally, and
the skipped layers are the ones the earlier full run already judged. Two runs at
once in one checkout do not share `.tools/.run/` safely: the later one rewrites
the numbered `step-<n>` pairs the earlier one is still reading, so its layers
come back FAIL on missing logs.


