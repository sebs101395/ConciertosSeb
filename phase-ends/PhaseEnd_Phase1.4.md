# PhaseEnd — Phase 1.4: Scheduled PC runs and alerts
Approved: 2026-11-27 | Closed: 2026-11-30 | Planner: claude-sonnet-5-5/medium | Tasks: 7 done, 0 superseded

## Milestone
Milestone: a Windows Task Scheduler job on the developer's PC runs the tracker twice a day on its own (plus a catch-up at logon), updates `data/`, sends Telegram alerts with the token from `Conciertos/config.json` or env, and Telegram warns when a source fails twice in a row, when a run crashes, or when the previous run is more than 24 h old; no workflow secrets; `probe.yml` kept as a manual tool. Check: `powershell -File scripts/schedule.ps1 status` shows the task with a last result of 0 and a next run time, and `var/logs/` holds a log of a run the scheduler started by itself.
Confirmed by the developer at the close.

## Tasks
- T1 — run monitor: per-source failure streaks and run gap | Done: `conciertos.monitor` keeps `var/monitor.json` streaks/gap state and returns warning texts; 5 tests, gate 71 green. Summary: A new module remembers, between runs, how many times in a row each source failed and when the last run finished. It produces a warning when a source fails twice in a row (once), a notice when it recovers, and a warning when no run finished for over 24 hours. Sending these texts is left to the next task. | commit: - | tasks/T1.md | logs/T1.md
- T2 — `conciertos scheduled` command: log, lock, catch-up, alerts | Done: `python -m conciertos scheduled [--no-telegram]` locks, logs to var/logs, sends gap/streak/crash alerts; gate 78 green; real pythonw run logged 7 HEALTH OK. Summary: A new command meant for Task Scheduler. It refuses to run twice at once, writes everything it prints to a daily log file that is kept 30 days, skips the scrape when a run finished less than 3 hours ago, and sends Telegram warnings for missed runs, sources failing repeatedly, and crashes. | commit: 6f918d6 | tasks/T2.md | logs/T2.md
- T3 — merge "n.° 12" titles: number markers and trailing parenthesis | Done: `norm_title` ignores "n°/n.°/nº/no." before a number and a trailing "(...)" group; run shows merged 5. Summary: The same Filarmónica concert listed by La Tiquetera and Teatro Metropolitano now gets one title key, so it merges. Concerts with different numbers stay separate. | commit: - | tasks/T3.md | logs/T3.md
- T4 — install, status and remove script for the scheduled task | Done: `scripts/schedule.ps1` install/status/run/remove; proven on this PC with ConciertosTest -NoTelegram, no admin prompt. Summary: One PowerShell script registers the Task Scheduler job (two daily times, plus 2 min after logon, catch-up after missed starts, battery allowed, 30 min limit, no overlapping runs, only while logged on, no admin), shows its state with the newest log's HEALTH/COUNTS lines, starts it now, and removes it. | commit: - | tasks/T4.md | logs/T4.md
- T5 — docs: scheduling guide, card, decisions, generation plan fixes | Done: docs/ops/scheduling.md written and indexed; decisions, card and GENERATION_PLAN lines updated; card within cap. Summary: A beginner guide for the scheduled job: install, status, run now, logs, remove, each Telegram warning and what to do, why runs are missed with the PC off and how catch-up works, and that events.json is committed by the developer. The card now names schedule.ps1, the scheduled command and var/. | commit: - | tasks/T5.md | logs/T5.md
- T6 — developer installs the real scheduled task | Done: real Telegram gap warning sent from a backdated state copy; install and scheduler-started run await the developer. Summary: A scratch script sent one real "[PRUEBA T6]" gap warning through the T2 alert path using a copy of the monitor state backdated 25 hours; the real state file was checked unchanged. The developer now installs the job and leaves it to run on its own once. | commit: - | tasks/T6.md | logs/T6.md
- T7 — phase cleanup | Done: .run/1.4 now holds only logs/t2c1.log (working note, the close deletes it); T6 warn_test.py (one-time check) and monitor.copy.json deleted; empty t2/, t3/ removed; ConciertosTest not registered. | commit: - | tasks/T7.md | logs/T7.md

