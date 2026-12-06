# -*- coding: utf-8 -*-
"""
COMENTARIOS Y MENSAJES · responde con el link a quien pide info (Instagram y Facebook)
====================================================================================
Comentarios (reels de los últimos 7 días):
  Si alguien comenta la palabra clave (PREPAGA, SUMATE o EMBAJADOR) o pide información
  ("info", "precio", "cuánto", "me interesa", "link"...):
    1. le manda por mensaje privado el link (Instagram Direct / Messenger),
    2. le responde en el comentario: "te lo mandé por mensaje" (o, si Meta no dejó mandar el privado,
       lo manda al link del perfil en Instagram / le deja el link en Facebook, donde sí se puede tocar),
    3. lo cuenta para el aprendizaje y el panel del Administrador.
Mensajes directos:
  La PRIMERA vez que alguien pide info, le responde con el link. Si después vuelve a escribir,
  NO le repite el mensaje: te avisa por mail para que le contestes vos.
Nunca se guarda ni se reenvía el texto de nadie.
"""
import random, re, unicodedata, datetime
from .comun import cfg, leer_estado, guardar_estado, ahora, desde_iso, log
from . import meta, panel, textos

NEGATIVAS = ("no me interesa", "no quiero", "no gracias", "no me sirve")
NOMBRE_PUB = {"cliente": "cliente", "vendedor": "asesor", "embajador": "embajador"}


def _norm(s):
    return unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().lower()


def _publico_de(c, txt, por_defecto=None):
    """Qué pidió: la palabra clave manda; si solo pidió info/precio, el público del reel. None = no pidió nada."""
    txt = _norm(txt)
    if any(n in txt for n in NEGATIVAS):
        return None
    palabras = re.findall(r"[a-z]+", txt)
    pub = next((p for p in ("embajador", "vendedor", "cliente") if _norm(c["palabra_" + p]) in palabras), None)
    if not pub and any(_norm(k) in txt for k in c.get("palabras_interes", [])):
        pub = por_defecto
    return pub


def _link(c, r, pub, red, origen):
    """El link del reel (con su código y su red) si pidió lo mismo que ofrece el reel; si no, el general."""
    if r and pub == r["publico"]:
        return textos.link_para(pub, c, r["id"], red=red)
    base = c["link_" + pub]
    return base + ("&" if "?" in base else "?") + "src=" + origen


def _avisar(titulo, texto):
    try:
        from . import github
        github.avisar_o_sumar(titulo + " — " + ahora().strftime("%d/%m"), texto)
    except Exception as e:
        log("No pude mandar el aviso:", e)


# ---------------------------------------------------------------------------
# COMENTARIOS
# ---------------------------------------------------------------------------
def comentarios_instagram(c, est, tok, recientes, hechos, sin_privado):
    yo = c["meta"]["instagram_usuario"].lower()
    for r in recientes:
        if not r.get("media_id"):
            continue
        try:
            coms = meta.comentarios(r["media_id"], tok)
        except meta.ErrorMeta as e:
            log("No pude leer comentarios de Instagram:", e); continue
        for cm in coms:
            if cm["id"] in hechos or (cm.get("username") or "").lower() == yo:
                continue
            hechos.add(cm["id"])
            pub = _publico_de(c, cm.get("text"), r["publico"])
            if not pub:
                continue
            texto = c["mensaje_privado_" + pub].format(link=_link(c, r, pub, "ig", "w-reels-com"))
            privado = False
            try:
                meta.responder_privado(cm["id"], texto, tok); privado = True
            except meta.ErrorMeta as e:
                log("Instagram: sin mensaje privado para @%s (%s)" % (cm.get("username"), str(e)[:120]))
            publica = random.choice(c["respuesta_publica"]) if privado else c.get("respuesta_sin_privado_" + pub, c["respuesta_publica"][0])
            try:
                meta.responder_publico(cm["id"], publica, tok)
            except meta.ErrorMeta as e:
                log("Instagram: no pude responder el comentario de @%s: %s" % (cm.get("username"), e))
            r["comentarios_clave"] = r.get("comentarios_clave", 0) + 1
            panel.contar_respuesta(est, "com", pub)
            log("Instagram: respondido @%s en %s (%s)" % (cm.get("username"), r["id"], "privado + comentario" if privado else "solo comentario"))
            if not privado:
                sin_privado.append("Instagram · @%s (%s)" % (cm.get("username") or "?", NOMBRE_PUB[pub]))


