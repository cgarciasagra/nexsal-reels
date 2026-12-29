# -*- coding: utf-8 -*-
"""Texto de la publicación (caption) de cada reel. Se arma combinando piezas, sin IA, e incluye el link."""
import random, re

APERTURAS = {
 "cliente": [
  "¿Te cansaste de tu obra social? 😮‍💨",
  "¿Tu prepaga te cobra muy caro? 💸",
  "¿Tu prepaga no te cubre nada? Cambiala 👇",
  "Esto tu obra social no te lo va a contar 🤫",
 ],
 "vendedor": [
  "¿Buscás trabajo y en todos lados te piden experiencia? 👀",
  "Un trabajo que podés empezar desde tu celular 📱",
  "¿Conocés gente que trabaja en blanco? Esto es para vos 👇",
  "Ingreso extra con tus horarios 👇",
 ],
 "embajador": [
  "Recomendá y ganá, sin vender nada 🙌",
  "¿Tus compañeros tienen recibo de sueldo? Esto te conviene 👇",
  "Cobrá por recomendar algo que a tu gente le sirve 👇",
 ],
}

CUERPOS = {
 "cliente": [
  "Si trabajás en blanco, tus aportes pueden cubrir todo o gran parte de tu plan. Cotizá en NexSal: la mejor prepaga, los mejores sanatorios, descuentos en farmacia y atención por colegio médico.",
  "Con NexSal accedés a la mejor prepaga, los mejores sanatorios, descuentos en farmacia y atención por colegio médico. Cotizás gratis en un minuto y, si te conviene, te afiliás desde tu casa.",
 ],
 "vendedor": [
  "En NexSal te capacitamos gratis desde el celular, con certificado al terminar. No hace falta experiencia.",
  "Empezás con tu propia gente: familia, amigos y compañeros que trabajan en blanco.",
  "Vos decidís cuándo y cuánto trabajar. Cobrás por cada afiliación aprobada.",
 ],
 "embajador": [
  "Tus compañeros pueden pasarse a una prepaga con los aportes de su recibo. Vos compartís tu enlace y cobrás un pago único por cada alta aprobada, según su sueldo.",
  "Sin horarios, sin objetivos y sin dejar tu trabajo. Te registrás en un minuto, gratis.",
 ],
}

LLAMADO = {
 "cliente": "👉 Cotizá gratis con tus aportes: {link}",
 "vendedor": "👉 Creá tu cuenta de asesor: {link}",
 "embajador": "👉 Creá tu panel de Embajador: {link}",
}


def link_para(publico, cfg, rid, ciudad=None, red="ig"):
    """Link con el código propio del reel y de la red (?src=w-r… Instagram · ?src=w-f… Facebook):
    tu web ya mide cotizaciones, legajos y cuentas por ese código, así se sabe de qué red vino cada uno."""
    from .conversiones import codigo
    base = cfg["link_" + publico]
    return base + ("&" if "?" in base else "?") + "src=" + codigo(rid, red)


def caption_facebook(caption, rid):
    """El mismo texto con el link de Facebook (código w-f…)."""
    from .conversiones import codigo
    cap = caption.replace("src=" + codigo(rid), "src=" + codigo(rid, "fb"))
    cap = cap.replace("\n🔗 El link está en nuestro perfil 👆", "")   # en Facebook el link del texto ya se puede tocar
    return re.sub(r"\n💬 O comentá \S+ y te mando el link por mensaje\.", "", cap)   # los comentarios de Facebook se responden a mano


