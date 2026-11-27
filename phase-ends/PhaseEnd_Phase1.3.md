# PhaseEnd — Phase 1.3: More sources, one at a time
Approved: 2026-11-27 | Closed: 2026-11-27 | Planner: claude-sonnet-5-5/medium | Tasks: 14 done, 0 superseded

## Milestone
Milestone: each new source (Teatro Metropolitano, Plaza Mayor, El Corazón de Bogotá / Movistar Arena, Idartes, and Comfama and Teatro Mayor where their checks pass) is a toggle in `sources.toml`, has a fixture test and a HEALTH line, La Tiquetera no longer stores Chía events, and a real run on the PC (`.venv/Scripts/python.exe -m conciertos run --no-telegram`) prints HEALTH for every source and a UNIQUE line per source counting the concerts only that source has.
Confirmed by the developer at the close.

## Tasks
- T1 — source toggles in sources.toml, one registry, UNIQUE count per source | Done: `sources.toml` switches each source on/off; run and probe share `run.registry()`; run prints `HEALTH <n> OFF` and `UNIQUE <n> N`. Summary: Each source can now be turned off in a small file at the project root without touching code. A source that is off is skipped, and the concerts it found before stay as they were. Every run now also says how many concerts only each source finds, which shows which sources earn their place. | commit: - | tasks/T1.md | logs/T1.md
- T2 — drop La Tiquetera events outside Medellín and Bogotá (Chía) | Done: La Tiquetera events take their city from the card's town tag or the detail JSON-LD address; other towns (Chía) are not stored. Summary: La Tiquetera's Bogotá search also lists events in Chía, which were being saved as Bogotá. Each event's own town is now read from the listing card and, failing that, from the event page's address, and events in any other town are skipped. Links stored earlier for such events get marked removed on the next good run, as usual. | commit: - | tasks/T2.md | logs/T2.md
- T3 — titles command and by-eye spot-check of merged 0 | Done: `python -m conciertos titles` lists every concert not removed, sorted by date, city and normalized title; a fixture test covers the order; 52 tests pass. Summary: A new command prints the stored concerts one per line so that near-duplicate shows from different ticket sites sit next to each other. On today's data (80 concerts) no two dated lines from different sites look like the same show, so "merged 0" looks true. The 33 undated concerts can never merge by design and wait for dates. | commit: - | tasks/T3.md | logs/T3.md
- T4 — cookbook entry for per-host spacing through an httpx request hook | Done: cookbook C0003 (httpx per-host spacing hook) and C0004 (selectolax lexbor import) exist with index lines. Summary: The polite-visitor throttle (one hook in the shared HTTP client that waits 2 s between requests to the same site) is now written up as a reusable technique with its test trick and pitfalls. The selectolax import pitfall from phase 1.2 is banked too, as the task note asked. | commit: - | tasks/T4.md | logs/T4.md
- T5 — GENERATION_PLAN wording to PC scheduling | Done: GENERATION_PLAN.md goal, done-criteria, 1.4, 1.5 scope, 1.6 milestone, 1.4 ordering line, Hosting decision rewritten for PC scheduling (R2); status fields untouched. | commit: - | tasks/T5.md | logs/T5.md
- T6 — Teatro Metropolitano source (Medellín) | Done: `teatrometropolitano` source parses the Medellín listing, keeps music only, is on in `sources.toml`; live run `HEALTH teatrometropolitano OK 6 items 8 kept 6`. Summary: Teatro Metropolitano's concerts now enter the tracker. The site lists eight shows; six are music and are kept, dance and children's shows are dropped. Health now shows how many listing items were seen and how many kept. | commit: 368eae5 | tasks/T6.md | logs/T6.md
- T7 — Plaza Mayor source (Medellín, JSON) | Done: `plazamayor` source reads the Events Calendar JSON (start_date today, paged), keeps music only, is on in `sources.toml`; live run `HEALTH plazamayor OK 0 items 5 kept 0`. Summary: Plaza Mayor's event calendar is now checked on every run. Today it lists five events (a pet fair, Comic Con, a brand bazaar) and none are concerts, so nothing is kept, but the source reports OK because the site answered. A concert listed there later will be picked up automatically. | commit: 872a920 | tasks/T7.md | logs/T7.md
- T8 — El Corazón de Bogotá (Movistar Arena) source | Done: `elcorazon` source live (HEALTH elcorazon OK 12), on in `sources.toml`, 4 fixture tests; gate 62 passed. Summary: The Bogotá arena now formerly called Movistar Arena is scraped from its new site. Dates and show times come from each event's own page, re-read at most weekly, and the venue is the page's own name. | commit: 3cb8235 | tasks/T8.md | logs/T8.md
- T9 — Idartes agenda source (Bogotá) | Done: `idartes` source live (HEALTH idartes OK 9 items 9 kept 9), on in `sources.toml`, 3 fixture tests; gate 65 passed. Summary: Free and public concerts from Bogotá's arts institute agenda are now tracked. Only the music category is read, and each event links to its Idartes page because these events sell no tickets. | commit: 7660bd6 | tasks/T9.md | logs/T9.md
- T10 — Comfama agenda source (Medellín), if its check passes | Done: Comfama dropped at the check: `www.comfama.com/agenda` redirects the polite client to a Radware bot-manager captcha; no code added. Summary: Before building the Comfama source we checked, from the PC with the project's honest client, whether the site lets automated readers in. Robots.txt allows the agenda, but the page itself sends us to an anti-bot captcha page. Our rule is that a blocked source is never fought, so Comfama is not added and nothing in the code changed. | commit: - | tasks/T10.md | logs/T10.md
- T11 — Teatro Mayor source (Bogotá), if the PC can read it | Done: Teatro Mayor checked from the PC: CloudFront 403 on robots.txt, homepage and /es/programacion; dropped, no code added. Summary: The PC cannot read the Teatro Mayor site: every page, including the robots file, returns a CloudFront "403 request could not be satisfied" page to our honest client. A blocked source is never fought, so no module was added. Its tickets are reportedly sold on TuBoleta, which we already scrape, so little is lost. | commit: - | tasks/T11.md | logs/T11.md
- T12 — milestone run on the PC | Done: real PC run prints HEALTH/COUNTS/UNIQUE for all 7 sources; venue_status bug fixed so no active TuBoleta/La Tiquetera event is not_fetched. Summary: The tracker ran for real on the PC with all seven sources switched on; every source reported OK and 103 concerts were stored, 4 of them merged across sites. The run exposed a small defect: three sources found the venue but never marked it as found, so it looked missing; that is fixed and tested. Plaza Mayor added no concerts (its 5 events are not concerts). | commit: - | tasks/T12.md | logs/T12.md
- T13 — phase cleanup | Done: the 3 run logs tracked docs cite now live in phase-ends/current/logs/evidence-1.3/; nothing tracked points into the 1.3 scratch folder except the plan's own T13 text. Summary: The phase's scratch folder held three run logs that earlier summaries and review notes cite as evidence. They were moved into the phase's tracked logs so they survive the close, and the citations were updated. The rest of the scratch is one-off check scripts the close can delete. | commit: - | tasks/T13.md | logs/T13.md
- T14 — Drop La Tiquetera events whose title names a town outside Medellín/Bogotá | Done: yes, all done-when items met | commit: - | tasks/T14.md | logs/T14.md