def comentarios_facebook(c, est, tok, recientes, hechos, sin_privado):
    pagina = str(c["meta"]["pagina_id"])
    for r in recientes:
        if not r.get("facebook_id"):
            continue
        try:
            coms = meta.fb_comentarios(r["facebook_id"], tok)
        except meta.ErrorMeta as e:
            log("Facebook: no pude leer comentarios (¿falta el permiso pages_read_user_content?):", str(e)[:200]); return
        for cm in coms:
            cid = "fb:" + cm["id"]
            if cid in hechos or str((cm.get("from") or {}).get("id")) == pagina:
                continue
            hechos.add(cid)
            pub = _publico_de(c, cm.get("message"), r["publico"])
            if not pub:
                continue
            link = _link(c, r, pub, "fb", "w-reels-com")
            privado = False
            try:
                meta.fb_responder_privado(cm["id"], c["mensaje_privado_" + pub].format(link=link), tok); privado = True
            except meta.ErrorMeta as e:
                log("Facebook: sin Messenger para un comentario (%s)" % str(e)[:120])
            # en Facebook el link de un comentario SÍ se puede tocar
            publica = random.choice(c.get("respuesta_publica_fb") or c["respuesta_publica"]) if privado else \
                c.get("respuesta_link_fb", "¡Gracias! 🙌 Acá tenés el link: {link}").format(link=link)
            try:
                meta.fb_responder_publico(cm["id"], publica, tok)
            except meta.ErrorMeta as e:
                log("Facebook: no pude responder el comentario (¿falta pages_manage_engagement?):", str(e)[:200])
                continue
            r["comentarios_clave"] = r.get("comentarios_clave", 0) + 1
            panel.contar_respuesta(est, "com", pub)
            log("Facebook: respondido un comentario en %s (%s)" % (r["id"], "Messenger + comentario" if privado else "link en el comentario"))
            if not privado:
                sin_privado.append("Facebook · %s (%s)" % ((cm.get("from") or {}).get("name") or "alguien", NOMBRE_PUB[pub]))


