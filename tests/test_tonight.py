# -*- coding: utf-8 -*-
from datetime import datetime

from starmap.catalog import Catalog
from starmap.sky import julian_day
from starmap.tonight import phase_name, sky_state


def test_sky_state_bodies():
    cat = Catalog()
    jd = julian_day(datetime(2026, 12, 8, 21, 0, 0))
    state = sky_state(cat, 45.0188, 39.0189, datetime(2026, 12, 8, 21, 0, 0))
    ids = {b["id"] for b in state["bodies"]}
    assert ids == {"Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter",
                   "Saturn", "Uranus", "Neptune"}
    for b in state["bodies"]:
        assert -90.0 <= b["alt"] <= 90.0


def test_bright_stars_visible():
    cat = Catalog()
    state = sky_state(cat, 45.0188, 39.0189, datetime(2026, 12, 8, 21, 0, 0))
    assert len(state["bright_stars"]) >= 20
    for s in state["bright_stars"]:
        assert s["alt"] > 0.0


def test_moon_phase_field():
    cat = Catalog()
    state = sky_state(cat, 45.0188, 39.0189, datetime(2026, 12, 8, 21, 0, 0))
    moon = next(b for b in state["bodies"] if b["id"] == "Moon")
    assert 0.0 <= moon["phase"] <= 1.0


def test_phase_names():
    assert phase_name(0.0) == "новолуние"
    assert phase_name(0.1) == "растущий серп"
    assert phase_name(0.5) == "полнолуние"
    assert phase_name(0.75) == "последняя четверть"
    assert phase_name(0.99) == "полнолуние"


def test_night_more_stars_than_noon():
    cat = Catalog()
    jd_night = julian_day(datetime(2026, 12, 8, 21, 0, 0))
    jd_noon = julian_day(datetime(2026, 12, 8, 12, 0, 0))
    state_n = sky_state(cat, 45.0188, 39.0189, datetime(2026, 12, 8, 21, 0, 0))
    state_d = sky_state(cat, 45.0188, 39.0189, datetime(2026, 12, 8, 12, 0, 0))
    # ночью топ-25 звёзд ярче, чем днём (средний mag меньше)
    mean_n = sum(s["mag"] for s in state_n["bright_stars"]) / len(state_n["bright_stars"])
    mean_d = sum(s["mag"] for s in state_d["bright_stars"]) / len(state_d["bright_stars"])
    assert mean_n < mean_d
