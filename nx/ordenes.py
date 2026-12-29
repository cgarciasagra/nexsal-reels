# -*- coding: utf-8 -*-
"""
ÓRDENES DEL PANEL · aplica los cambios que el dueño hace en nexsal.com.ar/reels-panel
====================================================================================
El panel (Cloudflare) nunca toca datos/estado.json: deja cada pedido como un archivo nuevo en
datos/ordenes/AAAAMMDD-HHMMSS-xxxx.json. Así no choca con lo que el sistema guarda al mismo tiempo.
Este módulo corre al principio de cada tarea (y en la tarea «ordenes», que el panel lanza cuando se pide
«publicar ya»): aplica las órdenes en orden, anota el resultado en estado["ordenes_log"] y borra el archivo.

Tipos de orden (campo "tipo"):
  reemplazar  {saca, nuevo}        el reel «saca» pasa al día siguiente (mismo horario); «nuevo» ocupa su lugar
  agregar     {nuevo, programado}  un reel propio en un horario libre (o "ya")
  posponer    {rid, a}             a = "manana" (mismo horario, próximo día libre) o fecha ISO
  textos      {rid, ...}           cambia caption / caption_fb / yt_titulo / yt_desc / yt_tags / sin_ia / redes / portada_ms
  publicar_ya {rid}                se publica en la próxima pasada (la del panel o la siguiente programada)
  descartar   {rid}                no se publica

«nuevo» trae: id, asset (nombre del video en el release «videos»), caption, caption_fb, yt_titulo, yt_desc,
yt_tags, sin_ia, redes {"fb": bool, "yt": bool}, portada_ms, duracion, publico, transcripcion.
"""
import os, re, json, glob, datetime
from .comun import RAIZ, leer_estado, guardar_estado, ahora, iso, desde_iso, log

CARPETA = os.path.join(RAIZ, "datos", "ordenes")
EDITABLES = ("caption", "caption_fb", "yt_titulo", "yt_desc", "yt_tags", "sin_ia", "redes", "portada_ms", "publico")
VIVOS = ("pendiente", "aprobado")


def _ocupado(est, programado, salvo=None):
    return any(r.get("programado") == programado and r.get("estado") in VIVOS + ("publicado",) and r.get("id") != salvo
               for r in est["reels"].values())


def _dia_siguiente_libre(est, programado, salvo=None):
    """Mismo horario, el primer día siguiente que esté libre (hasta 14 días)."""
    d = desde_iso(programado)
    base = max(d, ahora())   # si ya pasó, desde hoy
    d = base.replace(hour=d.hour, minute=d.minute, second=0, microsecond=0)
    for _ in range(14):
        d += datetime.timedelta(days=1)
        if not _ocupado(est, iso(d), salvo):
            return iso(d)
    return iso(d)


def _limpio(txt, n):
    return str(txt or "").replace("\r", "")[:n]


def _reel_nuevo(n, programado):
    rid = re.sub(r"[^0-9A-Za-z-]", "", str(n.get("id") or ""))[:60]
    if not re.match(r"^\d{8}-\d{6}-", rid):
        raise ValueError("id inválido")
    redes = n.get("redes") or {}
    r = {
        "id": rid, "estado": "aprobado", "creado": iso(), "programado": programado, "hora": programado[11:16],
        "publico": n.get("publico") if n.get("publico") in ("cliente", "vendedor", "embajador") else "cliente",
        "estructura": "PROPIO", "frases": [], "variantes": [], "combinacion": "PROPIO-" + rid[16:], "brazos": [],
        "duracion": round(float(n.get("duracion") or 0), 1), "voz": "dueño", "formato": "propio",
        "estilo": {"formato": "propio"}, "ciudad": None, "trial": False, "musica": None,
        "asset": _limpio(n.get("asset") or rid + ".mp4", 120),
        "caption": _limpio(n.get("caption"), 2200), "caption_fb": _limpio(n.get("caption_fb"), 5000),
        "link": _limpio(n.get("link"), 300),
        "yt_titulo": _limpio(n.get("yt_titulo"), 100), "yt_desc": _limpio(n.get("yt_desc"), 4900),
        "yt_tags": [str(t)[:40] for t in (n.get("yt_tags") or [])][:20],
        "sin_ia": bool(n.get("sin_ia")),
        "redes": {"fb": redes.get("fb", True) is not False, "yt": redes.get("yt", True) is not False},
        "portada_ms": int(n.get("portada_ms") or 400),
        "transcripcion": _limpio(n.get("transcripcion"), 6000),
        "origen": "panel",
    }
    if not r["caption"]:
        raise ValueError("falta el texto de Instagram")
    return r


