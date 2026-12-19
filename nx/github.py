# -*- coding: utf-8 -*-
"""Avisos y aprobaciones por GitHub (gratis): cada reel nuevo abre un "Issue" con el video.
GitHub te manda un mail / notificación al celular. Respondés en el Issue:
  publicar   → se publica en su horario
  ahora      → se publica en la próxima pasada
  descartar  → no se publica (podés agregar el motivo: "descartar: muy largo")
"""
import os, requests, mimetypes
from .comun import log

API = "https://api.github.com"


def _h():
    tok = os.environ.get("GITHUB_TOKEN")
    if not tok:
        return None
    return {"Authorization": "Bearer " + tok, "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}


def repo():
    return os.environ.get("GITHUB_REPOSITORY", "")


def activo():
    return bool(_h() and repo())


def _req(m, ruta, headers=None, **kw):
    r = requests.request(m, API + ruta, headers=headers or _h(), timeout=120, **kw)
    if r.status_code >= 400:
        raise RuntimeError("GitHub %s %s: %s" % (m, ruta, r.text[:300]))
    return r.json() if r.content else {}


def asegurar_etiquetas():
    for nombre, color in (("pendiente", "e3c06a"), ("publicado", "2aa39a"), ("descartado", "9fb2cc"), ("aviso", "f06a6a")):
        try:
            _req("POST", "/repos/%s/labels" % repo(), json={"name": nombre, "color": color})
        except RuntimeError:
            pass


def release_videos():
    try:
        return _req("GET", "/repos/%s/releases/tags/videos" % repo())
    except RuntimeError:
        return _req("POST", "/repos/%s/releases" % repo(), json={"tag_name": "videos", "name": "Videos de reels",
                    "body": "Videos generados por el sistema. Se borran solos después de publicarse.", "prerelease": True})


def subir_asset(ruta):
    rel = release_videos()
    nombre = os.path.basename(ruta)
    url = rel["upload_url"].split("{")[0] + "?name=" + nombre
    with open(ruta, "rb") as f:
        r = requests.post(url, headers=dict(_h(), **{"Content-Type": mimetypes.guess_type(ruta)[0] or "application/octet-stream"}), data=f, timeout=600)
    if r.status_code >= 400:
        raise RuntimeError("No se pudo subir %s: %s" % (nombre, r.text[:200]))
    return r.json()


def bajar_asset(nombre, destino):
    rel = release_videos()
    for a in rel.get("assets", []):
        if a["name"] == nombre:
            r = requests.get(a["url"], headers=dict(_h(), Accept="application/octet-stream"), timeout=600, stream=True)
            r.raise_for_status()
            with open(destino, "wb") as f:
                for ch in r.iter_content(1 << 20):
                    f.write(ch)
            return destino
    return None


def borrar_asset(nombre):
    rel = release_videos()
    for a in rel.get("assets", []):
        if a["name"] == nombre:
            _req("DELETE", "/repos/%s/releases/assets/%s" % (repo(), a["id"]))


def crear_issue(titulo, cuerpo, etiquetas, pie=None):
    # se asigna al dueño y lo menciona: así GitHub le manda el mail de aviso (los Issues de un robot no avisan solos)
    duenio = repo().split("/")[0]
    pie = pie or "respondé **publicar**, **ahora** o **descartar: motivo**"
    cuerpo = cuerpo + "\n\n---\n📩 @" + duenio + " · " + pie + " (también podés responder este mail)."
    try:
        return _req("POST", "/repos/%s/issues" % repo(), json={"title": titulo, "body": cuerpo, "labels": etiquetas, "assignees": [duenio]})
    except Exception:
        return _req("POST", "/repos/%s/issues" % repo(), json={"title": titulo, "body": cuerpo, "labels": etiquetas})


def comentar(num, texto):
    return _req("POST", "/repos/%s/issues/%s/comments" % (repo(), num), json={"body": texto})


def comentarios(num):
    return _req("GET", "/repos/%s/issues/%s/comments?per_page=100" % (repo(), num))


def cerrar(num, etiquetas):
    return _req("PATCH", "/repos/%s/issues/%s" % (repo(), num), json={"state": "closed", "labels": etiquetas})


def editar(num, **kw):
    return _req("PATCH", "/repos/%s/issues/%s" % (repo(), num), json=kw)


def avisar_o_sumar(titulo, texto):
    """Como avisar(), pero si ya hay un aviso abierto con ese título le agrega un comentario (así te llega otro mail)."""
    if not activo():
        log("AVISO:", titulo, texto); return
    abiertos = _req("GET", "/repos/%s/issues?state=open&labels=aviso&per_page=50" % repo())
    for i in abiertos:
        if i["title"] == titulo:
            comentar(i["number"], texto); return
    crear_issue(titulo, texto, ["aviso"])


def avisar(titulo, texto):
    """Abre un aviso (problemas que necesitan tu atención). No repite avisos abiertos con el mismo título."""
    if not activo():
        log("AVISO:", titulo, texto); return
    abiertos = _req("GET", "/repos/%s/issues?state=open&labels=aviso&per_page=50" % repo())
    if any(i["title"] == titulo for i in abiertos):
        return
    crear_issue(titulo, texto, ["aviso"])


# ----------------------------------------------------------------------------- videos de muestra públicos (19/12)
# El repositorio del sistema es privado: desde el mail del celular, sin sesión de GitHub, el link daba "Not found".
# La muestra liviana de cada reel va a un repositorio PÚBLICO aparte (solo videos, con nombre difícil de adivinar),
# que se descarga desde cualquier celular sin iniciar sesión. Se borra sola cuando el reel se publica o se descarta.
# Necesita el secreto PREVIAS_TOKEN (permiso de GitHub solo para ese repositorio). Sin él, se usa el link privado.
def previas_repo():
    return os.environ.get("PREVIAS_REPO") or "cgarciasagra/nexsal-previas"


def _hp():
    tok = os.environ.get("PREVIAS_TOKEN")
    return {"Authorization": "Bearer " + tok, "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"} if tok else None


def previas_activo():
    return bool(_hp())


def _release_previas():
    try:
        return _req("GET", "/repos/%s/releases/tags/muestras" % previas_repo(), headers=_hp())
    except RuntimeError:
        return _req("POST", "/repos/%s/releases" % previas_repo(), headers=_hp(), json={
            "tag_name": "muestras", "name": "Muestras", "prerelease": True,
            "body": "Muestras de reels para revisar. Se borran solas."})


def subir_previa(ruta, nombre):
    rel = _release_previas()
    url = rel["upload_url"].split("{")[0] + "?name=" + nombre
    with open(ruta, "rb") as f:
        r = requests.post(url, headers=dict(_hp(), **{"Content-Type": "video/mp4"}), data=f, timeout=600)
    if r.status_code >= 400:
        raise RuntimeError("No se pudo subir la muestra %s: %s" % (nombre, r.text[:200]))
    return r.json()["browser_download_url"]


def borrar_previa(nombre):
    rel = _release_previas()
    for a in rel.get("assets", []):
        if a["name"] == nombre:
            _req("DELETE", "/repos/%s/releases/assets/%s" % (previas_repo(), a["id"]), headers=_hp())
