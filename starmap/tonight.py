# -*- coding: utf-8 -*-
"""CLI: что видно на небе сейчас и справочник по объектам.

    python -m starmap tonight [--lat .. --lon .. --time "2026-12-08 22:00"]
    python -m starmap find Сириус
    python -m starmap sky --json
"""
import argparse
import json
import sys
from datetime import datetime, timedelta, timezone

from .catalog import Catalog, DEFAULT_LAT, DEFAULT_LON, spectral_class
from .sky import (altaz, julian_day, moon_position, planet_position,
                  sun_position)

NAME_TO_KEY = {
    "Солнце": "Sun", "Луна": "Moon", "Меркурий": "Mercury", "Венера": "Venus",
    "Марс": "Mars", "Юпитер": "Jupiter", "Сатурн": "Saturn",
    "Уран": "Uranus", "Нептун": "Neptune",
    "sun": "Sun", "moon": "Moon", "mercury": "Mercury", "venus": "Venus",
    "mars": "Mars", "jupiter": "Jupiter", "saturn": "Saturn",
    "uranus": "Uranus", "neptune": "Neptune",
}

PHASE_NAMES = [
    (0.03, "новолуние"), (0.22, "растущий серп"), (0.28, "первая четверть"),
    (0.47, "растущая Луна"), (0.53, "полнолуние"), (0.72, "убывающая Луна"),
    (0.78, "последняя четверть"), (0.97, "убывающий серп"),
]


def phase_name(phase):
    for edge, name in PHASE_NAMES:
        if phase < edge:
            return name
    return "полнолуние"


def _fmt_hms(deg):
    h = deg / 15.0
    hh = int(h)
    mm = int((h - hh) * 60)
    ss = (h - hh - mm / 60.0) * 3600
    return f"{hh}h{mm:02d}m{ss:04.1f}s"


def _fmt_dms(deg):
    sign = "+" if deg >= 0 else "−"
    d = abs(deg)
    dd = int(d)
    mm = (d - dd) * 60
    return f"{sign}{dd}°{mm:05.2f}′"


def sky_state(catalog, lat, lon, when_utc):
    jd = julian_day(when_utc)
    state = {"jd": jd, "when_utc": when_utc.isoformat(), "lat": lat, "lon": lon, "bodies": []}

    for name in catalog.planets["order"]:
        fact = catalog.planets["facts"][name]
        if name == "Sun":
            ra, dec = sun_position(jd)
            r_geo = 0.986
            mag = -26.7
        elif name == "Moon":
            ra, dec, phase, age, dist_km = moon_position(jd)
            r_geo = dist_km / 149597870.7
            mag = -12.7 if phase > 0.5 else -11.0
        else:
            ra, dec, r_geo = planet_position(name, jd)
            mag = None  # грубая оценка не критична для вывода
        alt, az = altaz(ra, dec, lat, lon, jd)
        body = {"id": name, "ru": fact["ru"], "ra": ra, "dec": dec,
                "alt": alt, "az": az, "r_au": r_geo}
        if name == "Moon":
            body["phase"] = phase
            body["age"] = age
        if mag is not None:
            body["mag"] = mag
        state["bodies"].append(body)

    state["bright_stars"] = []
    for mag_i, i, alt, az in catalog.visible_stars(lat, lon, jd, n=25):
        s = catalog.stars[i]
        nm = catalog.star_name(s[4]) or {}
        cons_abbr = catalog.abbrs[s[5]] if s[5] != 0xFF else None
        cons_ru = None
        if cons_abbr:
            cons_ru = next((c["ru"] for c in catalog.consts if c["abbr"] == cons_abbr), None)
        state["bright_stars"].append({
            "idx": i, "mag": round(s[2], 2), "alt": round(alt, 1), "az": round(az, 1),
            "ru": nm.get("ru") or "", "latin": nm.get("latin") or "",
            "cons": cons_ru or cons_abbr,
        })
    return state