## Decisions that still bind
-

## Rules proposed
- (none)

## Cookbook entries added
- (none)

## Research
R1.1-001 | phase 1.4 plan Interfaces section (scheduled PC runs and alerts) | Interfaces a phase 1.4 scheduled run and run monitor would touch (conciertos) | conciertos, cli, run, telegram, store, events-json, tests, pyproject, gitignore, scheduling, titles | retriever-code | 2026-11-27 | 84 lines
R1.1-002 | Phase 1.4 plan. Free Task Scheduler setup for `.venv\Scripts\python.exe -m conciertos run` twice a day on a non-always-on Windows 11 Home PC, with missed-run catch-up, install/check/remove, and Telegram failure alerts. | Windows 11 Home scheduled run of conciertos (twice daily, catch-up) + Telegram alerts | phase-1.4, scheduler, windows, telegram, healthchecks, research | retriever-web | 2026-11-27 | 88 lines

## Audit
- seed: median 26k, max 26k, n=7 (phase 1.4)
- previous phase 1.3: median 25k, growth 3.6%
- CLAUDE.md: 1229 bytes (unchanged)
- .claude/skills/pa-external-agents/SKILL.md: 11804 bytes (unchanged)
- .claude/skills/pa-planning/SKILL.md: 9158 bytes (unchanged)
- .claude/skills/project-architect/SKILL.md: 14701 bytes (unchanged)
- .claude-state/memory/MEMORY.md: 161 bytes (unchanged)
- HOW_WE_WORK.md: 7170 bytes
- cookbook/INDEX.md: 771 bytes
- rules/INDEX.md: 2963 bytes
### Carry audit — phase 1.4 (2026-11-27T17:45:02Z → open UTC, 2 sessions, 86 requests)
- beside 1.4: session f1baf582 $0.00 (0 turns), not attributed
- beside 1.4: session 7b4c14a0 $0.23 (6 turns), not attributed
- beside 1.4: session 75b44410 $0.00 (0 turns), not attributed

| file (read) | chars | n |
|---|---|---|
| tracker.ps1 | 26.4k | 3 |
| run.py | 23.0k | 4 |
| telegram.py | 11.6k | 2 |
| cli.py | 9.7k | 3 |
| latiquetera.py | 8.2k | 1 |
| monitor.py | 7.8k | 2 |
| store.py | 7.4k | 1 |
| test_latiquetera.py | 4.6k | 1 |
| T7.md | 3.5k | 1 |
| teatrometropolitano.py | 3.1k | 1 |
| file (write) | chars | n |
|---|---|---|
| test_scheduled.py | 4.7k | 1 |
| scheduled.py | 4.4k | 1 |
| scheduling.md | 4.2k | 1 |
| monitor.py | 3.6k | 1 |
| schedule.ps1 | 3.6k | 1 |
| test_monitor.py | 2.8k | 1 |
| run.py | 978 | 2 |
| cli.py | 556 | 2 |
| result kind | chars | n |
|---|---|---|
| Read | 135.9k | 47 |
| other | 101.6k | 49 |
| tools/plan_edit.py | 51.8k | 10 |
| bash other | 39.5k | 38 |
| Grep | 12.9k | 7 |
| Glob | 1.4k | 5 |
| run.sh | 1.3k | 5 |
| tools/card.py | 1.1k | 1 |
| Agent | 1.1k | 1 |
| Write | 948 | 6 |
- whole reads over 20.0k: 0
- seed floor: retriever-code 5,755 (n 4, prev 5,755) · retriever-digest 5,726 (n 2, prev 5,726) · retriever-web 4,303 (n 6, prev 4,303)
- outline credit: 0 outlines · 0 followed by a ranged read · 0 chars credited
- warm pings: 0 pings over 0 runs, 0 warmed waits over the TTL, rewrites across warmed waits 0, waits past the cap 0, cost: pings $0.0000 + relay $0.0000 + re-arm $0.0000 = $0.0000 vs rewrites replaced $0.0000, cheaper than one rewrite: n/a, undelivered 0
- toasts by cause (waiting): question 0, review 1, replan 0, permission 0, input 6, crash 0, idle 0, stop 0, subagent-stop 0, model 0, other 0
- router turns by cause: loop 65, relay 0, re-arm 0, other 6, relay cost $0.0000
- retriever re-asks: 0 of 0 retriever briefs repeat a lookup of the same run
- noise: 7 lines 392 chars — No such file or directory: 4 lines/235, usage: : 3 lines/157
- price: read $0.17/Mtok · 1h write $6.64/Mtok · output $16.61/Mtok (phase model mix)
- median requests after a read: 0
- carry/request: 4059 chars, 86 requests (prev 5429 chars, 197 requests, growth -25.2%)

