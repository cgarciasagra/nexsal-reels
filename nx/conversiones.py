# -*- coding: utf-8 -*-
"""
CONVERSIONES · qué trajo de verdad cada reel
============================================
Cada reel publica sus links con un código propio (?src=w-rAAMMDDHHMMSS). Tu web ya mide todo lo que pasa con ese
código (cotizador, legajos, cuentas de asesor, altas de Embajador). Una vez por día el sistema le pide a tu Apps Script
el resumen por reel (función reelsResumen, protegida con la clave NEXSAL_REELS_CLAVE) y lo usa para aprender.

Valor de cada cosa (más alto = más cerca de una venta):
  afiliación aprobada 8 · legajo iniciado 4 · cuenta de asesor creada 4 · alta de Embajador 3
  tocó «Afiliarme» 2 · dejó su contacto en el cotizador 1 · aprobó el filtro de /sumate 1
"""
import os, re, requests
from .comun import cfg, log

PESOS = {"aprobados": 8, "legajos": 4, "cuentas": 4, "embAltas": 3, "cotAfiliarme": 2, "cotContacto": 1, "sumFiltro": 1}


def codigo(rid, red="ig"):
    """20261205-181317-A10 → w-r261205181317 (Instagram) · w-f261205181317 (Facebook)"""
    d = re.sub(r"\D", "", rid)[:14]
    return {"fb": "w-f", "yt": "w-y"}.get(red, "w-r") + d[2:14]   # w-y… = YouTube


def por_reel(c=None):
    c = c or cfg()
    url = c.get("api_url")
    clave = os.environ.get("NEXSAL_REELS_CLAVE", "")
    if not url or not clave:
        raise RuntimeError("falta api_url en config.json o el secret NEXSAL_REELS_CLAVE")
    r = requests.post(url, data='{"fn":"reelsResumen","args":["%s",180]}' % clave.replace('"', ""),
                      headers={"Content-Type": "text/plain;charset=utf-8"}, timeout=90, allow_redirects=True)
    j = r.json()
    if not j.get("ok") or not (j.get("resultado") or {}).get("ok"):
        raise RuntimeError("la web respondió: %s" % (j.get("error") or (j.get("resultado") or {}).get("mensaje")))
    datos = j["resultado"]["reels"]
    out = {}
    from .comun import leer_estado
    for rid in leer_estado()["reels"]:
        xs = [datos.get(codigo(rid)), datos.get(codigo(rid, "fb")), datos.get(codigo(rid, "yt"))]   # Instagram + Facebook + YouTube
        if any(xs):
            out[rid] = sum(PESOS[k] * ((x or {}).get(k) or 0) for x in xs for k in PESOS)
    log("Conversiones medidas en %d reels" % len(out))
    return out
