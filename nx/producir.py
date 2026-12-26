# -*- coding: utf-8 -*-
"""
PRODUCIR · arma los reels del día
=================================
1. Decide cuántos reels hacen falta (frecuencia aprendida) y a qué hora va cada uno.
2. Elige la estructura y las variantes visuales (aprendizaje).
3. Arma el audio con tus voces, los subtítulos y las escenas.
4. Renderiza el video 1080×1920 con el motor de NexSal.
5. Lo deja pendiente de aprobación (o aprobado, si el modo es automático).
Uso:  python -m nx.producir [cantidad]
"""
import os, sys, json, random, subprocess, time, glob
from .comun import RAIZ, VOCES, MOTOR, SALIDA, cfg, leer_estado, guardar_estado, ahora, iso, desde_iso, duracion, log
from .banco import BANCO, ESTRUCTURAS
from . import escenas, aprender, textos, fotos_escena, formato_foto

FPS = 30


# VOCES: "mujer" = la voz original (carpeta voces/) · "hombre" = voces/hombre/. El sistema aprende cuál rinde más.
VOZ_CARPETAS = {"mujer": VOCES, "hombre": os.path.join(VOCES, "hombre")}


def ruta_voz(f, voz="mujer"):
    return os.path.join(VOZ_CARPETAS.get(voz, VOCES), f + ".mp3")


def voces_disponibles(voz=None):
    """Frases grabadas. voz=None: las que están en al menos una voz."""
    voces = [voz] if voz else list(VOZ_CARPETAS)
    return {k for k in BANCO if any(os.path.exists(ruta_voz(k, v)) for v in voces)}


def voces_para(frases):
    """Qué voces tienen grabadas TODAS las frases de una estructura."""
    return [v for v in VOZ_CARPETAS if all(os.path.exists(ruta_voz(f, v)) for f in frases)]


def estructuras_disponibles(publico=None):
    out = {}
    for k, frases in ESTRUCTURAS.items():
        if voces_para(frases):
            pub = BANCO[frases[0]]["publico"]
            if publico in (None, pub):
                out[k] = frases
    return out


def elegir_publico(c, est):
    mezcla = c["mezcla_publico"]
    hay = {p for p in mezcla if estructuras_disponibles(p)}
    if not hay:
        raise SystemExit("No hay ninguna estructura con todas sus voces grabadas.")
    opciones = [p for p in mezcla if p in hay]
    pesos = [mezcla[p] for p in opciones]
    return random.choices(opciones, weights=pesos)[0]


def armar_audio(frases, destino, c, voz="mujer", ajuste=None, musica_fija=None):
    """Une las voces con pausas cortas, agrega música de fondo si hay, y normaliza el volumen (-14 LUFS).
    ajuste (20/12): {"inicio", "pausa_entre_frases", "final", "velocidad"} para la versión de Instagram (más ágil, mismo tono)."""
    V = dict(c["video"], **(ajuste or {}))
    vel = float(V.get("velocidad", 1.0))
    t, ins, flt, tiempos = V["inicio"], [], [], []
    gap = V["pausa_entre_frases"]
    for i, f in enumerate(frases):
        a = ruta_voz(f, voz)
        d = duracion(a) / vel
        tiempos.append((t, d))
        ins += ["-i", a]
        ms = int(t * 1000)
        tempo = ",atempo=%.3f" % vel if abs(vel - 1) > 0.001 else ""
        flt.append("[%d:a]aresample=48000,aformat=channel_layouts=mono%s,adelay=%d|%d[a%d]" % (i, tempo, ms, ms, i))
        t += d + gap
    fin = t - gap + V["final"]
    mezcla = "".join("[a%d]" % i for i in range(len(frases))) + "amix=inputs=%d:normalize=0,apad[voz]" % len(frases)
    flt.append(mezcla)
    musicas = glob.glob(os.path.join(RAIZ, "musica", "*.mp3"))
    if musicas and c["video"]["musica"]:
        m = musica_fija if musica_fija and os.path.exists(musica_fija) else random.choice(musicas)
        largo = duracion(m)
        desde = random.uniform(3, max(3, largo - fin - 3)) if largo > fin + 8 else 0
        ins += ["-ss", "%.2f" % desde, "-stream_loop", "-1", "-i", m]
        k = len(frases)
        # música: nivelada bien abajo y con "ducking": baja sola cada vez que habla la voz
        flt.append("[voz]asplit=2[v1][vk]")
        flt.append("[%d:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=%s:TP=-8:LRA=7,"
                   "afade=t=in:d=0.6,afade=t=out:st=%.2f:d=1.0[m0]" % (k, c["video"].get("musica_lufs", -29), max(0, fin - 1.1)))
        flt.append("[m0][vk]sidechaincompress=threshold=0.015:ratio=5:attack=12:release=400:makeup=1[md]")
        flt.append("[v1]aformat=channel_layouts=stereo[v2]")
        flt.append("[v2][md]amix=inputs=2:normalize=0:duration=first[mx]")
        ult = "mx"
    else:
        m = None
        ult = "voz"
    flt.append("[%s]loudnorm=I=-14:TP=-1.5:LRA=11[o]" % ult)
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", ";".join(flt), "-map", "[o]", "-t", "%.2f" % fin,
                    "-ar", "48000", "-c:a", "aac", "-b:a", "160k", destino], check=True)
    return tiempos, round(fin, 2), (os.path.basename(m) if m else None)