def _print_tonight(catalog, lat, lon, when_utc):
    jd = julian_day(when_utc)
    local = when_utc + timedelta(hours=3)  # время Краснодара
    print(f"Место: широта {lat:.4f}°, долгота {lon:.4f}°")
    print(f"Время (UTC): {when_utc:%Y-%m-%d %H:%M}   местное (+3): {local:%H:%M}")
    print()

    ra, dec = sun_position(jd)
    alt, az = altaz(ra, dec, lat, lon, jd)
    print(f"Солнце: {_fmt_hms(ra)} {_fmt_dms(dec)}, высота {alt:+.1f}° "
          f"({'день' if alt > 0 else 'ночь' if alt < -18 else 'сумерки'})")

    ra, dec, phase, age, dist = moon_position(jd)
    alt, az = altaz(ra, dec, lat, lon, jd)
    print(f"Луна:   {_fmt_hms(ra)} {_fmt_dms(dec)}, высота {alt:+.1f}°, "
          f"фаза {phase * 100:.0f}% ({phase_name(phase)}, возраст {age:.1f} дн.)")
    print()

    print("Планеты:")
    for name in ["Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune"]:
        ra, dec, r_geo = planet_position(name, jd)
        alt, az = altaz(ra, dec, lat, lon, jd)
        vis = "видна" if alt > 0 else "под горизонтом"
        print(f"  {catalog.planets['facts'][name]['ru']:<10} {_fmt_hms(ra)} {_fmt_dms(dec)} "
              f"высота {alt:+6.1f}° азимут {az:5.1f}° ({vis}, {r_geo:.2f} а.е.)")
    print()

    print("Ярчайшие звёзды над горизонтом:")
    for mag_i, i, alt, az in catalog.visible_stars(lat, lon, jd, n=15):
        s = catalog.stars[i]
        nm = catalog.star_name(s[4]) or {}
        title = nm.get("ru") or nm.get("latin") or f"звезда #{i}"
        cons_abbr = catalog.abbrs[s[5]] if s[5] != 0xFF else "?"
        cons_ru = next((c["ru"] for c in catalog.consts if c["abbr"] == cons_abbr), cons_abbr)
        print(f"  {title:<24} {mag_i:5.2f}m  {cons_ru or cons_abbr:<12} "
              f"высота {alt:+6.1f}°  азимут {az:5.1f}°")
    print()

    dso = catalog.visible_dso(lat, lon, jd, min_alt=10.0)[:8]
    if dso:
        print("Объекты глубокого космоса (высота > 10°):")
        for mag, did, alt, az in dso:
            d = next(x for x in catalog.dso if x["id"] == did)
            print(f"  {d['ru']:<28} {mag:5.1f}m  {d['cons']:<4} высота {alt:+6.1f}°")


