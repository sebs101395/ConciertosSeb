from conciertos import cli
from conciertos.model import Event


def ev(id, source, city, title, date, status="active", date_status="ok"):
    return Event(id=id, source=source, city=city, title=title, venue="", date_raw="", url="",
                 first_seen="2026-01-01T00:00:00-05:00", last_seen="2026-01-01T00:00:00-05:00",
                 date=date, date_status=date_status, status=status)


def test_titles_order_and_removed():
    events = [
        ev("a", "tuboleta", "Medellín", "Zeta Tour", "2030-05-02"),
        ev("b", "ticketmaster", "Medellín", "KAROL G en Medellín", "2030-05-01"),
        ev("c", "latiquetera", "Medellín", "Aerosmith", "2030-05-01"),
        ev("d", "tuboleta", "Bogotá", "Karol G", "2030-05-01"),
        ev("e", "tuboleta", "Medellín", "Karol G 2030", "2030-05-01"),
        ev("f", "tuboleta", "Medellín", "Sin fecha", None, date_status="not_on_page"),
        ev("g", "tuboleta", "Medellín", "Gone", "2030-05-01", status="removed"),
    ]
    assert cli.title_lines(events) == [
        "2030-05-01  Bogotá  tuboleta  Karol G",
        "2030-05-01  Medellín  latiquetera  Aerosmith",
        "2030-05-01  Medellín  ticketmaster,tuboleta  KAROL G en Medellín",
        "2030-05-02  Medellín  tuboleta  Zeta Tour",
        "not_on_page  Medellín  tuboleta  Sin fecha",
    ]
