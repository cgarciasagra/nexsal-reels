# -*- coding: utf-8 -*-
"""
REELS CON AVATAR (25/12)
========================
Videos de avatar (HeyGen + voz de ElevenLabs) ya terminados: acomodados a 9:16, con la pregunta, los subtítulos
y la tarjeta final a la altura del pecho (la cara no se tapa nunca). Se guardan en avatares/listos/ como NOMBRE.mp4
con un NOMBRE.json al lado: {"publico": "vendedor|embajador|cliente", "titulo": "...", "voz": "mujer|hombre", "guion": "..."}.

La producción diaria mete como mucho UN avatar por día entre los reels de imágenes, cada video una sola vez
(repetirlo sería contenido duplicado). Llevan el brazo ["formato", "avatar"], así el aprendizaje compara avatar contra fotos.
"""
import os, json, shutil, subprocess
from .comun import RAIZ, iso, log
from . import textos, aprender

CARPETA = os.path.join(RAIZ, "avatares", "listos")


def disponibles(est):
    usados = set(est.get("avatares_usados", []))
    if not os.path.isdir(CARPETA):
        return []
    return sorted(f[:-4] for f in os.listdir(CARPETA) if f.endswith(".mp4") and f[:-4] not in usados
                  and os.path.exists(os.path.join(CARPETA, f[:-4] + ".json")))


def hay_avatar_el_dia(est, fecha):
    return any(r.get("formato") == "avatar" and r["programado"][:10] == fecha and r["estado"] in ("pendiente", "aprobado", "publicado")
               for r in est["reels"].values())


def registrar(c, est, nombre, hora, dt, salida):
    meta = json.load(open(os.path.join(CARPETA, nombre + ".json"), encoding="utf-8"))
    publico = meta.get("publico", "vendedor")
    rid = dt.strftime("%Y%m%d-%H%M%S") + "-av-" + nombre[:20]
    os.makedirs(salida, exist_ok=True)
    mp4 = os.path.join(salida, rid + ".mp4")
    shutil.copy(os.path.join(CARPETA, nombre + ".mp4"), mp4)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "0.3", "-i", mp4, "-frames:v", "1", "-q:v", "3", mp4[:-4] + ".jpg"], check=False)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4],
                               capture_output=True, text=True).stdout.strip() or 0)
    ciudad = None
    link = textos.link_para(publico, c, rid, ciudad)
    caption, caption_fb = textos.armar_ambos(publico, c, rid, ciudad)
    brazos = [["formato", "avatar"], ["guion", "AV-" + nombre], ["duracion", aprender.bucket_duracion(dur)], ["hora", hora],
              ["voz", publico + ":" + meta.get("voz", "mujer")]]
    for g, k in brazos:
        aprender.marcar_uso(est, g, k)
    est["reels"][rid] = {
        "id": rid, "estado": "aprobado" if c["aprobacion"]["modo"] == "automatico" else "pendiente", "creado": iso(), "programado": iso(dt),
        "hora": hora, "publico": publico, "estructura": "AV-" + nombre, "frases": [], "variantes": [], "combinacion": "AV-" + nombre,
        "duracion": round(dur, 2), "voz": meta.get("voz", "mujer"), "formato": "avatar", "estilo": {"formato": "avatar"},
        "caption": caption, "caption_fb": caption_fb, "link": link, "ciudad": ciudad, "trial": False, "musica": None,
        "brazos": brazos, "guion_avatar": meta.get("guion", ""), "avatar": nombre,
    }
    est.setdefault("avatares_usados", []).append(nombre)
    log("Reel con avatar %s (%s, %.1fs) para las %s" % (rid, meta.get("titulo", nombre), dur, hora))
    return rid
