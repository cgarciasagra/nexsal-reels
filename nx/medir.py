# -*- coding: utf-8 -*-
"""
MEDIR · lee las métricas de cada reel y aprende
===============================================
- A las 24 h, 72 h y 7 días de publicado, pide a Instagram: alcance, vistas, compartidos, guardados,
  comentarios, tiempo promedio visto y tasa de salteo.
- A las 72 h calcula el puntaje y le cuenta al aprendizaje si le fue bien o mal.
- Cada 'dias_para_evaluar' días ajusta cuántos reels por día conviene publicar.
"""
import statistics, datetime
from .comun import cfg, leer_estado, guardar_estado, ahora, iso, desde_iso, log
from . import meta, aprender, github


def ajustar_frecuencia(c, est):
    f = est["frecuencia"]
    dias = c["frecuencia"]["dias_para_evaluar"]
    ult = f.get("ultimo_ajuste")
    if ult and (ahora() - desde_iso(ult)).days < dias:
        return
    medidos = [r for r in est["reels"].values() if r.get("metricas_72h") and r.get("publicado")]
    lim = ahora() - datetime.timedelta(days=dias)
    lim2 = lim - datetime.timedelta(days=dias)
    rec = [r["metricas_72h"].get("reach") or 0 for r in medidos if desde_iso(r["publicado"]) >= lim]
    ant = [r["metricas_72h"].get("reach") or 0 for r in medidos if lim2 <= desde_iso(r["publicado"]) < lim]
    actual = f.get("por_dia", c["frecuencia"]["inicial"])
    if len(rec) < 5:
        return
    if not ant:
        f["ultimo_ajuste"] = iso(); f["mediana_alcance"] = statistics.median(rec); return
    m_rec, m_ant = statistics.median(rec), statistics.median(ant)
    nuevo = actual
    if m_rec >= 0.85 * m_ant and actual < c["frecuencia"]["maximo"]:
        nuevo = actual + 1          # publicar más no bajó el alcance por reel: probamos uno más
    elif m_rec < 0.65 * m_ant and actual > c["frecuencia"]["minimo"]:
        nuevo = actual - 1          # el alcance por reel cayó fuerte: volvemos atrás
    f.update({"por_dia": nuevo, "ultimo_ajuste": iso(), "mediana_alcance": m_rec, "mediana_anterior": m_ant})
    if nuevo != actual:
        log("Frecuencia: %d → %d reels por día (alcance mediano %d vs %d)" % (actual, nuevo, m_rec, m_ant))


def rehacer_aprendizaje(est, pub, tok):
    """25/12 (una sola vez): el aprendizaje se hizo con métricas de Instagram que daban 0 en casi todos los reels,
    así que todo puntuaba igual. Se vuelven a medir todos los reels con Instagram + Facebook y se recalcula desde cero."""
    log("Rehaciendo el aprendizaje con métricas de Instagram + Facebook…")
    for grupo in est.get("brazos", {}).values():
        for b in grupo.values():
            b["ok"], b["mal"] = 0.0, 0.0
    for r in pub:
        for k in ("metricas_24h", "metricas_72h", "metricas_7d", "acreditado", "pendiente_acreditar", "puntaje", "puntaje_24h", "puntaje_72h"):
            r.pop(k, None)
    for r in sorted(pub, key=lambda x: x["publicado"]):
        h = (ahora() - desde_iso(r["publicado"])).total_seconds() / 3600
        if h < 24:
            continue
        try:
            m = meta.metricas_reel(r, tok)
        except Exception as e:
            log("No pude medir", r["id"], e); continue
        m["comentarios_clave"] = r.get("comentarios_clave", 0)
        if r.get("conversiones") is not None:
            m["conversiones"] = r["conversiones"]
        r["metricas_24h"] = m
        if h >= 72:
            r["metricas_72h"] = m
        if h >= 168:
            r["metricas_7d"] = m
    for r in sorted(pub, key=lambda x: x["publicado"]):
        for etapa in ("24h", "72h"):
            if r.get("metricas_" + etapa):
                aprender.acreditar(est, r, etapa)
    aprender.reacreditar_pendientes(est)
    est["aprendizaje_v2"] = iso()
    medidos = [r for r in pub if r.get("metricas_24h")]
    log("Aprendizaje rehecho con %d reels. Vistas totales (IG+FB): %d" % (len(medidos), sum(r["metricas_24h"].get("views") or 0 for r in medidos)))
    guardar_estado(est)


