# -*- coding: utf-8 -*-
"""
FORMATO "FOTO PROTAGONISTA" · reels de 8 a 12 segundos (18/12, el dueño pidió rehacerlos de raíz)
===================================================================================================
Por qué: con el formato anterior, las animaciones (avatares, tarjetas, sellos) tapaban las fotos y algunas paletas no se leían.
Ahora cada reel es:
  1. GANCHO (1.ª frase): arriba en letra grande, palabra por palabra, visible desde el primer cuadro.
  2. CUERPO (1 frase): subtítulos grandes abajo, la palabra que suena en amarillo.
  3. CIERRE (1 frase): tarjeta blanca con logo, la frase de cierre y el link.
  De fondo, todo el tiempo: la foto hiperrealista de lo que se dice, ENTERA, que cambia cada ~3 s (nx/fotos_escena.py).
· Un solo estilo de color (blanco con contorno negro, amarillo para resaltar): se lee sobre cualquier foto.
· Duración: entre 8 y 12 s (config.json → formato.duracion_min / duracion_max).
· El sistema aprende qué gancho, qué cuerpo y qué cierre rinden (Thompson, igual que antes) y no repite combinaciones recientes.
El motor es motor/foto.html.
"""
import itertools, os, random, re
from .banco import BANCO
from . import aprender, fotos_escena


def conf(c):
    return dict({"duracion_min": 8.0, "duracion_max": 12.0}, **(c.get("formato") or {}))


def _publicos_de(f):
    p = BANCO[f]["publico"]
    return ("cliente", "vendedor", "embajador") if p == "todos" else (p,)


def _sirve(f, publico):
    # los "pilares" (pi-*) son para asesores y embajadores; al cliente no le hablan de comisiones
    return publico in _publicos_de(f) and not (publico == "cliente" and f.startswith("pi-"))


def combinaciones(publico, voz, c, dur_de):
    """Todas las (gancho, cuerpo, cierre) del público que duran entre duracion_min y duracion_max con esa voz."""
    from .producir import voces_disponibles
    disp = voces_disponibles(voz)
    E = conf(c)
    V = c["video"]
    roles = {r: [f for f in BANCO if BANCO[f]["rol"] == r and _sirve(f, publico) and f in disp and fotos_escena.grupo_de(f)]
             for r in ("gancho", "cuerpo", "cierre")}
    out = []
    for g, cu, ci in itertools.product(roles["gancho"], roles["cuerpo"], roles["cierre"]):
        # la serie "s4" (sumate paso a paso) solo se mezcla consigo misma, si no el guion pierde el hilo
        if len({f.startswith("s4-") for f in (g, cu, ci)}) > 1 and cu.startswith("s4-"):
            continue
        d = V["inicio"] + sum(dur_de(f) for f in (g, cu, ci)) + 2 * V["pausa_entre_frases"] + V["final"]
        if E["duracion_min"] <= d <= E["duracion_max"]:
            out.append(((g, cu, ci), round(d, 2)))
    return out


def elegir(est, combos, recientes):
    """Elige sumando lo aprendido de cada pieza; nunca repite el gancho del reel anterior ni una combinación reciente."""
    usados = {tuple(r.get("frases", [])) for r in recientes}
    ultimo_gancho = recientes[-1]["frases"][0] if recientes and recientes[-1].get("frases") else None
    libres = [x for x in combos if x[0] not in usados and x[0][0] != ultimo_gancho] or combos
    if random.random() < 0.15:
        return random.choice(libres)
    return max(libres, key=lambda x: 0.5 * aprender.muestra(est, "gancho", x[0][0]) + 0.3 * aprender.muestra(est, "cuerpo", x[0][1])
               + 0.2 * aprender.muestra(est, "cierre", x[0][2]) + random.random() * 1e-6)


# ----------------------------------------------------------------------------- texto → palabras con su tiempo
def _partes(texto):
    texto = texto.strip()
    if "|" in texto:
        return [x.strip() for x in texto.split("|") if x.strip()]
    partes = [p.strip() for p in re.split(r"(?<=[,:;.?!])\s+", texto) if p.strip()]
    m = []
    for p in partes:
        if m and (len(m[-1]) < 14 or len(p) < 10) and len(m[-1]) + len(p) < 60:
            m[-1] += " " + p
        else:
            m.append(p)
    return m


