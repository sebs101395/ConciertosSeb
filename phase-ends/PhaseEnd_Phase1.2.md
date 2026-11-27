# PhaseEnd — Phase 1.2: Real data: dates, venues, prices, one record per concert
Approved: 2026-11-27 | Closed: 2026-11-27 | Planner: claude-sonnet-5-5/medium | Tasks: 11 done, 0 superseded

## Milestone
Milestone: on a fresh run from the PC no event shows "Consultar fecha" without a `date_status` reason, TuBoleta, Ticketmaster and La Tiquetera events carry their real venue (or a `venue_status` reason), and the same concert sold on two sites appears once with both links: a fixture test proves the merge and `conciertos run --no-telegram` prints parsed / stored / merged / removed counts and a per-source health line counted after de-duplication.
Confirmed by the developer at the close.

## Tasks
- T1 — one polite HTTP client for every source | Done: `conciertos.http.make_client()` is the only client; per-host >= 2 s gap, UA and 20 s timeout set once; La Tiquetera's two GETs now spaced. Summary: Every request to a ticket site now goes through one shared client that identifies us honestly, gives up after 20 seconds and waits at least 2 seconds between two requests to the same site. La Tiquetera used to hit its site twice with no pause; now it waits. Future detail-page fetches get the same politeness for free. | commit: - | tasks/T1.md | logs/T1.md
- T2 — probe detail pages and save them as fixtures | Done: 7 detail pages saved via the T1 client; per-source data paths below. Ticketmaster served neither a 403 nor a block page (all 200). Summary: We downloaded real event pages from each ticket site once and saved them as test files. Every site puts the key facts in a machine-readable block (JSON-LD), with gaps noted below. Ticketmaster was not blocked: its "suspicious activity" text is a hidden message that is always in the page. | commit: - | tasks/T2.md | logs/T2.md
- T3 — record v2: new id scheme, richer fields, health after de-dup | Done: `model.make_id` (md5 source|URL path, title fallback) + Event v2 fields; events.json version 2 with v1 migration; HEALTH counted after de-dup. Summary: Each concert now gets its id from its ticket page address instead of its title, so shows that share a title no longer merge. The record has room for venue, real date, time, price, image and status. Old data files upgrade on their own and keep their first-seen dates. The health count now counts each event once, so Ticketmaster's doubled cards are no longer counted twice. | commit: 5c70dc7 | tasks/T3.md | logs/T3.md
- T4 — TuBoleta real dates, venue and price from event pages | Done: TuBoleta events get date, time, venue, lowest price and image from the detail page; the listing date slot is ignored; detail GETs are cached for 7 days. Summary: TuBoleta's list page showed the same fake date on every concert, so we now open each concert's own page to read the real date, time, place and cheapest price (ticket price plus fee). A concert's page is read again only if it was never read or was read over a week ago, so runs stay short. If a page has no readable date, the event says why. | commit: 26de333 | tasks/T4.md | logs/T4.md
- T5 — Ticketmaster real venue and date from event pages | Done: ticketmaster.enrich fetches detail pages (7-day cache, 2 s gap); venue/date/time/price/image from page; 403 or missing JSON-LD -> date_status=venue_status=blocked; listing health untouched. Summary: Ticketmaster concerts now show the real venue and date from each event page. When the site blocks us, the event is marked blocked (keeping any earlier good details) instead of failing the run. | commit: 9da54fd | tasks/T5.md | logs/T5.md
- T6 — La Tiquetera real venue, date and price from event pages | Done: La Tiquetera events get date, time, venue, lowest price, image, status from the detail page; organizer pages followed. Summary: Each La Tiquetera concert now shows its real date, time, venue and cheapest ticket still on sale, read from the event's own page. When the listing points to an organizer page, we follow it to the event. The city always comes from the listing, never from the page's location picker. | commit: 879cc62 | tasks/T6.md | logs/T6.md
- T7 — one record per concert across ticket sites | Done: `store.concerts(events)` groups link records into `Concert` records written as `concerts` in events.json; Telegram "new" = new concert; run prints COUNTS. Summary: When the same show is sold on two ticket sites, it is now one concert with both ticket links, each keeping its own site, address and cheapest price. Two dates of a tour stay two concerts. A new ticket link for a concert we already know no longer triggers an alert. Each run now prints how many links it read, how many concerts it stored and how many links were merged. Match rule (for 1.6 to measure): two links are the same concert when their normalized titles, normalized cities and dates are equal and the date is known. Normalizing strips accents, lowercases, drops punctuation, the city's words, 20xx years and the filler words en, concierto, tour, gira, colombia, live, medellin, bogota. If nothing is left, all the words are kept. Venue is the tie-break inside such a group: a link joins the first concert (links ordered by first_seen, source, id) whose known venue words share a word with its own. When either venue is unknown, the link joins anyway. A venue is unknown when it is empty or a listing placeholder ("Por definir", "La Tiquetera", "Ver en boletería ..."). Venue words drop de/del/la/el/los/las/y/the and city words. Undated links never merge. | commit: bd18452 | tasks/T7.md | logs/T7.md
- T8 — mark removed, past and sold-out concerts | Done: links missing from an OK source run get `status="removed"` (kept); `Concert.status` derived: removed / past / sold_out / active; COUNTS prints `removed N`. Summary: When a ticket site works but no longer lists a link we had, that link is now marked removed instead of disappearing or staying active. A site that fails changes nothing. A concert counts as removed only when every one of its links is gone; one whose date is before today counts as past; it counts as sold out only when La Tiquetera says "Agotado" on every link still listed. Each run prints how many concerts are removed. | commit: - | tasks/T8.md | logs/T8.md
- T9 — Telegram alert for the new record and a real send | Done: alert per new concert shows title, city · venue, ISO date + time (or `date_raw (reason)`), every link `source · price`; test-telegram sends a sample alert. Summary: Each new concert in the Telegram message now lists every ticket site selling it, each with its link and cheapest price ("desde $120.000 COP" or "precio no publicado"). The date is the real date and time; when it is unknown the message says why (fecha no publicada, página bloqueada, fecha ilegible, fecha sin revisar). The test command now sends a sample alert so the developer can see the real layout on the phone. | commit: - | tasks/T9.md | logs/T9.md
- T10 — milestone run on the PC | Done: real run on the PC prints HEALTH (post de-dup) and COUNTS parsed 80 / stored 80 / merged 0 / removed 0; check lists both empty. Summary: The tracker ran against the three live sites from this PC with Telegram off. All three sources answered (TuBoleta 46, Ticketmaster 24, La Tiquetera 10), 80 concerts were stored, none merged across sources and none removed. A check confirmed every undated concert says why its date is missing and every concert with a generic venue says why. | commit: - | tasks/T10.md | logs/T10.md
- T11 — phase cleanup | Done: nothing tracked points into .run/1.2/; the milestone log lives at phase-ends/current/logs/T10.m12.log. Summary: Checked the phase scratch folder for anything the project still needs. Only the milestone run's log was cited by tracked files; it moved into the phase logs and the references follow. The rest is disposable run output for the close to delete. | commit: c70738e | tasks/T11.md | logs/T11.md

