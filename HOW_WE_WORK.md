# How we work — Codes

<!-- The card: standing facts for every agent. Never appended to; the cap is
     card.max_chars in .claude/pa.json (default 10000) on the project's own lines (PA3's lines don't count).
     Each role prints its slice with `tools/card.py slice <role>`.
     Written at install (interview) and edited in the same task as whatever changed it (H7). -->

## Project <!-- roles: claude expert coder planner review auditor curator -->
Codes — Rastreador de conciertos en medellin. Constitution `PROJECT_CONTEXT.md`; roadmap `GENERATION_PLAN.md`;
rules `rules/INDEX.md`; techniques `cookbook/INDEX.md`; ops detail `docs/ops/INDEX.md`.

## Developer <!-- roles: claude planner review auditor curator -->
Who: Sebas. Experience: beginer. Domain: none.
Preferences: recommendations, not questions. Plain-English recaps at phase end. A notification
whenever anything waits on them. Autonomy: almost full autonomy. Notification channel: telegram or whatsapp.
The developer pushes; agents never do (the scheduled run alone pushes `data/events.json`). They ratify rules at the next plan approval.

## Tools <!-- roles: expert coder planner review auditor curator -->
PY = C:/Users/Soporte Inteccon/AppData/Local/Python/pythoncore-3.15-64/python.exe

| Name | Command | Purpose |
|---|---|---|
| launch | `PY tools/launch.py --state-json` | the state detector: the mod's read-only report; never typed by the developer |
| plan_edit | `PY tools/plan_edit.py` | the only writer of `PHASE_PLAN.md` (status, Changes, add/reopen) |
| status | `PY tools/status.py` | `.run/status.json` for the statusline; INBOX consume; waiting flags |
| task_log | `PY tools/task_log.py` | lint and finish a task summary |
| research_add | `PY tools/research_add.py` | allocate a report id, write the index line |
| rules_add | `PY tools/rules_add.py` | add, supersede, promote, retire a rule |
| skill_add | `PY tools/skill_add.py` | turn a `workflow:` gotcha into `.claude/skills/<name>/SKILL.md` |
| cookbook_add | `bash tools/cookbook_add.sh` | add a cookbook entry and its index line |
| phaseend_index | `PY tools/phaseend_index.py` | assemble and archive a PhaseEnd; `history` rebuilds `docs/PHASE_HISTORY.md` |
| genend_index | `PY tools/genend_index.py` | assemble a GenerationEnd |
| commit_task | `bash tools/commit_task.sh` | the only commit path; explicit paths, no trailers, never pushes (agents never push) |
| run | `bash tools/run.sh` | any command that may print >40 lines |
| curate | `PY tools/curate.py` | `memory --route\|--reindex`, `rules --reseed\|--demote`, `cookbook --demote`, `claude-md\|card --refresh`, `living-docs --entry`, `how-we-work --retire`; `--dry-run` first |
| conciertos | `.venv/Scripts/python.exe -m conciertos run [--no-telegram] [--source NAME]` / `probe` | scrape sources switched on in `sources.toml`, update `data/events.json`, Telegram; prints HEALTH, COUNTS, UNIQUE per source; `probe` = per-source health; `scheduled [--no-telegram] [--no-publish]` = Task Scheduler entry (lock, log, catch-up, alerts, commit+push `data/events.json`) |
| schedule | `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/schedule.ps1 install\|status\|run\|remove` | the Windows Task Scheduler job `ConciertosTracker`; guide `docs/ops/scheduling.md` |

## Skills <!-- roles: expert planner -->
<!-- one line per captured workflow; the SKILL.md is the canonical text -->
- (none yet)

