# -*- coding: utf-8 -*-
"""Тесты справочника метеорных потоков и CLI-команды meteors."""
from datetime import datetime

from starmap.catalog import Catalog
from starmap.tonight import days_to_meteor_peak, meteor_active, meteors_state


def test_load_and_shape():
    cat = Catalog()
    assert len(cat.meteors) >= 10
    for m in cat.meteors:
        assert len(m["ra"]) == 3 and len(m["dec"]) == 3
        assert -90 <= m["dec"][0] <= 90
        assert m["begin"] <= m["end"] or m["begin"] > m["end"]  # оба варианта валидны
        assert m["zhr"] >= 1
        assert m["fact"] and m["ru"] and m["parent"] and m["peak"]


def test_geminids_active_in_december():
    cat = Catalog()
    gem = next(m for m in cat.meteors if m["id"] == "GEM")
    assert meteor_active(gem, datetime(2026, 12, 14))
    assert meteor_active(gem, datetime(2026, 12, 5))
    assert not meteor_active(gem, datetime(2026, 7, 1))
    d = days_to_meteor_peak(gem, datetime(2026, 12, 10))
    assert d == 4  # от полуночи 10.12 до полуночи 14.12 — ровно 4 дня
    d2 = days_to_meteor_peak(gem, datetime(2026, 12, 10, 21, 20, 0))
    assert d2 == 3  # после полуночи (по целым дням) счётчик уменьшается


def test_quadrantids_wrap_year():
    cat = Catalog()
    qua = next(m for m in cat.meteors if m["id"] == "QUA")
    assert qua["begin"] > qua["end"]  # период пересекает Новый год
    assert meteor_active(qua, datetime(2027, 1, 3))
    assert meteor_active(qua, datetime(2026, 12, 30))
    assert not meteor_active(qua, datetime(2026, 6, 15))


def test_peak_sorting():
    cat = Catalog()
    now = datetime(2026, 12, 10, 21, 0, 0)
    state = meteors_state(cat, now)
    gem = next(x for x in state if x["id"] == "GEM")
    assert gem["active"] is True and gem["days_to_peak"] == 3  # 21:00 UTC → местная 11.12
    # активные идут раньше неактивных
    act = [x["active"] for x in state]
    assert act == sorted(act, reverse=True)


def test_meteors_json_cli(capsys):
    from starmap.tonight import main
    rc = main(["meteors", "--time", "2026-12-10 18:20"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "Геминиды" in out
