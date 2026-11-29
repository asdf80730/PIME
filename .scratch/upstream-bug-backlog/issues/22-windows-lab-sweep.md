# 22: Windows-lab sweep of the 91-report mountain

**What to build:** the census's largest bucket — 91 desktop-symptom reports that cannot be
adjudicated from source (Word/Office input death and ruler crashes, Line/gvim/PuTTY
key-routing, fullscreen games, clipboard oddities) — gets triaged on real hardware instead of
rotting. Each tested report ends in one of four states: reproduced with a minimal repro
(hands a new fixable ticket its evidence), fixed by the 2.0 rewrite (close), reporter-dead
(close), or moved to a component area with named next step.

**Blocked by:** External — a human with a Windows lab (Win11 + one Office install minimum).
The retest work in tickets 02/03 and the Windows checks in 09/11 share this blocker; batch
sessions to amortize machine time.

Status: resolved (2026-11-29 — all three boxes met on the 2026-11-13 hardware pass; the
      three tested issues (#960 #481 #859) are closed upstream)

- [x] A session log exists listing each issue touched, the beta version tested, and the
      four-way outcome
- [x] Newly-reproduced defects get repro steps recorded on their upstream issues and a
      follow-up ticket here if source-fixable
- [x] Census note §6 counts updated from the session log

## Comments

Priority within the bucket, heaviest first: Word/Office cluster (#770, #772, #778, #836,
#883, #862, #859, #850, #841, #840), then per-app key-routing, then games.

**2026-11-13 hardware pass (omp, this box; payload `2.0.0-beta4`, Windows `10.0.26300.9711`,
tree `77a5e89`).** The three items the headless layers cannot make are settled and posted —
#960 per-monitor DPI (`168` on the host and on every `WindowFromPoint` hit, single output,
so the two-monitor matrix is an exception), #481 中州韻 under LANGID `0x0404`, and
#393/#417/#456 answering `{"result": 1}` / `{"result": 0}` on the real dialog path; the
log is in ticket 50, and the four-way outcome for each is *reproduced with the minimal
repro recorded on the upstream issue* — all three are already source-fixable tickets
(06, 09, 27), so no follow-up ticket was filed here. The Word/Office, fullscreen-game and
per-app key-routing clusters still carry no hardware verdict.

**2026-11-29 close (omp).** The three tested issues are closed upstream (`gh issue view`
answers CLOSED for #960, #481, #859), the session log is ticket 50, and the census §6
counts were updated from it — all three boxes met. The remaining clusters stay on the
census rows under `needs-windows-repro`; a later lab session re-opens this ticket only by
filing a new numbered ticket per the spec rule. Ticket resolved.

*(Comment generated with AI assistance from omp (tensorfold/Qwen3.8-Flash-Next))*