def pausas_internas(archivo):
    """Fracciones (0-1) donde la voz hace pausas dentro de una frase: sirven para sincronizar los subtítulos."""
    r = subprocess.run(["ffmpeg", "-i", archivo, "-af", "silencedetect=n=-45dB:d=0.07", "-f", "null", "-"], capture_output=True, text=True).stderr
    import re as _re
    ini = [float(x) for x in _re.findall(r"silence_start: ([0-9.]+)", r)]
    fin = [float(x) for x in _re.findall(r"silence_end: ([0-9.]+)", r)]
    d = duracion(archivo)
    return [((a + b) / 2) / d for a, b in zip(ini, fin) if 0.15 < a / d and b / d < 0.92]


def armar_spec(rid, frases, variantes, tiempos, dur, publico, c, estilo=None, voz="mujer", fotos=None):
    kick = None
    scenes, caps = [], []
    for f, vi, (t0, d) in zip(frases, variantes, tiempos):
        b = BANCO[f]
        scenes += escenas.construir(b["variantes"][vi], t0, d, c, publico, kick)
        mp3 = ruta_voz(f, voz)
        pz = pausas_internas(mp3) if os.path.exists(mp3) else None
        caps += escenas.subtitulos(b["texto"], t0, d, cortes=b.get("cortes"), pausas=pz)
    # PRIMER SEGUNDO: el gancho ya está en pantalla en el cuadro 0 (sin fundido), así nadie pasa de largo
    s0 = scenes[0]
    s0["t"] = -1
    if s0.get("titulo"):
        s0["titulo"]["at"] = -1
    for el in s0.get("els", []):
        if el.get("at", 0) <= tiempos[0][0] + 0.6 * tiempos[0][1]:
            el["at"] = -1
        for sub in el.get("nodos", []) + el.get("items", []):
            if isinstance(sub, dict) and sub.get("at", 0) <= tiempos[0][0] + 0.3:
                sub["at"] = -1
    if caps:
        caps[0][0] = -0.3   # el primer subtítulo también está desde el cuadro 0
    sp = {"id": rid, "dur": dur, "marca_desde": -1, "caps": caps, "scenes": scenes, "marca": c.get("marca_" + publico, "")}
    sp.update({k: v for k, v in (estilo or {}).items() if k not in ("persona", "lado", "escena")})
    if fotos:   # 16/12: fotos hiperrealistas de lo que se dice, de fondo, cambiando cada ~3 s (nx/fotos_escena.py)
        sp["escena"] = {"fotos": fotos}
    quien = (estilo or {}).get("persona")
    if quien and quien != "sin":
        sp["persona"] = persona_spec(quien, tiempos, (estilo or {}).get("lado", "der"))
    return sp


POSES = ("neutra", "duda", "senala", "sonrie")


def persona_spec(quien, tiempos, lado):
    """La persona de apoyo cambia de pose con cada frase: duda en el gancho, sonrisa en el cierre, señala/explica en el medio."""
    medio = ["senala", "neutra"]
    poses = []
    for i, (t0, d) in enumerate(tiempos):
        pose = "duda" if i == 0 else ("sonrie" if i == len(tiempos) - 1 else medio[(i - 1) % 2])
        poses.append([-1 if i == 0 else round(t0 - 0.1, 2), pose])
    base = "img/persona/%s/" % quien
    return {"fotos": {p: base + p + ".jpg" for p in POSES}, "mates": {p: base + p + "_matte.png" for p in POSES},
            "poses": poses, "lado": lado, "h": 1380}


def personas_para(c, voz, publico):
    """Personas disponibles para esta voz y este público (config.json → persona)."""
    P = c.get("persona", {})
    if not P.get("activo"):
        return []
    out = []
    for k, v in P.get("personas", {}).items():
        if voz in v.get("voces", ["mujer"]) and publico in v.get("publicos", [publico]) and \
                all(os.path.exists(os.path.join(MOTOR, "img", "persona", k, p + ".jpg")) for p in POSES):
            out.append(k)
    return out


