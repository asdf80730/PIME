# PIME

A Windows text service (TSF) that forwards input to an out-of-process backend written in a
scripting language, so input methods can be developed without touching C++.

## Language

**Service**:
An input method module hosted by a backend, registered under a language-profile GUID, and
exporting `textReducer` and `response`.
_Avoid_: text service, IME module

**Backend**:
A process that hosts services and speaks the line protocol with the launcher; named in
`backends.json` (`python`, `node`, `go-backend`).
_Avoid_: server

**PIMETextService**:
The C++ TSF client DLL; the only component Windows loads into the host application.
_Avoid_: text service, client DLL

**Client**:
One pipe connection between `PIMETextService` and `PIMELauncher`, identified to the backend by a
freshly generated UUID.
_Avoid_: session, connection

**Init**:
The first request on every pipe connection; carries the language-profile GUID and the request that
resolves the GUID to a backend and a service.
_Avoid_: handshake, login

**Candidate**:
One completion item offered for the current composition or menu.
_Avoid_: suggestion, completion

**Candidate set**:
All candidates for the current composition or menu, before pagination.
_Avoid_: candidate list, candidate pool

**Candidate page**:
The subset of a candidate set shown at once.
_Avoid_: chunk, page candidates, candidate list

**Candidate cursor**:
The index of the highlighted candidate within the current candidate page.
_Avoid_: selection, selected index

**CandidateView**:
The paginated, selectable view of a candidate set: its page size, current page, and cursor.
_Avoid_: pager, candidate list model

**Phrase mode (聯想字)**:
The state after a character is committed in which the engine offers follow-on phrase
candidates keyed by the last committed string.
_Avoid_: association mode, autocomplete

**Wildcard pattern**:
A composition containing the wildcard character (`*` or `z`), which stands for one unknown key at
that position.
_Avoid_: mask, regex

**Wildcard query**:
The expansion of a wildcard pattern into the candidate set whose input codes match it.
_Avoid_: wildcard search, fuzzy lookup

**Character tier**:
The ordering class of a character in wildcard results: common, rare, or other.
_Avoid_: bucket, charset group

**Support floor**:
The oldest Windows release an installable artifact is allowed to run on, for every component that
artifact ships.
_Avoid_: minimum OS, minimum version, compatibility target

**Five-stroke keyset (五筆畫)**:
The five stroke classes used as input keys for stroke input — 橫、豎、撇、捺、點 folded into 橫豎撇捺折 — written with the home keys `h s p n z` and displayed as `一丨丿丶乙`.
_Avoid_: wubi (五筆 refers to the 五筆字型 shape method), five strokes (ambiguous with stroke count)

**Stroke table (筆畫表)**:
The chardefs mapping every stroke sequence, and every prefix of one, to characters: under a
complete code, the characters whose own sequence is it; under a prefix, those whose sequence
merely begins with it and still await strokes. The sole table backing the stroke Service.
_Avoid_: stroke dictionary (a Rime artifact), stroke dict

**Complete code (打完的字)**:
A character's own full stroke sequence; a candidate is complete at a key when the keys typed are
exactly its code, so choosing it needs no further stroke. The candidates under a key that are not
complete still await strokes. Which of the two a candidate is, the typist sees only through its
position in the key's candidate set.
_Avoid_: exact match, finished character, longest code (full-code tier in ADR 0002 is a different thing)

**Table holder (碼表承載器)**:
The in-process copy of a table that every instance of a Service shares, together with whether a load of
that table is in flight.
_Avoid_: singleton, global table, cache, CinTable (an engine-facing field name on one holder, not the concept)

**Capability roster (能力名冊)**:
The single declaration of which engine capabilities a Service may use; a Service outside the roster gets
neither the behaviour nor its 功能開關 menu items, whatever its own configuration package says. Today the
only rostered capability is Intelligent select.
_Avoid_: feature flag, capability flag, feature list, whitelist

**Intelligent select (智慧選字)**:
The engine capability that reorders the Candidate set for a composition key by the user's own selection
counts, optionally weighted by recent picks and the preceding character.
_Avoid_: learning mode, smart selection, frequency sorting

**Settings server (設定伺服器)**:
The short-lived loopback HTTP server a Service launches for its browser-based settings and user-phrase
pages; it authenticates the local browser session with a per-run token and exits after an idle timeout.
_Avoid_: config daemon, web panel, config server process

**Key bridge (按鍵橋接器)**:
The out-of-band keyboard bridge that forwards keystrokes from target windows TSF cannot attach to
into a Backend, echoing composition text back into the focused control and displaying its own
candidate overlay.
_Avoid_: hook helper, search-box workaround, TSF bypass

**Homophone query (同音字查詢)**:
The cinbase input mode that expands a chosen candidate into either its multiple phonetic readings
(when polyphonic) or the Candidate set of characters sharing that reading.
_Avoid_: homophone mode, pinyin lookup, same-sound search