## Paths <!-- roles: claude expert coder planner review auditor curator -->
- Oracles (the ground truth X3 names): saved pages `tests/fixtures/*.html`; prototype now in `docs/retired/Conciertos/` (reference, never edited)
- Data: `data/events.json` (the one data file)
- Generated (never hand-edited, H1): `data/events.json` (written by `conciertos run`)
- Hand-edited: `sources.toml` (repo root: `name = true|false` per source module, the one registry for run and probe), `src/conciertos/` (package; one module per source in `sources/`), `index.html`, `assets/` (the Pages site), `tests/`, `.github/workflows/`, `pyproject.toml`, `requirements.txt`
- Runtime (gitignored): `var/` — `monitor.json` state, `logs/run-YYYY-MM-DD.log`, run lock; never committed
- Secrets: `Conciertos/config.json` (Telegram token, gitignored; the only file left in `Conciertos/`): never Read whole, print, log or commit; code `json.load`s it
- Scratch: all of a phase's work in `.run/` goes under `.run/<phase>/` (gitignored; never the system temp), nowhere
  else in `.run/`. It is a temp folder only, never a home for long-term content: what the project needs lives in its
  proper place in the repo, and nothing tracked points into `.run/`. A tool or coder deletes the copies it made
  (tree copies, build output) when done with them; an expert, at its task's end, moves what later tasks, docs or
  tools need to its proper place and deletes leftover copies; the phase's cleanup task checks the rest and the
  close deletes it.
- Tool data: no tool reads a phase's scratch by a fixed path. A tool whose data is missing rebuilds it or stops with
  a message naming the command that rebuilds it; it never skips a check quietly.

## Build / run / test <!-- roles: claude expert coder planner review auditor curator -->
- Build: `PY -m venv .venv` then `.venv/Scripts/python.exe -m pip install -r requirements.txt -e .`
- Run: `.venv/Scripts/python.exe -m conciertos run --no-telegram` (drop the flag to send Telegram); health: `... -m conciertos probe`
- Test / the gate: `.venv/Scripts/python.exe -m pytest -q` — green means all pass (78 at 1.4 T2), no network
- Modes: one mode; tests use fixtures + `httpx.MockTransport`, never the network
Long gates go through `tools/run.sh` with a raised timeout, never a poll loop.

## Conventions & house style <!-- roles: claude expert coder planner review auditor curator -->
- Polite visitor: honest UA, no personal data; >= 2 s between requests to a host; timeout 20 s; robots.txt; a blocked source is FAIL, never fought
- Libraries: `httpx`, `selectolax`, `pytest` only; more needs the three-line justification. `requires-python >=3.12` (Actions runners 3.12)
- Scope: Medellín and Bogotá only. Agents never push
<!-- project-specific only; the general house style is in the project-architect skill -->

## Environment <!-- roles: claude expert coder planner review auditor curator -->
- OS / shells: Windows / bash, powershell
- Python: C:/Users/Soporte Inteccon/AppData/Local/Python/pythoncore-3.15-64/python.exe (3.15.2)
- Pins: exact pins in `requirements.txt` (httpx 0.29.0, selectolax 1.0.2, pytest 9.2.0) — detail in `docs/ops/INDEX.md`
- Harness gotchas that bite here: `.venv/Scripts/` (Windows layout), not `bin/`; package is under `src/`, not repo root

## Docs map <!-- roles: expert coder planner review auditor curator -->
- `docs/ops/INDEX.md` — setup, env, pins, per-topic ops notes
- `docs/ops/decisions.md` — standing decisions (La Tiquetera kept, scheduling on the PC, who pushes: the scheduled run and the developer, never agents); `docs/ops/publishing.md` — the Pages site
- `cookbook/INDEX.md` — techniques, grep by tag
- `rules/INDEX.md` — full rule texts
- `phase-ends/TASK_INDEX.md`, `phase-ends/RESEARCH_INDEX.md` — what was done and what was learned
- `docs/research-archive/` — migrated legacy reports
- `docs/retired/` — everything moved out of the load order

## Living docs <!-- roles: claude expert planner curator -->
- (none yet: `doc`: what it answers; when to update it)
