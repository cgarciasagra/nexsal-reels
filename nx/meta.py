# -*- coding: utf-8 -*-
"""
Conexión con Meta (Instagram y Facebook) usando la API oficial y gratuita.
Las claves se leen de los "Secrets" de GitHub (variables de entorno), nunca del código:
  META_APP_SECRET   clave secreta de la app Nexsal Reels
  META_USER_TOKEN   token largo (60 días) del Depurador de token
Con el token largo se obtiene un TOKEN DE PÁGINA que no vence; se guarda cifrado en datos/pagina.token
para que el sistema siga funcionando aunque el token largo caduque.
"""
import os, time, json, base64, hashlib, requests
from .comun import RAIZ, cfg, log

GRAPH = "https://graph.facebook.com"
RUPLOAD = "https://rupload.facebook.com"
TOKEN_FILE = os.path.join(RAIZ, "datos", "pagina.token")


class ErrorMeta(Exception):
    pass


def _v():
    return cfg()["meta"]["version"]


def _clave():
    s = os.environ.get("META_APP_SECRET", "")
    if not s:
        raise ErrorMeta("Falta el secret META_APP_SECRET en GitHub")
    from cryptography.fernet import Fernet
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(("nexsal-reels:" + s).encode()).digest()))


HUELLA_FILE = os.path.join(RAIZ, "datos", "pagina.huella")


def _huella_usuario():
    u = os.environ.get("META_USER_TOKEN", "")
    return hashlib.sha256(u.encode()).hexdigest()[:16] if u else ""


def _guardar_token_pagina(tok):
    os.makedirs(os.path.dirname(TOKEN_FILE), exist_ok=True)
    with open(TOKEN_FILE, "wb") as f:
        f.write(_clave().encrypt(tok.encode()))
    h = _huella_usuario()
    if h:
        open(HUELLA_FILE, "w").write(h)


def _leer_token_pagina():
    if not os.path.exists(TOKEN_FILE):
        return None
    try:
        return _clave().decrypt(open(TOKEN_FILE, "rb").read()).decode()
    except Exception:
        return None


def llamar(metodo, ruta, token, params=None, data=None, json_body=None, intentos=3, base=None):
    url = ruta if ruta.startswith("http") else "%s/%s/%s" % (base or GRAPH, _v(), ruta.lstrip("/"))
    params = dict(params or {})
    params["access_token"] = token
    ultimo = None
    for i in range(intentos):
        try:
            r = requests.request(metodo, url, params=params, data=data, json=json_body, timeout=120)
            j = r.json() if r.content else {}
            if r.status_code < 400 and "error" not in j:
                return j
            err = j.get("error", {}) if isinstance(j, dict) else {}
            ultimo = "%s %s: %s (code %s/%s)" % (metodo, ruta.split("?")[0], err.get("message", r.text[:300]), err.get("code"), err.get("error_subcode"))
            # errores que no se arreglan reintentando
            if err.get("code") in (100, 190, 200, 10, 803) or r.status_code in (400, 401, 403):
                break
        except requests.RequestException as e:
            ultimo = str(e)
        time.sleep(3 * (i + 1))
    raise ErrorMeta(ultimo)


def token_pagina():
    """Devuelve un token de página válido. Usa el guardado; si no sirve, lo genera con el token largo."""
    c = cfg()["meta"]
    tok = _leer_token_pagina()
    h = _huella_usuario()
    if tok and h and (not os.path.exists(HUELLA_FILE) or open(HUELLA_FILE).read().strip() != h):
        log("Token largo de Meta nuevo: renuevo el token de página (así toma los permisos nuevos)")
        tok = None
    if tok:
        try:
            llamar("GET", "me", tok, {"fields": "id"}, intentos=1)
            return tok
        except ErrorMeta as e:
            log("El token de página guardado no sirve:", e)
    user = os.environ.get("META_USER_TOKEN", "")
    if not user:
        raise ErrorMeta("Falta el secret META_USER_TOKEN y no hay token de página guardado")
    j = llamar("GET", c["pagina_id"], user, {"fields": "access_token,name"})
    tok = j.get("access_token")
    if not tok:
        raise ErrorMeta("Meta no devolvió el token de la página %s. ¿El token tiene pages_show_list?" % c["pagina_id"])
    _guardar_token_pagina(tok)
    log("Token de página nuevo guardado (no vence)")
    return tok


