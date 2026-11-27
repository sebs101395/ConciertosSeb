# Cloud probe
Workflow `.github/workflows/probe.yml`: trigger `workflow_dispatch` only, `permissions: contents: read`, ubuntu-latest, Python 3.12, no secrets, writes nothing, no Telegram. Runs `python -m conciertos probe`.
Line format: `PROBE <source> <OK|FAIL> status=<code|-> host=<final host|-> count=<n>[ error=...]`; always exit 0. OK = fetch ok and count > 0.
Local: `.venv/Scripts/python.exe -m conciertos probe`.

| source | local (2026-11-27) | cloud (date: PENDING) |
|---|---|---|
| tuboleta | OK 200 www.tuboleta.com 46 | PENDING |
| ticketmaster | OK 200 www.ticketmaster.co 48 | PENDING |
| latiquetera | OK 200 latiquetera.com 10 | PENDING |

Cloud column: filled from the developer's first run log (Actions tab -> probe -> Run workflow).