## Decisions that still bind
- T1 — throttling lives in an httpx `request` event hook keyed by host, not in sources; any new fetch (detail pages T4-T6) must use a client from `conciertos.http.make_client` and must not add its own sleeps.
- T3 — date_status closed set = ok, not_on_page, blocked, parse_failed, not_fetched (default); status = active, sold_out, removed.
- T3 — id = md5(f"{source}|{url path lower, no trailing /}")[:16]; when the path is empty: md5 of normalized source|city|title.
- T4 — a source may expose `enrich(events, previous, client, now_iso, sleep)`; run.scrape calls it after de-dup; T5/T6 reuse this hook.
- T5 — venue_status uses the DATE_STATUSES value set.
- T7 — `events` (per-link records) stays the source of truth and the detail cache; `concerts` in events.json is derived on every save and never read back; VERSION stays 2.
- T7 — a concert is new when every one of its links is new this run; the Event that stands for it is its first link with a known venue, else its first link.
- T8 — concert status precedence removed > past > sold_out > active; past = `date < today` (Bogotá date), undated never past.
- T8 — sold_out only from a link's `status="sold_out"`, set today only by La Tiquetera `a.event-date-sold-out` "Agotado" (T2); Ticketmaster empty offers are not used.
-

## Rules proposed
- (none)

## Cookbook entries added
C0002 | Detect anti-bot blocks by absent JSON-LD, not by phrase | scraping,anti-bot,ticketmaster | 2026-11-27 | 1.2/T5 | -

