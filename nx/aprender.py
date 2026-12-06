# -*- coding: utf-8 -*-
"""
APRENDIZAJE · cómo decide el sistema qué hacer
==============================================
Cada decisión es un "brazo" con un historial de aciertos (muestreo de Thompson): al principio explora,
y a medida que hay datos elige más seguido lo que rinde, sin dejar de probar un poco lo demás.

LO QUE IMPORTA (aprende fuerte):   gancho (la primera frase) · estructura · duración · horario
VARIEDAD (aprende suave):          color · animación · fondo · diseño de cada frase

PUNTAJE DE CADA REEL: no es "más vistas = mejor". Se compara cada métrica con el historial (percentil 0 a 1) y se pondera:
  conversiones reales (registros/cotizaciones que vinieron del link de ese reel) .. 30 %
  pedidos de info (comentarios o mensajes con PREPAGA / SUMATE / EMBAJADOR) ....... 15 %
  compartidos (envíos por mensaje: la señal que más pesa en Instagram) ............ 15 %
  guardados ....................................................................... 10 %
  tiempo visto respecto de la duración ............................................ 10 %
  los que NO lo pasaron de largo en los primeros segundos (1 - tasa de salteo) .... 10 %
  alcance ......................................................................... 10 %
Si una métrica todavía no existe (por ejemplo, conversiones), su peso se reparte entre las demás.

SEÑAL TEMPRANA: a las 24 h se acredita el 40 % con datos provisorios, y a las 72 h el 60 % restante.
PRUEBAS DE GANCHO (A/B): dos reels idénticos salvo la primera frase, como trial reels (gente que no te sigue).
El ganador le suma un acierto completo a su gancho: es la forma más rápida y limpia de aprender qué frena el dedo.
"""
import random, math

FOCO = ("estructura", "gancho", "duracion", "hora", "voz")
PESOS = {"conversiones": 0.30, "clave": 0.15, "shares": 0.15, "saved": 0.10, "visto": 0.10, "no_salteo": 0.10, "reach": 0.10}


def _brazo(estado, grupo, clave):
    return estado["brazos"].setdefault(grupo, {}).setdefault(clave, {"ok": 0.0, "mal": 0.0, "usos": 0})


def muestra(estado, grupo, clave):
    b = _brazo(estado, grupo, clave)
    return random.betavariate(1 + b["ok"], 1 + b["mal"])


def elegir(estado, grupo, opciones, exploracion_minima=None):
    """Muestreo de Thompson. Los grupos de variedad exploran más (50 %), los de foco poco (10 %)."""
    opciones = list(opciones)
    if not opciones:
        return None
    if exploracion_minima is None:
        exploracion_minima = 0.10 if grupo in FOCO else 0.5
    if random.random() < exploracion_minima:
        return random.choice(opciones)
    return max(opciones, key=lambda o: muestra(estado, grupo, o))


def marcar_uso(estado, grupo, clave):
    _brazo(estado, grupo, clave)["usos"] += 1


def bucket_duracion(seg):
    return "corto" if seg < 13 else ("medio" if seg < 20 else "largo")


# ---------------------------------------------------------------------------
def senales(m, dur):
    """Convierte las métricas crudas de Instagram en señales comparables."""
    alc = max(1, m.get("reach") or 0)
    s = {
        "reach": math.log10(alc),
        "shares": (m.get("shares") or 0) / alc,
        "saved": (m.get("saved") or 0) / alc,
        "clave": (m.get("comentarios_clave") or 0) / alc,
        "visto": min(1.5, (m.get("ig_reels_avg_watch_time") or 0) / 1000.0 / max(1, dur)),
    }
    if m.get("reels_skip_rate") is not None:
        sk = m["reels_skip_rate"]
        s["no_salteo"] = 1 - (sk / 100 if sk > 1 else sk)
    if m.get("conversiones") is not None:
        s["conversiones"] = (m.get("conversiones") or 0) / alc
    return s


def _percentil(valor, historial):
    if not historial:
        return 0.5
    menores = sum(1 for h in historial if h < valor)
    iguales = sum(1 for h in historial if h == valor)
    return (menores + 0.5 * iguales) / len(historial)


def puntaje(estado, reel, etapa):
    """Puntaje 0-1 del reel = promedio ponderado de percentiles contra los últimos 60 reels medidos."""
    m = reel.get("metricas_" + etapa) or {}
    s = senales(m, reel.get("duracion", 15))
    otros = [r for r in estado["reels"].values() if r is not reel and r.get("metricas_" + etapa)]
    otros = sorted(otros, key=lambda r: r.get("publicado", ""))[-60:]
    hist = [senales(r["metricas_" + etapa], r.get("duracion", 15)) for r in otros]
    tot, peso = 0.0, 0.0
    for k, w in PESOS.items():
        if k not in s:
            continue
        h = [x[k] for x in hist if k in x]
        if k == "conversiones" and not any(h) and not s[k]:
            continue  # todavía no hay conversiones medidas en ningún reel: no cuenta
        tot += w * (_percentil(s[k], h) if len(h) >= 3 else 0.5)
        peso += w
    return round(tot / peso, 4) if peso else 0.5


def acreditar(estado, reel, etapa):
    """Suma aciertos fraccionarios a cada decisión usada en el reel (40 % a las 24 h, 60 % a las 72 h)."""
    p = puntaje(estado, reel, etapa)
    reel["puntaje_" + etapa] = p
    reel["puntaje"] = p
    w_total = {"24h": 0.4, "72h": 0.6}.get(etapa, 0)
    n_hist = sum(1 for r in estado["reels"].values() if r.get("metricas_" + etapa))
    if n_hist < 4:
        reel.setdefault("pendiente_acreditar", []).append(etapa)   # con menos de 4 reels no hay contra qué comparar
        return p
    for grupo, clave in reel.get("brazos", []):
        w = w_total * (1.0 if grupo in FOCO else 0.5)
        b = _brazo(estado, grupo, clave)
        b["ok"] += round(w * p, 4)
        b["mal"] += round(w * (1 - p), 4)
    reel.setdefault("acreditado", []).append(etapa)
    return p


def reacreditar_pendientes(estado):
    for r in estado["reels"].values():
        for etapa in list(r.get("pendiente_acreditar", [])):
            n_hist = sum(1 for x in estado["reels"].values() if x.get("metricas_" + etapa))
            if n_hist >= 4:
                r["pendiente_acreditar"].remove(etapa)
                acreditar(estado, r, etapa)


def resolver_ab(estado):
    """Compara los pares A/B de gancho cuando ambos tienen métricas de 24 h. El ganador suma 1, el perdedor 1 en contra."""
    pares = {}
    for r in estado["reels"].values():
        if r.get("par_ab") and r.get("metricas_24h") and r.get("estado") == "publicado":
            pares.setdefault(r["par_ab"], []).append(r)
    resultados = []
    for pid, rs in pares.items():
        if len(rs) != 2 or any(r.get("ab_resuelto") for r in rs):
            continue
        a, b = rs
        pa, pb = puntaje(estado, a, "24h"), puntaje(estado, b, "24h")
        if abs(pa - pb) < 0.03:
            ganador = None
        else:
            ganador, perdedor = (a, b) if pa > pb else (b, a)
            _brazo(estado, "gancho", ganador["frases"][0])["ok"] += 1
            _brazo(estado, "gancho", perdedor["frases"][0])["mal"] += 1
        for r in rs:
            r["ab_resuelto"] = True
        resultados.append((pid, a["frases"][0], pa, b["frases"][0], pb, ganador["frases"][0] if ganador else "empate"))
    return resultados
