import json, sys
sys.path.insert(0, "src")
from conciertos.model import venue_words
ev = json.load(open("data/events.json", encoding="utf-8"))["events"]
print("keys", sorted(ev[0].keys()))
d = [e for e in ev if "Consultar fecha" in (e.get("date_raw") or "") and not e.get("date_status")]
v = [e for e in ev if not venue_words(e.get("venue") or "", e.get("city") or "") and not e.get("venue_status")]
print("events", len(ev), "undated_no_status", len(d), "generic_venue_no_status", len(v))
for e in d + v: print(" ", e.get("source"), e.get("title"), e.get("venue"))
from collections import Counter
print("date_status", Counter(e.get("date_status") for e in ev))
print("venue_status", Counter(e.get("venue_status") for e in ev))
