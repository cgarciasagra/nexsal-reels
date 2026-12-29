# -*- coding: utf-8 -*-
"""
PUBLICAR · aprobaciones y publicación
=====================================
modo "subir":     sube los reels recién producidos a GitHub y abre un Issue para que los apruebes.
modo "publicar":  lee tus respuestas en los Issues y publica en Instagram (y Facebook y YouTube Shorts) los aprobados cuya hora llegó.
"""
import os, sys, re, datetime, traceback, secrets, subprocess
from .comun import SALIDA, cfg, leer_estado, guardar_estado, ahora, iso, desde_iso, log
from . import github, meta, textos, youtube

APROBAR = re.compile(r"^\s*(publicar|publicalo|ok|okey|si|sí|dale|aprobado|aprobar|ahora)\b", re.I)
DESCARTAR = re.compile(r"^\s*(descartar|descartalo|no|rechazar|borrar)\b", re.I)


def _cuerpo_issue(r, url_video, url_portada):
    dt = desde_iso(r["programado"])
    c = cfg()
    modo = c["aprobacion"]["modo"]
    nota = {"aprobar": "No se publica nada sin tu OK.",
            "silencio": "Si no respondés en %d horas, se publica solo." % c["aprobacion"]["horas_silencio"],
            "automatico": "Modo automático: se publica solo."}[modo]
    if r.get("solo_con_ok"):
        nota = "Reel de prueba: no se publica nada sin tu OK."
    return "\n".join([
        "### 🎬 [Ver el video](%s)" % url_video,
        "",
        "**Se publica:** %s a las %s · **Público:** %s · **Estructura:** %s · **Duración:** %.0f s%s" % (
            dt.strftime("%d/%m"), dt.strftime("%H:%M"), r["publico"], r["estructura"], r["duracion"], " · **Trial reel**" if r.get("trial") else ""),
        "",
        "**Texto de la publicación:**",
        "```", r["caption"], "```",
        "",
        "---",
        "**Respondé con una palabra:** `publicar` · `ahora` (sale en la próxima pasada) · `descartar` (podés sumar el motivo: `descartar: muy largo`)",
        "",
        "_%s_" % nota,
    ])


def subir_pendientes():
    est = leer_estado()
    if not github.activo():
        log("Sin GitHub: los videos quedan en la carpeta salida/"); return
    github.asegurar_etiquetas()
    for r in est["reels"].values():
        if r.get("issue") or r["estado"] not in ("pendiente", "aprobado"):
            continue
        mp4 = os.path.join(SALIDA, r["id"] + ".mp4")
        if not os.path.exists(mp4):
            continue
        a = github.subir_asset(mp4)
        mp4_ig = mp4.replace(".mp4", "-ig.mp4")
        a_ig = github.subir_asset(mp4_ig) if os.path.exists(mp4_ig) else None
        if a_ig:
            r["asset_ig"] = os.path.basename(mp4_ig)
        jpg = mp4.replace(".mp4", ".jpg")
        p = github.subir_asset(jpg) if os.path.exists(jpg) else None
        titulo = "%s Reel %s · %s" % ("✅" if r["estado"] == "aprobado" else "🕐", desde_iso(r["programado"]).strftime("%d/%m %H:%M"), r["estructura"])
        url = a["browser_download_url"]
        previa = _subir_previa(r, mp4)
        if previa:
            url = previa
        cuerpo = _cuerpo_issue(r, url, p["browser_download_url"] if p else None)
        if a_ig:
            cuerpo = cuerpo.replace("\n", "\n📱 [Versión Instagram](%s) (más ágil: gancho entero desde el primer segundo)\n" % a_ig["browser_download_url"], 1)
        iss = github.crear_issue(titulo, cuerpo, ["pendiente"])
        r["issue"] = iss["number"]
        r["asset"] = os.path.basename(mp4)
        guardar_estado(est)
        log("Issue #%s abierto para %s" % (iss["number"], r["id"]))


def _subir_previa(r, mp4):
    """Muestra liviana (720p, ~2-4 MB) en el repositorio público de muestras: se descarga desde el celular sin sesión."""
    if not github.previas_activo():
        return None
    liviano = mp4.replace(".mp4", "-muestra.mp4")
    try:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", mp4, "-vf", "scale=720:-2", "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "26", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", liviano], check=True)
        nombre = "%s-%s.mp4" % (r["id"], secrets.token_hex(6))
        url = github.subir_previa(liviano, nombre)
        r["previa"] = nombre
        return url
    except Exception as e:
        log("No pude subir la muestra pública (queda el link privado):", e)
        return None
    finally:
        if os.path.exists(liviano):
            os.remove(liviano)


