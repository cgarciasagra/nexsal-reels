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
    sin_privado = []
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
                # 1) mensaje privado con el link (en Instagram, el único lugar fuera del perfil donde un link se puede tocar)
                privado = False
                try:
                    meta.responder_privado(cm["id"], texto, tok)
                    privado = True
                except meta.ErrorMeta as e:
                    log("Sin mensaje privado para @%s (%s): respondo en el comentario" % (cm.get("username"), str(e)[:120]))
                # 2) respuesta en el comentario: si salió el privado, avisa que lo mire; si no, lo manda al link del perfil
                publica = random.choice(c["respuesta_publica"]) if privado else c.get("respuesta_sin_privado_" + pub, c["respuesta_publica"][0])
                try:
                    meta.responder_publico(cm["id"], publica, tok)
                    r["comentarios_clave"] = r.get("comentarios_clave", 0) + 1
                    panel.contar_respuesta(est, "com", pub)
                    log("Respondido @%s en %s (%s)" % (cm.get("username"), r["id"], "privado + comentario" if privado else "solo comentario"))
                except meta.ErrorMeta as e:
                    log("No pude responder a @%s: %s" % (cm.get("username"), e))
                if not privado:
                    sin_privado.append("@%s (%s)" % (cm.get("username") or "?", {"cliente": "cliente", "vendedor": "asesor", "embajador": "embajador"}[pub]))
                hechos.add(cm["id"])
    est["comentarios_respondidos"] = list(hechos)[-5000:]
    if sin_privado:
        try:
            from . import github
            github.avisar_o_sumar("🙋 Pidieron info en un reel — %s" % ahora().strftime("%d/%m"),
                "Estas personas pidieron info en un comentario. Les respondí en el comentario que usen el link de tu perfil, "
                "pero **Instagram no dejó mandarles el mensaje privado**:\n\n" + "\n".join("- " + x for x in sin_privado) +
                "\n\n👉 Si querés, escribiles vos por Instagram: ya mostraron interés.\n\nCuando termines, cerrá este aviso («Close issue»).")
        except Exception as e:
            log("No pude mandar el aviso:", e)
    if c.get("responder_mensajes_directos"):
        mensajes_directos(c, est, tok)
    guardar_estado(est)


def mensajes_directos(c, est, tok):
    """Mensajes directos de Instagram:
    - la PRIMERA vez que alguien escribe PREPAGA, SUMATE o EMBAJADOR (o pide info), le responde con el enlace;
    - si esa persona vuelve a escribir (ya recibió el link), NO le repite el mensaje: te avisa por mail
      para que le contestes vos (es un interesado real y una charla humana convierte mucho más).
    No se guarda ni se reenvía el texto de nadie: el aviso solo dice cuántos te escribieron."""
    import datetime
    hechos = set(est.setdefault("mensajes_respondidos", []))
    ya_link = est.setdefault("dm_link_enviado", {})          # persona → cuándo le mandamos el link
    para_vos = 0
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
        # ¿esta persona ya recibió nuestro link (en esta charla o por una respuesta a su comentario)?
        nuestro = any((x.get("from") or {}).get("id") == ig for x in msgs[1:])
        if nuestro or de in ya_link:
            para_vos += 1
            hechos.add(m.get("id"))
            continue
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
            ya_link[de] = ahora().isoformat()
        except meta.ErrorMeta as e:
            log("No pude responder un mensaje directo:", e)
        hechos.add(m.get("id"))
    est["mensajes_respondidos"] = list(hechos)[-5000:]
    # se olvida a quien le mandamos el link hace más de 30 días (si vuelve a pedir info, recibe el link de nuevo)
    lim = (ahora() - datetime.timedelta(days=30)).isoformat()
    est["dm_link_enviado"] = {k: v for k, v in ya_link.items() if v >= lim}
    if para_vos:
        log("%d persona(s) respondieron el mensaje: aviso para contestar a mano" % para_vos)
        try:
            from . import github
            github.avisar_o_sumar("💬 Te respondieron por Instagram — %s" % ahora().strftime("%d/%m"),
                "**%d persona%s respondi%s el mensaje con el link** y está%s esperando tu respuesta.\n\n"
                "👉 Entrá a Instagram → Mensajes y contestale%s vos: ya mostraron interés, una charla humana es lo que más convierte.\n\n"
                "⏰ Instagram deja responder solo dentro de las 24 horas desde su último mensaje.\n\n"
                "Cuando termines, cerrá este aviso (botón «Close issue»)." % (
                    para_vos, "s" if para_vos > 1 else "", "eron" if para_vos > 1 else "ó", "n" if para_vos > 1 else "", "s" if para_vos > 1 else ""))
        except Exception as e:
            log("No pude mandar el aviso:", e)


if __name__ == "__main__":
    main()