# ---------------------------------------------------------------------------
# PUBLICAR
# ---------------------------------------------------------------------------
def publicar_instagram(video, caption, token, trial=False, ia=False, thumb_ms=1500):
    c = cfg()["meta"]
    ig = c["instagram_id"]
    size = os.path.getsize(video)
    params = {"media_type": "REELS", "upload_type": "resumable", "caption": caption,
              "share_to_feed": "true", "thumb_offset": str(int(thumb_ms))}
    if ia:
        params["is_ai_generated"] = "true"
    if trial:
        params["trial_params"] = json.dumps({"graduation_strategy": "SS_PERFORMANCE"})
    try:
        cont = llamar("POST", "%s/media" % ig, token, params)
    except ErrorMeta as e:
        if trial or ia:
            log("Instagram rechazó una opción (trial/IA), reintento sin ella:", e)
            params.pop("trial_params", None)
            if "is_ai_generated" in str(e):
                params.pop("is_ai_generated", None)
            cont = llamar("POST", "%s/media" % ig, token, params)
            trial = False
        else:
            raise
    cid = cont["id"]
    uri = cont.get("uri") or "%s/ig-api-upload/%s/%s" % (RUPLOAD, _v(), cid)
    with open(video, "rb") as f:
        r = requests.post(uri, data=f, timeout=600, headers={"Authorization": "OAuth " + token, "offset": "0", "file_size": str(size)})
    if r.status_code >= 400:
        raise ErrorMeta("Subida a Instagram falló: %s" % r.text[:300])
    # esperar a que Instagram procese el video
    for _ in range(60):
        st = llamar("GET", cid, token, {"fields": "status_code,status"})
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise ErrorMeta("Instagram no pudo procesar el video: %s" % st.get("status"))
        time.sleep(10)
    else:
        raise ErrorMeta("Instagram tardó demasiado en procesar el video")
    pub = llamar("POST", "%s/media_publish" % ig, token, {"creation_id": cid})
    mid = pub["id"]
    info = llamar("GET", mid, token, {"fields": "permalink,media_product_type"})
    etiqueta = None
    if ia:   # se confirma que Instagram le puso la etiqueta "Información de IA" (sin etiqueta, Meta no recomienda el reel)
        try:
            etiqueta = bool(llamar("GET", mid, token, {"fields": "is_ai_generated"}).get("is_ai_generated"))
        except ErrorMeta as e:
            log("No pude confirmar la etiqueta de IA:", e)
    return {"id": mid, "permalink": info.get("permalink"), "trial": trial, "etiqueta_ia": etiqueta}


def publicar_facebook(video, descripcion, token, ia=False):
    c = cfg()["meta"]
    pid = c["pagina_id"]
    size = os.path.getsize(video)
    ini = llamar("POST", "%s/video_reels" % pid, token, {"upload_phase": "start"})
    vid = ini["video_id"]
    url = ini.get("upload_url") or "%s/video-upload/%s/%s" % (RUPLOAD, _v(), vid)
    with open(video, "rb") as f:
        r = requests.post(url, data=f, timeout=600, headers={"Authorization": "OAuth " + token, "offset": "0", "file_size": str(size)})
    if r.status_code >= 400:
        raise ErrorMeta("Subida a Facebook falló: %s" % r.text[:300])
    fin = {"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED", "description": descripcion}
    if ia:
        fin["is_ai_generated"] = "true"   # etiqueta "Información de IA" de Meta (va en el paso finish)
    try:
        llamar("POST", "%s/video_reels" % pid, token, fin)
    except ErrorMeta as e:
        if not ia or "is_ai_generated" not in str(e):
            raise
        log("Facebook rechazó la etiqueta de IA, publico sin ella (el aviso queda en el texto y en el video):", e)
        fin.pop("is_ai_generated"); llamar("POST", "%s/video_reels" % pid, token, fin)
    return {"id": vid}


