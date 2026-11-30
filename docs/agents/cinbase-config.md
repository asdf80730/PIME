# cinbase per-IME configuration

Reference when adding or changing a cinbase setting (the family tickets 12–20 of
`.scratch/upstream-bug-backlog/` all do). Facts pinned against `master`
2026-11-13 (the record-list sections are from the 2026-11-13 architecture
review).

## How a value resolves

`CinBaseConfig` (`python/cinbase/config.py`, module-level singleton at `:439`)
loads in two layers (`load()`, `:211-242`):

1. **Shipped defaults**: `python/input_methods/<ime>/config/config.json`, applied
   over `__init__()` defaults on every load (`getDefaultConfigDir()`, `:331-332`).
   This is the layer that reaches users who already have a personal config.
2. **User config**: `%APPDATA%\PIME\<ime>\config.json`
   (`getConfigDir()`/`getConfigFile()`, `:190-196`), with a legacy `~/PIME/<ime>`
   fallback.

Every table-affecting value is re-discovered by `checkConfigChange`
(`python/cinbase/__init__.py`) diffing `cfg` against the `CinTable` mirror
attributes — see ticket 05's Comments in `.scratch/upstream-bug-backlog/issues/`
for the loader-side surface and its pending fixes.

## Where each backend opens its settings

Three homes, one per backend; a key has to be present in the pair its backend
uses, and the two lists are not shared.

| Backend | Tool module | Page | Script |
| --- | --- | --- | --- |
| cinbase family | `python/cinbase/configtool.py` (`/config` route at `:244`, handler list at `:238-247`) | `python/cinbase/config/config.htm` | `python/cinbase/config/js/config.js` |
| chewing | `python/input_methods/chewing/config_tool.py` (`/config` route at `:316`, handler list at `:312-320`) | `python/input_methods/chewing/config_tool.html` | `python/input_methods/chewing/js/config.js` |
| rime, rime-cn | none: no tool module, no page | — | — |

The rime pair ship only `python/input_methods/rime/ime.json` and
`python/input_methods/rime-cn/ime.json`, each declaring `"moduleName": "rime_ime"`
so the dispatcher loads that folder's own wrapper,
`python/input_methods/rime/rime_ime.py` and
`python/input_methods/rime-cn/rime_ime.py`; both re-export `RimeTextService`
(`python/rimebase/rime_service.py:64`), which the `serviceName` field names. A
rime-only setting is therefore a `CONFIG_RECORDS` row plus those two JSON files,
with no page control to update.

## How a route answers

Both tools share one `BaseHandler`, so a route added beside `/config` inherits the
loopback `Host` and `Origin` checks and the `SERVER_TIMEOUT` idle reset, on the per-run
token cookie of its own tool. `@tornado.web.authenticated` on a missing cookie answers a
`GET` or `HEAD` with `302` to `login_url` (both apps set it to `/version`, with `?next=`
appended) and only a non-`GET` method with `403`. A pin for such a route therefore asserts
`302` plus its `Location` on the `GET` arm and `403` on the `POST` arm.

## Adding a key is one row

`INV-02` — the invariant list row in `docs/agents/invariants.md` is the sentence;
this section is its expansion.

Since ticket 02 of the 2026-11-13 architecture review, `CinBaseConfig` owns
ONE record list, `CONFIG_RECORDS` in `python/cinbase/config.py`. Each row is
`(key, default, control, table_affecting, mirror, effect, overrides)` and is
the whole declaration of a setting; every other copy is derived from it:

1. `CinBaseConfig.__init__` seeds each attribute from its row's `default` —
   the attribute always exists;
2. the shipped `python/input_methods/<ime>/config/config.json` of every
   Service is the deterministic writer `write_shipped_configs()`: a row with
   no `overrides` ships everywhere as `default`, a row with `overrides` ships
   only to the Services it names (value = `overrides[ime]`), so the former
   eight-file trap — the original eight, `chebihua` making nine today — is just
   this writer's per-`overrides` map
   (regenerate with `python/python3/python.exe` and the module's
   `write_shipped_configs()`; the committed files are its bytes);
3. the shared config page (`python/cinbase/config/config.htm` scripted by
   `js/config.js`) reads the list from the `records` and `selKeys` fields of
   the `/config` response (`python/cinbase/configtool.py`), so the script
   carries no restated defaults — a `control` of `"none"` means the key has
   no page control and none is expected;
4. for table-affecting rows only, `mirror` names the `CinTable` attribute
   `checkConfigChange` compares and `effect` its reload consequence, so the
   diff loop iterates the flagged rows instead of a hand-written sequence;
5. the engine reads it: `initCinBaseContext` (the one-shot pair
   `defaultEnglish`/`defaultFullSpace`, which `applyConfig` re-applies too, so
   a saved page reaches the running Service) and `applyConfig` (everything
   else), reached live through `checkConfigChange`.

`tests/test_cinbase_config_keys.py` pins these derivations and stays green as
the single cross-file check: one test per projection, plus the engine-side scan
(`test_every_record_key_is_read_by_the_engine`) that a row no engine function
reads is a dead option. `keyboardLayout`, `colorCandWnd` and
`directCommitString` are the worked example: each was an orphan present only
in the shipped JSONs, and one row each brought it to the class, the JSONs,
the page, and the diff table.

## Singleton caveat

Until upstream PR #1014 lands, each cin IME's `__init__` calls
`CinBaseConfig.__init__()` on the shared module instance and then
`copy.deepcopy()`s it (`python/input_methods/*/[ime]_ime.py`), which resets the
object the running config tool reads and races between reset and copy. Do not
add state that survives `__init__()` to this class; #1014 gives every IME its
own instance.
