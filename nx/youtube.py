# -*- coding: utf-8 -*-
"""
YOUTUBE SHORTS · sube cada reel publicado también al canal de YouTube de NexSal (@Nexsal-ar)
==========================================================================================
Se activa en config.json → "youtube": {"activo": true} y con 3 secrets en GitHub:
  YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN
  (el refresh token se saca UNA sola vez, en tu compu, con:  python -m nx.youtube_token CLIENT_ID CLIENT_SECRET)
Límite gratis de la API: ~6 subidas por día con la cuota estándar (10.000 unidades; cada subida gasta 1.600). Sobra.
IMPORTANTE: YouTube deja en PRIVADO los videos subidos por API desde proyectos de Google Cloud que no pasaron su
auditoría (gratis, con un formulario). Si pasa, el sistema avisa en GitHub y deja de subir hasta que se reactive.
El video se declara como "contenido alterado o sintético" (voces generadas), como pide YouTube.
"""
import os, json, time, datetime, requests
from .comun import cfg, log

SECRETS = ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")


def activo():
    return bool(cfg().get("youtube", {}).get("activo")) and all(os.environ.get(k) for k in SECRETS)


class BloqueoPrivado(Exception):
    """YouTube dejó el video en privado porque el proyecto de la API todavía no pasó la auditoría."""


_TOK = {}


def _token():
    if _TOK.get("v") and time.time() < _TOK.get("hasta", 0):
        return _TOK["v"]
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}, timeout=60)
    if r.status_code >= 400:
        raise RuntimeError("YouTube no aceptó el permiso (¿se venció o revocó el YT_REFRESH_TOKEN?): %s" % r.text[:200])
    _TOK.update(v=r.json()["access_token"], hasta=time.time() + 2400)
    return _TOK["v"]


def _texto(s, max_bytes):
    """YouTube rechaza '<' y '>' y mide la descripción en BYTES (acentos y emojis ocupan más de uno)."""
    s = str(s or "").replace("<", "‹").replace(">", "›")
    b = s.encode("utf-8")
    return s if len(b) <= max_bytes else b[:max_bytes].decode("utf-8", "ignore").rstrip()


def _tags(etiquetas):
    out, total = [], 0
    for t in etiquetas:
        t = _texto(str(t).lstrip("#").strip(), 100)
        if t and t.lower() not in [x.lower() for x in out] and total + len(t) + 1 <= 480:
            out.append(t); total += len(t) + 1
    return out[:15]


def subir(video, titulo, descripcion, etiquetas, sintetico=None):
    """Sube el video como Short. Devuelve el id del video en YouTube."""
    y = cfg()["youtube"]
    tok = _token()
    titulo = _texto(titulo, 300).strip() or "NexSal"
    if "#shorts" not in titulo.lower():
        titulo = titulo[:91].rstrip() + " #Shorts"
    meta = {"snippet": {"title": titulo[:100], "description": _texto(descripcion, 4900), "tags": _tags(etiquetas),
                        "categoryId": str(y.get("categoria", "22")), "defaultLanguage": y.get("idioma", "es-419"),
                        "defaultAudioLanguage": y.get("idioma", "es-419")},
            "status": {"privacyStatus": y.get("privacidad", "public"), "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": bool(y.get("contenido_sintetico", True)) if sintetico is None else bool(sintetico)}}
    ini = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                        headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json; charset=UTF-8",
                                 "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(os.path.getsize(video))},
                        data=json.dumps(meta), timeout=60)
    if ini.status_code >= 400:
        raise RuntimeError("YouTube rechazó la subida: %s" % ini.text[:300])
    with open(video, "rb") as f:
        r = requests.put(ini.headers["Location"], data=f, headers={"Authorization": "Bearer " + tok, "Content-Type": "video/mp4"}, timeout=900)
    if r.status_code >= 400:
        raise RuntimeError("Falló la subida a YouTube: %s" % r.text[:300])
    j = r.json()
    vid = j["id"]
    if y.get("privacidad", "public") == "public" and (j.get("status") or {}).get("privacyStatus") == "private":
        raise BloqueoPrivado(vid)
    log("Subido a YouTube: https://youtube.com/shorts/" + vid)
    return vid


def a_lista(video_id, lista_id):
    """Agrega el Short a una lista del canal (opcional: config.json → youtube.listas)."""
    tok = _token()
    for intento in range(3):   # YouTube a veces contesta 409 justo después de subir: se reintenta
        r = requests.post("https://www.googleapis.com/youtube/v3/playlistItems", params={"part": "snippet"}, timeout=60,
                          headers={"Authorization": "Bearer " + tok},
                          json={"snippet": {"playlistId": lista_id, "resourceId": {"kind": "youtube#video", "videoId": video_id}}})
        if r.status_code < 400 or (r.status_code != 409 and r.status_code < 500):
            break
        time.sleep(15 * (intento + 1))
    if r.status_code >= 400:
        raise RuntimeError(r.text[:200])


def metricas(video_id):
    """Vistas, me gusta y comentarios del Short (gasta 1 unidad de cuota)."""
    tok = _token()
    r = requests.get("https://www.googleapis.com/youtube/v3/videos", params={"part": "statistics", "id": video_id},
                     headers={"Authorization": "Bearer " + tok}, timeout=60)
    it = (r.json().get("items") or [{}])[0].get("statistics", {})
    return {k: int(v) for k, v in it.items() if str(v).isdigit()}


def canal():
    """Nombre y @ del canal al que apunta el permiso (para el diagnóstico)."""
    tok = _token()
    r = requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "snippet", "mine": "true"},
                     headers={"Authorization": "Bearer " + tok}, timeout=60).json()
    sn = ((r.get("items") or [{}])[0]).get("snippet", {})
    return sn.get("title"), sn.get("customUrl")