def limpiar_previas(est):
    """Borra las muestras públicas de los reels que ya se publicaron o se descartaron."""
    if not github.previas_activo():
        return
    for r in est["reels"].values():
        if r.get("previa") and r["estado"] not in ("pendiente", "aprobado"):
            try:
                github.borrar_previa(r["previa"]); r.pop("previa")
            except Exception as e:
                log("No pude borrar la muestra", r["previa"], e)


def leer_respuestas(est):
    c = cfg()
    for r in est["reels"].values():
        if r["estado"] != "pendiente" or not r.get("issue"):
            continue
        decision = None
        for com in github.comentarios(r["issue"]):
            if com.get("author_association") not in ("OWNER", "MEMBER", "COLLABORATOR"):
                continue
            txt = com.get("body", "")
            if DESCARTAR.search(txt):
                decision = ("descartar", txt)
            elif APROBAR.search(txt):
                decision = ("ahora" if re.match(r"^\s*ahora", txt, re.I) else "publicar", txt)
        if decision:
            if decision[0] == "descartar":
                r["estado"] = "descartado"
                r["motivo_descarte"] = decision[1][:300]
                # un descarte cuenta como mal resultado para lo que se usó
                for g, k in r.get("brazos", []):
                    est["brazos"].setdefault(g, {}).setdefault(k, {"ok": 0, "mal": 0, "usos": 0})["mal"] += 1
                github.comentar(r["issue"], "🗑️ Descartado. Lo tengo en cuenta para los próximos.")
                github.cerrar(r["issue"], ["descartado"])
                _borrar_video(r)
                log("Descartado", r["id"])
            else:
                r["estado"] = "aprobado"
                if decision[0] == "ahora":
                    r["programado"] = iso()
                log("Aprobado", r["id"])
        elif c["aprobacion"]["modo"] == "automatico":
            r["estado"] = "aprobado"      # 20/12 (dueño): sin aprobaciones, también los reels de prueba
        elif r.get("solo_con_ok"):
            pass          # reel de prueba pedido a mano: espera tu respuesta, nunca se publica solo
        elif c["aprobacion"]["modo"] == "silencio":
            horas = (ahora() - desde_iso(r["creado"])).total_seconds() / 3600
            if horas >= c["aprobacion"]["horas_silencio"]:
                r["estado"] = "aprobado"; r["aprobado_por_silencio"] = True
                log("Aprobado por silencio", r["id"])


def _borrar_video(r):
    if not github.activo():
        return
    try:
        github.borrar_asset(r["id"] + ".mp4"); github.borrar_asset(r["id"] + ".jpg")
        if r.get("asset_ig"):
            github.borrar_asset(r["asset_ig"])
    except Exception as e:
        log("No pude borrar el video de GitHub:", e)


def _publicar_youtube(r, local, c, est):
    """Nunca deja escapar un error: Instagram ya salió y no tiene que reintentarse por culpa de YouTube."""
    try:
        _subir_youtube(r, local, c, est)
    except Exception as e:
        log("YouTube / aviso falló:", e)


def _subir_youtube(r, local, c, est):
    """Sube el mismo reel como Short al canal de YouTube. Si falla, Instagram y Facebook ya salieron igual."""
    if not youtube.activo() or r.get("youtube_id"):
        return
    if est.get("youtube_bloqueado"):
        log("YouTube en pausa: el proyecto de la API todavía deja los videos en privado (ver aviso en GitHub).")
        return
    try:
        titulo, desc, tags = textos.textos_youtube(r, c)
        r["youtube_id"] = youtube.subir(local, titulo, desc, tags, sintetico=False if r.get("sin_ia") else None)
        r["youtube_publicado"] = iso()
        lista = (c.get("youtube", {}).get("listas") or {}).get(r.get("publico"))
        if lista:
            try:
                youtube.a_lista(r["youtube_id"], lista)
            except Exception as e:
                log("No pude agregar el Short a la lista:", e)
    except youtube.BloqueoPrivado as e:
        r["youtube_id"] = str(e)
        est["youtube_bloqueado"] = iso()
        github.avisar("⚠️ YouTube deja los Shorts en privado",
                      "El Short se subió pero YouTube lo dejó **privado** (https://studio.youtube.com/video/%s/edit).\n\n"
                      "Pasa con proyectos de Google Cloud que todavía no pasaron la auditoría de la API de YouTube. "
                      "Mientras tanto el sistema deja de subir a YouTube (Instagram y Facebook siguen normales).\n\n"
                      "**Cómo se arregla:** pedí la auditoría gratis en https://support.google.com/youtube/contact/yt_api_form "
                      "y, cuando la aprueben, borrá la línea `youtube_bloqueado` de `datos/estado.json`." % e)
    except Exception as e:
        r["youtube_error"] = str(e)[:300]
        log("YouTube falló (Instagram sí salió):", e)
        github.avisar_o_sumar("⚠️ No se pudo subir un Short a YouTube", "Reel `%s`: `%s`" % (r["id"], str(e)[:300]))