def _print_find(catalog, query, lat, lon, when_utc):
    jd = julian_day(when_utc)
    results = catalog.search(query)
    if not results:
        print(f"Ничего не найдено по запросу «{query}»")
        return 1
    r = results[0]
    print(f"Найдено: {r['title']} ({r['kind']})")
    if r["kind"] == "star":
        i = r["id"]
        s = catalog.stars[i]
        nm = catalog.star_name(s[4]) or {}
        alt, az = altaz(s[0], s[1], lat, lon, jd)
        letter, color = spectral_class(s[3])
        fact = catalog.facts["stars"].get(nm.get("latin") or "", {})
        cons_abbr = catalog.abbrs[s[5]] if s[5] != 0xFF else None
        cons_ru = next((c["ru"] for c in catalog.consts if c["abbr"] == cons_abbr), None)
        print(f"  RA {s[0] / 15:.3f}ч  Dec {s[1]:+.2f}°  mag {s[2]:.2f}m")
        print(f"  Созвездие: {cons_ru or '?'} ({cons_abbr})")
        print(f"  Цвет: {letter} ({color})")
        if fact:
            if fact.get("dist"):
                print(f"  Расстояние: ~{fact['dist']} св. лет")
            print(f"  {fact.get('fact', '')}")
        print(f"  Сейчас: высота {alt:+.1f}°, азимут {az:.1f}° — "
              + ("видна над горизонтом" if alt > 0 else "под горизонтом"))
    elif r["kind"] == "const":
        c = next(x for x in catalog.consts if x["abbr"] == r["id"])
        myth = catalog.facts["constellations"].get(r["id"], "")
        print(f"  {c['latin']} — {c['ru']}")
        print(f"  {myth}")
        print("  Ярчайшие звёзды:")
        for i in catalog.stars_in_constellation(r["id"], 6):
            s = catalog.stars[i]
            nm = catalog.star_name(s[4]) or {}
            title = nm.get("ru") or nm.get("latin") or f"#HIP {i}"
            print(f"    {title:<22} {s[2]:5.2f}m")
    elif r["kind"] == "dso":
        d = next(x for x in catalog.dso if x["id"] == r["id"])
        ra = (d["ra"][0] + d["ra"][1] / 60.0 + d["ra"][2] / 3600.0) * 15.0
        dec = d["dec"][0] + d["dec"][1] / 60.0 + d["dec"][2] / 3600.0
        alt, az = altaz(ra, dec, lat, lon, jd)
        print(f"  {d['type']}, {d['mag']:.1f}m, {d.get('dist', '')}, {d['cons']}")
        print(f"  RA {_fmt_hms(ra)}  Dec {_fmt_dms(dec)}")
        print(f"  {d['fact']}")
        print(f"  Сейчас: высота {alt:+.1f}° — " + ("виден" if alt > 0 else "под горизонтом"))
    elif r["kind"] == "meteor":
        m = next(x for x in catalog.meteors if x["id"] == r["id"])
        ra = (m["ra"][0] + m["ra"][1] / 60.0 + m["ra"][2] / 3600.0) * 15.0
        dec = m["dec"][0] + m["dec"][1] / 60.0 + m["dec"][2] / 3600.0
        alt, az = altaz(ra, dec, lat, lon, jd)
        local = when_utc + timedelta(hours=3)
        if meteor_active(m, local):
            d = days_to_meteor_peak(m, local)
            status = "активен" + (", пик сегодня!" if d == 0 else f", пик через {d} дн.")
        else:
            status = f"начнётся {m['begin']}"
        print(f"  {m['parent']}, ZHR ~{m['zhr']}, период {m['begin']} — {m['end']}")
        print(f"  Радиант: RA {_fmt_hms(ra)}  Dec {_fmt_dms(dec)}  (пик {m['peak']})")
        print(f"  Сейчас: высота радианта {alt:+.1f}° — " + ("над горизонтом" if alt > 6 else "под горизонтом"))
        print(f"  {m['fact']}")
        print(f"  Статус: {status}")
    elif r["kind"] == "planet":
        key = NAME_TO_KEY.get(r["id"], r["id"])
        fact = catalog.planets["facts"][key]
        if key == "Sun":
            ra, dec = sun_position(jd)
        elif key == "Moon":
            ra, dec, phase, age, dist = moon_position(jd)
        else:
            ra, dec, r_geo = planet_position(key, jd)
        alt, az = altaz(ra, dec, lat, lon, jd)
        print(f"  {fact['type']}, расстояние {fact['dist']}")
        print(f"  RA {_fmt_hms(ra)}  Dec {_fmt_dms(dec)}")
        print(f"  {fact['fact']}")
        print(f"  Сейчас: высота {alt:+.1f}° — " + ("виден(а)" if alt > 0 else "под горизонтом"))
    return 0


def meteor_active(m, when):
    """Активен ли поток в дату when (MM-DD, переход года учитывается)."""
    s = when.strftime("%m-%d")
    if m["begin"] <= m["end"]:
        return m["begin"] <= s <= m["end"]
    return s >= m["begin"] or s <= m["end"]


