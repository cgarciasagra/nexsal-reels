# -*- coding: utf-8 -*-
"""Texto de la publicación (caption) de cada reel. Se arma combinando piezas, sin IA, e incluye el link."""
import random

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
  "Con NexSal tenés la mejor prepaga, los mejores sanatorios, descuentos en farmacia y atención por colegio médico. Cotizás gratis en un minuto y, si te conviene, te afiliás desde tu casa.",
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
 "cliente": "📩 Mandanos PREPAGA por mensaje y te pasamos el enlace. O cotizá directo: {link}",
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
    return caption.replace("src=" + codigo(rid), "src=" + codigo(rid, "fb"))


def armar(publico, cfg, link, ciudad=None):
    palabra = cfg["palabra_" + publico]
    lineas = [random.choice(APERTURAS[publico]), "", random.choice(CUERPOS[publico]), "",
              LLAMADO[publico].format(link=link.replace("https://", "")),
              "💬 O comentá %s y te mando el link por mensaje." % palabra]
    if cfg.get("aclaracion_" + publico):
        lineas += ["", cfg["aclaracion_" + publico]]
    tags = list(cfg["hashtags_" + publico])
    random.shuffle(tags)
    tags = tags[:4]
    if ciudad:
        tags.append("#" + ciudad.lower().replace(" ", "").replace("á", "a").replace("ó", "o").replace("í", "i"))
    lineas += ["", " ".join(tags)]
    return "\n".join(lineas)