# ---------------------------------------------------------------------------
# MENSAJES DIRECTOS (Instagram Direct y Messenger)
# ---------------------------------------------------------------------------
def _dms(c, est, tok, red, convs, propio, enviar):
    """red: 'ig' o 'fb'. propio: id de la cuenta (para reconocer nuestros mensajes). Devuelve cuántos esperan respuesta humana."""
    hechos = set(est.setdefault("mensajes_respondidos", []))
    ya_link = est.setdefault("dm_link_enviado", {})          # persona → cuándo le mandamos el link
    para_vos = 0
    for cv in convs:
        msgs = cv.get("messages", {}).get("data", [])
        if not msgs:
            continue
        m = msgs[0]  # el más reciente
        de = str((m.get("from") or {}).get("id") or "")
        clave = red + ":" + str(m.get("id"))
        if not de or de == str(propio) or clave in hechos or m.get("id") in hechos:
            continue
        try:
            cuando = datetime.datetime.strptime(m["created_time"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=datetime.timezone.utc)
            if (datetime.datetime.now(datetime.timezone.utc) - cuando).total_seconds() > 23 * 3600:
                continue  # solo se puede responder dentro de las 24 h
        except Exception:
            pass
        hechos.add(clave)
        persona = red + ":" + de
        # ¿ya recibió nuestro link (en esta charla o por una respuesta a su comentario)? → que le contestes vos
        if any(str((x.get("from") or {}).get("id")) == str(propio) for x in msgs[1:]) or persona in ya_link:
            para_vos += 1
            continue
        pub = _publico_de(c, m.get("message"), "cliente")
        if not pub:
            continue
        try:
            enviar(de, c["mensaje_privado_" + pub].format(link=_link(c, None, pub, red, "w-reels-dm" if red == "ig" else "w-fb-dm")), tok)
            ya_link[persona] = ahora().isoformat()
            panel.contar_respuesta(est, "dm", pub)
            log("%s: mensaje respondido con el link (%s)" % ("Instagram" if red == "ig" else "Messenger", pub))
        except meta.ErrorMeta as e:
            log("%s: no pude responder un mensaje: %s" % ("Instagram" if red == "ig" else "Messenger", str(e)[:200]))
    est["mensajes_respondidos"] = list(hechos)[-5000:]
    lim = (ahora() - datetime.timedelta(days=30)).isoformat()
    est["dm_link_enviado"] = {k: v for k, v in ya_link.items() if v >= lim}
    return para_vos


def mensajes_directos(c, est, tok):
    total = []
    try:
        n = _dms(c, est, tok, "ig", meta.conversaciones(tok), c["meta"]["instagram_id"], meta.responder_dm)
        if n:
            total.append("%d en Instagram" % n)
    except meta.ErrorMeta as e:
        log("No pude leer los mensajes de Instagram (¿activaste 'Permitir acceso a los mensajes'?):", str(e)[:200])
    if c.get("responder_facebook", True):
        try:
            n = _dms(c, est, tok, "fb", meta.fb_conversaciones(tok), c["meta"]["pagina_id"], meta.fb_responder_dm)
            if n:
                total.append("%d en Messenger" % n)
        except meta.ErrorMeta as e:
            log("Messenger: no pude leer los mensajes (¿falta el permiso pages_messaging?):", str(e)[:200])
    if total:
        log("Respondieron el mensaje con el link: %s → aviso para contestar a mano" % ", ".join(total))
        _avisar("💬 Te respondieron un mensaje",
                "**Te respondieron el mensaje con el link: %s.** Están esperando tu respuesta.\n\n"
                "👉 Entrá a Instagram → Mensajes y/o a Messenger de la página y contestales vos: ya mostraron interés, "
                "una charla humana es lo que más convierte.\n\n"
                "⏰ Meta deja responder solo dentro de las 24 horas desde su último mensaje.\n\n"
                "Cuando termines, cerrá este aviso (botón «Close issue»)." % ", ".join(total))


def main():
    c, est = cfg(), leer_estado()
    if c.get("pausado"):
        return
    tok = meta.token_pagina()
    recientes = [r for r in est["reels"].values() if r["estado"] == "publicado" and r.get("publicado")
                 and (ahora() - desde_iso(r["publicado"])).days < 7]
    hechos = set(est.setdefault("comentarios_respondidos", []))
    sin_privado = []
    if recientes:
        comentarios_instagram(c, est, tok, recientes, hechos, sin_privado)
        if c.get("responder_facebook", True):
            comentarios_facebook(c, est, tok, recientes, hechos, sin_privado)
    est["comentarios_respondidos"] = list(hechos)[-5000:]
    if sin_privado:
        _avisar("🙋 Pidieron info en un reel",
                "Estas personas pidieron info en un comentario. Les respondí en el comentario, "
                "pero **Meta no dejó mandarles el mensaje privado**:\n\n" + "\n".join("- " + x for x in sin_privado) +
                "\n\n👉 Si querés, escribiles vos: ya mostraron interés.\n\nCuando termines, cerrá este aviso («Close issue»).")
    if c.get("responder_mensajes_directos"):
        mensajes_directos(c, est, tok)
    guardar_estado(est)


if __name__ == "__main__":
    main()