def main():
    c, est = cfg(), leer_estado()
    pub = [r for r in est["reels"].values() if r["estado"] == "publicado" and r.get("media_id")]
    if not pub:
        log("Todavía no hay reels publicados para medir."); return
    tok = meta.token_pagina()
    try:
        from . import conversiones
        conv = conversiones.por_reel(c)
    except Exception as e:
        conv = None
        log("Conversiones no disponibles todavía:", e)
    if not est.get("aprendizaje_v2"):
        rehacer_aprendizaje(est, pub, tok)
    for r in sorted(pub, key=lambda x: x["publicado"]):
        h = (ahora() - desde_iso(r["publicado"])).total_seconds() / 3600
        if conv is not None:
            r["conversiones"] = conv.get(r["id"], 0)
        for etapa, horas in (("24h", 24), ("72h", 72), ("7d", 168)):
            k = "metricas_" + etapa
            if h >= horas and k not in r:
                m = meta.metricas_reel(r, tok)          # 25/12: Instagram + Facebook
                m["comentarios_clave"] = r.get("comentarios_clave", 0)
                if conv is not None:
                    m["conversiones"] = r.get("conversiones", 0)
                r[k] = m
                log("Métricas %s de %s: %s" % (etapa, r["id"], m))
                if etapa in ("24h", "72h"):
                    p = aprender.acreditar(est, r, etapa)
                    log("Puntaje %s: %.2f (0 = el peor, 1 = el mejor del historial)" % (etapa, p))
    aprender.reacreditar_pendientes(est)
    for pid, g1, p1, g2, p2, gan in aprender.resolver_ab(est):
        log("A/B %s: %s (%.2f) vs %s (%.2f) → gana %s" % (pid, g1, p1, g2, p2, gan))
        est.setdefault("ab_historial", []).append({"par": pid, "a": g1, "pa": p1, "b": g2, "pb": p2, "gana": gan})
    ajustar_frecuencia(c, est)
    from . import panel
    fotos = panel.fotos_del_dia(est, tok)
    guardar_estado(est)
    resumen(est)
    panel.enviar(est, fotos, c)


def resumen(est):
    """Escribe datos/RESUMEN.md: lo que el sistema aprendió, en castellano."""
    lin = ["# Lo que aprendió el sistema", "", "_Actualizado: %s_" % ahora().strftime("%d/%m/%Y %H:%M"), ""]
    pub = [r for r in est["reels"].values() if r["estado"] == "publicado"]
    lin.append("**Reels publicados:** %d · **Reels por día ahora:** %s" % (len(pub), est["frecuencia"].get("por_dia", "-")))
    lin.append("")
    for grupo, titulo in (("gancho", "Ganchos (primera frase)"), ("estructura", "Estructuras"), ("duracion", "Duración"), ("hora", "Horarios"), ("voz", "Voz"),
                          ("tema", "Colores"), ("anim", "Animaciones")):
        b = est["brazos"].get(grupo, {})
        if not b:
            continue
        lin += ["## " + titulo, "", "| Opción | Usos | Bien | Mal | Tasa |", "|---|---|---|---|---|"]
        for k, v in sorted(b.items(), key=lambda kv: -(kv[1]["ok"] + 1) / (kv[1]["ok"] + kv[1]["mal"] + 2)):
            lin.append("| %s | %d | %.1f | %.1f | %.0f%% |" % (k, v["usos"], v["ok"], v["mal"], 100 * (v["ok"] + 1) / (v["ok"] + v["mal"] + 2)))
        lin.append("")
    ab = est.get("ab_historial", [])[-10:]
    if ab:
        lin += ["## Pruebas A/B de ganchos (últimas)", ""] + ["- %s vs %s → **%s**" % (x["a"], x["b"], x["gana"]) for x in ab] + [""]
    mejores = sorted([r for r in pub if r.get("puntaje") is not None], key=lambda r: -r["puntaje"])[:5]
    if mejores:
        lin += ["## Los 5 mejores reels", ""]
        for r in mejores:
            m = r.get("metricas_72h", {})
            lin.append("- %s · %s · alcance %s · compartidos %s · guardados %s · conversiones %s · [ver](%s)" % (
                r["id"], r["estructura"], m.get("reach"), m.get("shares"), m.get("saved"), r.get("conversiones", "-"), r.get("permalink")))
    from .comun import RAIZ
    import os
    open(os.path.join(RAIZ, "datos", "RESUMEN.md"), "w", encoding="utf-8").write("\n".join(lin) + "\n")


if __name__ == "__main__":
    main()
