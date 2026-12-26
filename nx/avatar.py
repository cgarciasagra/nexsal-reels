# -*- coding: utf-8 -*-
"""
REELS CON AVATAR (25/12)
========================
Videos de avatar (HeyGen + voz de ElevenLabs) ya terminados: acomodados a 9:16, con la pregunta, los subtítulos
y la tarjeta final a la altura del pecho (la cara no se tapa nunca). Se guardan en avatares/listos/ como NOMBRE.mp4
con un NOMBRE.json al lado: {"publico": "vendedor|embajador|cliente", "titulo": "...", "voz": "mujer|hombre", "guion": "..."}.

La producción diaria mete como mucho UN avatar por día entre los reels de imágenes. 26/12: primero los que nunca
salieron; cuando se usaron todos, se repiten en rueda (el que hace más tiempo que no sale), con un retoque leve de
color y grano para que no sea el archivo idéntico, hasta que haya videos nuevos. Llevan el brazo ["formato", "avatar"], así el aprendizaje compara avatar contra fotos.
"""
import os, re, json, shutil, subprocess
from .comun import RAIZ, iso, log
from . import textos, aprender

CARPETA = os.path.join(RAIZ, "avatares", "listos")
SINCRO = os.path.join(RAIZ, "avatares", "sincronizados")      # 25/12: videos con labios sincronizados (cuaderno de Colab)
LOTE_JSON = os.path.join(RAIZ, "avatares", "lote", "lote.json")
MOTOR = os.path.join(RAIZ, "motor")
EXTRA_TARJETA = 2.2      # segundos que se suman al final para la tarjeta con la web
CIERRES = {
    "vendedor": {"texto": "Vende Prepagas|*Altas comisiones*", "link": "nexsal.com.ar/sumate", "aclaracion": "Actividad independiente, por comisión", "marca": "Asesores de salud"},
    "embajador": {"texto": "Recomienda Prepagas|*Gana comisiones*", "link": "nexsal.com.ar/embajadores", "aclaracion": "Actividad independiente, por comisión", "marca": "Embajadores NexSal"},
    "cliente": {"texto": "Cotizá *gratis*|con tus aportes", "link": "nexsal.com.ar", "aclaracion": "Cotización online y sin compromiso", "marca": "Prepagas con tus aportes"},
}


def _lote():
    try:
        return {x["id"]: x for x in json.load(open(LOTE_JSON, encoding="utf-8"))}
    except Exception:
        return {}


def sincronizados(est):
    """Videos con labios sincronizados que todavía no salieron (cada uno una sola vez)."""
    from .comun import cfg
    if not cfg().get("usar_sincronizados", True):
        return []
    usados = set(est.get("avatares_usados", []))
    lote = _lote()
    if not os.path.isdir(SINCRO):
        return []
    return sorted(f[:-4] for f in os.listdir(SINCRO) if f.endswith(".mp4") and f[:-4] in lote and "S-" + f[:-4] not in usados)


def avatares_el_dia(est, fecha):
    return sum(1 for r in est["reels"].values() if r.get("formato") == "avatar" and r["programado"][:10] == fecha
               and r["estado"] in ("pendiente", "aprobado", "publicado"))


def _spec_textos(item):
    """Pregunta arriba (a la altura del pecho) mientras se dice; después subtítulos por partes; al final la tarjeta."""
    fr = item["frases"]
    g = fr[0]
    spec = {"dur": round(item["duracion"] + EXTRA_TARJETA, 2), "aviso_ia": "Avatar y voz creados con IA", "lista": [],
            "titulo": {"texto": g["texto"].replace("*?", "?*"), "t0": -0.4, "t1": round(g["t1"] + 0.12, 2)}, "frases": []}
    for f in fr[1:]:
        partes = [p.strip() for p in f.get("texto_partes", f["texto"]).split("|") if p.strip()]
        if len(partes) == 1:
            partes = [f["texto"]]
        tot = sum(len(p.replace("*", "")) for p in partes)
        t = f["t0"]
        for p in partes:
            d = (f["t1"] - f["t0"]) * len(p.replace("*", "")) / tot
            # en el texto del banco el resaltado abarca varias palabras: se marca cada palabra
            palabras = re.sub(r"\*([^*]+)\*", lambda m: " ".join("*%s*" % w for w in m.group(1).split()), p)
            spec["frases"].append({"texto": palabras, "t0": round(t, 2), "t1": round(t + d, 2)})
            t += d
    cierre = dict(CIERRES.get(item["publico"], CIERRES["vendedor"]))
    spec["marca"] = cierre.pop("marca")
    cierre["t0"] = round(fr[-1]["t1"] + 0.1, 2)
    spec["cierre"] = cierre
    spec["titulo"]["texto"] = re.sub(r"\*([^*]+)\*", lambda m: " ".join("*%s*" % w for w in m.group(1).split()), spec["titulo"]["texto"])
    return spec