def _descartar(r, por, nota):
    r["estado"] = "descartado"; r["descartado_por"] = por
    if r.get("issue") and github.activo():
        try:
            github.comentar(r["issue"], nota)
            github.cerrar(r["issue"], ["descartado"])
        except Exception as e:
            log("No pude cerrar el aviso de", r["id"], e)
    log("Descartado (%s):" % por, r["id"])


def limpiar_cola(est, c=None):
    """Saca de la cola los reels que no deben salir. Se llama ANTES de producir (así los horarios que quedan
    libres se rellenan el mismo día) y antes de publicar."""
    c = c or cfg()
    if (c.get("formato") or {}).get("motor") == "foto":
        from .formato_foto import GUIONES
        revisados = {tuple(v) for v in GUIONES.values()}
        for r in est["reels"].values():
            if r["estado"] not in ("pendiente", "aprobado") or r.get("formato") in ("avatar", "propio"):   # 25/12: los avatares no se filtran por guion · 28/12: ni los videos propios del dueño
                continue
            if r.get("formato") != "foto":
                _descartar(r, "formato anterior", "🗑️ Descartado: es del formato anterior (se rehízo el formato de raíz el 18/12).")
            elif tuple(r.get("frases") or ()) not in revisados:
                _descartar(r, "guion poco claro", "🗑️ Descartado: el guion no se entendía solo (se revisaron todos los guiones el 19/12).")
    # 20/12: nunca dos reels con el mismo guion en la cola, ni uno igual a otro publicado hace menos de 3 días
    # (Instagram lo toma como contenido repetido y baja el alcance). Se queda el que sale primero.
    lim = ahora() - datetime.timedelta(days=3)
    vistos = {tuple(r.get("frases") or ()) for r in est["reels"].values()
              if r["estado"] == "publicado" and r.get("frases") and r.get("publicado") and desde_iso(r["publicado"]) > lim}
    for r in sorted(est["reels"].values(), key=lambda r: (r["estado"] != "aprobado", r["programado"])):   # gana el ya aprobado
        if r["estado"] not in ("pendiente", "aprobado") or not r.get("frases"):
            continue
        k = tuple(r["frases"])
        if k in vistos:
            _descartar(r, "repetido", "🗑️ Descartado: tiene el mismo guion que otro reel reciente o en cola (no conviene repetir).")
        else:
            vistos.add(k)
    guardar_estado(est)