## Agent runs
- T6 | pa-claude | partner | claude-sonnet-5-5 | medium | ctx 189k | $2.810 | saved $7.49 | completed | parent c249b089
- T1 | pa-expert | expert | claude-opus-5-5 | low | ctx 40k | $0.359 | saved - | completed | parent c249b089
- T2 | pa-expert | expert | claude-opus-5-5 | low | ctx 41k | $0.337 | saved $0.10 | completed | parent c249b089
- T2 | pa-coder | coder | claude-sonnet-5-5 | medium | ctx 40k | $0.216 | saved - | completed | parent a5cf98ce
- T3 | pa-expert | expert | claude-opus-5-5 | low | ctx 37k | $0.309 | saved - | completed | parent c249b089
- T4 | pa-expert | expert | claude-opus-5-5 | low | ctx 40k | $0.339 | saved - | completed | parent c249b089
- T5 | pa-expert | expert | claude-opus-5-5 | low | ctx 43k | $0.412 | saved - | completed | parent c249b089
- T6 | pa-expert | expert | claude-opus-5-5 | low | ctx 38k | $0.304 | saved - | completed | parent c249b089
- T7 | pa-claude | partner | claude-opus-5-5 | medium | ctx 84k | $1.183 | saved - | completed | parent 63ca2d4f
- T7 | pa-expert | expert | claude-opus-5-5 | low | ctx 34k | $0.346 | saved - | completed | parent 63ca2d4f

## Discussions
- (none)

## Deferred
- from T7: nothing. (unconsumed)

## Changes
- 2026-11-27 router: T1 next -> done
- 2026-11-27 router: T2 next -> done
- 2026-11-27 router: T3 next -> done
- 2026-11-27 router: T4 next -> done
- 2026-11-27 router: T5 next -> done
- 2026-11-30 partner: T6 next -> done — Developer confirmed: Task Scheduler logon run 2026-11-30 09:27, result 0, all 7 sources OK, Telegram alert received
- 2026-11-30 router: T7 next -> done

## Plain-English Recap
Phase 1.4 closed. Built: src/conciertos/monitor.py (var/monitor.json: per-source failure streaks, warn on 2nd consecutive FAIL, recovery notice, 24 h gap warning once per gap); `conciertos scheduled` (lock var/scheduled.lock, daily log var/logs/run-YYYY-MM-DD.log kept 30 days, skip if a run finished <3 h ago, Telegram new concerts + warnings, redacted crash alert, exit 1); norm_title drops n°/n.°/nº/no. before a number and a trailing parenthesis (Filarmed pair merges); scripts/schedule.ps1 install/status/run/remove (task ConciertosTracker, user-level, logged-on only, no admin, catch-up after missed start, +2 min after logon); docs/ops/scheduling.md beginner guide; var/ gitignored; 81 tests pass. Milestone verified: scheduler-started logon run 2026-11-30 09:27, result 0, 7 sources OK, 112 stored, 7 merged, Telegram alert received; [PRUEBA T6] gap warning received 2026-11-27. Developer added 12:00 after the tasks (commit 350eab3): runs now 08:00, 12:00, 20:00 + logon. Old prototype task LiveRadar_Conciertos (tracker.ps1 in .gemini/antigravity scratch) disabled, not deleted; old web Conciertos/index.html now stale. Open: data/events.json changes every run and is committed by the developer; public vs private repo at 1.5; developer wants the web (dashboard) next in 1.5, improved over the old Conciertos/index.html; GENERATION_PLAN 1.4 line still says "twice a day".