## Decisions that still bind
- T1 — a new source module needs its line in `sources.toml` or every run and probe stops (exit 2, message names both sides).
-

## Rules proposed
- (none)

## Cookbook entries added
C0003 | Per-host request spacing via an httpx request hook | httpx,scraping,politeness,testing | 2026-11-27 | 1.3/T4 | R1.1-002
C0004 | selectolax 1.0.2: use selectolax.lexbor LexborHTMLParser | selectolax,scraping,import | 2026-11-27 | 1.3/T4 | 1.2/T2

## Research
R1.1-001 | Exact signatures and record shapes a phase adding concert sources touches (run.py, source contract, model, store, http, cli, tests, pyproject, telegram) | Concert source interfaces (for phase 1.3 Interfaces section) | conciertos, sources, interfaces, phase-1.3, research | retriever-code | 2026-11-27 | 80 lines
R1.1-002 | what phase 1.3 (more concert sources, one at a time) must reuse or fix from phase 1.2 task summaries T1-T11 | Phase 1.2 carry-forward for the phase 1.3 planner | phase-1.3, phase-1.2, scraping, detail-pages, httpx, rate-limit, la-tiquetera, chia, merge, cookbook, tests | retriever-digest | 2026-11-27 | 60 lines
R1.1-003 | phase 1.3 candidate sources for Bogota concert tracker | Bogota concert listing sources: format, fields, robots, overlap; Ticketmaster Discovery CO coverage | bogota, concerts, sources, movistar-arena, idartes, teatro-mayor, ticketmaster-discovery, robots | retriever-web | 2026-11-27 | 44 lines
R1.1-004 | phase 1.3 candidate sources for Medellin concert tracker | Medellin concert listing sources: format, fields, robots, overlap (verified live) | medellin, concerts, sources, tribe-events, robots, tuboleta | retriever-web | 2026-11-27 | 52 lines