def days_to_meteor_peak(m, when):
    """Дней до пика потока (отрицательно — пик уже был)."""
    y = when.year
    target = datetime(y, int(m["peak"][0:2]), int(m["peak"][3:5]), tzinfo=when.tzinfo)
    if (target - when).days < -180:
        target = datetime(y + 1, int(m["peak"][0:2]), int(m["peak"][3:5]), tzinfo=when.tzinfo)
    return (target - when).days


def meteors_state(catalog, when):
    """Список потоков с активностью и расстоянием до пика."""
    local = when + timedelta(hours=3)  # местное время Краснодара
    out = []
    for m in catalog.meteors:
        ra = (m["ra"][0] + m["ra"][1] / 60.0 + m["ra"][2] / 3600.0) * 15.0
        dec = m["dec"][0] + m["dec"][1] / 60.0 + m["dec"][2] / 3600.0
        alt, az = altaz(ra, dec, 45.0188, 39.0189, julian_day(local.replace(tzinfo=None)))
        out.append({
            "id": m["id"], "ru": m["ru"], "zhr": m["zhr"],
            "begin": m["begin"], "peak": m["peak"], "end": m["end"],
            "ra": ra, "dec": dec, "radiant_alt": round(alt, 1),
            "active": meteor_active(m, local),
            "days_to_peak": days_to_meteor_peak(m, local),
        })
    out.sort(key=lambda x: (not x["active"], abs(x["days_to_peak"])))
    return out


def _print_meteors(catalog, when):
    local = when + timedelta(hours=3)
    print(f"Метеорные потоки на {local:%Y-%m-%d} (местное время Краснодара):")
    print()
    for m in meteors_state(catalog, when):
        if m["active"]:
            d = m["days_to_peak"]
            if d == 0:
                peak = "пик сегодня!"
            elif d > 0:
                peak = f"пик через {d} дн."
            else:
                peak = f"пик был {-d} дн. назад"
            status = f"активен, {peak}"
        else:
            status = f"начнётся {m['begin']} (через {m['days_to_peak']} дн. до пика)"
        alt_s = f"высота {m['radiant_alt']:+.0f}°" if m["active"] else ""
        vis = "радиант над горизонтом" if m["radiant_alt"] > 6 else "радиант под горизонтом"
        print(f"  {m['ru']:<16} {m['id']:<4} ZHR ~{m['zhr']:<4} {status:<26} {vis} {alt_s}")
    print()
    print("ZHR — число метеоров в час для идеального наблюдателя при радианте в зените.")
    print("Реально видно заметно меньше: зависит от прозрачности неба и высоты радианта.")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="starmap", description="Карта звёздного неба: CLI-справочник")
    parser.add_argument("command", choices=["tonight", "find", "sky", "meteors"])
    parser.add_argument("query", nargs="?", help="что искать (для find)")
    parser.add_argument("--lat", type=float, default=DEFAULT_LAT)
    parser.add_argument("--lon", type=float, default=DEFAULT_LON)
    parser.add_argument("--time", help='момент времени, напр. "2026-12-08 22:00" (UTC)')
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    catalog = Catalog()
    if args.time:
        when = datetime.fromisoformat(args.time)
    else:
        when = datetime.now(timezone.utc).replace(tzinfo=None)

    if args.command == "tonight":
        if args.json:
            print(json.dumps(sky_state(catalog, args.lat, args.lon, when), ensure_ascii=False, indent=1))
        else:
            _print_tonight(catalog, args.lat, args.lon, when)
        return 0
    if args.command == "find":
        if not args.query:
            parser.error("укажите название объекта, например: find Сириус")
        return _print_find(catalog, args.query, args.lat, args.lon, when)
    if args.command == "meteors":
        if args.json:
            print(json.dumps(meteors_state(catalog, when), ensure_ascii=False, indent=1))
        else:
            _print_meteors(catalog, when)
        return 0
    if args.command == "sky":
        print(json.dumps(sky_state(catalog, args.lat, args.lon, when), ensure_ascii=False, indent=1))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
