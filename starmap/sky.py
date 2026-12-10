# -*- coding: utf-8 -*-
"""Небесная механика: время, координаты, положения светил.

Чистая математика без внешних зависимостей (только стандартная библиотека).

Точность: формулы низкого класса точности (Мееус, «тривиальные» ряды) —
порядка угловых минут, чего более чем достаточно для карты неба.
"""
import math

DEG = math.pi / 180.0

# Обрубок эпохи J2000.0
J2000 = 2451545.0

# Элементы орбит (JPL "Approximate Positions of the Planets", таблица 1,
# значение на J2000.0 + изменение за столетие). Углы в градусах, a в а.е.
PLANET_ELEMENTS = {
    "Mercury": dict(a=0.38709927, adot=0.00000037, e=0.20563593, edot=0.00001906,
                    I=7.00497902, Idot=-0.00594749, L=252.25032350, Ldot=149472.67411175,
                    peri=77.45779628, peridot=0.16047689, node=48.33076593, nodedot=-0.12534081),
    "Venus":   dict(a=0.72333566, adot=0.00000390, e=0.00677672, edot=-0.00004107,
                    I=3.39467605, Idot=-0.00078890, L=181.97909950, Ldot=58517.81538729,
                    peri=131.60246718, peridot=0.00268329, node=76.67984255, nodedot=-0.27769418),
    "Earth":   dict(a=1.00000261, adot=0.00000562, e=0.01671123, edot=-0.00004392,
                    I=-0.00001531, Idot=-0.01294668, L=100.46457166, Ldot=35999.37244981,
                    peri=102.93768193, peridot=0.32327364, node=0.0, nodedot=0.0),
    "Mars":    dict(a=1.52371034, adot=0.00001847, e=0.09339410, edot=0.00007882,
                    I=1.84969142, Idot=-0.00813131, L=-4.55343205, Ldot=19140.30268499,
                    peri=-23.94362959, peridot=0.44441088, node=49.55953891, nodedot=-0.29257343),
    "Jupiter": dict(a=5.20288700, adot=-0.00011607, e=0.04838624, edot=-0.00013253,
                    I=1.30439695, Idot=-0.00183714, L=34.39644051, Ldot=3034.74612775,
                    peri=14.72847983, peridot=0.21252668, node=100.47390909, nodedot=0.20469106),
    "Saturn":  dict(a=9.53667594, adot=-0.00125060, e=0.05386179, edot=-0.00050991,
                    I=2.48599187, Idot=0.00193609, L=49.95424423, Ldot=1222.49362201,
                    peri=92.59887831, peridot=-0.41897216, node=113.66242448, nodedot=-0.28867794),
    "Uranus":  dict(a=19.18916464, adot=-0.00196176, e=0.04725744, edot=-0.00004397,
                    I=0.77263783, Idot=-0.00242939, L=313.23810451, Ldot=428.48202785,
                    peri=170.95427630, peridot=0.40805281, node=74.01692503, nodedot=0.04240589),
    "Neptune": dict(a=30.06992276, adot=0.00026291, e=0.00859048, edot=0.00005105,
                    I=1.77004347, Idot=0.00035372, L=-55.12002969, Ldot=218.45945325,
                    peri=44.96476227, peridot=-0.32241464, node=131.78422574, nodedot=-0.00508664),
}


def norm_deg(x):
    """Приведение угла к [0, 360)."""
    x = math.fmod(x, 360.0)
    if x < 0:
        x += 360.0
    return x


def julian_day(dt):
    """JD по моменту времени (datetime, naive = UTC)."""
    year, month = dt.year, dt.month
    day = dt.day + (dt.hour + dt.minute / 60.0 + (dt.second + dt.microsecond * 1e-6) / 3600.0) / 24.0
    if month <= 2:
        year -= 1
        month += 12
    a = year // 100
    b = 2 - a + a // 4
    return int(365.25 * (year + 4716)) + int(30.6001 * (month + 1)) + day + b - 1524.5


def _t(jd):
    return (jd - J2000) / 36525.0


