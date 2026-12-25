# -*- coding: utf-8 -*-
"""
PANEL · manda los números de los reels al Administrador de NexSal (sección «Reels»)
=================================================================================
Una vez por día (después de medir) y cada vez que se publica un reel, envía al Apps Script:
  - la lista de reels publicados con sus últimas métricas de Instagram,
  - una «foto» del día con lo acumulado de cada reel (así el panel calcula las vistas de cada día),
  - cuántas respuestas automáticas mandó por día (comentarios y mensajes directos),
  - lo que va aprendiendo (mejor gancho, duración y horario).
Los clics, cotizaciones, registros y afiliaciones los cuenta el propio Apps Script con el código de cada reel.
No viaja ningún dato personal.
"""
import os, re, json, datetime
import requests
from .comun import cfg, leer_estado, ahora, desde_iso, log
from .banco import BANCO
from . import conversiones


def _txt(fid):
    t = (BANCO.get(fid) or {}).get("texto", fid)
    return re.sub(r"\s+", " ", t.replace("|", " ").replace("*", "")).strip()


def _num(v):
    try:
        return round(float(v), 2)
    except (TypeError, ValueError):
        return 0


def armar(est, fotos=None):
    reels = []
    for r in est["reels"].values():
        if r.get("estado") != "publicado" or not r.get("publicado"):
            continue
        m = dict(r.get("metricas_hoy") or r.get("metricas_7d") or r.get("metricas_72h") or r.get("metricas_24h") or {})
        f = dict(r.get("metricas_fb_hoy") or {})
        reels.append({
            "codigo": conversiones.codigo(r["id"]), "id": r["id"], "publicado": r["publicado"], "publico": r["publico"],
            "estructura": r.get("estructura", ""), "gancho": _txt(r["frases"][0]) if r.get("frases") else (r.get("guion_avatar", "")[:80]),
            "trial": bool(r.get("trial")), "permalink": r.get("permalink") or "", "duracion": _num(r.get("duracion")),
            "vistas": _num(m.get("views")), "alcance": _num(m.get("reach")), "likes": _num(m.get("likes")),
            "comentarios": _num(m.get("comments")), "compartidos": _num(m.get("shares")), "guardados": _num(m.get("saved")),
            "visto_prom": _num(m.get("ig_reels_avg_watch_time")), "salteo": _num(m.get("reels_skip_rate")),
            "respuestas": int(r.get("comentarios_clave", 0)), "puntaje": r.get("puntaje"),
            "en_facebook": bool(r.get("facebook_id")), "voz": r.get("voz", "mujer"),
            "fb_vistas": _num(f.get("views")), "fb_alcance": _num(f.get("reach")), "fb_likes": _num(f.get("likes")),
            "fb_comentarios": _num(f.get("comments")), "fb_compartidos": _num(f.get("shares")), "fb_visto_prom": _num(f.get("avg_ms")),
        })
    aprende = {}
    for grupo in ("gancho", "duracion", "hora", "estructura", "voz"):
        b = est.get("brazos", {}).get(grupo, {})
        filas = [(k, v) for k, v in b.items() if v.get("ok", 0) + v.get("mal", 0) >= 1]
        filas.sort(key=lambda kv: -(kv[1]["ok"] + 1) / (kv[1]["ok"] + kv[1]["mal"] + 2))
        aprende[grupo] = [{"opcion": _txt(k) if grupo == "gancho" else k, "usos": v.get("usos", 0),
                           "tasa": round(100 * (v["ok"] + 1) / (v["ok"] + v["mal"] + 2))} for k, v in filas[:5]]
    corte = (ahora() - datetime.timedelta(days=400)).strftime("%Y-%m-%d")
    resp = {d: v for d, v in est.get("respuestas_dia", {}).items() if d >= corte}
    return {"reels": reels, "fotos": fotos or [], "respuestas": resp, "aprende": aprende,
            "por_dia": est.get("frecuencia", {}).get("por_dia"), "actualizado": ahora().strftime("%Y-%m-%d %H:%M")}


def fotos_del_dia(est, tok):
    """Pide a Instagram y a Facebook lo acumulado de cada reel de los últimos 60 días."""
    from . import meta
    fecha = (ahora() - datetime.timedelta(hours=6)).strftime("%Y-%m-%d")   # a las 3 de la mañana cuenta como «ayer»
    out = []
    for r in est["reels"].values():
        if r.get("estado") != "publicado" or not r.get("media_id"):
            continue
        if (ahora() - desde_iso(r["publicado"])).days > 60:
            continue
        try:
            m = meta.metricas(r["media_id"], tok)
        except Exception as e:
            log("Sin métricas de Instagram para", r["id"], e); m = {}
        f = {}
        if r.get("facebook_id"):
            try:
                f = meta.metricas_facebook(r["facebook_id"], tok)
                if f.get("_error"):
                    log("Facebook no dio métricas de", r["id"], f["_error"])
            except Exception as e:
                log("Sin métricas de Facebook para", r["id"], e)
        if not m and not f:
            continue
        if m:
            r["metricas_hoy"] = m
        if f:
            r["metricas_fb_hoy"] = f
        m = m or r.get("metricas_hoy") or {}
        out.append({"fecha": fecha, "codigo": conversiones.codigo(r["id"]), "vistas": _num(m.get("views")),
                    "alcance": _num(m.get("reach")), "likes": _num(m.get("likes")), "comentarios": _num(m.get("comments")),
                    "compartidos": _num(m.get("shares")), "guardados": _num(m.get("saved")),
                    "fb_vistas": _num(f.get("views")), "fb_alcance": _num(f.get("reach")),
                    "fb_interacciones": _num(f.get("likes")) + _num(f.get("comments")) + _num(f.get("shares")),
                    "fb_compartidos": _num(f.get("shares"))})
    return out


def enviar(est, fotos=None, c=None):
    """Nunca frena al resto del sistema: si falla, solo lo anota."""
    c = c or cfg()
    url, clave = c.get("api_url"), os.environ.get("NEXSAL_REELS_CLAVE", "")
    if not url or not clave:
        log("Panel del Administrador: falta el secret NEXSAL_REELS_CLAVE (se activa cuando lo cargues)."); return
    try:
        cuerpo = json.dumps({"fn": "reelsGuardar", "args": [clave, armar(est, fotos)]}, ensure_ascii=False)
        r = requests.post(url, data=cuerpo.encode("utf-8"), headers={"Content-Type": "text/plain;charset=utf-8"},
                          timeout=120, allow_redirects=True)
        j = r.json()
        res = j.get("resultado") or {}
        if j.get("ok") and res.get("ok"):
            log("Panel del Administrador actualizado (%s reels, %s fotos)" % (res.get("reels"), res.get("fotos")))
        else:
            log("El Administrador no aceptó los datos:", j.get("error") or res.get("mensaje"))
    except Exception as e:
        log("No pude actualizar el panel del Administrador:", e)


def contar_respuesta(est, tipo, publico):
    """tipo: 'com' (comentario respondido) o 'dm' (mensaje directo respondido)."""
    d = ahora().strftime("%Y-%m-%d")
    dia = est.setdefault("respuestas_dia", {}).setdefault(d, {"com": 0, "dm": 0, "cliente": 0, "vendedor": 0, "embajador": 0})
    dia[tipo] = dia.get(tipo, 0) + 1
    dia[publico] = dia.get(publico, 0) + 1