def _palabras(texto):
    """'que *organiza los asados*?' → [('que', False), ('organiza', True), ('los', True), ('asados?', True)]"""
    out, em = [], False
    for tok in texto.split():
        a = tok.startswith("*") or (tok[:2] in ("¿*", "¡*"))
        if a:
            em = True
        limpio = tok.replace("*", "")
        out.append((limpio, em))
        if tok.rstrip("?!.,:;").endswith("*"):
            em = False
    return out


def palabras_con_tiempo(texto, t0, d, cortes=None, pausas=None):
    """Cada palabra con el momento en que la dice la voz (por renglón, ajustado a las pausas reales; dentro del renglón, por largo)."""
    from .escenas import subtitulos
    filas = subtitulos(texto, t0, d, cortes=cortes, pausas=pausas)   # [[ini, fin, html], ...] con el mismo corte que _partes
    partes = _partes(texto)
    if len(filas) != len(partes):
        filas = [[t0, t0 + d, None]]; partes = [" ".join(partes)]
    res = []
    for (a, b, _), p in zip(filas, partes):
        ws = _palabras(p)
        pesos = [len(w) + 2 for w, _ in ws]
        tot, acc = sum(pesos), 0
        fila = []
        for (w, em), k in zip(ws, pesos):
            fila.append([round(a + (b - a) * 0.92 * acc / tot, 2), w, em])
            acc += k
        res.append((a, b, fila))
    return res


_ATADAS = {"el", "la", "los", "las", "un", "una", "de", "del", "y", "e", "o", "que", "tu", "tus", "su", "sus", "en", "a", "al",
           "con", "por", "para", "se", "te", "lo", "mi", "es", "no", "sin", "muy"}


def _trozos(fila, a, b, max_pal=4, max_car=17):
    """Un renglón largo se parte en trozos cortos (que entren en un renglón) para que el subtítulo se lea de un vistazo.
    Un trozo nunca termina en una palabrita que va con la siguiente ("el", "de", "que"...): esa pasa al trozo siguiente."""
    out, cur = [], []
    for w in fila:
        if cur and (len(cur) >= max_pal or sum(len(x[1]) + 1 for x in cur) + len(w[1]) > max_car):
            pasa = []
            while len(cur) > 1 and cur[-1][1].lower().strip("¿¡,.") in _ATADAS:
                pasa.insert(0, cur.pop())
            out.append(cur); cur = pasa
        cur.append(w)
    if cur:
        if len(cur) == 1 and out and len(out[-1]) < max_pal + 1:
            out[-1] += cur
        else:
            out.append(cur)
    res = []
    for i, tr in enumerate(out):
        ini = tr[0][0] if i else a
        fin = out[i + 1][0][0] if i + 1 < len(out) else b
        res.append([round(ini - 0.05, 2), round(fin, 2), tr])
    return res


def armar_spec(rid, frases, tiempos, dur, publico, c, voz, fotos):
    from .producir import ruta_voz, pausas_internas
    pal = []
    for f, (t0, d) in zip(frases, tiempos):
        b = BANCO[f]
        mp3 = ruta_voz(f, voz)
        pz = pausas_internas(mp3) if os.path.exists(mp3) else None
        pal.append(palabras_con_tiempo(b["texto"], t0, d, b.get("cortes"), pz))
    # 1) gancho arriba: el primer renglón ya está en pantalla en el cuadro 0 (así nadie pasa de largo)
    titulo = []
    for i, (a, b, fila) in enumerate(pal[0]):
        for w in fila:
            titulo.append([-1 if i == 0 else w[0], w[1], w[2]])
    # 2) subtítulos abajo: solo el cuerpo (el gancho ya está arriba y el cierre va en su tarjeta)
    caps = []
    for frase in pal[1:-1]:
        for a, b, fila in frase:
            caps += _trozos(fila, a, b)
    for i in range(len(caps) - 1):           # sin huecos ni encimados entre trozos seguidos
        if caps[i + 1][0] - caps[i][1] < 0.25:
            caps[i][1] = caps[i + 1][0]
    # 3) cierre
    k0 = tiempos[-1][0] - 0.12
    palabras_cierre = [[w[0], w[1], w[2]] for _, _, fila in pal[-1] for w in fila]
    cierre = {"t": round(k0, 2), "palabras": palabras_cierre, "link": c.get("web_corta_" + publico, "nexsal.com.ar"),
              "aclaracion": c.get("aclaracion_" + publico, "")}
    return {"id": rid, "motor": "foto", "dur": dur, "fotos": fotos, "marca": c.get("marca_" + publico, ""),
            "titulo": {"palabras": titulo}, "caps": caps, "cierre": cierre}
