"""Pruebas del parseo de fecha y hora para la edicion (v1.1.2)."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from app.services.parser import parse_date_value, parse_time_value

TZ = "Europe/Madrid"


def _base(dias=2, hora=17, minuto=45):
    tz = ZoneInfo(TZ)
    return (datetime.now(tz) + timedelta(days=dias)).replace(
        hour=hora, minute=minuto, second=0, microsecond=0
    )


def test_fecha_explicita_conserva_la_hora():
    base = _base(hora=17, minuto=45)
    nueva = parse_date_value("15/12/2026", TZ, base)
    assert (nueva.year, nueva.month, nueva.day) == (2026, 12, 15)
    assert (nueva.hour, nueva.minute) == (17, 45)


def test_fecha_con_hora_incluida():
    nueva = parse_date_value("15/12/2026 18:30", TZ, _base())
    assert (nueva.year, nueva.month, nueva.day) == (2026, 12, 15)
    assert (nueva.hour, nueva.minute) == (18, 30)


def test_manana():
    base = _base()
    nueva = parse_date_value("mañana", TZ, base)
    esperado = datetime.now(ZoneInfo(TZ)).date() + timedelta(days=1)
    assert nueva.date() == esperado
    assert (nueva.hour, nueva.minute) == (base.hour, base.minute)


def test_fecha_sin_ano_salta_al_siguiente_si_ya_paso():
    nueva = parse_date_value("01/01", TZ, _base())
    assert (nueva.month, nueva.day) == (1, 1)
    assert nueva > datetime.now(ZoneInfo(TZ))


def test_formato_con_guiones():
    nueva = parse_date_value("20-03-2027", TZ, _base())
    assert (nueva.year, nueva.month, nueva.day) == (2027, 3, 20)


def test_fecha_invalida():
    with pytest.raises(ValueError):
        parse_date_value("32/13/2026", TZ, _base())


def test_texto_incomprensible():
    with pytest.raises(ValueError):
        parse_date_value("bla bla", TZ, _base())


def test_hora_hh_mm():
    base = _base()
    nueva = parse_time_value("18:30", base)
    assert (nueva.hour, nueva.minute) == (18, 30)
    assert nueva.date() == base.date()


def test_hora_con_h():
    nueva = parse_time_value("9h", _base())
    assert (nueva.hour, nueva.minute) == (9, 0)


def test_hora_simple():
    nueva = parse_time_value("7", _base())
    assert (nueva.hour, nueva.minute) == (7, 0)


def test_mediodia_y_medianoche():
    assert parse_time_value("mediodía", _base()).hour == 12
    assert parse_time_value("medianoche", _base()).hour == 0


def test_hora_invalida():
    with pytest.raises(ValueError):
        parse_time_value("25:99", _base())
    with pytest.raises(ValueError):
        parse_time_value("no es una hora", _base())
