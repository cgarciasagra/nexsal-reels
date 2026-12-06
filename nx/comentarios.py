# -*- coding: utf-8 -*-
"""
COMENTARIOS · responde a quien comenta la palabra clave
=======================================================
Si alguien comenta la palabra clave (PREPAGA, SUMATE o EMBAJADOR) o pide información
("info", "precio", "cuánto", "me interesa", "link"...) en un reel de los últimos 7 días:
  1. le manda por mensaje privado el link correspondiente,
  2. le responde en público "¡Te lo mandé por mensaje!" (eso suma comentarios y alcance),
  3. lo cuenta para el aprendizaje (es la señal más directa de interés real).
"""
import random, re, unicodedata
from .comun import cfg, leer_estado, guardar_estado, ahora, desde_iso, log
from . import meta, panel


def _norm(s):
    s = unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().lower()
    return s


def main():
    c, est = cfg(), leer_estado()
    if c.get("pausado"):
        return
    recientes = [r for r in est["reels"].values() if r["estado"] == "publicado" and r.get("media_id")
                 and (ahora() - desde_iso(r["publicado"])).days < 7]
    if not recientes:
        log("Sin reels recientes."); return
    tok = meta.token_pagina()
    hechos = set(est["comentarios_respondidos"])
    yo = c["meta"]["instagram_usuario"].lower()
    for r in recientes:
        interes = [_norm(x) for x in c.get("palabras_interes", [])]
        try:
            coms = meta.comentarios(r["media_id"], tok)
        except meta.ErrorMeta as e:
            log("No pude leer comentarios:", e); continue
        for cm in coms:
            if cm["id"] in hechos or (cm.get("username") or "").lower() == yo:
                continue
            txt = _norm(cm.get("text"))
            # 1) si escribió una palabra clave (PREPAGA, SUMATE, EMBAJADOR), manda el link de ESA palabra,
            #    aunque el reel sea de otro público; 2) si solo pidió info/precio, el link del público del reel.
            if any(n in txt for n in ("no me interesa", "no quiero", "no gracias", "no me sirve")):
                hechos.add(cm["id"]); continue          # primero las negativas: a esos no se les manda nada
            palabras = re.findall(r"[a-z]+", txt)
            pub = next((p for p in ("embajador", "vendedor", "cliente") if _norm(c["palabra_" + p]) in palabras), None)
            if not pub and any(k in txt for k in interes):
                pub = r["publico"]
            if pub:
                link = r.get("link") if pub == r["publico"] else None
                if not link:
                    base = c["link_" + pub]
                    link = base + ("&" if "?" in base else "?") + "src=w-reels-com"
                texto = c["mensaje_privado_" + pub].format(link=link)
                try:
                    meta.responder_privado(cm["id"], texto, tok)
                    meta.responder_publico(cm["id"], random.choice(c["respuesta_publica"]), tok)
                    r["comentarios_clave"] = r.get("comentarios_clave", 0) + 1
                    panel.contar_respuesta(est, "com", pub)
                    log("Respondido @%s en %s" % (cm.get("username"), r["id"]))
                except meta.ErrorMeta as e:
                    log("No pude responder a @%s: %s" % (cm.get("username"), e))
                hechos.add(cm["id"])
    est["comentarios_respondidos"] = list(hechos)[-5000:]
    if c.get("responder_mensajes_directos"):
        mensajes_directos(c, est, tok)
    guardar_estado(est)


def mensajes_directos(c, est, tok):
    """Si alguien manda PREPAGA, SUMATE o EMBAJADOR (o pide info) por mensaje directo, le responde con el enlace."""
    import datetime
    hechos = set(est.setdefault("mensajes_respondidos", []))
    ig = c["meta"]["instagram_id"]
    try:
        convs = meta.conversaciones(tok)
    except meta.ErrorMeta as e:
        log("No pude leer los mensajes directos (¿activaste 'Permitir acceso a los mensajes' en Instagram?):", e); return
    for cv in convs:
        msgs = cv.get("messages", {}).get("data", [])
        if not msgs:
            continue
        m = msgs[0]  # el más reciente
        de = (m.get("from") or {}).get("id")
        if not de or de == ig or m.get("id") in hechos:
            continue
        try:
            cuando = datetime.datetime.strptime(m["created_time"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=datetime.timezone.utc)
            if (datetime.datetime.now(datetime.timezone.utc) - cuando).total_seconds() > 23 * 3600:
                continue  # Instagram solo deja responder dentro de las 24 h
        except Exception:
            pass
        txt = _norm(m.get("message"))
        pub = None
        for p in ("embajador", "vendedor", "cliente"):
            if _norm(c["palabra_" + p]) in txt:
                pub = p; break
        if not pub and any(_norm(k) in txt for k in c.get("palabras_interes", [])):
            pub = "cliente"
        if not pub:
            continue
        base = c["link_" + pub]
        link = base + ("&" if "?" in base else "?") + "src=w-reels-dm"
        try:
            meta.responder_dm(de, c["mensaje_privado_" + pub].format(link=link), tok)
            log("Mensaje directo respondido (%s)" % pub)
            panel.contar_respuesta(est, "dm", pub)
        except meta.ErrorMeta as e:
            log("No pude responder un mensaje directo:", e)
        hechos.add(m.get("id"))
    est["mensajes_respondidos"] = list(hechos)[-5000:]


if __name__ == "__main__":
    main()