def publicar_listos():
    c = cfg()
    est = leer_estado()
    if c.get("pausado"):
        log("Sistema en pausa: no se publica."); return
    if github.activo():
        leer_respuestas(est); guardar_estado(est)
    limpiar_cola(est, c)
    limpiar_previas(est); guardar_estado(est)
    if c.get("publicacion_pausada"):
        log("Publicación en pausa (config.json → \"publicacion_pausada\": true): los reels nuevos esperan tu OK."); return
    margen = ahora() + datetime.timedelta(minutes=20)
    listos = sorted([r for r in est["reels"].values() if r["estado"] == "aprobado" and desde_iso(r["programado"]) <= margen],
                    key=lambda r: (not r.get("ya"), r["programado"]))   # 29/12: «publicar ya» del panel va primero
    if not listos:
        log("Nada para publicar ahora."); return
    try:
        tok = meta.token_pagina()
    except meta.ErrorMeta as e:
        github.avisar("⚠️ No puedo conectarme con Instagram",
                      "El sistema no pudo obtener permiso para publicar.\n\nDetalle: `%s`\n\n"
                      "**Cómo se arregla:** generá un token nuevo en el Explorador de la API Graph (app Nexsal Reels), extendelo en el "
                      "Depurador de token y pegalo en GitHub → Settings → Secrets and variables → Actions → `META_USER_TOKEN`." % e)
        raise
    for r in listos[:1]:  # uno por pasada: así no se amontonan
        local = os.path.join(SALIDA, r["id"] + ".mp4")
        if not os.path.exists(local):
            os.makedirs(SALIDA, exist_ok=True)
            if not (github.activo() and github.bajar_asset(r["id"] + ".mp4", local)):
                log("No encuentro el video de", r["id"]); r["estado"] = "error"; continue
        local_ig = local
        if r.get("asset_ig"):        # 20/12: Instagram recibe su versión más ágil; Facebook y YouTube, la normal
            cand = os.path.join(SALIDA, r["asset_ig"])
            if os.path.exists(cand) or (github.activo() and github.bajar_asset(r["asset_ig"], cand)):
                local_ig = cand
        ia = c["meta"]["marcar_como_ia"] and not r.get("sin_ia")   # 28/12: «sin_ia» = video real del dueño (sin etiqueta ni aviso de IA)
        if not r.get("sin_ia"):
            r["caption"] = textos.con_aviso(r["caption"], c)
            if r.get("caption_fb"):
                r["caption_fb"] = textos.con_aviso(r["caption_fb"], c)
        try:
            res = meta.publicar_instagram(local_ig, r["caption"], tok, trial=r.get("trial", False), ia=ia, thumb_ms=int(r.get("portada_ms") or 400))   # 29/12: portada elegida en el panel
            if r.get("trial") and not res["trial"]:
                # Instagram no deja publicar reels de prueba en esta cuenta: se avisa UNA vez y se deja de pedir por 7 días
                if not est.get("trial_no_disponible"):
                    github.avisar("ℹ️ Instagram no permite reels de prueba en @%s" % c["meta"].get("instagram_usuario", ""),
                                  "Instagram rechazó la opción de reel de prueba (\"la app no tiene permiso\"). Pasa cuando la cuenta "
                                  "tiene menos de 200 seguidores o Instagram no la está recomendando.\n\nRevisá en la app: "
                                  "Configuración → Estado de la cuenta → ¿Se puede recomendar tu contenido?\n\nMientras tanto el "
                                  "sistema publica reels comunes y no arma pruebas A/B (dos reels casi iguales el mismo día bajan el alcance). "
                                  "Cada 7 días vuelve a probar solo.")
                est["trial_no_disponible"] = iso()
            elif res["trial"]:
                est.pop("trial_no_disponible", None)
            r.update({"estado": "publicado", "publicado": iso(), "media_id": res["id"], "permalink": res.get("permalink"), "trial": res["trial"]})
            log("Publicado en Instagram:", res.get("permalink"))
            r["etiqueta_ia"] = res.get("etiqueta_ia")
            if res.get("etiqueta_ia") is False and not est.get("aviso_etiqueta_ia"):
                github.avisar("⚠️ Instagram no puso la etiqueta de IA en un reel",
                              "Se pidió la etiqueta \"Información de IA\" pero Instagram no la muestra en %s. Sin esa etiqueta, "
                              "desde el 2/12/2026 Meta deja de recomendar reels con personas o voces hechas con IA. El aviso sigue "
                              "en el texto y dentro del video." % (res.get("permalink") or r["id"]))
                est["aviso_etiqueta_ia"] = iso()
            if c["meta"]["publicar_en_facebook"] and (r.get("redes") or {}).get("fb", True):   # 29/12: el panel puede sacar Facebook o YouTube
                try:
                    fb = meta.publicar_facebook(local, r.get("caption_fb") or textos.caption_facebook(r["caption"], r["id"]), tok, ia=ia)
                    r["facebook_id"] = fb["id"]
                except meta.ErrorMeta as e:
                    log("Facebook falló (Instagram sí salió):", e)
            if (r.get("redes") or {}).get("yt", True):
                _publicar_youtube(r, local, c, est)
            if r.get("issue"):
                links = [res.get("permalink") or res["id"]]
                if r.get("youtube_id"):
                    links.append("https://youtube.com/shorts/" + r["youtube_id"])
                github.comentar(r["issue"], "🚀 Publicado: %s" % " · ".join(links))
                github.cerrar(r["issue"], ["publicado"])
            _borrar_video(r)
            try:
                from . import panel
                panel.enviar(est, None, c)     # el reel nuevo aparece enseguida en el Administrador
            except Exception as e2:
                log("Panel:", e2)
        except Exception as e:
            r["intentos"] = r.get("intentos", 0) + 1
            log("Error publicando %s: %s" % (r["id"], e)); traceback.print_exc()
            if r["intentos"] >= 3:
                r["estado"] = "error"
                github.avisar("⚠️ No se pudo publicar un reel", "Reel `%s` falló 3 veces.\n\nÚltimo error: `%s`" % (r["id"], e))
        guardar_estado(est)


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else "publicar"
    subir_pendientes() if modo == "subir" else publicar_listos()
