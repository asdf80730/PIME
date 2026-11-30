# Verifying the Python backend layer

The umbrella entry point, its `STEP_TIMEOUT`/`HANG` bounding and the two-path
harness proof are in `docs/agents/verification.md`. The layer's own commands:

  - **Python backend** — the full `tests/` suite (protocol loop over the one wire
  fixture and its reply-key list, `INV-05` and `INV-10`; TextService
  dispatch, service manager, cin counting, input-method smoke, docs pages,
  README build contract, shipped-payload contract for `version.txt` and the
  libchewing data dir):

  ```
  python3 -m unittest discover -s tests -p "test_*.py" -v
  ```

  `tests/run_local_tests.sh` also runs the same suite on the shipped
  interpreter (`python/python3/python.exe`; read `python/python3/python3*._pth`
  for the bundled version) under Wine; the Linux-only
  IME smoke test skips itself there, and so do the modules that import
  `cinbase`, because `cinbase/__init__.py` reaches
  `propsys.dll.VariantToString`, which this Wine build does not implement (Wine
  aborts into `winedbg` instead of raising, so the test would hang). The host
  run keeps that coverage: those modules install the smoke runner's Win32
  shims, and the logic under test never calls a Win32 function. Run the
  bundled suite directly with:

  ```
  WINEDEBUG=-all wine python/python3/python.exe -m unittest discover -s tests -p "test_*.py" -v
  ```

  `tests/chewing_test.py` does not match the pattern on purpose: it imports `windll`
  and drives the Windows desktop. Run it on Windows by hand.

  `tests/test_input_methods_smoke.py` instantiates the real service subclasses
  with Windows API shims, activates them, and sends key events. It covers the
  eight cinbase services it can exercise plus `cheeng` and `meow`;
  `chewing`/`braille_chewing` are reported as
  skipped when the system libchewing does not match the bundled binding, and
  `rime` when `librime.so` is absent. It needs `libopencc-dev` (the wrapper loads
  `libopencc.so`); without it the test skips. `libchewing3`/`librime1` are
  optional: installing them turns the skipped checks into real ones, matching
  the versions PIME ships. Input methods that import Windows-only modules can
  still be syntax-checked:

  ```
  python3 -m compileall -q -x '(^|/)python3(/|$)' python
  ```

  The lint layer runs beside it, on the same committed config as the Windows
  gate: `ruff check --config ruff.toml python tests` — `F` + `E9` error-class
  rules, `F403`/`F405` off, vendored `python/python3/` excluded; the step
  prints a named `SKIP` when `ruff` is not installed. The runner image carries
  no `ruff` apt package, so the `linux-checks` job installs it with
  `python3 -m pip install --user --break-system-packages ruff`; the layer
  accepts either the `ruff` shim or the `python3 -m ruff` module form.


Narrowing the Python layer to one file on the shipped interpreter needs
`discover`: `python/python3/python.exe` is an embedded distribution whose
`python3*._pth` pins `sys.path` to the interpreter directory and ignores
`PYTHONPATH`, so `python/python3/python.exe -m unittest tests.test_x` fails with
`No module named tests`, and dropping a package marker into the `tests` directory
is not the fix. What works from the repo root:

```
python/python3/python.exe -m unittest discover -s tests -p "test_x.py" -v
```

Passing the dotted name to `discover` is not needed — the `-p` pattern is the
selector, and it is the same interpreter and the same tests the umbrella runs.

`Ran 0 tests in 0.000s` with `NO TESTS RAN` and exit 0 is a **red**, not a
clean run: the pattern matched no module, most often because the named file
lives only in a linked worktree while the command ran from the main checkout.
Read the count line beside the `OK`, and reach for
`tests/run_worktree_tests.py <test-file> <worktree>` when the file is a
worktree-only one — that driver aborts (rc 3) rather than reporting zero.

A third line to expect rather than chase: the rime cases drive the bundled
`rime.dll`, whose own logger writes an E-prefixed line from customizer.cc:56 to stderr
reading Error loading config from a temp-dir default.yaml, because a case builds its
context over a directory that holds no such file. The step still answers OK; the line is
the DLL own log, not a second failure beside the tally.


Commits on this checkout also pass a pre-commit gate that runs the Python backend
suite on the shipped interpreter, skipping the suite's slow layer — regenerating
every committed cinbase table through the converter — unless a staged path touches
`python/cinbase/cin|json|tools` or the check itself, which is the case that pays
for it. `tests/verify_windows.sh` prints the seconds each layer took; quote that
line rather than a figure copied into a doc.
It skips by exporting `PIME_SKIP_TABLE_REGEN=1`, which only
`tests/test_cinbase_tables.py` honours; `tests/verify_windows.sh` never sets it,
so the full gate always regenerates. The gate is versioned at
`tests/hooks/pre-commit`; recreate it with
`cp tests/hooks/pre-commit .git/hooks/ && chmod +x .git/hooks/pre-commit`.
A manual `unittest discover` inherits that variable from whatever shell you typed
it in, and the suite reports the difference only as one extra skip in its
`OK (skipped=N)` line. So a `Validation` line names the skip count it actually
observed, and a commit touching a cinbase table or the converter is claimed green
only after a run with the variable explicitly unset.
Product worktrees skip it (they carry no `tests/`), and
`git commit --no-verify` carries a deliberately mid-refactor commit that the
next commit makes green.


