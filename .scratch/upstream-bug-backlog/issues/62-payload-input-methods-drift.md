# 62: Record the install-type reason the payload `input_methods` set is smaller than the tree

**What to build:** the two readings of the python service set are written down so every
"not testable on the payload" verdict names which one it used. Facts are under Measured.

**Blocked by:** None (can start immediately).

Status: resolved (2026-12-06 — STD listing measured live on this box, FULL derived from the
section list of `installer/installer.nsi`; `meow` adjudicated as the one tree service with no
section, #475 settled by the upstream close)
Category: task

- [x] Install-type listings taken on this box (2026-12-06). **STD is measured live:**
      `installer\PIME-2.0.0-beta6-setup.exe /S /D=C:\Users\asdf8\pime-full` from an
      **elevated** terminal gives `python\input_methods\` = `__init__.py`, `__pycache__`,
      `chewing`, no `node\` directory at all, and `python\` = `keycodes.py`, `logflag.py`,
      `logpreview.py`, `pimepaths.py`, `server.py`, `serviceManager.py`, `textService.py`
      plus the `libchewing`, `opencc`, `python3`, `rimebase`, `keybridge` packages (all from
      the `SectionIn 1 2` `Register` section, `installer.nsi:459-460`), with `cinbase` absent.
      **FULL is derived from the script**, not listed live, because NSIS 3.08 accepts only
      `/S`, `/NCRC` and `/D=` on the command line (Chapter 3.2.1) and parses nothing for
      install types — a silent run always takes install type #1, so the old `/S /2 …` recipe
      in this ticket was wrong and the stub ignores `/2`. The thirteen python sections —
      `chewing` (`SectionIn 1 2`, `installer.nsi:282`) plus the twelve `SectionIn 2` ones
      (`:289 :297 :315 :323 :331 :339 :347 :355 :363 :372 :380 :390`) — produce fourteen
      `ime.json` service dirs, the single `rime` section writing both `rime` and `rime-cn`;
      the four node sections land in `node\input_methods\`. `cheliu` is conditional: its
      `SetOutPath`/`File` pair sits inside the `${If} ${FileExists} "$LIU_UNI_TAB_FILE"`
      guard (`:301-310`), so the wizard gives fourteen dirs when `liu-uni.tab` is picked in
      the `nsDialogs::SelectFileDialog` at `:300` and thirteen when it is not. To reproduce
      FULL by hand: run the same setup **without** `/S` and pick **Full** on the Choose
      Components page. Elevation is human-gated on this machine (AGENTS.md), so the click is
      a human-run step.
- [x] `meow` is adjudicated: not shipped by either install type, because no `meow` string
      exists in `installer.nsi`; recorded in census §4.1 (the `input_methods` sentence) and
      in a dated §4.5 block (`Payload set, both install types`, 2026-12-06) that pins the
      STD set (three `SectionIn 1 2` sections) against the FULL set and names `meow` as the
      only tree service with no section.
- [x] #475 is settled by the upstream close, not by a payload test: `gh issue view 475`
      answers `CLOSED`, `updatedAt` `2026-11-15T07:03:05Z`, labels `bug`/`rime`; the
      rime/rime-cn presence behind its `stale-unreproducible` / `act: close-out` record is
      the repo-tree reading, which this box already has (`python/input_methods/rime`,
      `rime-cn` in the tree, and the tree run
      `python/python3/python.exe -m unittest discover -s tests -p "test_rime_app_options.py"`
      → `Ran 12 tests` / `OK`, re-run 2026-12-06). Recorded in the same §4.5 block; the
      `joined.json` classification is unchanged, and `bash tests/check_census_partition.sh`
      still answers `PASS  census partition (239 records …)`.

## Comments

Measured 2026-11-29 against the installed payload and the tree:

- Payload, standard install: `C:\Program Files (x86)\PIME\python\input_methods\` holds
  `__init__.py`, `__pycache__` and `chewing\` only; `keycodes.py`, `server.py`,
  `serviceManager.py`, `textService.py` and the `libchewing`, `opencc`, `python3` packages sit
  one level up in `python\`.
- Tree: `python/input_methods/` holds the 15 `ime.json` services (`chearray chebihua checj
  chedayi cheeng cheez cheliu chepinyin chephonetic chesimplex chewing braille_chewing meow
  rime rime-cn`); `cinbase`, `keybridge` and `rimebase` are siblings at `python/`, not under
  `input_methods/`.
- Cause: `installer/installer.nsi:246-247` define the STD/FULL install types, the `chewing`
  section is `SectionIn 1 2` (line 275) and the other thirteen python service sections are
  `SectionIn 2`, FULL only — so a standard install ships exactly `chewing`, which is what both
  the beta4 and beta6 payloads show.
- Gap: `meow` has no NSIS section at all (no `meow` string anywhere in `installer.nsi`), so
  neither install type copies `python/input_methods/meow`.

**2026-12-06 (after the `cb496f0c` sync).** The line numbers above predate the merge; the
current `installer/installer.nsi` declares the two install types at `:245-246`, `chewing` as
`SectionIn 1 2` at `:282`, and twelve python service sections as `SectionIn 2`
(`:289 :297 :315 :323 :331 :339 :347 :355 :363 :372 :380 :390`). Thirteen python sections,
fourteen `ime.json` service dirs — the `rime` section at `:390` writes both
`input_methods\rime` and `input_methods\rime-cn` — plus four node sections in
`node\input_methods\`. The `meow` gap is unchanged: no section, shipped by neither type.

Settled here: the `meow` adjudication and the #475 re-read, both written into census §4.1
and a dated §4.5 block; `gh issue view 475` answers `CLOSED` at `2026-11-15T07:03:05Z`, and
the tree run `python/python3/python.exe -m unittest discover -s tests -p
"test_rime_app_options.py"` answers `Ran 12 tests` / `OK`, so #475 needs no install.
`bash tests/check_census_partition.sh` → `PASS  census partition (239 records …)`, its
self-test `0 failed`, `tests/test_docs_pages.py` → `Ran 3 tests` / `OK`, and
`bash tests/check_tracker_layout.sh` → `checked 12 feature directories, 111 ticket(s),
30 blocking edge(s)`.

Measured 2026-12-06, elevated. `installer/PIME-2.0.0-beta6-setup.exe` is built here
(makensis 3.08 over `installer/installer.nsi`, with `build/`, `build64/`, `build_arm64/`
copied into the repo root from `.tools/stage/`; all four are gitignored outputs a later run
reuses).

- `installer\PIME-2.0.0-beta6-setup.exe /S /D=C:\Users\asdf8\pime-full` →
  `python\input_methods\` = `__init__.py`, `__pycache__`, `chewing`; no `node\` directory;
  `python\` also carries `rimebase`, `keybridge`, `libchewing`, `opencc`, `python3` and the
  seven top-level modules from the `Register` section (`:459-460`), `cinbase` absent. The
  root holds `LICENSE.txt`, `PIMELauncher.exe`, `Uninstall.exe`, `backends.json`,
  `version.txt` (= `2.0.0-beta6`), `arm64\`, `x86\` — no `x64\`, matching the
  `${IsNativeARM64}` branch at `:490-497` on this ARM64 box. So the STD reading of 2026-11-29
  is reproduced exactly.
- `/2` is **not** an NSIS option: the 3.08 stub parses only `/S`, `/NCRC`, `/D=`
  (Chapter 3.2.1, `Source\exehead\Main.c`), and a silent run takes install type #1. The
  earlier `/S /2 …` recipe therefore produced a STD install, and the FULL listing stays a
  script derivation unless the wizard is used — run the setup without `/S` and pick **Full**.
- `cheliu` is the one dir that depends on a dialog answer: `:301-310` copies it only when
  `nsDialogs::SelectFileDialog` (`:300`) returned a `liu-uni.tab`, so FULL is 14 dirs with
  the tab file and 13 without it.
- After the run the four HKLM entries followed the scratch dir: `InprocServer32` for
  `{35F67E9D-A54D-4177-9697-8B0AB71A9E04}` in both the 64-bit and the `WOW6432Node` view,
  `Run\PIMELauncher`, `Software\PIME` (default value), and `Uninstall\PIME`
  (`UninstallString`; the key is named `PIME`, not `PIME 2.0.0-beta6`). The restore is the
  same setup with `/S /D=C:\Program Files (x86)\PIME`, which reproduces the STD payload that
  key had before, so nothing is lost by the round trip.

*(Comment generated with AI assistance from omp (tensorfold/Qwen3.8-Flash-Next))*