## Audit
- seed: median 25k, max 26k, n=14 (phase 1.3)
- previous phase 1.2: median 24k, growth 3.0%
- CLAUDE.md: 1229 bytes (unchanged)
- .claude/skills/pa-external-agents/SKILL.md: 11804 bytes (unchanged)
- .claude/skills/pa-planning/SKILL.md: 9158 bytes (unchanged)
- .claude/skills/project-architect/SKILL.md: 14701 bytes (unchanged)
- .claude-state/memory/MEMORY.md: 161 bytes (unchanged)
- HOW_WE_WORK.md: 6774 bytes
- cookbook/INDEX.md: 771 bytes
- rules/INDEX.md: 2963 bytes
### Carry audit — phase 1.3 (2026-11-27T17:03:34Z → open UTC, 1 sessions, 197 requests)

| file (read) | chars | n |
|---|---|---|
| tracker.ps1 | 26.4k | 3 |
| latiquetera.py | 24.7k | 3 |
| test_latiquetera.py | 13.9k | 3 |
| run.py | 10.9k | 2 |
| run.py | 7.0k | 3 |
| elcorazon.py | 6.7k | 1 |
| teatrometropolitano.py | 6.2k | 2 |
| T7.md | 3.5k | 1 |
| model.py | 3.4k | 3 |
| test_store.py | 3.0k | 1 |
| file (write) | chars | n |
|---|---|---|
| run.py | 647 | 1 |
| latiquetera.py | 563 | 1 |
| GENERATION_PLAN.md | 527 | 1 |
| result kind | chars | n |
|---|---|---|
| bash other | 198.0k | 101 |
| Read | 129.0k | 46 |
| tools/plan_edit.py | 91.0k | 15 |
| tools/task_log.py | 10.1k | 19 |
| Grep | 10.0k | 10 |
| run.sh | 5.8k | 12 |
| other | 4.4k | 50 |
| Agent | 4.3k | 4 |
| tools/cookbook_add.sh | 2.2k | 1 |
| tools/run_cleanup.py | 611 | 3 |
- whole reads over 20.0k: 0
- seed floor: retriever-code 5,738 (n 3, prev 5,738) · retriever-digest 5,726 (n 2, prev 5,726) · retriever-web 4,257 (n 5, prev 4,257)
- outline credit: 0 outlines · 0 followed by a ranged read · 0 chars credited
- warm pings: 0 pings over 0 runs, 0 warmed waits over the TTL, rewrites across warmed waits 0, waits past the cap 0, cost: pings $0.0000 + relay $0.0000 + re-arm $0.0000 = $0.0000 vs rewrites replaced $0.0000, cheaper than one rewrite: n/a, undelivered 0
- toasts by cause (waiting): question 0, review 1, replan 0, permission 0, input 2, crash 0, idle 0, stop 0, subagent-stop 0, model 0, other 0
- router turns by cause: loop 95, relay 0, re-arm 0, other 2, relay cost $0.0000
- retriever re-asks: 0 of 0 retriever briefs repeat a lookup of the same run
- noise: 8 lines 360 chars — No such file or directory: 5 lines/248, usage: : 3 lines/112
- price: read $0.14/Mtok · 1h write $5.72/Mtok · output $14.30/Mtok (phase model mix)
- median requests after a read: 0
- carry/request: 2319 chars, 197 requests (prev 5500 chars, 159 requests, growth -57.8%)
- flag: 2 whole-plan reads by pa-claude