def gmst_deg(jd):
    """Среднее звёздное время в Гринвиче, градусы (Мееус 12.4)."""
    t = _t(jd)
    g = 280.46061837 + 360.98564736629 * (jd - J2000) + 0.000387933 * t * t - t * t * t / 38710000.0
    return norm_deg(g)


def altaz(ra_deg, dec_deg, lat_deg, lon_deg, jd):
    """Горизонтальные координаты (высота, азимут от севера по часовой).

    lon_deg — восточная положительная (Краснодар ≈ 39.02).
    """
    ha = norm_deg(gmst_deg(jd) + lon_deg - ra_deg)
    if ha > 180.0:
        ha -= 360.0
    phi = lat_deg * DEG
    dec = dec_deg * DEG
    h = ha * DEG
    sin_alt = math.sin(phi) * math.sin(dec) + math.cos(phi) * math.cos(dec) * math.cos(h)
    sin_alt = max(-1.0, min(1.0, sin_alt))
    alt = math.asin(sin_alt)
    az = math.atan2(math.sin(h), math.cos(h) * math.sin(phi) - math.tan(dec) * math.cos(phi))
    return alt / DEG, norm_deg((az / DEG) + 180.0)


def sun_position(jd):
    """Геоцентрические RA/Dec Солнца (Мееус, гл. 25). Возвращает (ra, dec)."""
    t = _t(jd)
    l0 = 280.46646 + 36000.76983 * t + 0.0003032 * t * t
    m = 357.52911 + 35999.05029 * t - 0.0001537 * t * t
    c = (1.914602 - 0.004817 * t - 0.000014 * t * t) * math.sin(m * DEG) \
        + (0.019993 - 0.000101 * t) * math.sin(2 * m * DEG) + 0.000289 * math.sin(3 * m * DEG)
    lam = l0 + c
    return ecliptic_to_equatorial(lam, 0.0, jd)


def obliquity(jd):
    t = _t(jd)
    return 23.439291 - 0.0130042 * t - 1.64e-7 * t * t


def ecliptic_to_equatorial(lam_deg, beta_deg, jd):
    eps = obliquity(jd) * DEG
    lam, beta = lam_deg * DEG, beta_deg * DEG
    ra = math.atan2(math.sin(lam) * math.cos(eps) - math.tan(beta) * math.sin(eps), math.cos(lam))
    dec = math.asin(math.sin(beta) * math.cos(eps) + math.cos(beta) * math.sin(eps) * math.sin(lam))
    return norm_deg(ra / DEG), dec / DEG


def moon_position(jd):
    """Луна: (ra, dec, фаза 0..1, возраст сут, расстояние км).

    Усечённый ряд Мееуса (осн. члены) — точность ~0.3°.
    """
    t = _t(jd)
    lp = 218.3164477 + 481267.88123421 * t - 0.0015786 * t * t
    d = 297.8501921 + 445267.1114034 * t - 0.0018819 * t * t
    m = 357.5291092 + 35999.0502909 * t - 0.0001536 * t * t
    mp = 134.9633964 + 477198.8675055 * t + 0.0087414 * t * t
    f = 93.2720950 + 483202.0175233 * t - 0.0036539 * t * t

    lam = lp + 6.289 * math.sin(mp * DEG) \
        + 1.274 * math.sin((2 * d - mp) * DEG) \
        + 0.658 * math.sin(2 * d * DEG) \
        + 0.214 * math.sin(2 * mp * DEG) \
        - 0.186 * math.sin(m * DEG) \
        - 0.114 * math.sin(2 * f * DEG) \
        + 0.059 * math.sin((2 * d - 2 * mp) * DEG) \
        + 0.057 * math.sin((2 * d - m - mp) * DEG) \
        + 0.053 * math.sin((2 * d + mp) * DEG)
    beta = 5.128 * math.sin(f * DEG) \
        + 0.281 * math.sin((mp + f) * DEG) \
        - 0.278 * math.sin((f - mp) * DEG) \
        - 0.173 * math.sin((2 * d - f) * DEG)
    delta_km = 385000.56 \
        - 20905.355 * math.cos(mp * DEG) \
        - 3699.111 * math.cos((2 * d - mp) * DEG) \
        - 2955.968 * math.cos(2 * d * DEG) \
        + 569.925 * math.cos(2 * mp * DEG)

    sun_lam = (sun_position(jd)[0], 0.0)  # RA Солнца — для фазы возьмём эклиптические долготы
    t2 = _t(jd)
    l0 = 280.46646 + 36000.76983 * t2
    m = 357.52911 + 35999.05029 * t2
    c = 1.914602 * math.sin(m * DEG) + 0.019993 * math.sin(2 * m * DEG)
    sun_lam_deg = l0 + c
    elong = norm_deg(lam - sun_lam_deg)
    phase = (1.0 - math.cos(elong * DEG)) / 2.0
    age = elong / 360.0 * 29.530588
    ra, dec = ecliptic_to_equatorial(lam, beta, jd)
    return ra, dec, phase, age, delta_km


