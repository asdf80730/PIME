# The install-time log decision is one value, read by two layers

The beta window needs evidence attached to a report, and it needs it from a plain
install. The decision is therefore made once, on the installer's components page, and
travels through exactly four carriers; every reader derives from that chain, so no second
source can drift.

- **One checkbox.** `installer/installer.nsi` carries the decision as the `logging`
  Section on the components page (`!insertmacro MUI_PAGE_COMPONENTS`), checked by default,
  named and described in all three files under `installer/locale/`.
- **One registry value.** Both arms write `HKLM\Software\PIME` → `EnableLogging`, `"1"`
  when the box is on and `"0"` when it is not, in the 64-bit view (`KEY_WOW64_64KEY`), so
  an upgrade cannot leave a stale answer. `CleanPIMERegistry`
  (`installer/macros.nsh:233`) removes the whole key on uninstall, and the `Run` key stays
  argument-free, so the shipped start command is unchanged by the box.
- **One child-env entry.** `PIMELauncher/src/backend_manager.rs` reads that value with
  `RegGetValueW` and hands every backend child `PIME_LOGGING=1` or `PIME_LOGGING=0`,
  beside `PYTHONIOENCODING` and `PYTHONUNBUFFERED`.
- **One parse, two readers.** `python/logflag.py` holds the single parse,
  `LOGGING_ENABLED = os.environ.get("PIME_LOGGING", "0") == "1"`; `python/server.py`
  names it `PIME_LOGGING_ENABLED` and `python/cinbase/__init__.py` names it `DEBUG_MODE`.
  No other module imports the leaf, so the backend and the launcher's file layer cannot
  disagree.

The launcher's file layer answers three arms, in this precedence: an explicit `/log-file`
wins over everything; else an explicit `/console` prints to the console and creates no
file; else a bare run with the value on writes
`%LOCALAPPDATA%\PIME\Logs\launcher.log` plus one `.1`, the pair bounded per process by
`2 * LOG_MAX_BYTES` because the watchdog and its worker each run one writer into the same
file. The two settings pages read the same folders through one leaf,
`python/logpreview.py`: `GET /logs` answers `backendLog`, `launcherLog`, `debug` and
`engineLogs`, each file tail and the debug dict capped at `LOG_TAIL_LINES` (20) so one
paste-back block stays one screen. A missing file is a named empty section, never an error.

## Considered options

- **One checkbox, one value, one env entry** — adopted. Four carriers, four pairs of
  pins, and every reader is one hop from the checkbox.
- **Two checkboxes, one per layer** — rejected: the two layers answer the same question
  for the same report, and a pair of boxes makes their four combinations a fifth case to
  test for no extra expressive power.
- **A per-module env pair (`PIME_LOGGING` plus a separate debug flag)** — rejected: two
  parses of one answer drift the moment a reader forgets one, which is the defect the leaf
  removes.
- **Reading the registry from Python** — rejected: the interpreter must start before the
  first read is useful, and the launcher already holds the value; `logflag.py` parses the
  child env, so the un-installed tree keeps the present `False` behaviour and the Linux
  suites stay unaffected.
- **A JSON sidecar per log** — rejected: the rotation handler already bounds the chain,
  and a second file per log doubles the count the settings page has to summarize.

## Consequences

- `backends.json` stays byte-identical across this work: the decision rides the registry
  and the child env, not the manifest.
- The pins are `tests/test_cinbase_debug_json.py` (the three env arms through the leaf),
  `tests/test_server_log_rotation.py` (`LoggingFlagTests` plus the rotation caps),
  `tests/test_settings_logs_route.py` (the four sections, the two tails and the debug cap
  per tool, identity with the leaf helpers), `tests/test_rime_log_bounds.py` (the glog
  name shape behind `engineLogs`) and the launcher's own `#[cfg(test)]` arms for the three
  paths and the size bound.
- The installer layer is settled on Windows CI; the code-verified rows of the four tickets
  name what the native run still has to confirm.