def textos_youtube(r, cfg):
    """(título, descripción, etiquetas) para el Short de YouTube.
    En YouTube el link de la descripción sí se puede tocar → va el link completo con su código (w-y…)."""
    from .conversiones import codigo
    rid = r["id"]
    base = r.get("caption_fb") or caption_facebook(r["caption"], rid)
    desc = base.replace("src=" + codigo(rid, "fb"), "src=" + codigo(rid, "yt")).replace("src=" + codigo(rid), "src=" + codigo(rid, "yt"))
    desc = desc.replace("📩 Mandanos PREPAGA por mensaje y te pasamos el enlace. O cotizá directo:", "👉 Cotizá gratis en un minuto:")   # YouTube no tiene mensajes privados
    primera = desc.split("\n")[0]
    titulo = re.sub(r"[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F\u200D]", "", primera).strip()
    titulo = titulo or cfg.get("marca_" + r.get("publico", "cliente"), "NexSal")
    tags = re.findall(r"#(\w+)", desc)
    if r.get("yt_titulo"):    # 29/12: textos propios armados en el panel
        titulo = r["yt_titulo"]
    if r.get("yt_desc"):
        desc = r["yt_desc"]
    if r.get("yt_tags"):
        tags = [t.lstrip("#") for t in r["yt_tags"]]
    extra = (cfg.get("youtube") or {}).get("pie_descripcion")
    if extra:
        desc += "\n\n" + extra
    if "#shorts" not in desc.lower():
        desc += " #Shorts"
    return titulo, desc, tags + ["NexSal", "prepaga", "Argentina"]


def armar(publico, cfg, link, ciudad=None, red="ig", _eleccion=None):
    """Texto de la publicación.
    Instagram: los links del texto NO se pueden tocar → se muestra la web corta y se manda al link del perfil o a comentar.
    Facebook: el link del texto sí se puede tocar → va el link completo con su código (w-f…)."""
    palabra = cfg["palabra_" + publico]
    ap, cu, tags = _eleccion or (random.choice(APERTURAS[publico]), random.choice(CUERPOS[publico]), random.sample(list(cfg["hashtags_" + publico]), min(4, len(cfg["hashtags_" + publico]))))
    tags = list(tags)
    if red == "fb":
        llamado = LLAMADO[publico].format(link=link)
        lineas = [ap, "", cu, "", llamado]   # sin "comentá X": Meta lo toma como pedido de interacción y baja el alcance
    else:
        web = cfg.get("web_corta_" + publico) or link.replace("https://", "").split("?")[0]
        llamado = LLAMADO[publico].format(link=web)
        lineas = [ap, "", cu, "", llamado, "🔗 El link está en nuestro perfil 👆"]   # sin "comentá X" (pedido de interacción)
    if cfg.get("aclaracion_" + publico):
        lineas += ["", cfg["aclaracion_" + publico]]
    if cfg.get("aviso_ia"):   # 19/12: las personas y las voces son hechas con IA → se avisa siempre (Meta, TikTok y YouTube lo exigen)
        lineas += [cfg["aviso_ia"]]
    if ciudad:
        tags.append("#" + ciudad.lower().replace(" ", "").replace("á", "a").replace("ó", "o").replace("í", "i").replace("é", "e").replace("ú", "u"))
    lineas += ["", " ".join(tags)]
    return "\n".join(lineas)


def armar_ambos(publico, cfg, rid, ciudad=None):
    """Los dos textos con el mismo contenido: (Instagram, Facebook)."""
    ele = (random.choice(APERTURAS[publico]), random.choice(CUERPOS[publico]), random.sample(list(cfg["hashtags_" + publico]), min(4, len(cfg["hashtags_" + publico]))))
    return (armar(publico, cfg, link_para(publico, cfg, rid, ciudad), ciudad, "ig", ele),
            armar(publico, cfg, link_para(publico, cfg, rid, ciudad, "fb"), ciudad, "fb", ele))


def con_aviso(cap, cfg):
    """Reels armados antes del 19/12 no traen el aviso de IA en el texto: se agrega antes de los hashtags."""
    av = cfg.get("aviso_ia")
    if not cap or not av or av in cap:
        return cap
    partes = cap.rsplit("\n\n", 1)
    if len(partes) == 2 and partes[1].lstrip().startswith("#"):
        return partes[0] + "\n" + av + "\n\n" + partes[1]
    return cap + "\n\n" + av
