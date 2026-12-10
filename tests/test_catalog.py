# -*- coding: utf-8 -*-
import math

from starmap.catalog import Catalog


def test_catalog_loads():
    cat = Catalog()
    assert len(cat.stars) > 4500
    assert len(cat.consts) >= 88
    assert len(cat.dso) >= 25


def test_brightest_is_sirius():
    cat = Catalog()
    idx = cat.brightest(1)[0]
    nm = cat.star_name(cat.stars[idx][4]) or {}
    assert nm.get("latin") == "Sirius"
    assert abs(cat.stars[idx][2] - (-1.44)) < 0.05


def test_named_stars_present():
    cat = Catalog()
    count = sum(1 for i, s in enumerate(cat.stars) if cat.star_name(s[4]))
    assert count >= 450


def test_constellation_of_sirius():
    cat = Catalog()
    idx = cat.brightest(1)[0]
    ra, dec = cat.stars[idx][0], cat.stars[idx][1]
    abbr = cat.constellation_of(ra, dec)
    assert abbr in (None, "CMa")  # геометрия должна либо указать на Большого Пса, либо не найти


def test_constellation_of_vega():
    cat = Catalog()
    abbr = cat.constellation_of(279.23, 38.78)  # Вега
    assert abbr == "Lyr"


def test_constellation_of_polaris():
    cat = Catalog()
    abbr = cat.constellation_of(37.9546, 89.2641)
    assert abbr == "UMi"


def test_search_russian_and_latin():
    cat = Catalog()
    r = cat.search("Сириус")
    assert any(x["kind"] == "star" for x in r)
    r = cat.search("vega")
    assert any(x["kind"] == "star" and "Vega" in str(x) for x in r)


def test_search_constellation_and_dso():
    cat = Catalog()
    r = cat.search("Лира")
    assert any(x["kind"] == "const" for x in r)
    r = cat.search("Андромеда")
    assert any(x["kind"] == "dso" for x in r)
    assert any(x["kind"] == "const" for x in r)


def test_dso_coordinates_m31():
    cat = Catalog()
    m31 = next(d for d in cat.dso if d["id"] == "M31")
    ra_h = m31["ra"][0] + m31["ra"][1] / 60.0 + m31["ra"][2] / 3600.0
    dec = m31["dec"][0] + m31["dec"][1] / 60.0 + m31["dec"][2] / 3600.0
    assert abs(ra_h - 0.712) < 0.02
    assert abs(dec - 41.27) < 0.15


def test_visible_stars_all_above_horizon():
    cat = Catalog()
    from datetime import datetime
    from starmap.sky import julian_day
    jd = julian_day(datetime(2026, 12, 8, 21, 0, 0))
    for mag, i, alt, az in cat.visible_stars(45.0188, 39.0189, jd, n=10):
        assert alt > 0.0


def test_facts_linked():
    cat = Catalog()
    # Сириус должен быть найден по latin-имени в facts
    assert any(k == "Sirius" for k in cat.facts["stars"])
    assert len(cat.facts["constellations"]) >= 88
    assert len(cat.planets["order"]) == 9