def _filtro_camara(item, spec):
    """25/12: para que no canse ver siempre el mismo plano:
    - acercamiento lento durante la pregunta,
    - corte a primer plano cuando arranca la respuesta,
    - una escena intercalada (~1,5 s) en el medio de la respuesta, con la foto que ilustra esa frase y un zoom suave,
    - vuelta al avatar (plano casi completo) para el cierre con la tarjeta.
    La cara del avatar está siempre al principio y al final."""
    from . import fotos_escena
    fr = item["frases"]
    g1 = fr[0]["t1"]
    r0, r1 = (fr[1]["t0"], fr[-1]["t1"]) if len(fr) > 1 else (g1, g1)
    corte = None
    if r1 - r0 >= 2.8:
        a = round(r0 + 0.38 * (r1 - r0), 2)
        corte = (a, round(a + min(1.6, 0.35 * (r1 - r0)), 2))
    fin_primer_plano = corte[1] if corte else r1
    z = ("if(lt(on/25,{g1}),1+0.05*(on/25)/{g1},if(lt(on/25,{f}),1.10,1.03))").format(g1=max(g1, 0.5), f=fin_primer_plano)
    # el centro del acercamiento va a la altura de la cara (tercio superior), no al medio de la imagen
    camara = ("[0:v]fps=25,scale=-2:1920,crop=1080:1920,setsar=1,tpad=stop_mode=clone:stop_duration=4,"
              "zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih*0.3-(ih/zoom*0.3)':d=1:s=1080x1920:fps=25[v];").format(z=z)
    foto = None
    if corte:
        clave = fr[1]["clave"]
        g = fotos_escena.grupo_de(clave)
        fotos = fotos_escena.disponibles(g) if g else []
        if fotos:
            import random
            foto = os.path.join(MOTOR, random.choice(fotos))
    if not foto:
        return camara.replace("[v];", "[vc];"), []
    a, b = corte
    filtro = camara + ("[2:v]scale=1080:1920,setsar=1,zoompan=z='1+0.0016*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=25,"
                       "setpts=PTS-STARTPTS+{a}/TB[ph];[v][ph]overlay=0:0:enable='between(t,{a},{b})':eof_action=pass[vc];").format(a=a, b=b)
    return filtro, ["-loop", "1", "-t", "%.2f" % (b - a + 0.2), "-i", foto]


def armar_video_sincronizado(item, entrada, destino, rid):
    """Agrega pregunta, subtítulos y tarjeta (motor/avatar.html) al video sincronizado y lo deja en 9:16."""
    from playwright.sync_api import sync_playwright
    spec = _spec_textos(item)
    os.makedirs(os.path.join(MOTOR, "spec"), exist_ok=True)
    open(os.path.join(MOTOR, "spec", rid + ".js"), "w", encoding="utf-8").write("window.SPEC=" + json.dumps(spec, ensure_ascii=False) + ";")
    pagina = os.path.join(MOTOR, "_%s.html" % rid)
    open(pagina, "w", encoding="utf-8").write(open(os.path.join(MOTOR, "avatar.html"), encoding="utf-8").read().replace("__ID__", rid))
    fps, n = 25, int(spec["dur"] * 25)
    filtro, extra = _filtro_camara(item, spec)
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", entrada, "-f", "image2pipe", "-framerate", str(fps), "-i", "-"] + extra + [
           "-filter_complex", filtro + "[vc][1:v]overlay=0:0:shortest=1,format=yuv420p[o];"
           "[0:a]apad,atrim=0:%.2f,loudnorm=I=-14:TP=-1.5:LRA=11[a]" % spec["dur"],
           "-map", "[o]", "-map", "[a]", "-t", "%.2f" % spec["dur"], "-c:v", "libx264", "-preset", "medium", "-crf", "19",
           "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", destino]
    chrome = os.environ.get("CHROME", "/usr/bin/google-chrome")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=chrome, args=["--allow-file-access-from-files"])
            pg = b.new_page(viewport={"width": 1080, "height": 1920})
            pg.goto("file://" + pagina)
            pg.evaluate("window.__ready")
            for i in range(n):
                pg.evaluate("t => dibujar(t)", i / fps)
                proc.stdin.write(pg.screenshot(type="png", omit_background=True))
            b.close()
    finally:
        proc.stdin.close(); proc.wait()
        for x in (pagina, os.path.join(MOTOR, "spec", rid + ".js")):
            if os.path.exists(x):
                os.remove(x)
    if proc.returncode != 0 or not os.path.exists(destino):
        raise RuntimeError("No se pudo armar el video del avatar %s" % rid)
    return spec["dur"]


