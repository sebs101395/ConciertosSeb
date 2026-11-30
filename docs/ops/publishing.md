# Publishing the concert page

## How the site is published
The page is a static site on GitHub Pages, served from the `main` branch, folder `(root)` of the public
repo https://github.com/sebs101395/ConciertosSeb. It is made of `index.html`, `assets/` and `.nojekyll`,
and it reads `data/events.json`.

At the end of each scheduled run (08:00, 12:00, 20:00 and 2 minutes after you log on), the program
commits `data/events.json` and runs `git push origin main` by itself. GitHub then rebuilds the site;
the new data shows up a few minutes after the push. Agents (Claude) never push; only this scheduled
program and you do.

## Site URL
https://sebs101395.github.io/ConciertosSeb/

## See the page on your own PC
The page cannot be opened by double-clicking `index.html` (the browser blocks loading the data file
from disk). Serve it instead. In a terminal, from the repo folder:

    .venv/Scripts/python.exe -m http.server 8000

Then open http://localhost:8000 in your browser. Stop the server with Ctrl+C.

## The Telegram publish warning
If a push fails you get one Telegram message starting with `ALERTA publicación falló:` followed by the
reason. It means the data was still saved on your PC, but the website was not updated. You get it once
per failure streak; when publishing works again you get `publicación recuperada tras N fallos`.

What to do:
1. Read the reason. Common ones: no internet, GitHub login expired, or the branch is not `main`.
2. Look at the day's log in `var/logs/run-YYYY-MM-DD.log`: the `PUBLISH FAIL` line says what git said.
3. Fix it (connect, or run `git push origin main` once by hand so Windows asks you to sign in again).
4. The next scheduled run pushes everything that was waiting; nothing is lost.

## Turn publishing off
Reinstall the scheduled task with the switch:

    powershell -NoProfile -ExecutionPolicy Bypass -File scripts/schedule.ps1 install -NoPublish

Runs then still update `data/events.json` and send alerts, but never commit or push (the log shows
`PUBLISH skip --no-publish`). Run `install` without `-NoPublish` to turn it back on.
