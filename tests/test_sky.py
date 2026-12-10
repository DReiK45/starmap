# -*- coding: utf-8 -*-
import math
from datetime import datetime

from starmap import sky
from starmap.sky import (altaz, gmst_deg, julian_day, moon_position,
                          planet_position, sun_position)

DEG = math.pi / 180.0


def test_gmst_at_j2000():
    # Эталон: JD 2451545.0 → GMST = 18.697374558 h = 280.46061837°
    assert abs(gmst_deg(2451545.0) - 280.46061837) < 1e-3


def test_julian_day():
    assert abs(julian_day(datetime(2000, 1, 1, 12, 0, 0)) - 2451545.0) < 1e-6
    assert abs(julian_day(datetime(2026, 12, 8, 12, 0, 0)) - 2461383.0) < 1e-6


def test_polaris_altitude_equals_latitude():
    # Полярная (RA 2h31m ≈ 37.95°, Dec 89.26°): высота ≈ широте места
    jd = julian_day(datetime(2026, 12, 8, 21, 0, 0))
    alt, az = altaz(37.9546, 89.2641, 45.0188, 39.0189, jd)
    assert abs(alt - 45.0188) < 0.8
    # азимут около северного
    assert az < 10 or az > 350


def test_altaz_wrap_continuity():
    # RA 359.9° и RA -0.1° — одна и та же точка неба
    jd = julian_day(datetime(2026, 12, 8, 21, 0, 0))
    a1 = altaz(359.9, 45.0, 45.0188, 39.0189, jd)
    a2 = altaz(-0.1, 45.0, 45.0188, 39.0189, jd)
    assert abs(a1[0] - a2[0]) < 1e-9 and abs(a1[1] - a2[1]) < 1e-9


def test_rising_point_azimuth():
    # Звезда с dec=0° в полдневной полуплоскости имеет азимут 90° (восток) при ha=-90°
    # Проверим иначе: объект в восточной части меридианной дуги
    # возьмём точку на востоке: ha = -90°, значит lst - ra = -90 → ra = lst + 90
    jd = julian_day(datetime(2026, 12, 8, 21, 0, 0))
    lst = gmst_deg(jd) + 39.0189
    ra = (lst + 90.0) % 360.0
    alt, az = altaz(ra, 0.0, 45.0188, 39.0189, jd)
    assert abs(az - 90.0) < 0.5
    # и это ровно точка восхода: alt ≈ 0
    assert abs(alt) < 1.0


def test_circumpolar_star_never_sets():
    # Звезда с dec=+60° на широте 45° не заходит: минимальная высота = lat+dec-90 = 15°
    jd0 = julian_day(datetime(2026, 12, 8, 0, 0, 0))
    min_alt = 90.0
    for h in range(0, 24, 2):
        alt, az = altaz(200.0, 60.0, 45.0188, 39.0189, jd0 + h / 24.0)
        min_alt = min(min_alt, alt)
    assert min_alt > 14.0


def test_sun_december_dec():
    # 8 декабря 2026 Солнце около дек −22.6°, RA около 16.9h (255°)
    jd = julian_day(datetime(2026, 12, 8, 12, 0, 0))
    ra, dec = sun_position(jd)
    assert abs(dec - (-22.7)) < 0.6
    assert abs(ra - 255.0) < 3.0


def test_sun_june_dec():
    # 21 июня дек Солнца ≈ +23.4°
    jd = julian_day(datetime(2026, 6, 21, 12, 0, 0))
    ra, dec = sun_position(jd)
    assert abs(dec - 23.4) < 0.5


def test_sun_ecliptic_longitude_equinox():
    # 20 марта 2026 — равноденствие: эклиптическая долгота Солнца ≈ 0°
    # проверим через RA: у точки равноденствия RA ≈ 0
    jd = julian_day(datetime(2026, 3, 20, 12, 0, 0))
    ra, dec = sun_position(jd)
    assert abs(ra - 0.0) < 2.5 or abs(ra - 360.0) < 2.5


def test_moon_range():
    jd = julian_day(datetime(2026, 12, 8, 21, 0, 0))
    ra, dec, phase, age, dist = moon_position(jd)
    assert 0.0 <= phase <= 1.0
    assert abs(dec) <= 29.0
    assert 356000 < dist < 407000


def test_earth_distance():
    # Гелиоцентрическое расстояние Земли ~1 а.е. ±2%
    jd = julian_day(datetime(2026, 12, 8, 12, 0, 0))
    x, y, z = sky.earth_heliocentric(jd)
    r = math.sqrt(x * x + y * y + z * z)
    assert abs(r - 1.0) < 0.02


def test_planet_positions_plausible():
    jd = julian_day(datetime(2026, 12, 8, 12, 0, 0))
    for name in ["Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune"]:
        ra, dec, r = planet_position(name, jd)
        assert 0.0 <= ra < 360.0
        assert -35.0 <= dec <= 35.0
        assert 0.2 < r < 35.0


def test_jupiter_far():
    # Юпитер геоцентрически не ближе 3.9 а.е.
    jd = julian_day(datetime(2026, 12, 8, 12, 0, 0))
    _, _, r = planet_position("Jupiter", jd)
    assert r > 3.9


def test_versus_known_sun_position():
    # 1 января 2026 00:00 UTC: RA Солнца ≈ 18h45m (280.6°), dec ≈ -23.0°
    jd = julian_day(datetime(2026, 1, 1, 0, 0, 0))
    ra, dec = sun_position(jd)
    assert abs(dec - (-23.0)) < 0.5
    assert abs(ra - 280.6) < 2.0
