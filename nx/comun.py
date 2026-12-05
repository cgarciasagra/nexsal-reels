# -*- coding: utf-8 -*-
"""Utilidades compartidas: rutas, configuración, estado (memoria del sistema) y hora argentina."""
import json, os, datetime, subprocess

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(RAIZ, "config.json")
ESTADO = os.path.join(RAIZ, "datos", "estado.json")
VOCES = os.path.join(RAIZ, "voces")
MOTOR = os.path.join(RAIZ, "motor")
SALIDA = os.path.join(RAIZ, "salida")
TZ = datetime.timezone(datetime.timedelta(hours=-3))  # Argentina


def ahora():
    return datetime.datetime.now(TZ)


def iso(dt=None):
    return (dt or ahora()).isoformat(timespec="seconds")


def desde_iso(s):
    return datetime.datetime.fromisoformat(s)


def cfg():
    with open(CONFIG, encoding="utf-8") as f:
        return json.load(f)


def leer_estado():
    if not os.path.exists(ESTADO):
        return {"reels": {}, "brazos": {}, "frecuencia": {}, "comentarios_respondidos": [], "avisos": []}
    with open(ESTADO, encoding="utf-8") as f:
        e = json.load(f)
    for k, v in {"reels": {}, "brazos": {}, "frecuencia": {}, "comentarios_respondidos": [], "avisos": []}.items():
        e.setdefault(k, v)
    return e


def guardar_estado(e):
    os.makedirs(os.path.dirname(ESTADO), exist_ok=True)
    tmp = ESTADO + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(e, f, ensure_ascii=False, indent=1)
    os.replace(tmp, ESTADO)


def duracion(archivo):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", archivo],
                         capture_output=True, text=True).stdout.strip()
    return float(out)


def log(*a):
    print("[" + ahora().strftime("%d/%m %H:%M") + "]", *a, flush=True)
