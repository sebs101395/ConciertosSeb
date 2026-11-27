# Phase history

Built by `tools/phaseend_index.py history` from the PhaseEnds and rebuilt at each close; never edited by hand. Each phase's PhaseEnd holds the rest.

## Phases

- 1.1 | 2026-11-27 | Python core and the three current sources | Phase 1.1 closed.

## This generation's recaps (1, newest first)

### 1.1: Python core and the three current sources (2026-11-27)

Phase 1.1 closed. Built the Python package (src/conciertos/) with three sources (TuBoleta 46, Ticketmaster CO 48, La Tiquetera 10 events), safe history with per-source HEALTH lines (failed or empty source keeps its old events, none marked new), Telegram alerts with token redaction, a manual cloud probe, 22 offline tests and a filled HOW_WE_WORK card. Cloud probe result: TuBoleta and La Tiquetera work from GitHub Actions, Ticketmaster returns 403 (cloud IPs blocked); developer decided all scheduled runs go on the PC via Windows Task Scheduler (affects phases 1.4 and 1.5 of GENERATION_PLAN). La Tiquetera kept as a source (no redirect). Open for later phases: event id merges same-title shows (80 of 104 stored) fix in 1.2; La Tiquetera missing 2 s delay; real Telegram send not yet tested (run conciertos test-telegram); package at src/conciertos/ because conciertos/ collides with Conciertos/ on Windows; GitHub remote origin set, developer pushes.