def registrar_sincronizado(c, est, nombre, hora, dt, salida):
    item = _lote()[nombre]
    publico = item["publico"]
    rid = dt.strftime("%Y%m%d-%H%M%S") + "-av-" + item["guion"][4:]
    os.makedirs(salida, exist_ok=True)
    mp4 = os.path.join(salida, rid + ".mp4")
    dur = armar_video_sincronizado(item, os.path.join(SINCRO, nombre + ".mp4"), mp4, rid)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "0.3", "-i", mp4, "-frames:v", "1", "-q:v", "3", mp4[:-4] + ".jpg"], check=False)
    link = textos.link_para(publico, c, rid, None)
    caption, caption_fb = textos.armar_ambos(publico, c, rid, None)
    frases = [f["clave"] for f in item["frases"]]
    brazos = [["formato", "avatar"], ["guion", item["guion"]], ["gancho", frases[0]], ["cuerpo", frases[1] if len(frases) > 1 else "-"],
              ["avatar", item["base"]], ["duracion", aprender.bucket_duracion(dur)], ["hora", hora], ["voz", publico + ":" + item["voz"]]]
    for g, k in brazos:
        aprender.marcar_uso(est, g, k)
    est["reels"][rid] = {
        "id": rid, "estado": "aprobado" if c["aprobacion"]["modo"] == "automatico" else "pendiente", "creado": iso(), "programado": iso(dt),
        "hora": hora, "publico": publico, "estructura": item["guion"], "frases": frases, "variantes": [0] * len(frases),
        "combinacion": item["guion"], "duracion": round(dur, 2), "voz": item["voz"], "formato": "avatar",
        "estilo": {"formato": "avatar", "base": item["base"]}, "caption": caption, "caption_fb": caption_fb, "link": link,
        "ciudad": None, "trial": False, "musica": None, "brazos": brazos, "avatar": "S-" + nombre,
    }
    est.setdefault("avatares_usados", []).append("S-" + nombre)
    log("Reel con avatar sincronizado %s (%s, %.1fs) para las %s" % (rid, item["base"], dur, hora))
    return rid


def _todos():
    if not os.path.isdir(CARPETA):
        return []
    return sorted(f[:-4] for f in os.listdir(CARPETA) if f.endswith(".mp4") and os.path.exists(os.path.join(CARPETA, f[:-4] + ".json")))


def _meta(nombre):
    try:
        return json.load(open(os.path.join(CARPETA, nombre + ".json"), encoding="utf-8"))
    except Exception:
        return {}


def disponibles(est):
    """Los que nunca salieron primero; si ya salieron todos, en rueda: el que hace más tiempo que no sale."""
    usados = est.get("avatares_usados", [])
    todos = _todos()
    nuevos = [n for n in todos if n not in usados]
    if nuevos:
        # "prioridad" en el .json adelanta un video nuevo (más alto sale antes)
        return sorted(nuevos, key=lambda n: -_meta(n).get("prioridad", 0))
    ultimo = {n: i for i, n in enumerate(usados)}          # posición de la última vez que salió
    return sorted(todos, key=lambda n: ultimo.get(n, -1))


def veces_usado(est, nombre):
    return est.get("avatares_usados", []).count(nombre)


def hay_avatar_el_dia(est, fecha):
    return any(r.get("formato") == "avatar" and r["programado"][:10] == fecha and r["estado"] in ("pendiente", "aprobado", "publicado")
               for r in est["reels"].values())


def registrar(c, est, nombre, hora, dt, salida):
    meta = json.load(open(os.path.join(CARPETA, nombre + ".json"), encoding="utf-8"))
    publico = meta.get("publico", "vendedor")
    rid = dt.strftime("%Y%m%d-%H%M%S") + "-av-" + nombre[:20]
    os.makedirs(salida, exist_ok=True)
    mp4 = os.path.join(salida, rid + ".mp4")
    vez = veces_usado(est, nombre)
    if vez == 0:
        shutil.copy(os.path.join(CARPETA, nombre + ".mp4"), mp4)
    else:
        # repetición: retoque leve de color y grano distinto cada vez, sin recortar (arriba está la barra y abajo el aviso de IA)
        b, sat, ct = ((0.012, 1.04, 1.02), (-0.01, 1.06, 1.0), (0.006, 0.97, 1.03), (-0.006, 1.02, 0.98))[vez % 4]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(CARPETA, nombre + ".mp4"), "-vf",
                        "eq=brightness=%.3f:saturation=%.2f:contrast=%.2f,noise=alls=2:allf=t,format=yuv420p" % (b, sat, ct),
                        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-c:a", "copy", "-movflags", "+faststart", mp4], check=True)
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
    log("Reel con avatar %s (%s, %.1fs, vez %d) para las %s" % (rid, meta.get("titulo", nombre), dur, vez + 1, hora))
    return rid