def _kepler(m_deg, e):
    """Решение уравнения Кеплера M = E - e*sin E (Ньютон)."""
    m = math.radians(m_deg % 360.0)
    e_ = m + e * math.sin(m)
    for _ in range(8):
        de = (e_ - e * math.sin(e_) - m) / (1 - e * math.cos(e_))
        e_ -= de
        if abs(de) < 1e-10:
            break
    return e_


def _heliocentric(name, jd):
    """Гелиоцентрические координаты планеты (эклиптические, а.е.)."""
    el = PLANET_ELEMENTS[name]
    t = _t(jd)
    a = el["a"] + el["adot"] * t
    e = el["e"] + el["edot"] * t
    I = (el["I"] + el["Idot"] * t) * DEG
    L = el["L"] + el["Ldot"] * t
    peri = el["peri"] + el["peridot"] * t
    node = el["node"] + el["nodedot"] * t
    m_deg = norm_deg(L - peri)
    e_ = _kepler(m_deg, e)
    xp = a * (math.cos(e_) - e)
    yp = a * math.sqrt(1 - e * e) * math.sin(e_)
    # из плоскости орбиты в эклиптику
    w = (peri - node) * DEG
    n = node * DEG
    xe = xp * (math.cos(n) * math.cos(w) - math.sin(n) * math.sin(w)) - yp * (math.cos(n) * math.sin(w) + math.sin(n) * math.cos(w))
    ye = xp * (math.sin(n) * math.cos(w) + math.cos(n) * math.sin(w)) + yp * (-math.sin(n) * math.sin(w) + math.cos(n) * math.cos(w))
    ze = xp * math.sin(w) * math.sin(I) + yp * math.cos(w) * math.sin(I)
    return xe, ye, ze


def earth_heliocentric(jd):
    return _heliocentric("Earth", jd)


def planet_position(name, jd):
    """Геоцентрические RA/Dec планеты. Возвращает (ra, dec, r_geo а.е.)."""
    xe, ye, ze = _heliocentric(name, jd)
    x, y, z = earth_heliocentric(jd)
    gx, gy, gz = xe - x, ye - y, ze - z
    r = math.sqrt(gx * gx + gy * gy + gz * gz)
    lam = math.atan2(gy, gx)
    beta = math.atan2(gz, math.hypot(gx, gy))
    ra, dec = ecliptic_to_equatorial(lam / DEG, beta / DEG, jd)
    return ra, dec, r


def apparent_magnitude_estimate(name, jd):
    """Грубая оценка видимой звёздной величины (для подкраски маркера)."""
    base = {"Mercury": 0.0, "Venus": -4.1, "Mars": 0.7, "Jupiter": -2.2,
            "Saturn": 0.7, "Uranus": 5.6, "Neptune": 7.8}[name]
    _, _, r_geo = planet_position(name, jd)
    # простая поправка за расстояние (грубая, для отображения)
    ref = {"Mercury": 1.0, "Venus": 1.0, "Mars": 1.5, "Jupiter": 5.2,
           "Saturn": 9.5, "Uranus": 19.2, "Neptune": 30.1}[name]
    return base + 5.0 * math.log10(max(r_geo, 0.1) / ref)