# ---------------------------------------------------------------------------
# MÉTRICAS Y COMENTARIOS
# ---------------------------------------------------------------------------
METRICAS = ["reach", "views", "saved", "shares", "comments", "likes", "total_interactions", "ig_reels_avg_watch_time", "reels_skip_rate"]


def metricas(media_id, token):
    out = {}
    try:
        j = llamar("GET", "%s/insights" % media_id, token, {"metric": ",".join(METRICAS)}, intentos=1)
        for d in j.get("data", []):
            v = d.get("values", [{}])[0].get("value") if d.get("values") else d.get("total_value", {}).get("value")
            out[d["name"]] = v
    except ErrorMeta:
        # alguna métrica no existe en esta versión: se piden de a una
        for m in METRICAS:
            try:
                j = llamar("GET", "%s/insights" % media_id, token, {"metric": m}, intentos=1)
                d = j.get("data", [{}])[0]
                out[m] = d.get("values", [{}])[0].get("value") if d.get("values") else d.get("total_value", {}).get("value")
            except ErrorMeta:
                pass
    return out


def metricas_facebook(video_id, token):
    """Métricas del reel en la página de Facebook: reproducciones, alcance, tiempo visto, reacciones, comentarios y compartidos."""
    out = {}
    try:
        j = llamar("GET", "%s/video_insights" % video_id, token, {}, intentos=1)
        for d in j.get("data", []):
            v = (d.get("values") or [{}])[0].get("value")
            out[d.get("name")] = v
    except ErrorMeta as e:
        out["_error"] = str(e)[:200]
    try:
        j = llamar("GET", str(video_id), token, {"fields": "likes.summary(true).limit(0),comments.summary(true).limit(0)"}, intentos=1)
        out["_likes"] = ((j.get("likes") or {}).get("summary") or {}).get("total_count")
        out["_comments"] = ((j.get("comments") or {}).get("summary") or {}).get("total_count")
    except ErrorMeta:
        pass
    def num(*ks):
        for k in ks:
            v = out.get(k)
            if isinstance(v, (int, float)):
                return v
        return 0
    soc = out.get("post_video_social_actions") or {}
    soc = soc if isinstance(soc, dict) else {}
    reac = out.get("post_video_likes_by_reaction_type") or {}
    reac_total = sum(v for v in reac.values() if isinstance(v, (int, float))) if isinstance(reac, dict) else 0
    likes = reac_total or num("_likes")
    comentarios = soc.get("COMMENT") or soc.get("comment") or num("_comments")
    compartidos = soc.get("SHARE") or soc.get("share") or 0
    return {"views": num("blue_reels_play_count", "fb_reels_total_plays", "total_video_views"),
            "reach": num("post_impressions_unique", "total_video_impressions_unique"),
            "likes": likes, "comments": comentarios or 0, "shares": compartidos, "saved": 0,
            "avg_ms": num("post_video_avg_time_watched", "total_video_avg_time_watched"),
            "_error": out.get("_error")}


def metricas_reel(reel, token):
    """25/12: métricas de Instagram + Facebook sumadas. Antes el aprendizaje usaba solo Instagram, donde casi todo da 0,
    y la audiencia real (Facebook) no contaba. Se guardan también las crudas de cada red en "ig" y "fb"."""
    ig = metricas(reel["media_id"], token) if reel.get("media_id") else {}
    fb = metricas_facebook(reel["facebook_id"], token) if reel.get("facebook_id") else {}
    n = lambda d, k: d.get(k) if isinstance(d.get(k), (int, float)) else 0
    v_ig, v_fb = n(ig, "views"), n(fb, "views")
    alc_fb = n(fb, "reach") or v_fb          # Facebook casi nunca da alcance único de reels: se usan las reproducciones
    out = {k: n(ig, k) + n(fb, k) for k in ("saved", "shares", "comments", "likes")}
    out["views"] = v_ig + v_fb
    out["reach"] = n(ig, "reach") + alc_fb
    # tiempo visto promedio, ponderado por reproducciones de cada red (en milisegundos, como Instagram)
    t_ig, t_fb = n(ig, "ig_reels_avg_watch_time"), n(fb, "avg_ms")
    out["ig_reels_avg_watch_time"] = round((t_ig * v_ig + t_fb * v_fb) / (v_ig + v_fb)) if (v_ig + v_fb) else 0
    # la tasa de salteo solo existe en Instagram, y solo tiene sentido si allá hubo vistas
    if v_ig and ig.get("reels_skip_rate") is not None:
        out["reels_skip_rate"] = ig["reels_skip_rate"]
    out["ig"] = ig
    out["fb"] = {k: v for k, v in fb.items() if k != "_error" or v}
    return out