def _aplicar(est, o):
    tipo = o.get("tipo")
    R = est["reels"]
    if tipo in ("reemplazar", "agregar"):
        n = o.get("nuevo") or {}
        if n.get("id") in R:
            return "ya estaba cargado"
        if tipo == "reemplazar":
            sale = R.get(o.get("saca") or "")
            if not sale or sale.get("estado") not in VIVOS:
                raise ValueError("el reel a reemplazar ya no está en cola")
            programado = sale["programado"]
            if desde_iso(programado) < ahora() - datetime.timedelta(hours=1):
                programado = iso(ahora().replace(second=0, microsecond=0))
            sale["programado"] = _dia_siguiente_libre(est, sale["programado"], sale["id"])
            sale["hora"] = sale["programado"][11:16]
            sale["nota_panel"] = "%s: pasó al %s (lo reemplazó %s)" % (iso()[:16], sale["programado"][:16], n.get("id"))
        else:
            programado = o.get("programado")
            if not programado or programado == "ya":
                programado = iso(ahora().replace(second=0, microsecond=0))
            desde_iso(programado)   # valida
        r = _reel_nuevo(n, programado)
        if o.get("ya"):
            r["ya"] = True
        R[r["id"]] = r
        return "cargado para %s" % programado[:16].replace("T", " ")
    r = R.get(o.get("rid") or "")
    if not r:
        raise ValueError("no encuentro el reel")
    if tipo == "posponer":
        if r.get("estado") not in VIVOS:
            raise ValueError("ya no está en cola")
        a = o.get("a") or "manana"
        r["programado"] = _dia_siguiente_libre(est, r["programado"], r["id"]) if a == "manana" else iso(desde_iso(a))
        r["hora"] = r["programado"][11:16]
        return "pasó al %s" % r["programado"][:16].replace("T", " ")
    if tipo == "textos":
        if r.get("estado") not in VIVOS:
            raise ValueError("ya se publicó: los textos no se pueden cambiar desde acá")
        for k in EDITABLES:
            if k in o:
                v = o[k]
                if k == "redes":
                    v = {"fb": (v or {}).get("fb", True) is not False, "yt": (v or {}).get("yt", True) is not False}
                elif k == "sin_ia":
                    v = bool(v)
                elif k == "portada_ms":
                    v = int(v or 400)
                elif k == "yt_tags":
                    v = [str(t)[:40] for t in (v or [])][:20]
                else:
                    v = _limpio(v, 5000)
                r[k] = v
        return "textos actualizados"
    if tipo == "publicar_ya":
        if r.get("estado") not in VIVOS:
            raise ValueError("ya no está en cola")
        r["estado"] = "aprobado"
        r["ya"] = True
        r["programado"] = iso(ahora().replace(second=0, microsecond=0))
        r["hora"] = r["programado"][11:16]
        return "sale en la próxima pasada"
    if tipo == "descartar":
        if r.get("estado") not in VIVOS:
            raise ValueError("ya no está en cola")
        r["estado"] = "descartado"
        r["descartado_por"] = "panel"
        return "descartado"
    raise ValueError("tipo de orden desconocido: %s" % tipo)


def aplicar():
    archivos = sorted(glob.glob(os.path.join(CARPETA, "*.json")))
    if not archivos:
        return 0
    est = leer_estado()
    hist = est.setdefault("ordenes_log", [])
    n = 0
    for f in archivos:
        nombre = os.path.basename(f)
        o = {}
        try:
            with open(f, encoding="utf-8") as fh:
                o = json.load(fh)
            res, ok = _aplicar(est, o), True
        except Exception as e:
            res, ok = str(e), False
            o = o if isinstance(o, dict) else {}
        hist.append({"archivo": nombre, "tipo": o.get("tipo"), "rid": o.get("rid") or o.get("saca") or (o.get("nuevo") or {}).get("id"),
                     "ok": ok, "resultado": res, "aplicado": iso(), "pedido": o.get("pedido")})
        log("Orden %s (%s): %s" % (nombre, o.get("tipo"), res))
        os.remove(f)
        n += 1
    est["ordenes_log"] = hist[-60:]
    guardar_estado(est)
    return n


if __name__ == "__main__":
    log("Órdenes del panel aplicadas:", aplicar())
