# Phase history

Built by `tools/phaseend_index.py history` from the PhaseEnds and rebuilt at each close; never edited by hand. Each phase's PhaseEnd holds the rest.

## Phases

- 1.1 | 2026-11-27 | Python core and the three current sources | Phase 1.1 closed.
- 1.2 | 2026-11-27 | Real data: dates, venues, prices, one record per concert | Phase 1.2 closed.
- 1.3 | 2026-11-27 | More sources, one at a time | Phase 1.3 closed.

## This generation's recaps (1, newest first)

### 1.3: More sources, one at a time (2026-11-27)

Phase 1.3 closed. Seven sources switchable in sources.toml (one registry, HEALTH/COUNTS/UNIQUE lines per source; an OFF source keeps its stored links): TuBoleta, Ticketmaster CO, La Tiquetera (Chia and other out-of-scope towns dropped by card tag, detail address and title list), Teatro Metropolitano (music/opera only), Plaza Mayor (JSON, 0 concerts today, kept on), El Corazon de Bogota (formerly Movistar Arena), Idartes (Musica filter). Comfama dropped (Radware captcha), Teatro Mayor dropped (CloudFront 403 from the PC): blocked sources are never fought. Real PC run: all 7 OK, 106 parsed, 103 stored, 4 merged across sites (Camila, La Ultima del Ano, New Order, LP), 66 tests pass. Fixed venue_status not set on detail read. By-eye spot-check: merged 0 was correct before new sources. Cookbook C0003 (per-host spacing hook), C0004 (selectolax lexbor import). GENERATION_PLAN reworded for PC scheduling (two stale lines remain: title 'en la nube' and 1.5 ordering line). Open: Filarmed n.deg 12 pair not merged (title normalisation for n./n.deg and trailing parenthesis, later phase); public vs private repo to decide at 1.5; Idartes has no venue so it never merges.

### 1.2: Real data: dates, venues, prices, one record per concert (2026-11-27)

Phase 1.2 closed. Built: shared polite HTTP client (2 s per-host spacing, honest UA); new event id from ticket URL path (src/conciertos/model.py), data/events.json v2 with date, date_status, time, venue, venue_status, price_min, image, status; detail-page enrichment for TuBoleta, Ticketmaster CO (blocked detected by missing JSON-LD, never by the 'actividad sospechosa' text, cookbook C0002) and La Tiquetera, re-fetched only after 7 days; one concert record across ticket sites (match on normalized title+city+date, venue tie-break, undated links never merge); statuses removed/past/sold_out/active, nothing deleted; Telegram alert with venue, date or reason, per-site links and prices, real send confirmed by developer. Milestone run on the PC: 80 concerts (TuBoleta 46, Ticketmaster 24, La Tiquetera 10), 47 dated, 32 not on page, 1 parse_failed, merged 0 accepted, 43 tests pass. Ticketmaster detail pages were not blocked from the PC, so no Discovery API key is needed yet. Open: La Tiquetera lists Chia events under Bogota (recommend dropping); TuBoleta/La Tiquetera venues still not_fetched until next run; merged 0 to be spot-checked by eye; GENERATION_PLAN cloud wording (goal, 1.4, 1.5, 1.6, hosting) must be changed to PC scheduling when planning 1.4/1.5; public/private repo decision at 1.5; Telegram still shows only one link per concert in some paths (done in T9), cookbook entry for per-host spacing via httpx hook not yet banked.

### 1.1: Python core and the three current sources (2026-11-27)

Phase 1.1 closed. Built the Python package (src/conciertos/) with three sources (TuBoleta 46, Ticketmaster CO 48, La Tiquetera 10 events), safe history with per-source HEALTH lines (failed or empty source keeps its old events, none marked new), Telegram alerts with token redaction, a manual cloud probe, 22 offline tests and a filled HOW_WE_WORK card. Cloud probe result: TuBoleta and La Tiquetera work from GitHub Actions, Ticketmaster returns 403 (cloud IPs blocked); developer decided all scheduled runs go on the PC via Windows Task Scheduler (affects phases 1.4 and 1.5 of GENERATION_PLAN). La Tiquetera kept as a source (no redirect). Open for later phases: event id merges same-title shows (80 of 104 stored) fix in 1.2; La Tiquetera missing 2 s delay; real Telegram send not yet tested (run conciertos test-telegram); package at src/conciertos/ because conciertos/ collides with Conciertos/ on Windows; GitHub remote origin set, developer pushes.