def comentarios(media_id, token):
    j = llamar("GET", "%s/comments" % media_id, token, {"fields": "id,text,username,timestamp", "limit": 100})
    return j.get("data", [])


def responder_privado(comment_id, texto, token):
    """Respuesta privada (mensaje directo) a quien comentó. Instagram permite 1 por comentario, dentro de 7 días."""
    c = cfg()["meta"]
    body = {"recipient": {"comment_id": comment_id}, "message": {"text": texto}}
    try:
        return llamar("POST", "%s/messages" % c["pagina_id"], token, json_body=body, intentos=1)
    except ErrorMeta:
        return llamar("POST", "%s/messages" % c["instagram_id"], token, json_body=body, intentos=1)


def responder_publico(comment_id, texto, token):
    return llamar("POST", "%s/replies" % comment_id, token, {"message": texto}, intentos=1)


def limite_publicacion(token):
    c = cfg()["meta"]
    return llamar("GET", "%s/content_publishing_limit" % c["instagram_id"], token, {"fields": "quota_usage,config"}, intentos=1)


def conversaciones(token):
    """Mensajes directos recientes de Instagram (necesita 'Permitir acceso a los mensajes' en la app de Instagram)."""
    c = cfg()["meta"]
    j = llamar("GET", "%s/conversations" % c["pagina_id"], token,
               {"platform": "instagram", "fields": "participants,messages.limit(6){id,message,from,created_time}", "limit": 30}, intentos=1)
    return j.get("data", [])


# ---------------------------------------------------------------------------
# FACEBOOK: comentarios y Messenger de la página
# (necesita en el token: pages_read_user_content, pages_manage_engagement y pages_messaging)
# ---------------------------------------------------------------------------
def fb_comentarios(video_id, token):
    j = llamar("GET", "%s/comments" % video_id, token, {"fields": "id,message,from{id,name},created_time", "filter": "toplevel", "limit": 100}, intentos=1)
    return j.get("data", [])


def fb_responder_privado(comment_id, texto, token):
    """Mensaje privado por Messenger a quien comentó (Facebook permite 1 por comentario, dentro de 7 días)."""
    c = cfg()["meta"]
    return llamar("POST", "%s/messages" % c["pagina_id"], token, json_body={"recipient": {"comment_id": comment_id}, "message": {"text": texto}}, intentos=1)


def fb_responder_publico(comment_id, texto, token):
    return llamar("POST", "%s/comments" % comment_id, token, {"message": texto}, intentos=1)


def fb_conversaciones(token):
    c = cfg()["meta"]
    j = llamar("GET", "%s/conversations" % c["pagina_id"], token,
               {"platform": "messenger", "fields": "participants,messages.limit(6){id,message,from,created_time}", "limit": 30}, intentos=1)
    return j.get("data", [])


def fb_responder_dm(psid, texto, token):
    c = cfg()["meta"]
    body = {"recipient": {"id": psid}, "message": {"text": texto}, "messaging_type": "RESPONSE"}
    return llamar("POST", "%s/messages" % c["pagina_id"], token, json_body=body, intentos=1)


def responder_dm(igsid, texto, token):
    c = cfg()["meta"]
    body = {"recipient": {"id": igsid}, "message": {"text": texto}, "messaging_type": "RESPONSE"}
    return llamar("POST", "%s/messages" % c["pagina_id"], token, json_body=body, intentos=1)