class SolapeError(Exception):
    pass


def render(rid, spec, audio, destino):
    from playwright.sync_api import sync_playwright
    os.makedirs(os.path.join(MOTOR, "spec"), exist_ok=True)
    with open(os.path.join(MOTOR, "spec", rid + ".js"), "w", encoding="utf-8") as f:
        f.write("window.SPEC=" + json.dumps(spec, ensure_ascii=False) + ";")
    if spec.get("motor") == "foto":   # formato "foto protagonista" (18/12): motor/foto.html
        html = open(os.path.join(MOTOR, "foto.html"), encoding="utf-8").read().replace("__ID__", rid)
    elif os.path.exists(os.path.join(MOTOR, "persona.js")):   # formato anterior: paletas, fondos y persona de apoyo
        from .motor_estilos import generar
        html = generar(MOTOR).replace("__ID__", rid)
    else:
        html = open(os.path.join(MOTOR, "sumate.html"), encoding="utf-8").read().replace("__ID__", rid)
    pagina = os.path.join(MOTOR, "_%s.html" % rid)
    open(pagina, "w", encoding="utf-8").write(html)
    chrome = os.environ.get("CHROME", "/usr/bin/google-chrome")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-", "-i", audio,
           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-maxrate", "9000k", "-bufsize", "18000k",
           "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "copy", "-shortest", "-movflags", "+faststart", destino]
    errores = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome, args=["--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.on("pageerror", lambda e: errores.append(str(e)))
        pg.goto("file://" + pagina)
        pg.evaluate("window.__ready")
        pg.wait_for_timeout(300)
        if errores:
            raise RuntimeError("Error en el motor: %s" % errores[:3])
        # control de calidad: que ninguna pieza se pise con otra (cada 0,25 s)
        solapes = []
        t = 0.0
        while t < spec["dur"]:
            for par in pg.evaluate("solapes(%f)" % t):
                solapes.append((round(t, 2), par))
            t += 0.25
        if solapes:
            b.close()
            raise SolapeError(solapes)
        ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        n = int(spec["dur"] * FPS) + 1
        for i in range(n):
            pg.evaluate("render(%f)" % (i / FPS))
            ff.stdin.write(pg.screenshot(type="jpeg", quality=96))
        # portada: un cuadro con el gancho bien visible
        pg.evaluate("render(%f)" % min(2.0, spec["dur"] / 3))
        pg.screenshot(path=destino.replace(".mp4", ".jpg"), type="jpeg", quality=85)
        ff.stdin.close(); ff.wait()
        b.close()
    os.remove(pagina)
    if errores:
        raise RuntimeError("Error en el motor: %s" % errores[:3])


def huecos_del_dia(c, est, cuantos):
    """Horarios libres de hoy (o mañana si ya pasaron) para programar los reels."""
    ocupados = {r["programado"] for r in est["reels"].values() if r["estado"] in ("pendiente", "aprobado")}
    dia = ahora()
    salida = []
    for intento in range(3):
        horas = list(c["horarios"])
        while horas and len(salida) < cuantos:
            h = aprender.elegir(est, "hora", horas)
            horas.remove(h)
            hh, mm = map(int, h.split(":"))
            dt = dia.replace(hour=hh, minute=mm, second=0, microsecond=0)
            if dt < ahora() or iso(dt) in ocupados:
                continue
            salida.append((h, dt))
        if len(salida) >= cuantos:
            break
        dia = (dia + __import__("datetime").timedelta(days=1)).replace(hour=0, minute=0)
    return salida


def cuantos_hoy(c, est):
    f = est["frecuencia"]
    por_dia = f.get("por_dia", c["frecuencia"]["inicial"])
    f["por_dia"] = por_dia
    hoy = ahora().date().isoformat()
    ya = sum(1 for r in est["reels"].values() if r["estado"] in ("pendiente", "aprobado", "publicado") and r["programado"][:10] == hoy
             and not (r.get("solo_con_ok") and r["estado"] == "pendiente"))   # un reel de prueba sin OK no ocupa cupo
    return max(0, por_dia - ya)


def combinacion_reciente(est, clave, dias=30):
    lim = ahora().timestamp() - dias * 86400
    return any(r.get("combinacion") == clave and desde_iso(r["creado"]).timestamp() > lim for r in est["reels"].values())


def duracion_estimada(frases, c):
    v = (voces_para(frases) or ["mujer"])[0]
    return sum(duracion(ruta_voz(f, v)) for f in frases) + c["video"]["pausa_entre_frases"] * (len(frases) - 1) + 1.1


def elegir_estructura(est, ests, c):
    """Elige la estructura sumando lo aprendido de su gancho, de la estructura en sí y de su duración (corto/medio/largo)."""
    if random.random() < 0.10:
        return random.choice(list(ests))
    def valor(k):
        fr = ests[k]
        return (0.45 * aprender.muestra(est, "gancho", fr[0]) + 0.35 * aprender.muestra(est, "estructura", k)
                + 0.20 * aprender.muestra(est, "duracion", aprender.bucket_duracion(duracion_estimada(fr, c))))
    return max(ests, key=valor)


def revisar_video(video, dur, puntos=(0.05, 0.3, 0.55, 0.8, 0.97)):
    """Control final antes de mandarte el reel: mira 5 cuadros del video terminado. Si alguno sale negro o de un solo color
    (una foto que no cargó, un error del motor), el reel NO se sube: se borra y se avisa en el registro."""
    from PIL import Image, ImageStat
    import io as _io
    malos = []
    try:                       # 20/12: se mide sobre el largo REAL del archivo (en reels de 4 s el último cuadro puede no existir)
        dur = min(dur, duracion(video))
    except Exception:
        pass
    for p in puntos:
        t = max(0.0, min(dur - 0.35, dur * p))
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.2f" % t, "-i", video, "-frames:v", "1", "-vf", "scale=108:192",
                            "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
        try:
            st = ImageStat.Stat(Image.open(_io.BytesIO(r.stdout)).convert("L"))
            if st.mean[0] < 14 or st.stddev[0] < 6:
                malos.append("%.1fs" % t)
        except Exception:
            malos.append("%.1fs (no se pudo leer)" % t)
    if malos:
        try:
            os.remove(video)
        except OSError:
            pass
        raise RuntimeError("El video salió con cuadros negros o vacíos en %s: no se sube" % ", ".join(malos))


def video_instagram(c, rid, frases, publico, voz, fotos, musica):
    """20/12: versión aparte para Instagram (mismo guion, misma voz y mismas fotos, así se entiende igual):
    el gancho entero ya está escrito en el primer cuadro, la voz arranca enseguida, pausas más cortas y la voz un poco
    más ágil (sin cambiar el tono). Instagram corta la distribución si la gente pasa de largo en el primer segundo.
    Facebook y YouTube siguen con la versión normal. Si algo falla, Instagram usa la normal."""
    ig = (c.get("formato") or {}).get("instagram") or {}
    if not ig.get("activo", True):
        return None
    ajuste = {"inicio": ig.get("inicio", 0.05), "pausa_entre_frases": ig.get("pausa_entre_frases", 0.05),
              "final": ig.get("final", 0.7), "velocidad": ig.get("velocidad", 1.1)}
    if formato_foto.es_corto(frases):
        ajuste["final"] = formato_foto.FINAL_CORTO
    rid_ig = rid + "-ig"
    audio = os.path.join(SALIDA, rid_ig + ".m4a")
    video = os.path.join(SALIDA, rid_ig + ".mp4")
    try:
        m = os.path.join(RAIZ, "musica", musica) if musica else None
        tiempos, dur, _ = armar_audio(frases, audio, c, voz, ajuste, musica_fija=m)
        fotos_ig = fotos_escena.para_reel(frases, tiempos, c) or fotos
        spec = formato_foto.armar_spec(rid_ig, frases, tiempos, dur, publico, c, voz, fotos_ig, gancho_entero=True)
        render(rid_ig, spec, audio, video)
        revisar_video(video, dur)
        jpg = video.replace(".mp4", ".jpg")
        if os.path.exists(jpg):
            os.remove(jpg)
        log("Versión Instagram de %s lista (%.1fs)" % (rid, dur))
        return dur
    except Exception as e:
        log("No salió la versión Instagram de %s (se usa la normal): %s" % (rid, str(e)[:200]))
        for x in (video,):
            if os.path.exists(x):
                os.remove(x)
        return None
    finally:
        if os.path.exists(audio):
            os.remove(audio)


def es_formato_foto(c):
    return (c.get("formato") or {}).get("motor") == "foto"


def producir_uno_foto(c, est, hora, programado, forzar=None):
    """Formato "foto protagonista" (nx/formato_foto.py + motor/foto.html): guiones revisados (formato_foto.GUIONES), 10 a 17 s, foto entera."""
    recientes = sorted(est["reels"].values(), key=lambda r: r["creado"])[-6:]
    if forzar:
        publico, frases = forzar["publico"], list(forzar["frases"])
        voz = forzar.get("voz") or (voces_para(frases) or ["mujer"])[0]
    else:
        publico = elegir_publico(c, est)
        if recientes and recientes[-1]["publico"] == publico:
            publico = elegir_publico(c, est)          # segunda tirada: así se alternan los públicos
        opciones_voz = [v for v in VOZ_CARPETAS if voces_disponibles(v)] or ["mujer"]
        voz = aprender.elegir(est, "voz", [publico + ":" + v for v in opciones_voz]).split(":")[-1] \
            if len(opciones_voz) > 1 else opciones_voz[0]
        combos = formato_foto.combinaciones(publico, voz, c, lambda f: duracion(ruta_voz(f, voz)))
        if not combos:
            raise RuntimeError("No hay guiones de %s con todas las voces de %s grabadas" % (publico, voz))
        frases = list(formato_foto.elegir(est, combos, recientes)[0])
    ek = "F:" + "+".join(frases)
    rid = ahora().strftime("%Y%m%d-%H%M%S") + "-" + frases[0]
    os.makedirs(SALIDA, exist_ok=True)
    audio = os.path.join(SALIDA, rid + ".m4a")
    aj = {"final": formato_foto.FINAL_CORTO} if formato_foto.es_corto(frases) else None
    tiempos, dur, musica = armar_audio(frases, audio, c, voz, aj)
    fotos = fotos_escena.para_reel(frases, tiempos, c)
    if not fotos:
        raise RuntimeError("Faltan fotos de escena para %s (python -m nx.fotos_escena generar)" % ", ".join(frases))
    video = os.path.join(SALIDA, rid + ".mp4")
    t0 = time.time()
    render(rid, formato_foto.armar_spec(rid, frases, tiempos, dur, publico, c, voz, fotos), audio, video)
    os.remove(audio)
    revisar_video(video, dur)
    dur_ig = video_instagram(c, rid, frases, publico, voz, fotos, musica)
    ciudad = random.choice(list(c["ciudades"])) if c.get("ciudades") else None
    link = textos.link_para(publico, c, rid, ciudad)
    caption, caption_fb = textos.armar_ambos(publico, c, rid, ciudad)
    trial = random.random() < c["trial_reels"]["proporcion"] if c["trial_reels"]["activo"] and not trial_no_disponible(est) else False
    if forzar:
        trial = forzar.get("trial", trial)
    brazos = [["formato", "foto"], ["guion", formato_foto.id_guion(frases)], ["gancho", frases[0]], ["cuerpo", frases[1] if len(frases) > 1 else "-"], ["cierre", frases[-1] if len(frases) > 2 else "web-en-pantalla"],
              ["duracion", aprender.bucket_duracion(dur)], ["hora", hora], ["voz", publico + ":" + voz]]
    brazos += [["foto", x[1]] for x in fotos]      # cada foto aprende cuánto rinde (las peores se renuevan primero)
    for g, k in brazos:
        aprender.marcar_uso(est, g, k)
    modo = c["aprobacion"]["modo"]
    est["reels"][rid] = {
        "id": rid, "estado": "aprobado" if modo == "automatico" else "pendiente", "creado": iso(), "programado": iso(programado),
        "hora": hora, "publico": publico, "estructura": ek, "frases": frases, "variantes": [0] * len(frases), "combinacion": ek,
        "duracion": dur, "voz": voz, "formato": "foto", "estilo": {"formato": "foto"}, "caption": caption, "caption_fb": caption_fb,
        "link": link, "ciudad": ciudad, "trial": trial, "musica": musica, "brazos": brazos,
    }
    if dur_ig:
        est["reels"][rid]["duracion_ig"] = dur_ig
    if forzar and forzar.get("par_ab"):
        est["reels"][rid]["par_ab"] = forzar["par_ab"]
    log("Reel %s listo (formato foto, %.1fs, render %ds) para las %s" % (rid, dur, time.time() - t0, hora))
    return rid


def armar_par_ab_foto(c, est):
    """A/B de gancho en el formato nuevo: mismo cuerpo y cierre, dos ganchos distintos (mismo guion salvo el gancho)."""
    publico = elegir_publico(c, est)
    voz = (voces_para([f for f in BANCO if BANCO[f]["publico"] in (publico, "todos")]) or ["mujer"])[0]
    combos = formato_foto.combinaciones(publico, voz, c, lambda f: duracion(ruta_voz(f, voz)))
    por_resto = {}
    for fr, _, _ in combos:
        por_resto.setdefault(tuple(fr[1:]), []).append(fr[0])
    pares = [(k, v) for k, v in por_resto.items() if len(v) >= 2]
    if not pares:
        return None
    resto, ganchos = random.choice(pares)
    a = max(ganchos, key=lambda g: aprender.muestra(est, "gancho", g))
    b = min([g for g in ganchos if g != a], key=lambda g: est["brazos"].get("gancho", {}).get(g, {}).get("usos", 0) + random.random())
    pid = ahora().strftime("%Y%m%d") + "-F-" + resto[0]
    return [dict(publico=publico, frases=[a] + list(resto), trial=True, par_ab=pid, voz=voz),
            dict(publico=publico, frases=[b] + list(resto), trial=True, par_ab=pid, voz=voz)]


def producir_uno(c, est, hora, programado, forzar=None):
    """forzar: dict(publico, ek, frases, trial, par_ab) para las pruebas A/B de gancho."""
    if es_formato_foto(c):
        return producir_uno_foto(c, est, hora, programado, forzar)
    recientes = sorted(est["reels"].values(), key=lambda r: r["creado"])[-4:]
    if forzar:
        publico, ek, frases = forzar["publico"], forzar["ek"], forzar["frases"]
        ests = {ek: frases}
    else:
        publico = elegir_publico(c, est)
        if recientes and recientes[-1]["publico"] == publico:
            publico = elegir_publico(c, est)          # segunda tirada: así se alternan los públicos
        ests = estructuras_disponibles(publico)
        usadas = {r["estructura"] for r in recientes}
        if len([k for k in ests if k not in usadas]) >= 2:
            ests = {k: v for k, v in ests.items() if k not in usadas}   # no repetir estructura de los últimos 4 reels
    for intento in range(25):
        ek = forzar["ek"] if forzar else elegir_estructura(est, ests, c)
        frases = ests[ek]
        variantes = []
        for f in frases:
            n = len(BANCO[f]["variantes"])
            vi = int(aprender.elegir(est, "variante:" + f, [str(i) for i in range(n)])) if n > 1 else 0
            variantes.append(vi)
        clave = ek + ":" + ",".join(map(str, variantes))
        if forzar or not combinacion_reciente(est, clave):
            break
    rid = ahora().strftime("%Y%m%d-%H%M%S") + "-" + ek.replace("/", "-")
    os.makedirs(SALIDA, exist_ok=True)
    E = c.get("estilos", {})
    estilo = {"tema": aprender.elegir(est, "tema", E.get("temas", ["noche"])),
              "anim": aprender.elegir(est, "anim", E.get("animaciones", ["suave"])),
              "deco": aprender.elegir(est, "deco", E.get("decoraciones", ["puntos"]))}
    # la voz: el sistema aprende si rinde más la de mujer o la de hombre (y alterna para probar)
    opciones_voz = voces_para(frases) or ["mujer"]
    # se aprende por público: puede que la voz de hombre rinda más para asesores y la de mujer para clientes
    voz = (forzar or {}).get("voz") or (aprender.elegir(est, "voz", [publico + ":" + v for v in opciones_voz]).split(":")[-1]
                                        if len(opciones_voz) > 1 else opciones_voz[0])
    if voz not in opciones_voz:
        voz = opciones_voz[0]
    # fondo, persona de apoyo y de qué lado: también se aprenden (y varían para que ningún reel parezca plantilla)
    estilo["fondo"] = aprender.elegir(est, "fondo", E.get("fondos", ["degrade"]))
    quienes = personas_para(c, voz, publico)
    estilo["persona"] = aprender.elegir(est, "persona", quienes + ["sin"]) if quienes else "sin"
    if estilo["persona"] != "sin":
        estilo["lado"] = aprender.elegir(est, "lado", ["der", "izq"])
    audio = os.path.join(SALIDA, rid + ".m4a")
    tiempos, dur, musica = armar_audio(frases, audio, c, voz)
    # 16/12 (dueño): fotos hiperrealistas de lo que dice cada frase, que cambian cada ~3 s, con cualquier voz.
    # Cuando hay fotos para todas las frases van siempre, y reemplazan a la persona de apoyo (no se pisan).
    fotos = fotos_escena.para_reel(frases, tiempos, c)
    estilo["escena"] = "fotos" if fotos else "sin"
    if fotos:
        estilo["persona"] = "sin"; estilo.pop("lado", None)
    video = os.path.join(SALIDA, rid + ".mp4")
    t0 = time.time()
    for intento in range(6):
        spec = armar_spec(rid, frases, variantes, tiempos, dur, publico, c, estilo, voz, fotos)
        try:
            render(rid, spec, audio, video)
            break
        except SolapeError as e:
            log("Se pisan piezas %s (intento %d): pruebo otro diseño" % (e.args[0][:2], intento + 1))
            variantes = [random.randrange(len(BANCO[f]["variantes"])) for f in frases]
            if intento >= 2:
                estilo["anim"] = "suave"   # la animación más quieta nunca se pisa
            if intento == 3 and estilo.get("persona", "sin") != "sin":
                estilo["lado"] = "izq" if estilo.get("lado") == "der" else "der"
            if intento >= 4:
                estilo["persona"] = "sin"; estilo.pop("lado", None)
            clave = ek + ":" + ",".join(map(str, variantes))
    else:
        raise RuntimeError("No encontré un diseño sin superposiciones para " + ek)
    os.remove(audio)
    ciudad = random.choice(list(c["ciudades"])) if c.get("ciudades") else None
    link = textos.link_para(publico, c, rid, ciudad)
    caption, caption_fb = textos.armar_ambos(publico, c, rid, ciudad)
    trial = random.random() < c["trial_reels"]["proporcion"] if c["trial_reels"]["activo"] else False
    if forzar:
        trial = forzar.get("trial", trial)
    brazos = [["estructura", ek.split("/")[0]], ["gancho", frases[0]], ["duracion", aprender.bucket_duracion(dur)], ["hora", hora], ["voz", publico + ":" + voz],
              ["tema", estilo["tema"]], ["anim", estilo["anim"]], ["deco", estilo["deco"]], ["fondo", estilo["fondo"]],
              ["persona", estilo.get("persona", "sin")], ["escena", estilo.get("escena", "sin")]] + ([["lado", estilo["lado"]]] if estilo.get("lado") else []) + \
             [["variante:" + f, str(v)] for f, v in zip(frases, variantes)]
    for g, k in brazos:
        aprender.marcar_uso(est, g, k)
    modo = c["aprobacion"]["modo"]
    est["reels"][rid] = {
        "id": rid, "estado": "aprobado" if modo == "automatico" else "pendiente", "creado": iso(), "programado": iso(programado),
        "hora": hora, "publico": publico, "estructura": ek, "frases": frases, "variantes": variantes, "combinacion": clave,
        "duracion": dur, "voz": voz, "estilo": estilo, "caption": caption, "caption_fb": caption_fb, "link": link, "ciudad": ciudad, "trial": trial, "musica": musica, "brazos": brazos,
    }
    if forzar and forzar.get("par_ab"):
        est["reels"][rid]["par_ab"] = forzar["par_ab"]
    log("Reel %s listo (%s, %.1fs, render %ds) para las %s" % (rid, ek, dur, time.time() - t0, hora))
    return rid


def armar_par_ab(c, est):
    """Dos reels iguales salvo la primera frase (el gancho), publicados como trial reels: el que gana enseña qué gancho rinde."""
    publico = elegir_publico(c, est)
    ests = estructuras_disponibles(publico)
    disp = voces_disponibles()
    ganchos = [k for k, v in BANCO.items() if v["publico"] == publico and v["rol"] == "gancho" and k in disp]
    if len(ganchos) < 2 or not ests:
        return None
    ek = elegir_estructura(est, ests, c)
    frases = ests[ek]
    otros = [g for g in ganchos if g != frases[0]]
    # el rival: el gancho del que menos sabemos (más incertidumbre = más para aprender)
    rival = min(otros, key=lambda g: est["brazos"].get("gancho", {}).get(g, {}).get("usos", 0) + random.random())
    pid = ahora().strftime("%Y%m%d") + "-" + ek
    comunes = [v for v in voces_para(frases) if v in voces_para([rival] + frases[1:])] or ["mujer"]
    voz = random.choice(comunes)
    return [dict(publico=publico, ek=ek, frases=frases, trial=True, par_ab=pid, voz=voz),
            dict(publico=publico, ek=ek + "/" + rival, frases=[rival] + frases[1:], trial=True, par_ab=pid, voz=voz)]


def trial_no_disponible(est, dias=7):
    """Fecha en que Instagram rechazó por última vez un reel de prueba, si fue hace menos de `dias` días (después se vuelve a probar)."""
    f = est.get("trial_no_disponible")
    if f and (ahora() - desde_iso(f)).days < dias:
        return f
    return None


def main():
    c, est = cfg(), leer_estado()
    if c.get("pausado"):
        log("Sistema en pausa (config.json → \"pausado\": true). No se produce nada."); return []
    if c.get("produccion_pausada"):
        log("Producción en pausa (config.json → \"produccion_pausada\": true)."); return []
    from .publicar import limpiar_cola
    limpiar_cola(est, c)      # 20/12: primero se descarta lo que no va a salir, así esos horarios se rellenan hoy
    n = int(sys.argv[1]) if len(sys.argv) > 1 else cuantos_hoy(c, est)
    hechos = []
    huecos = huecos_del_dia(c, est, n)
    # 18/12: reel de prueba con frases elegidas a mano, por ejemplo "1 em-01,em-05,em-07" en el campo cantidad del workflow
    if len(sys.argv) > 2 and huecos:
        frases = [f.strip() for f in sys.argv[2].split(",") if f.strip()]
        faltan = [f for f in frases if f not in BANCO]
        if faltan:
            raise SystemExit("Estas frases no existen en el banco: %s" % ", ".join(faltan))
        p = BANCO[frases[0]]["publico"]
        publico = p if p != "todos" else next((BANCO[f]["publico"] for f in frases if BANCO[f]["publico"] != "todos"), "vendedor")
        hora, dt = huecos[0]
        forzar = dict(publico=publico, frases=frases)
        if len(sys.argv) > 3 and sys.argv[3] in VOZ_CARPETAS:      # voz elegida: "1 em-01,em-05,em-07 hombre"
            forzar["voz"] = sys.argv[3]
        rid = producir_uno(c, est, hora, dt, forzar)
        est["reels"][rid]["solo_con_ok"] = True      # reel de prueba: espera tu OK, nunca se aprueba por silencio
        est["reels"][rid]["estado"] = "pendiente"
        hechos.append(rid)
        guardar_estado(est)
        log("Reel de prueba con frases elegidas:", ", ".join(frases))
        return hechos
    # 25/12: reels con avatar primero (26/12: los listos se repiten en rueda si no hay nuevos): los terminados en avatares/listos/ (uno por día)
    # y los de labios sincronizados en avatares/sincronizados/, hasta "avatares_por_dia". Si no hay, salen los de fotos.
    from . import avatar
    por_dia = c.get("avatares_por_dia", 3)
    quedan = []
    # 26/12: el avatar va en el último horario del día (21:30): nada lo pisa después hasta el día siguiente
    for hora, dt in sorted(huecos, key=lambda h: h[1], reverse=True):
        fecha = dt.date().isoformat()
        hecho = None
        try:
            if avatar.avatares_el_dia(est, fecha) < por_dia:
                if avatar.disponibles(est) and not avatar.hay_avatar_el_dia(est, fecha):
                    hecho = avatar.registrar(c, est, avatar.disponibles(est)[0], hora, dt, SALIDA)
                elif avatar.sincronizados(est):
                    hecho = avatar.registrar_sincronizado(c, est, avatar.sincronizados(est)[0], hora, dt, SALIDA)
        except Exception as e:
            log("No salió el reel con avatar de las %s (%s): va uno de fotos" % (hora, str(e)[:200]))
        if hecho:
            hechos.append(hecho); guardar_estado(est)
        else:
            quedan.append((hora, dt))
    huecos = sorted(quedan, key=lambda h: h[1])
    ab = c.get("ab_ganchos", {})
    # 18/12: si Instagram no deja publicar reels de prueba (cuenta con menos de 200 seguidores o fuera de recomendaciones),
    # los pares A/B salían como dos reels comunes casi iguales el mismo día: eso parece contenido repetido y baja el alcance.
    sin_trial = trial_no_disponible(est)
    if sin_trial:
        log("Instagram no permite reels de prueba en esta cuenta (desde %s): no se arman pares A/B." % sin_trial[:10])
    if ab.get("activo") and not sin_trial and len(huecos) >= 2 and ahora().timetuple().tm_yday % max(1, ab.get("cada_dias", 2)) == 0:
        par = armar_par_ab_foto(c, est) if es_formato_foto(c) else armar_par_ab(c, est)
        if par:
            for (hora, dt), forzar in zip(huecos[:2], par):
                hechos.append(producir_uno(c, est, hora, dt, forzar))
                guardar_estado(est)
            huecos = huecos[2:]
            log("Prueba A/B de ganchos: %s contra %s" % (par[0]["frases"][0], par[1]["frases"][0]))
    for hora, dt in huecos:
        for intento in range(2):      # si un reel no pasa el control final, se arma otro con otra combinación
            try:
                hechos.append(producir_uno(c, est, hora, dt))
                break
            except Exception as e:
                log("Reel de las %s no salió (%s)%s" % (hora, str(e)[:200], ": pruebo con otra combinación" if intento == 0 else ": queda ese horario libre"))
        guardar_estado(est)
    log("Producidos:", len(hechos))
    return hechos


if __name__ == "__main__":
    main()