## Agent runs
- T14 | pa-claude | partner | claude-sonnet-5-5 | medium | ctx 171k | $2.405 | saved $7.00 | completed | parent c249b089
- T1 | pa-expert | expert | claude-opus-5-5 | low | ctx 49k | $0.521 | saved - | completed | parent c249b089
- T2 | pa-expert | expert | claude-opus-5-5 | low | ctx 51k | $0.578 | saved - | completed | parent c249b089
- T3 | pa-expert | expert | claude-opus-5-5 | low | ctx 45k | $0.438 | saved - | completed | parent c249b089
- T4 | pa-expert | expert | claude-opus-5-5 | low | ctx 35k | $0.254 | saved - | completed | parent c249b089
- T5 | pa-expert | expert | claude-opus-5-5 | low | ctx 35k | $0.267 | saved - | completed | parent c249b089
- T6 | pa-expert | expert | claude-opus-5-5 | low | ctx 39k | $0.312 | saved $0.15 | completed | parent c249b089
- T6 | pa-coder | coder | claude-sonnet-5-5 | medium | ctx 43k | $0.237 | saved - | completed | parent ab830ecf
- T7 | pa-expert | expert | claude-opus-5-5 | low | ctx 43k | $0.378 | saved $0.00 | completed | parent c249b089
- T7 | pa-coder | coder | claude-sonnet-5-5 | medium | ctx 40k | $0.183 | saved - | completed | parent a3cb01bd
- T8 | pa-expert | expert | claude-opus-5-5 | low | ctx 40k | $0.316 | saved $0.03 | completed | parent c249b089
- T8 | pa-coder | coder | claude-sonnet-5-5 | medium | ctx 46k | $0.259 | saved - | completed | parent adb1ec7b
- T9 | pa-expert | expert | claude-opus-5-5 | low | ctx 40k | $0.322 | saved $0.38 | completed | parent c249b089
- T9 | pa-coder | coder | claude-sonnet-5-5 | medium | ctx 51k | $0.261 | saved - | completed | parent a07befa8
- T10 | pa-expert | expert | claude-opus-5-5 | low | ctx 37k | $0.276 | saved - | completed | parent c249b089
- T11 | pa-expert | expert | claude-opus-5-5 | low | ctx 37k | $0.253 | saved - | completed | parent c249b089
- T12 | pa-expert | expert | claude-opus-5-5 | low | ctx 46k | $0.515 | saved - | completed | parent c249b089
- T13 | pa-expert | expert | claude-opus-5-5 | low | ctx 34k | $0.256 | saved - | completed | parent c249b089
- T14 | pa-expert | expert | claude-opus-5-5 | low | ctx 42k | $0.439 | saved - | completed | parent c249b089

## Discussions
- (none)

## Deferred
- from T14: nothing (unconsumed)

## Changes
- 2026-11-27 router: T1 next -> done
- 2026-11-27 router: T2 next -> done
- 2026-11-27 router: T3 next -> done
- 2026-11-27 router: T4 next -> done
- 2026-11-27 router: T5 next -> done
- 2026-11-27 planner: added T14 — Drop La Tiquetera events whose title names a town outside Medellín/Bogotá
- 2026-11-27 router: T6 next -> done
- 2026-11-27 router: T7 next -> done
- 2026-11-27 router: T8 next -> done
- 2026-11-27 router: T9 next -> done
- 2026-11-27 router: T10 next -> done
- 2026-11-27 router: T11 next -> done
- 2026-11-27 router: T12 next -> done
- 2026-11-27 router: T13 next -> done
- 2026-11-27 router: T14 next -> done

## Plain-English Recap
Phase 1.3 closed. Seven sources switchable in sources.toml (one registry, HEALTH/COUNTS/UNIQUE lines per source; an OFF source keeps its stored links): TuBoleta, Ticketmaster CO, La Tiquetera (Chia and other out-of-scope towns dropped by card tag, detail address and title list), Teatro Metropolitano (music/opera only), Plaza Mayor (JSON, 0 concerts today, kept on), El Corazon de Bogota (formerly Movistar Arena), Idartes (Musica filter). Comfama dropped (Radware captcha), Teatro Mayor dropped (CloudFront 403 from the PC): blocked sources are never fought. Real PC run: all 7 OK, 106 parsed, 103 stored, 4 merged across sites (Camila, La Ultima del Ano, New Order, LP), 66 tests pass. Fixed venue_status not set on detail read. By-eye spot-check: merged 0 was correct before new sources. Cookbook C0003 (per-host spacing hook), C0004 (selectolax lexbor import). GENERATION_PLAN reworded for PC scheduling (two stale lines remain: title 'en la nube' and 1.5 ordering line). Open: Filarmed n.deg 12 pair not merged (title normalisation for n./n.deg and trailing parenthesis, later phase); public vs private repo to decide at 1.5; Idartes has no venue so it never merges.