## Research
R1.1-001 | phase 1.2 plan, Interfaces section (src/conciertos/** and tests/**) | Concert tracker package interfaces (for phase 1.2 Interfaces section) | conciertos, interfaces, store, merge, event-id, health, sources, telegram, tests | retriever-code | 2026-11-27 | 84 lines
R1.1-002 | what phase 1.2 (dates, venues, prices, cross-source dedupe, removed-event marking, new id scheme) needs from 1.1 (T1-T10, PhaseEnd, decisions, cloud-probe) | Phase 1.1 task summaries: inputs for phase 1.2 planning | phase-1.2, phase-1.1, tuboleta, ticketmaster, latiquetera, store, telegram, event-id, health, dedupe | retriever-digest | 2026-11-27 | 34 lines
R1.1-003 | Phase 1.2 plan, concert tracker detail-page fetches (TuBoleta, Ticketmaster CO, La Tiquetera) | Colombia ticket sites: where event date/venue/price/sold-out live on detail pages | research, scraping, colombia, tuboleta, ticketmaster, latiquetera, robots | retriever-web | 2026-11-27 | 51 lines

## Audit
- seed: median 24k, max 25k, n=11 (phase 1.2)
- previous phase 1.1: median 24k, growth 1.5%
- CLAUDE.md: 1229 bytes (unchanged)
- .claude/skills/pa-external-agents/SKILL.md: 11804 bytes (unchanged)
- .claude/skills/pa-planning/SKILL.md: 9158 bytes (unchanged)
- .claude/skills/project-architect/SKILL.md: 14701 bytes (unchanged)
- .claude-state/memory/MEMORY.md: 161 bytes (unchanged)
- HOW_WE_WORK.md: 6595 bytes
- cookbook/INDEX.md: 518 bytes
- rules/INDEX.md: 2963 bytes
### Carry audit — phase 1.2 (2026-11-27T15:59:05Z → open UTC, 1 sessions, 159 requests)

| file (read) | chars | n |
|---|---|---|
| tracker.ps1 | 26.4k | 3 |
| tuboleta.py | 11.0k | 3 |
| test_store.py | 6.0k | 2 |
| tuboleta.py | 4.1k | 2 |
| model.py | 3.1k | 3 |
| run.py | 2.7k | 1 |
| latiquetera.py | 2.0k | 2 |
| ticketmaster.py | 2.0k | 1 |
| store.py | 1.8k | 1 |
| model.py | 1.5k | 1 |
| file (write) | chars | n |
|---|---|---|
| store.py | 3.8k | 3 |
| T7.md | 3.4k | 1 |
| test_store.py | 2.4k | 1 |
| model.py | 2.1k | 2 |
| T3.md | 1.9k | 1 |
| T7.md | 1.5k | 1 |
| run.py | 682 | 1 |
| latiquetera.py | 491 | 1 |
| result kind | chars | n |
|---|---|---|
| bash other | 185.3k | 80 |
| tools/plan_edit.py | 86.7k | 12 |
| Read | 65.1k | 33 |
| run.sh | 8.2k | 12 |
| Agent | 4.3k | 4 |
| other | 2.9k | 36 |
| tools/task_log.py | 1.9k | 6 |
| tools/commit_task.sh | 1.7k | 6 |
| Edit | 1.7k | 14 |
| tools/check_events.py | 712 | 1 |
- whole reads over 20.0k: 0
- seed floor: retriever-code 5,646 (n 2, prev 5,646) · retriever-digest 5,717 (n 1, prev 5,717) · retriever-web 4,140 (n 3, prev 4,140)
- outline credit: 0 outlines · 0 followed by a ranged read · 0 chars credited
- warm pings: 0 pings over 0 runs, 0 warmed waits over the TTL, rewrites across warmed waits 0, waits past the cap 0, cost: pings $0.0000 + relay $0.0000 + re-arm $0.0000 = $0.0000 vs rewrites replaced $0.0000, cheaper than one rewrite: n/a, undelivered 0
- toasts by cause (waiting): question 0, review 2, replan 0, permission 0, input 1, crash 0, idle 0, stop 0, subagent-stop 0, model 0, other 0
- router turns by cause: loop 87, relay 0, re-arm 0, other 2, relay cost $0.0000
- retriever re-asks: 0 of 0 retriever briefs repeat a lookup of the same run
- noise: 2 lines 129 chars — No such file or directory: 2 lines/129
- price: read $0.16/Mtok · 1h write $6.22/Mtok · output $15.55/Mtok (phase model mix)
- median requests after a read: 0
- carry/request: 2268 chars, 159 requests (prev 3682 chars, 137 requests, growth -38.4%)

## Agent runs
- T11 | pa-claude | partner | claude-sonnet-5-5 | medium | ctx 138k | $1.700 | saved $3.66 | completed | parent c249b089
- T1 | pa-expert | expert | claude-opus-5-5 | low | ctx 44k | $0.405 | saved - | completed | parent c249b089
- T2 | pa-expert | expert | claude-opus-5-5 | low | ctx 46k | $0.511 | saved - | completed | parent c249b089
- T3 | pa-expert | expert | claude-opus-5-5 | low | ctx 38k | $0.305 | saved $0.35 | completed | parent c249b089
- T3 | pa-coder | coder | claude-sonnet-5-5 | medium | ctx 38k | $0.215 | saved - | completed | parent afe4a41a
- T4 | pa-expert | expert | claude-opus-5-5 | low | ctx 42k | $0.365 | saved $0.41 | completed | parent c249b089
- T4 | pa-coder | coder | claude-sonnet-5-5 | medium | ctx 44k | $0.223 | saved - | completed | parent ae52bacf
- T5 | pa-expert | expert | claude-opus-5-5 | low | ctx 43k | $0.397 | saved $0.12 | completed | parent c249b089
- T5 | pa-coder | coder | claude-sonnet-5-5 | medium | ctx 34k | $0.141 | saved - | completed | parent af16aa63
- T6 | pa-expert | expert | claude-opus-5-5 | low | ctx 46k | $0.449 | saved $0.09 | completed | parent c249b089
- T6 | pa-coder | coder | claude-sonnet-5-5 | medium | ctx 35k | $0.153 | saved - | completed | parent ac3ffc45
- T7 | pa-expert | expert | claude-opus-5-5 | low | ctx 61k | $0.837 | saved - | completed | parent c249b089
- T8 | pa-expert | expert | claude-opus-5-5 | low | ctx 47k | $0.428 | saved - | completed | parent c249b089
- T9 | pa-expert | expert | claude-opus-5-5 | low | ctx 51k | $0.618 | saved - | completed | parent c249b089
- T10 | pa-expert | expert | claude-opus-5-5 | low | ctx 36k | $0.282 | saved - | completed | parent c249b089
- T11 | pa-expert | expert | claude-opus-5-5 | low | ctx 33k | $0.229 | saved - | completed | parent c249b089

## Discussions
- (none)

## Deferred
- from T11: nothing (unconsumed)

## Changes
- 2026-11-27 router: T1 next -> done
- 2026-11-27 router: T2 next -> done
- 2026-11-27 router: T3 next -> done
- 2026-11-27 router: T4 next -> done
- 2026-11-27 router: T5 next -> done
- 2026-11-27 router: T6 next -> done
- 2026-11-27 router: T7 next -> done
- 2026-11-27 router: T8 next -> done
- 2026-11-27 router: T9 next -> done
- 2026-11-27 router: T10 next -> done
- 2026-11-27 router: T11 next -> done

## Plain-English Recap
Phase 1.2 closed. Built: shared polite HTTP client (2 s per-host spacing, honest UA); new event id from ticket URL path (src/conciertos/model.py), data/events.json v2 with date, date_status, time, venue, venue_status, price_min, image, status; detail-page enrichment for TuBoleta, Ticketmaster CO (blocked detected by missing JSON-LD, never by the 'actividad sospechosa' text, cookbook C0002) and La Tiquetera, re-fetched only after 7 days; one concert record across ticket sites (match on normalized title+city+date, venue tie-break, undated links never merge); statuses removed/past/sold_out/active, nothing deleted; Telegram alert with venue, date or reason, per-site links and prices, real send confirmed by developer. Milestone run on the PC: 80 concerts (TuBoleta 46, Ticketmaster 24, La Tiquetera 10), 47 dated, 32 not on page, 1 parse_failed, merged 0 accepted, 43 tests pass. Ticketmaster detail pages were not blocked from the PC, so no Discovery API key is needed yet. Open: La Tiquetera lists Chia events under Bogota (recommend dropping); TuBoleta/La Tiquetera venues still not_fetched until next run; merged 0 to be spot-checked by eye; GENERATION_PLAN cloud wording (goal, 1.4, 1.5, 1.6, hosting) must be changed to PC scheduling when planning 1.4/1.5; public/private repo decision at 1.5; Telegram still shows only one link per concert in some paths (done in T9), cookbook entry for per-host spacing via httpx hook not yet banked.
