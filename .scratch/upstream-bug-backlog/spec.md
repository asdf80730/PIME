# Spec: Upstream bug backlog execution

Status: claimed (2026-11-11 — per-record state is authoritative in
`.scratch/upstream-bug-backlog/issues/NN-*.md`; the count below is the ticket total,
not a progress figure.)

Effort to shrink EasyIME/PIME's open-bug count from the 239-issue census of
2026-10-29. Readable verdict buckets and per-issue notes:
`docs/research/upstream-bug-backlog-2026-10.md` (the census); the full per-issue
`act`/`status` matrix: `.scratch/upstream-bugs/joined.json`, re-derivable with the
jq one-liner in the census §8 (raw-data holding, see its `ARCHIVE.md`); recent-window
candidate adjudication: `docs/research/upstream-issue-triage.md`.

## What we are building

Nothing ships as one artifact. The effort is 64 tickets under
`.scratch/upstream-bug-backlog/issues/`, worked frontier-style (any ticket whose
"Blocked by" tickets are done may start). Waves:

- **01–05 hygiene/gates** — tracker closes, beta3 retests, retest requests,
  PR reviews. Ticket 05 (PR #1004) gates the whole cinbase family.
- **06–12 source fixes** — independent files, no blockers: user-phrase delete
  prints (3 issues, 1 PR), 大易/酷倉 table repairs, rime locale/log/app_options,
  candidate font config.
- **13–20 cinbase family** — all blocked by 05; one engine file; land 05's config
  surface first, then the selection/lead-key/caps/Ctrl behaviors.
- **21–22 external** — libchewing pin bump awaits an upstream release; the
  91-report Windows mountain awaits a lab machine.

**Upstream index** — the upstream issue behind each H1-numbered ticket:
#502/#982→04, #355/#1004→05, #838→45, #852→44, #853→43, #854→42, #857→41, #858→40
(49 too), #859→39, #860→38, #862→37, #868→36, #869→35 (49 too), #870→34, #883→33 (54 too),
#887→32 (49 too), #890→31, #895→30, #902→29, #942→28, #960→27 (50 too), #962→46, #973→26,
#1025→25; #481/#393/#417/#456→50. Re-derive with
`for f in .scratch/upstream-bug-backlog/issues/*.md; do head -n 1 "$f"; done`; the
hygiene and cinbase tickets (01–24, 47–48, 51–57) name their issues in the body.

**Reading a ticket's state.** `Status:` is a role only — an untouched ticket and one
whose agent-side work is finished (awaiting a maintainer merge) both read
`ready-for-human`. The agent-side edge is the dated `Decision`/`Outcome` record under
the ticket's `## Comments`: present means the agent half is done and the open boxes
name the event it waits on; absent means the work is untouched. Pick "the next
ticket" by scanning tickets this way, not by archaeology through session transcripts.

## Invariants

- Upstream GitHub issues are evidence and targets, never our work tracker
  (`docs/agents/issue-tracker.md`); closes happen by maintainer action on
  evidence we post.
- No patch may collide with PCMan's open PRs (#1004, #982, #962); ticket 05 owns
  the #1004 relationship.
- Every code ticket follows the house PR pattern (one issue family per PR, issue
  number in the title, test at the testable layer, bilingual reporter reply) —
  triage doc §3 and `docs/agents/upstream-pr.md`.
- Table edits keep `.cin` and runtime JSON committed as a pair
  (`docs/agents/input-method-tables.md`).

## Done means

- Tickets 01–03 posted; census §4 annotated with what actually closed.
- Tickets 06–20 merged upstream or explicitly declined by maintainer.
- Census note re-snapshotted with new open counts; no new fixable-here defect
  discovered meanwhile (if found, it becomes a new numbered ticket here).
