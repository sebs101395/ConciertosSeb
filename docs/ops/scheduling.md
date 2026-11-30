# Scheduled runs on this PC (Windows Task Scheduler)

The tracker runs by itself three times a day (08:00, 12:00 and 20:00) and 2 minutes after you log on to Windows.
The job is called `ConciertosTracker`. It runs `pythonw -m conciertos scheduled` from the repo folder,
with no window, as your own user, no admin needed. All commands below are typed in a terminal opened
in the repo folder (`C:\Users\Soporte Inteccon\Videos\Codes`).

## 1. Install
```
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/schedule.ps1 install
```
It prints `Installed task 'ConciertosTracker': daily at 08:00, 12:00, 20:00 and 2 min after logon.`
Options: `-Times 07:00,19:00` other times; `-NoTelegram` runs without sending messages (for trying it out);
`-Name X` another task name. Running install again replaces the task (safe).

## 2. Check that it works
```
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/schedule.ps1 status
```
Shows the last run time, the last result (`0` = good, `1` = every source failed or a crash), the next run
time, and the HEALTH/COUNTS lines of the newest log. "does not exist" means it is not installed.
You can also open the Windows app "Programador de tareas" (Task Scheduler) and find `ConciertosTracker`.

## 3. Run it now
```
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/schedule.ps1 run
```
Then wait a minute or two and run `status`. Note: if a run finished less than 3 hours ago, the new run
only logs `SCHEDULED skip` and does not scrape again (this avoids double runs after logon).
To force a real scrape by hand, use `.venv/Scripts/python.exe -m conciertos run` instead.

## 4. Read the logs
- `var/logs/run-YYYY-MM-DD.log`: one file per day, every run of that day appended. Open with Notepad.
- Lines to look for: `SCHEDULED ... start`, `HEALTH <source> OK <n>` or `FAIL`, `COUNTS`, `SCHEDULED done exit 0`.
- Logs older than 30 days are deleted automatically.
- `var/monitor.json`: the tracker's memory (last run, failures in a row per source). Do not edit it.
- `var/` is runtime state, ignored by git: never committed.

## 5. Remove
```
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/schedule.ps1 remove
```
Stops all scheduled runs. Safe to run even if it is not installed. Install again any time.

## Telegram warnings: what they mean, what to do
- New concerts: the normal message. Nothing to do.
- `ALERTA <source> FAIL 2 veces seguidas: <error>`: one source failed two runs in a row (site down,
  changed its page, or blocked us). Sent once until it recovers. Wait a day; if it persists, open
  the log, then run `.venv/Scripts/python.exe -m conciertos probe` and ask for a fix. Turn the
  source off with `name = false` in `sources.toml` if needed. A blocked source is never fought.
- `RECUPERADO <source> OK <n>`: that source works again. Nothing to do.
- `ALERTA conciertos: sin ejecucion completa desde <time> (<h> h)`: no finished run for over 24 hours,
  usually because the PC was off. Sent once per gap. Nothing to do if the PC was off; otherwise run `status`.
- `run crashed: <error>`: the run broke (for example a damaged `data/events.json`). Open today's log
  for the full error and ask for a fix.
- No messages at all: check `Conciertos/config.json` holds the token (the log says
  `TELEGRAM skipped: no credentials` or `TELEGRAM FAIL`).

## Why runs are missed when the PC is off, and catch-up
Task Scheduler only works while the PC is on and you are logged on. If the PC is off or asleep at 08:00,
that run does not happen. Catch-up: the task is set to "run as soon as possible after a missed start",
and it also runs 2 minutes after you log on, so the first time you use the PC you get one run.
Only one run happens at once (a lock in `var/`, an extra start is ignored), and a run within 3 h of
the last one is skipped. Runs on battery are allowed; a run is stopped after 30 minutes.

## data/events.json changes after each run
Each real run rewrites `data/events.json` (events, health, update time). So `git status` shows it
modified only briefly: at the end of each run the scheduled program commits `data/events.json` and pushes
`main`, which updates the public page (agents never push). Details, warnings and how to turn it off:
`publishing.md`.
