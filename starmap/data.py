# -*- coding: utf-8 -*-
"""Загрузка встроенных каталогов пакета starmap."""
import json
import struct
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"


def _load_json(name):
    with open(DATA_DIR / name, encoding="utf-8") as f:
        return json.load(f)


def load_stars_bin(path=None):
    """stars.bin: заголовок 'ST8b' + u16 n, затем n записей по 9 байт:
    ra u16 (deg/360*65536), dec u16 ((dec+90)/180*65535), mag u8 ((mag+2)*25),
    bv u8, name u16 (0xFFFF — нет), cons u8 (0xFF — нет).
    Возвращает список кортежей (ra, dec, mag, bv, name_idx, cons_idx).
    """
    path = Path(path) if path else DATA_DIR / "stars.bin"
    blob = path.read_bytes()
    magic, n = struct.unpack_from("<4sH", blob, 0)
    assert magic == b"ST8b", "не тот файл каталога"
    out = []
    off = 6
    for _ in range(n):
        ra, dec, mag, bv, name, cons = struct.unpack_from("<HHBBHB", blob, off)
        out.append((ra / 65536.0 * 360.0, dec / 65535.0 * 180.0 - 90.0,
                    mag / 25.0 - 2.0, bv / 100.0 - 0.5, name, cons))
        off += 9
    return out


def load_names():
    """names.json: [{latin, ru, bayer, cons}] — имя звёзд по индексу."""
    return _load_json("names.json")


def load_constellations():
    """constellations.json: {abbr, ru, latin, label, lines, bounds}."""
    return _load_json("constellations.json")


def load_facts():
    """facts.json: справочник (звёзды по HIP, созвездия, планеты)."""
    return _load_json("facts.json")


def load_dso():
    """dso.json: список объектов глубокого космоса."""
    return _load_json("dso.json")


def load_planets():
    """planets.json: порядок, факты; элементы орбит живут в sky.PLANET_ELEMENTS."""
    return _load_json("planets.json")


def load_meteors():
    """meteors.json: годовые метеорные потоки (радиант, период, пик, ZHR)."""
    return _load_json("meteors.json")
