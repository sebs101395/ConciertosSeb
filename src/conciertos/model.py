"""The Event record shared by every source, the store and the notifier."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    id: str
    source: str
    city: str
    title: str
    venue: str
    date_raw: str  # as the source shows it, or "Consultar fecha"
    url: str
    first_seen: str  # ISO 8601 with offset, America/Bogota
    last_seen: str  # ISO 8601 with offset, America/Bogota
