# -*- coding: utf-8 -*-
"""Convierte las variantes del banco en escenas del motor estilo Sumate (motor/sumate.html)."""
import re

Y0, Y1 = 580, 1340   # zona libre entre el título y los subtítulos

PILARES = {
 "comisiones": ["money", "Importantes comisiones", "por cada afiliación"],
 "horario": ["clock", "Libertad horaria", "trabajás cuando quieras"],
 "oficina": ["cel", "Tu oficina móvil", "un portal en tu celular"],
 # clientes
 "prepaga": ["shield", "La mejor prepaga", "con tus aportes"],
 "sanatorios": ["hosp", "Los mejores sanatorios", "y clínicas"],
 "farmacia": ["gift", "Descuentos en farmacia", "en tus remedios"],
 "colegio": ["users", "Colegio Médico", "atención por sus profesionales"],
}


def _em(s):
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", s)


def _centrar(alturas, gap=46, y0=Y0, y1=Y1):
    total = sum(alturas) + gap * (len(alturas) - 1)
    y = y0 + max(0, (y1 - y0 - total) // 2)
    out = []
    for h in alturas:
        out.append(int(y)); y += h + gap
    return out


def construir(var, t0, d, cfg, publico, kick=None):
    T = lambda r: round(t0 + max(0.0, min(1.0, r)) * d, 2)
    tipo = var["tipo"]
    tit = {"t": var["titulo"], "at": T(0)} if var.get("titulo") else None
    if tit and var.get("sub"):
        tit["sub"] = var["sub"]
    els = []

    if tipo == "cv":
        sellos = [{"t": s, "at": T(0.12 + 0.35 * i / max(1, len(var["sellos"]) - 1))} for i, s in enumerate(var["sellos"])]
        rs = var.get("rsello", 0.7)
        els.append({"k": "cv", "y": 600, "at": T(0.02), "sellos": sellos, "dim": T(rs), "h": var.get("hoja")})
        els.append({"k": "sello", "t": var["sello"], "y": 690, "at": T(rs)})

    elif tipo == "lista":
        filas = var["filas"]
        for (icon, t, s, r), y in zip(filas, _centrar([118] * len(filas), 56)):
            els.append({"k": "fila", "icon": icon, "t": t, "s": s, "y": y, "at": T(r)})

    elif tipo == "pilares":
        # los tres pilares (comisiones, horario, oficina móvil) con distintos diseños
        orden = var.get("orden", ["comisiones", "horario", "oficina"])
        rs = var.get("r", [0.0, 0.33, 0.66])
        dis = var.get("diseno", "lista")
        P = [PILARES[k] for k in orden]
        if dis == "lista":
            for (icon, t, s), r, y in zip(P, rs, _centrar([118] * len(P), 64)):
                els.append({"k": "fila", "icon": icon, "t": t, "s": s, "y": y, "at": T(r)})
        elif dis == "trio":
            els.append({"k": "trio", "y": 720, "items": [{"icon": i, "t": "<br>".join(t.rsplit(" ", 1)), "s": s, "at": T(r)} for (i, t, s), r in zip(P, rs)]})
        elif dis == "movil":
            els.append({"k": "movil", "y": 640, "at": T(0.0),
                        "badges": [{"icon": i, "t": t, "s": s, "at": T(r)} for (i, t, s), r in zip(P, rs)]})
        elif dis == "grid":
            items = []
            for k, ((i, t, s), r) in enumerate(zip(P, rs)):
                items.append({"icon": i, "t": t, "s": s, "at": T(r), "x": 90 + (k % 2) * 460, "y": 640 + (k // 2) * 360, "w": 420, "h": 320})
            els.append({"k": "trio", "y": 640, "items": items})
        elif dis == "pills":
            ys = _centrar([96] * len(P), 50, 760)
            els.append({"k": "hero", "icon": "star", "y": 560, "at": T(0.0)})
            for (i, t, s), r, y in zip(P, rs, ys):
                els.append({"k": "pill", "t": t, "g": i == "money", "y": y, "at": T(r)})

    elif tipo == "pasos":
        n = len(var["pasos"])
        gap = 190
        y = Y0 + (Y1 - Y0 - gap * (n - 1) - 100) // 2
        els.append({"k": "pasos", "y": y, "gap": gap, "items": [{"t": t, "s": s, "at": T(r)} for t, s, r in var["pasos"]]})
        if var.get("pill"):
            els.append({"k": "pill", "t": var["pill"][0], "g": True, "y": y + gap * (n - 1) + 160, "at": T(var["pill"][1])})

    elif tipo == "cert":
        els.append({"k": "cert", "t": var.get("t", "Asesor de salud"), "s": var.get("s", "NexSal · Formación completa"), "y": 700, "at": T(0.05)})
        for i, p in enumerate(var.get("pills", [])):
            els.append({"k": "pill", "t": p[0], "g": len(p) < 3 or p[2] == "g", "y": 1150 + 120 * i, "at": T(p[1])})

    elif tipo == "red":
        nodos = []
        n = len(var["nodos"])
        for i, nd in enumerate(var["nodos"]):
            nombre, g = (nd + ["m"])[:2] if isinstance(nd, list) else (nd, None)
            nodos.append({"n": nombre, "g": g, "k": nombre, "at": T(0.1 + 0.75 * i / max(1, n - 1)),
                          "edad": "m" if nombre in ("Mamá", "Papá", "Tío", "Tía", "Abuela", "Abuelo") else None})
        els.append({"k": "red", "centro": var.get("centro", "nexsal"), "centro_txt": var.get("centro_txt"), "nodos": nodos, "at": T(0.02),
                    "cy": 950, "r": 330})

    elif tipo == "notif":
        els.append({"k": "notif", "t": var["t"], "s": var.get("s", ""), "chip": var.get("chip"), "y": 700, "at": T(0.03),
                    "chipat": T(var.get("rchip", 0.5)), "av": {"k": var.get("persona", "comp")}})

    elif tipo == "recibo":
        els.append({"k": "recibo", "filas": var["filas"], "marca": var.get("marca", len(var["filas"]) - 1), "mat": T(var.get("rmarca", 0.55)),
                    "y": 640, "at": T(0.03)})
        for i, p in enumerate(var.get("pills", [])):
            els.append({"k": "pill", "t": p[0], "g": len(p) < 3 or p[2] == "g", "y": 1120 + 120 * i, "at": T(p[1])})

    elif tipo == "monto":
        y = 640
        if var.get("notif"):
            n = var["notif"]
            els.append({"k": "notif", "t": n[0], "s": n[1], "chip": n[2] if len(n) > 2 else None, "y": 590, "at": T(0.0), "chipat": T(0.15)})
            y = 870
        if var.get("recibo"):
            els.append({"k": "recibo", "filas": var["recibo"], "y": y, "at": T(0.05)})
            y += 150 + 76 * len(var["recibo"])
        els.append({"k": "num", "v": var["valor"], "y": y + 10, "at": T(var.get("rnum", 0.6)), "pre": var.get("pre", "$")})
        if var.get("nota"):
            els.append({"k": "nota", "t": var["nota"], "y": y + 210, "at": T(var.get("rnum", 0.6) + 0.05)})

    elif tipo == "hero":
        alt = [220, 112 * (var["big"].count("<br>") + 1)] + [96] * len(var.get("pills", []))
        ys = _centrar(alt, 56)
        els.append({"k": "hero", "icon": var["icono"], "y": ys[0], "at": T(0.02)})
        els.append({"k": "big", "t": var["big"], "y": ys[1], "at": T(var.get("rbig", 0.12))})
        for p, y in zip(var.get("pills", []), ys[2:]):
            els.append({"k": "pill", "t": p[0], "g": len(p) < 3 or p[2] == "g", "y": y, "at": T(p[1])})

    elif tipo == "emoji":
        alt = [240, 112 * (var["big"].count("<br>") + 1)]
        ys = _centrar(alt, 60)
        els.append({"k": "emoji", "t": var["emoji"], "s": 240, "y": ys[0], "at": T(0.02)})
        els.append({"k": "big", "t": var["big"], "y": ys[1], "at": T(0.15)})

    elif tipo == "texto":
        tit = None
        els.append({"k": "big", "t": var["big"], "y": var.get("y", 740), "fs": var.get("fs", 116), "at": T(0.02)})
        for i, p in enumerate(var.get("pills", [])):
            els.append({"k": "pill", "t": p[0], "g": len(p) < 3 or p[2] == "g", "y": 1100 + 120 * i, "at": T(p[1])})

    elif tipo == "chat":
        els.append({"k": "chathd", "n": var["nombre"], "y": 560, "at": T(0)})
        y, hora = 720, 19 * 60 + 2
        for who, txt, r in var["msgs"]:
            at = T(r)
            h = "%02d:%02d" % (hora // 60, hora % 60); hora += 1
            b = {"k": "bub", "who": who, "t": txt, "y": y, "at": at, "hr": h}
            if who == "el":
                b["wr"] = round(max(t0, at - 0.8), 2)
            els.append(b)
            y += 140 + 58 * (len(txt) // 28)

    elif tipo == "cta":
        tit = None
        palabra = cfg["palabra_" + publico]
        if var.get("modo") == "compartir":
            els += [{"k": "hero", "icon": "send", "y": 600, "at": T(0.02)},
                    {"k": "big", "t": "Mandáselo<br>a <em>quien lo necesite</em>", "y": 880, "fs": 80, "at": T(0.1)},
                    {"k": "pill", "t": "💬 Comentá " + palabra, "g": True, "y": 1120, "at": T(0.5)}]
        else:
            els += [{"k": "kick", "t": cfg["cta_kicker_" + publico], "y": 620, "at": T(0.0)},
                    {"k": "big", "t": var.get("big") or cfg["cta_titulo_" + publico], "y": 680,
                     "fs": 92 if len(re.sub(r"<[^>]+>", "", var.get("big") or cfg["cta_titulo_" + publico])) <= 32 else 72, "at": T(0.08)},
                    {"k": "pill", "t": "🔗 " + cfg["web_corta_" + publico], "g": True, "y": 945, "at": T(0.3)},
                    {"k": "pill", "t": "💬 Comentá " + palabra, "y": 1095, "at": T(0.45)},
                    {"k": "chev", "y": 1240, "at": T(0.5)}]
        # la aclaración legal va abajo del todo, debajo de los subtítulos
        els.append({"k": "nota", "t": cfg.get("aclaracion_" + publico, ""), "y": 1640, "at": T(0.6)})

    else:
        raise ValueError("tipo de escena desconocido: " + tipo)

    sc = {"t": round(t0, 2), "els": els}
    if tit:
        sc["titulo"] = tit
    return [sc]


def subtitulos(texto, t0, d, voz_intervalos=None, cortes=None, pausas=None):
    """Parte el texto en renglones cortos y les asigna tiempo ('|' marca cortes manuales)."""
    texto = texto.strip()
    if "|" in texto:
        partes = [x.strip() for x in texto.split("|") if x.strip()]
    else:
        partes = [p.strip() for p in re.split(r"(?<=[,:;.?!])\s+", texto) if p.strip()]
        m = []
        for p in partes:
            if m and (len(m[-1]) < 14 or len(p) < 10) and len(m[-1]) + len(p) < 60:
                m[-1] += " " + p
            else:
                m.append(p)
        partes = m
    if cortes and len(cortes) == len(partes) - 1:
        fr = [0] + list(cortes) + [1]
    else:
        n = [len(x) for x in partes]; tot = sum(n); fr, acc = [0], 0
        for k in n:
            acc += k; fr.append(acc / tot)
    # si conocemos las pausas reales de la voz, cada renglón cambia justo en la pausa más cercana
    if pausas and len(fr) > 2:
        libres = sorted(pausas)
        for i in range(1, len(fr) - 1):
            cerca = [p for p in libres if abs(p - fr[i]) < 0.2 and fr[i - 1] + 0.05 < p < fr[i + 1] - 0.05]
            if cerca:
                fr[i] = min(cerca, key=lambda p: abs(p - fr[i]))
    return [[round(t0 + fr[i] * d, 2), round(t0 + fr[i + 1] * d, 2), _em(p)] for i, p in enumerate(partes)]
