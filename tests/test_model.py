from conciertos.model import norm_title


def test_number_marker_and_trailing_parenthesis_merge():
    a = norm_title("Concierto n° 12 de Temporada Identidad", "Medellín")
    b = norm_title("Concierto n.° 12 de Temporada Identidad (Filarmed)", "Medellín")
    assert a == b
    assert norm_title("Concierto nº 12 de Temporada Identidad") == norm_title("Concierto No. 12 de Temporada Identidad")


def test_different_numbers_differ():
    assert norm_title("Concierto n° 11 de Temporada Identidad") != norm_title("Concierto n° 12 de Temporada Identidad")


def test_parenthesis_alone_kept():
    assert norm_title("(Filarmed)") == "filarmed"
