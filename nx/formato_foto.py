# -*- coding: utf-8 -*-
"""
FORMATO "FOTO PROTAGONISTA" · reels cortos (10 a 17 s) (18/12, el dueño pidió rehacerlos de raíz)
===================================================================================================
Por qué: con el formato anterior, las animaciones (avatares, tarjetas, sellos) tapaban las fotos y algunas paletas no se leían.
Ahora cada reel es:
  1. GANCHO (1.ª frase): arriba en letra grande, palabra por palabra, visible desde el primer cuadro.
  2. CUERPO (1 o 2 frases): subtítulos grandes abajo, la palabra que suena en amarillo.
  3. CIERRE (1 frase): tarjeta blanca con logo, la frase de cierre y el link.
  De fondo, todo el tiempo: la foto hiperrealista de lo que se dice, ENTERA, que cambia cada ~3 s (nx/fotos_escena.py).
· Un solo estilo de color (blanco con contorno negro, amarillo para resaltar): se lee sobre cualquier foto.
· 19/12: solo salen los GUIONES revisados a mano (abajo): cada uno dice de qué se trata, qué hacer y qué ganás.
  Por eso duran 10 a 17 s: un reel de 9 s que no se entiende no sirve.
· El sistema aprende qué guion y qué gancho rinden (Thompson, igual que antes) y no repite combinaciones recientes.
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


# ----------------------------------------------------------------------------- guiones revisados a mano
# 19/12 (el dueño): "dice recomendá, pero no dice recomendá qué". Armar gancho+cuerpo+cierre al azar daba guiones
# que no se entendían ("¿Sos el que organiza los asados? → Recomendás y vos cobrás" sin decir QUÉ se recomienda).
# Ahora solo salen estos guiones, leídos uno por uno. Regla: quien lo ve una sola vez tiene que saber
#   1) de qué se trata (pasarse a la mejor prepaga / venderla), 2) qué tiene que hacer y 3) qué gana.
# Ninguno pide "comentá X" ni "mandale este video" (Meta lo castiga como pedido de interacción).
# NexSal es un broker, no una prepaga: se habla de "la mejor prepaga" y de cuánto ganás, no de la marca.
# Los que usan frases del BLOQUE 4 (em-09, em-10, em-11, cl-13, as-11) salen recién cuando esas voces estén grabadas.
GUIONES = {
    # EMBAJADORES
    "E-asado-recibo": ["em-01", "em-04", "em-05", "em-07"],      # organiza asados · sus compañeros pueden pasarse a una prepaga con sus aportes · recomendás, se afilian, cobrás
    "E-consulta-recibo": ["em-02", "em-04", "em-05", "em-07"],
    "E-asado-comision": ["em-01", "em-04", "pi-03", "em-07"],    # … · comisiones importantes por cada afiliación
    "E-consulta-tiempo": ["em-02", "em-06", "pi-03", "em-07"],   # vendé prepagas en tu tiempo libre · comisiones por cada afiliación
    "E-asado-tiempo": ["em-01", "em-06", "pi-03", "em-07"],
    "E-asado-nexsal": ["em-01", "em-09", "em-10", "em-07"],      # BLOQUE 4: recomendá la mejor prepaga a tus compañeros · por cada compañero que se afilia, cobrás
    "E-consulta-nexsal": ["em-02", "em-09", "em-11", "em-07"],     # BLOQUE 4: cuantos más compañeros se afilian, más ganás
    "E-asado-ganas": ["em-01", "em-09", "em-11", "em-07"],
    # CLIENTES
    "C-cansado-nexsal": ["cl-01", "cl-06", "cl-09"],            # cansado de tu obra social · cotizá en NexSal: la mejor prepaga…
    "C-caro-nexsal": ["cl-02", "cl-07", "cl-09"],
    "C-cubre-nexsal": ["cl-03", "cl-07", "cl-09"],
    "C-cansado-aportes": ["cl-01", "cl-05", "cl-08", "cl-09"],  # aportes cubren tu plan · cotizás gratis y te afiliás desde casa
    "C-caro-aportes": ["cl-02", "cl-05", "cl-08", "cl-09"],
    "C-secreto-sueldo": ["cl-04", "cl-12", "cl-05", "cl-09"],   # esto tu obra social no te cuenta · parte de tu sueldo va a tu obra social · tus aportes cubren
    "C-cansado-bloque4": ["cl-01", "cl-13", "cl-08", "cl-09"],  # BLOQUE 4: con tus aportes podés pasarte a la mejor prepaga
    "C-caro-bloque4": ["cl-02", "cl-13", "cl-08", "cl-09"],
    # ASESORES / VENDEDORES
    "V-celular-mismodia": ["as-04", "as-05", "pi-03", "as-09"],  # ¿vender prepagas desde el celular? · te registrás y salís vendiendo · comisiones
    "V-ciudad-certif": ["as-03", "as-06", "pi-02", "as-09"],
    "V-asesor-certif": ["as-01", "as-06", "pi-03", "as-09"],
    "V-plataforma": ["s4-plataforma", "s4-capacita", "s4-creatucuenta"],
    "V-experiencia": ["s4-experiencia", "as-02", "pi-03", "as-09"],   # ¿te piden experiencia? nosotros no · te formamos gratis como asesor de salud
    "V-formamos-gente": ["as-02", "as-07", "pi-03", "as-09"],
    "V-celular-cuanto": ["as-04", "s4-cuantoganas", "s4-pagounico", "as-09"],
    "V-celular-ejemplo": ["as-04", "s4-cuantoganas", "s4-ejemplo", "as-09"],
    "V-asesor-gente": ["as-01", "as-07", "pi-02", "as-09"],
    "V-celular-bloque4": ["as-04", "as-11", "as-05", "as-09"],   # BLOQUE 4: vendés la mejor prepaga y cobrás por cada afiliación
    # 20/12 (dueño): REELS CORTOS · pregunta-dolor + "En NexSal…" + web. Cuando sus voces están grabadas, salen SOLO estos.
    'K-busca-celular': ['k-v01', 'k-vr1', 'k-vc'],
    'K-busca-gratis': ['k-v01', 'k-vr2', 'k-vc'],
    'K-extra-celular': ['k-v02', 'k-vr1', 'k-vc'],
    'K-extra-horarios': ['k-v02', 'k-vr5', 'k-vc'],
    'K-experiencia': ['k-v03', 'k-vr3', 'k-vc'],
    'K-edad': ['k-v04', 'k-vr4', 'k-vc'],
    'K-sueldo-celular': ['k-v05', 'k-vr1', 'k-vc'],
    'K-sueldo-gratis': ['k-v05', 'k-vr2', 'k-vc'],
    'K-sintrabajo-gratis': ['k-v06', 'k-vr2', 'k-vc'],
    'K-sintrabajo-experiencia': ['k-v06', 'k-vr3', 'k-vc'],
    'K-casa-celular': ['k-v07', 'k-vr1', 'k-vc'],
    'K-cincuenta': ['k-v08', 'k-vr4', 'k-vc'],
    'K-horarios': ['k-v09', 'k-vr5', 'k-vc'],
    'K-cansado-horario': ['k-v10', 'k-vr5', 'k-vc'],
    'K-E-sindejar': ['k-e01', 'k-er1', 'k-ec'],
    'K-E-quejan': ['k-e02', 'k-er1', 'k-ec'],
    'K-E-consejo': ['k-e03', 'k-er1', 'k-ec'],
    'K-C-aumento-cotiza': ['k-c01', 'k-cr2', 'k-cc'],
    'K-C-aumento-aportes': ['k-c01', 'k-cr1', 'k-cc'],
    'K-C-nolausas': ['k-c02', 'k-cr1', 'k-cc'],
    'K-C-turno': ['k-c03', 'k-cr2', 'k-cc'],
    'K-C-blanco': ['k-c04', 'k-cr1', 'k-cc'],
}
DURACION_TOPE = 17.5   # un guion que se entiende vale más que uno corto: el tope duro es este


def publico_de_guion(frases):
    for f in frases:
        p = BANCO[f]["publico"]
        if p != "todos":
            return p


def combinaciones(publico, voz, c, dur_de):
    """Los guiones revisados del público que tienen todas sus voces (en esa voz) y sus fotos. → [(frases, duración, id)]"""
    from .producir import voces_disponibles
    disp = voces_disponibles(voz)
    V = c["video"]
    out = []
    for gid, fr in GUIONES.items():
        if publico_de_guion(fr) != publico or not all(f in BANCO and f in disp and fotos_escena.grupo_de(f) for f in fr):
            continue
        d = V["inicio"] + sum(dur_de(f) for f in fr) + (len(fr) - 1) * V["pausa_entre_frases"] + V["final"]
        if d <= DURACION_TOPE:
            out.append((tuple(fr), round(d, 2), gid))
    cortos = [x for x in out if x[2].startswith("K-")]
    return cortos or out      # 20/12: si ya están grabados los cortos de este público, solo salen esos


def id_guion(frases):
    return next((g for g, fr in GUIONES.items() if list(fr) == list(frases)), "+".join(frases))


def elegir(est, combos, recientes):
    """Elige por lo aprendido de cada guion y de su gancho; nunca repite el gancho del reel anterior ni un guion reciente."""
    usados = {tuple(r.get("frases", [])) for r in recientes}
    ultimo_gancho = recientes[-1]["frases"][0] if recientes and recientes[-1].get("frases") else None
    libres = [x for x in combos if x[0] not in usados and x[0][0] != ultimo_gancho] or combos
    if random.random() < 0.15:
        return random.choice(libres)
    return max(libres, key=lambda x: 0.45 * aprender.muestra(est, "guion", x[2]) + 0.4 * aprender.muestra(est, "gancho", x[0][0])
               + 0.15 * aprender.muestra(est, "cierre", x[0][-1]) + random.random() * 1e-6)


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
        if cur and cur[-1][1].endswith((",", ":", ";")):      # una coma corta el subtítulo ahí: se lee como se dice
            out.append(cur); cur = []
        elif cur and (len(cur) >= max_pal or sum(len(x[1]) + 1 for x in cur) + len(w[1]) > max_car):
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


def armar_spec(rid, frases, tiempos, dur, publico, c, voz, fotos, gancho_entero=False):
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
            titulo.append([-1 if (i == 0 or gancho_entero) else w[0], w[1], w[2]])   # Instagram: el gancho entero desde el cuadro 0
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
              "aclaracion": " · ".join(x for x in [c.get("aviso_ia_video", ""), c.get("aclaracion_" + publico, "")] if x)}
    return {"id": rid, "motor": "foto", "dur": dur, "fotos": fotos, "marca": c.get("marca_" + publico, ""),
            "titulo": {"palabras": titulo}, "caps": caps, "cierre": cierre}
