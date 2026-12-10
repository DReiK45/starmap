# -*- coding: utf-8 -*-
"""Каталог неба: звёзды, созвездия, объекты, поиск и принадлежность созвездиям."""
import math

from . import data as _data
from .sky import altaz

# Спектральные классы по B-V (грубая шкала)
SPECTRAL_CLASSES = [
    (0.0, "B", "голубоватая"),
    (0.3, "A", "белая"),
    (0.58, "F", "жёлто-белая"),
    (0.81, "G", "жёлтая"),
    (1.4, "K", "оранжевая"),
    (2.0, "M", "красная"),
]

DEFAULT_LAT, DEFAULT_LON = 45.0188, 39.0189  # Краснодар


def spectral_class(bv):
    for edge, letter, name in SPECTRAL_CLASSES:
        if bv < edge:
            return letter, name
    return "M", "красная"


def _ring_unroll(ring, ra_pt):
    """Разворачивает кольцо в непрерывную RA-ветвь вокруг точки (ребра ≤ 180°)."""
    pts = []
    prev = None
    for r, d in ring:
        x = r
        if prev is None:
            x += round((ra_pt - x) / 360.0) * 360.0
        else:
            while x - prev > 180.0:
                x -= 360.0
            while x - prev < -180.0:
                x += 360.0
        pts.append([x, d])
        prev = x
    return pts


def _in_ring(ra, dec, ring):
    """Возвращает 'inside' | 'cap' | None (шапка — зона выше дуги намотанного кольца)."""
    pts = _ring_unroll(ring, ra)
    xs = [p[0] for p in pts]
    total = sum(abs(xs[i] - xs[i - 1]) for i in range(len(xs)))
    if total > 300.0:
        decs = [p[1] for p in pts]
        if max(decs) > 0 and dec > max(decs):
            return "cap"
        if max(decs) <= 0 and dec < min(decs):
            return "cap"
    inside = False
    j = len(pts) - 1
    for i, (x1, y1) in enumerate(pts):
        x2, y2 = pts[j]
        if (y1 > dec) != (y2 > dec):
            xin = (x2 - x1) * (dec - y1) / (y2 - y1) + x1
            if ra < xin:
                inside = not inside
        j = i
    return "inside" if inside else None


def _rank_cap(c, dec):
    # среди шапок ближе та, чья дуга выше (север) или ниже (юг)
    decs = [p[1] for p in c]
    return max(decs) if max(decs) > 0 else -min(decs)


class Catalog:
    def __init__(self):
        self.stars = _data.load_stars_bin()
        self.names = _data.load_names()
        self.consts = _data.load_constellations()
        self.facts = _data.load_facts()
        self.dso = _data.load_dso()
        self.planets = _data.load_planets()
        self.meteors = _data.load_meteors()
        self.abbrs = [c["abbr"] for c in self.consts]
        self.abbr_index = {a: i for i, a in enumerate(self.abbrs)}

    # ---------- звёзды ----------

    def star_name(self, name_idx):
        if name_idx == 0xFFFF or name_idx >= len(self.names):
            return None
        return self.names[name_idx]

    def brightest(self, n=20, mag_max=6.0):
        idx = [i for i, s in enumerate(self.stars) if s[2] <= mag_max]
        idx.sort(key=lambda i: self.stars[i][2])
        return idx[:n]

    def stars_in_constellation(self, abbr, n=8):
        ci = self.abbr_index.get(abbr)
        if ci is None:
            return []
        idx = [i for i, s in enumerate(self.stars) if s[5] == ci]
        idx.sort(key=lambda i: self.stars[i][2])
        return idx[:n]

    def constellation_of(self, ra, dec):
        """Созвездие по координатам: точный hit приоритетнее, среди шапок — ближайшая к полюсу."""
        caps = []
        for c in self.consts:
            for ring in c["bounds"]:
                st = _in_ring(ra, dec, ring)
                if st == "inside":
                    return c["abbr"]
                if st == "cap":
                    caps.append((_rank_cap(ring, dec), c["abbr"]))
        if caps:
            caps.sort(reverse=True)
            return caps[0][1]
        return None

    def search(self, query, limit=12):
        """Поиск по всем типам объектов. Возвращает список карточек-ссылок."""
        q = query.strip().lower()
        if not q:
            return []
        results = []

        for p in self.planets["order"]:
            f = self.planets["facts"][p]
            if q in f["ru"].lower() or q in p.lower():
                results.append({"kind": "planet", "id": p, "title": f["ru"]})

        for d in self.dso:
            names = [d["ru"].lower(), d["id"].lower()]
            if any(q in x for x in names) or any(q in (x or "").lower() for x in d.get("aliases", [])):
                results.append({"kind": "dso", "id": d["id"], "title": d["ru"]})

        for c in self.consts:
            if q in c["ru"].lower() or q in c["latin"].lower() or q == c["abbr"].lower():
                results.append({"kind": "const", "id": c["abbr"], "title": c["ru"]})

        for m in self.meteors:
            if q in m["ru"].lower() or q in m["id"].lower() or "метеор" in q:
                results.append({"kind": "meteor", "id": m["id"], "title": m["ru"]})

        for i, nm in enumerate(self.names):
            latin = nm.get("latin") or ""
            ru = nm.get("ru") or ""
            if q in ru.lower() or q in latin.lower():
                results.append({"kind": "star", "id": nm.get("idx"), "title": ru or latin, "latin": latin})
        return results[:limit]

    # ---------- видимость ----------

    def visible_stars(self, lat, lon, jd, min_alt=0.0, n=20):
        """Ярчайшие звёзды над горизонтом в момент jd."""
        out = []
        for i, s in enumerate(self.stars):
            alt, az = altaz(s[0], s[1], lat, lon, jd)
            if alt >= min_alt:
                out.append((s[2], i, alt, az))
        out.sort()
        return out[:n]

    def visible_dso(self, lat, lon, jd, min_alt=0.0):
        out = []
        for d in self.dso:
            ra = (d["ra"][0] + d["ra"][1] / 60.0 + d["ra"][2] / 3600.0) * 15.0
            dec = d["dec"][0] + d["dec"][1] / 60.0 + d["dec"][2] / 3600.0
            alt, az = altaz(ra, dec, lat, lon, jd)
            if alt >= min_alt:
                out.append((d["mag"], d["id"], alt, az))
        out.sort()
        return out
