# -*- coding: utf-8 -*-
"""
FOTOS DE ESCENA · imágenes hiperrealistas que acompañan lo que dice la voz (pedido del dueño, 16/12)
====================================================================================================
Cada frase del banco tiene su escena: "¿Sos el que organiza los asados?" → un hombre con pinta de asador en la parrilla;
"¿Te cansaste de tu obra social?" → una sala de espera llena; "los mejores sanatorios" → una clínica moderna.
En el reel, la foto va de fondo a pantalla completa y CAMBIA CADA ~3 SEGUNDOS (config.json → escenas.cada_seg),
con fundido y un movimiento lento de cámara. Vale igual para la voz de mujer y la de hombre.

· Las fotos son GENERADAS CON IA (Cloudflare Workers AI, cupo gratis diario): son personas inventadas, nunca reales.
· Se generan una sola vez y quedan guardadas en motor/img/escena/<grupo>/<n>.jpg: no se gasta cupo en cada reel.
· Las frases que dicen lo mismo comparten grupo (por ejemplo, todas las de "comentá ... y te mando el link").
· Cada tanda nueva te llega en un aviso (Issue) para revisar. Respondés:
      borrar asado-2 cel-1           → se borran y se hacen de nuevo en la próxima tanda
      rehacer asado-2: más joven     → se borra y la nueva se hace con tu indicación
      ok                             → cierra el aviso
Uso:
  python -m nx.fotos_escena generar [cantidad]   genera las que faltan (por defecto config.json → escenas.max_por_tanda)
  python -m nx.fotos_escena revisar              lee tus respuestas en los avisos de fotos
  python -m nx.fotos_escena estado               cuántas hay por grupo
Secretos: CLOUDFLARE_ACCOUNT_ID y CLOUDFLARE_API_TOKEN (cuenta de Cloudflare de NexSal, permiso Workers AI).
"""
import base64, json, os, random, re, sys, time
from io import BytesIO
import requests
from .comun import RAIZ, MOTOR, cfg, log, iso

CARPETA = os.path.join(MOTOR, "img", "escena")
INDICE = os.path.join(RAIZ, "datos", "fotos_escena.json")
ANCHO, ALTO = 1080, 1920

# Todo en POSITIVO (flux no entiende negaciones: lo que se nombra, aparece). Centrado, para que el recorte vertical no corte a nadie.
ESTILO = ("hyperrealistic photograph, candid lifestyle photo in Argentina, shot on a full-frame camera with a 35mm lens, natural "
          "light, shallow depth of field, realistic skin and textures, warm natural colors, everyday clothes, vertical portrait "
          "framing with the main subject in the center of the frame, plain unmarked walls and surfaces")

# grupo → escenas (cada una es una foto distinta). Personas inventadas, argentinas, variadas en edad y género.
GRUPOS = {
    # ---------- EMBAJADORES ----------
    "asado": [
        "a cheerful Argentine man in his forties with a short beard and an apron over a polo shirt, tending a charcoal parrilla "
        "full of sizzling beef ribs and chorizos in a backyard at sunset, smoke rising",
        "a smiling Argentine man holding grilling tongs next to a brick barbecue grill with steaks and sausages, friends laughing "
        "softly blurred behind him, warm evening light",
        "a group of Argentine friends and coworkers around a long wooden table at an outdoor asado, plates of grilled meat, bread "
        "and salad, everyone laughing, string lights overhead",
        "an Argentine man in his thirties proudly carrying a wooden board with freshly grilled meat toward a table of friends, "
        "golden hour in a garden",
    ],
    "consultado": [
        "a friendly Argentine man in his thirties showing his smartphone to two curious coworkers in an office break room, "
        "everyone leaning in to look",
        "a confident Argentine woman giving advice to a friend at a café table, both smiling and looking at a phone",
        "a man in a store aisle explaining the features of a product to a friend who listens attentively",
        "a young Argentine woman at her desk surrounded by colleagues asking her opinion, she smiles and explains",
    ],
    "influencia": [
        "a proud smiling Argentine man receiving a warm handshake and congratulations from colleagues in a bright modern office",
        "a happy Argentine woman holding her phone with a delighted expression, celebrating good news, warm light",
        "an Argentine man raising a glass in a toast while friends cheer for him at a backyard gathering",
        "a confident Argentine woman standing in front of a small group of friends who look at her with admiration, golden hour",
    ],
    "recibo": [
        "two Argentine factory coworkers in work uniforms chatting during a break, one holding a printed payslip",
        "an Argentine office worker at her desk calmly reviewing a printed payslip with an interested expression",
        "a group of Argentine coworkers chatting and laughing in a company cafeteria at lunch",
        "close-up of hands holding a printed salary receipt on a wooden table next to a mate gourd",
    ],
    "cobras": [
        "a smiling Argentine man looking at his smartphone with satisfaction while sitting on a sofa at home",
        "two Argentine friends shaking hands warmly across a café table, both smiling",
        "an Argentine woman checking her phone with a happy surprised expression in her kitchen",
        "an Argentine man showing his phone to a friend who nods in agreement on an outdoor patio",
    ],
    "tiempo-libre": [
        "a relaxed Argentine man sitting at a sidewalk café terrace with a coffee, typing on his smartphone, afternoon light",
        "an Argentine woman on a cozy living room sofa in the evening using her phone, warm lamp light",
        "an Argentine man on a park bench on a sunny weekend, smiling at his phone",
        "a young Argentine father at home in the evening using his phone while his child plays softly blurred in the background",
    ],
    "invitacion": [
        "a smiling Argentine man in his thirties looking at the camera and giving a thumbs up, warm blurred background",
        "a group of diverse Argentine friends smiling together at the camera at an outdoor gathering",
        "a confident Argentine woman smiling at the camera with her arms crossed, bright modern office behind her",
        "a friendly Argentine woman in her forties pointing at the camera with a big smile, sunny street behind her",
    ],
    "comentar": [
        "close-up of a man's hands typing a comment on a smartphone, warm cozy light",
        "a smiling Argentine woman texting on her phone at a café table",
        "close-up of a thumb tapping a phone screen, softly blurred living room behind",
        "a young Argentine man sitting on a bus typing on his phone and smiling",
    ],
    # ---------- ASESORES ----------
    "asesor": [
        "a professional Argentine woman health advisor in smart casual clothes smiling while talking with a family at their "
        "living room table",
        "a confident Argentine man with a laptop advising a young couple at a café, everyone smiling",
        "an Argentine woman advisor showing a tablet to an elderly couple in their warm home",
        "an Argentine man on a video call on his laptop in a bright home office with plants, smiling",
    ],
    "formacion": [
        "a young Argentine woman taking an online course on her laptop at a kitchen table, taking notes in a notebook",
        "a small group of adults in a bright training room listening to a friendly instructor",
        "an Argentine man in his forties watching a lesson on his laptop and taking notes under an evening lamp",
        "an Argentine woman with headphones studying on a tablet and smiling",
    ],
    "ciudad": [
        "a wide tree-lined avenue of an Argentine city at golden hour with people walking",
        "an Argentine man walking confidently down a busy city street with a backpack, morning light",
        "an Argentine woman with a phone in a city plaza with blooming jacaranda trees",
        "a sunny city street in northern Argentina with colonial style buildings and people walking",
    ],
    "celular": [
        "close-up of an Argentine woman's hands holding a smartphone at a café table",
        "an Argentine man smiling at his phone while relaxing on a sofa",
        "a young Argentine woman on the subway smiling at her phone",
        "an Argentine man resting in a hammock in a garden, smiling at his phone",
    ],
    "mismo-dia": [
        "an Argentine woman signing up on her laptop with a satisfied smile in the morning light",
        "an Argentine man shaking hands with a smiling client couple in their living room",
        "an Argentine woman studying on her phone with a cup of coffee in the morning",
        "an Argentine man leaving home in the morning with a confident smile and his phone in hand",
    ],
    "certificado": [
        "a young Argentine woman proudly holding a printed certificate in a bright room",
        "an Argentine man in his fifties learning on a laptop, focused and happy",
        "a smiling young Argentine man holding a diploma in front of a bookshelf",
        "an Argentine woman giving a thumbs up in front of her laptop at home",
    ],
    "tu-gente": [
        "an Argentine woman chatting with her neighbor over a garden fence, both smiling",
        "an Argentine man sharing mate with relatives at home while explaining something with his hands",
        "an Argentine woman chatting with family members at a lunch table",
        "an Argentine man talking with a coworker next to a coffee machine at work",
    ],
    "link": [
        "an Argentine woman smiling and pointing down toward her phone screen, bright background",
        "close-up of a smartphone in a hand with a softly blurred café behind",
        "an Argentine man tapping his phone with a satisfied smile, sunny window light",
        "a young Argentine woman holding her phone up and smiling, outdoor terrace",
    ],
    # ---------- PILARES (comisiones, horario, oficina móvil) ----------
    "libertad": [
        "an Argentine man working on his phone at a sunny café terrace, relaxed and smiling",
        "an Argentine woman with a laptop on a balcony at sunrise, cup of coffee beside her",
        "an Argentine woman picking up her child at the school gate at midday, both smiling",
        "an Argentine man answering his phone in a park with his dog beside him",
    ],
    "comisiones": [
        "a happy Argentine man looking at his phone with a surprised delighted expression at home",
        "an Argentine woman smiling while putting banknotes in her wallet at her kitchen table",
        "an Argentine man celebrating with a fist pump while looking at his laptop",
        "an Argentine couple smiling while planning a trip at their dining table with a laptop",
    ],
    "horario": [
        "an Argentine woman having a calm breakfast at home mid-morning, smiling, sunlight through the window",
        "an Argentine man jogging in a park in the morning",
        "an Argentine woman picking up her kids at school in the afternoon",
        "an Argentine man playing with his dog in a garden in the afternoon",
    ],
    "oficina-movil": [
        "an Argentine man working on his smartphone in the passenger seat of a car",
        "an Argentine woman working on her phone on a park bench",
        "close-up of a smartphone in hand on a train with the city passing by",
        "an Argentine woman working on her phone at a café window seat",
    ],
    # ---------- CLIENTES ----------
    "obra-social": [
        "a frustrated Argentine man waiting in a crowded public hospital waiting room",
        "a tired Argentine woman on hold on the phone at her kitchen table, annoyed",
        "a long line of people waiting at a public health office counter",
        "an annoyed Argentine man looking at a paper form at an office counter",
    ],
    "caro": [
        "a worried Argentine woman looking at a bill at her kitchen table with a calculator",
        "an Argentine man frowning at a payment on his phone",
        "an Argentine couple reviewing bills at their dining table, concerned",
        "close-up of hands with a calculator and printed bills on a table",
    ],
    "cambiala": [
        "an upset Argentine woman at a pharmacy counter",
        "a relieved smiling Argentine woman walking out of a bright modern clinic",
        "a happy Argentine family at the reception of a bright modern clinic",
        "an Argentine man reading a letter with a frustrated expression at home",
    ],
    "secreto": [
        "an Argentine man whispering a secret to a surprised friend",
        "an Argentine woman looking surprised while reading her phone",
        "an Argentine man raising an eyebrow with an intrigued smile",
        "two Argentine coworkers talking in confidence in an office hallway",
    ],
    "en-blanco": [
        "an Argentine office worker woman smiling at her desk",
        "an Argentine factory worker in uniform smiling at the camera",
        "an Argentine man reading his payslip with a pleased expression",
        "an Argentine store employee smiling behind a shop counter",
    ],
    "cobertura": [
        "a bright modern private clinic lobby with comfortable seating and plants",
        "a friendly doctor talking with a smiling patient in a bright consultation room",
        "a pharmacist handing a paper bag to a smiling customer at a modern pharmacy",
        "a smiling Argentine family walking through a bright modern hospital corridor",
    ],
    "desde-casa": [
        "an Argentine woman on her sofa with a laptop, smiling",
        "an Argentine man filling in an online form on his phone at home with a mate gourd beside him",
        "an Argentine couple at home looking at a laptop with pleased expressions",
        "an Argentine woman at her kitchen table with her phone and a cup of coffee, smiling",
    ],
    "companero": [
        "two Argentine coworkers at a desk, one complaining with animated gestures while the other smiles holding a phone",
        "an Argentine man laughing and showing his phone to a grumpy colleague",
        "an Argentine woman sending a message on her phone with a mischievous smile",
        "Argentine coworkers chatting in a break room",
    ],
    "sueldo": [
        "close-up of a printed payslip and coins on a wooden table",
        "an Argentine man looking at his salary deposit on his phone",
        "a hand flipping the month page of a wall calendar in a kitchen",
        "an Argentine woman counting money at her kitchen table",
    ],
    # ---------- SERIE "SUMATE" (s4) ----------
    "plataforma": [
        "an Argentine woman using a modern app on her phone in a bright living room",
        "a modern bright office with people working on laptops",
        "close-up of a tablet held in two hands in a bright room",
        "an Argentine man using a laptop at home with a satisfied smile",
    ],
    "experiencia": [
        "a disappointed young Argentine man reading something on his phone at a café",
        "a nervous young Argentine woman at a job interview in an office",
        "a confident young Argentine woman smiling at the camera",
        "an Argentine man in his fifties looking hopeful in the morning light",
    ],
    "cuanto": [
        "a curious Argentine man raising his eyebrows looking at the camera",
        "an Argentine woman with a curious smile leaning toward the camera",
        "an Argentine man rubbing his chin thoughtfully",
        "an Argentine woman looking at her phone with a curious expression",
    ],
}

FRASE_GRUPO = {
    "em-01": "asado", "em-02": "consultado", "em-03": "influencia", "em-04": "recibo", "em-05": "cobras",
    "em-06": "tiempo-libre", "em-07": "invitacion", "em-08": "comentar",
    "as-01": "asesor", "as-02": "formacion", "as-03": "ciudad", "as-04": "celular", "as-05": "mismo-dia",
    "as-06": "certificado", "as-07": "tu-gente", "as-08": "invitacion", "as-09": "link", "as-10": "comentar",
    "pi-01": "libertad", "pi-02": "libertad", "pi-03": "comisiones", "pi-04": "horario", "pi-05": "oficina-movil",
    "cl-01": "obra-social", "cl-02": "caro", "cl-03": "cambiala", "cl-04": "secreto", "cl-05": "en-blanco",
    "cl-06": "cobertura", "cl-07": "cobertura", "cl-08": "desde-casa", "cl-09": "comentar", "cl-10": "comentar",
    "cl-11": "companero", "cl-12": "sueldo",
    "s4-plataforma": "plataforma", "s4-experiencia": "experiencia", "s4-capacita": "formacion", "s4-tugente": "tu-gente",
    "s4-cuantoganas": "cuanto", "s4-pagounico": "comisiones", "s4-ejemplo": "en-blanco", "s4-creatucuenta": "mismo-dia",
}


def conf(c=None):
    c = c or cfg()
    E = dict({"activo": True, "cada_seg": 3.0, "por_grupo": 4, "max_por_tanda": 40,
              "modelo": "@cf/black-forest-labs/flux-1-schnell", "pasos": 4}, **(c.get("escenas") or {}))
    return E


# ----------------------------------------------------------------------------- índice
def indice():
    try:
        return json.load(open(INDICE, encoding="utf-8"))
    except Exception:
        return {"fotos": {}, "issue": None, "comentarios_vistos": []}


def guardar(ind):
    os.makedirs(os.path.dirname(INDICE), exist_ok=True)
    json.dump(ind, open(INDICE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def ruta(grupo, n):
    return os.path.join(CARPETA, grupo, "%d.jpg" % n)


def disponibles(grupo):
    """Fotos listas de un grupo (rutas relativas al motor, como las pide el HTML)."""
    d = os.path.join(CARPETA, grupo)
    if not os.path.isdir(d):
        return []
    return sorted("img/escena/%s/%s" % (grupo, f) for f in os.listdir(d) if f.endswith(".jpg"))


def grupo_de(frase):
    return FRASE_GRUPO.get(frase)


def faltantes(E=None):
    """(grupo, n) que faltan, primero los grupos de ganchos (lo que se ve en el primer segundo) y los que no tienen ninguna."""
    E = E or conf()
    ganchos = {"asado", "consultado", "obra-social", "caro", "cambiala", "secreto", "asesor", "formacion", "ciudad",
               "celular", "plataforma", "experiencia", "cuanto", "sueldo"}
    out = []
    for g in GRUPOS:
        for n in range(1, min(E["por_grupo"], len(GRUPOS[g])) + 1):
            if not os.path.exists(ruta(g, n)):
                out.append((len(disponibles(g)) > 0, g not in ganchos, n, g))
    return [(g, n) for _, _, n, g in sorted(out)]


# ----------------------------------------------------------------------------- Cloudflare
def activo():
    return bool(os.environ.get("CLOUDFLARE_ACCOUNT_ID") and os.environ.get("CLOUDFLARE_API_TOKEN"))


class SinCupo(Exception):
    pass


def _imagen(prompt, E):
    url = "https://api.cloudflare.com/client/v4/accounts/%s/ai/run/%s" % (os.environ["CLOUDFLARE_ACCOUNT_ID"].strip(), E["modelo"])
    r = requests.post(url, headers={"Authorization": "Bearer " + os.environ["CLOUDFLARE_API_TOKEN"].strip()},
                      json={"prompt": prompt, "steps": E["pasos"]}, timeout=180)
    # el cupo agotado se mira SOLO en las respuestas con error (una imagen buena en base64 puede contener cualquier texto)
    if r.status_code == 429:
        raise SinCupo(r.text[:200])
    if r.status_code >= 400:
        if "allocation" in r.text.lower() or '"code":4006' in r.text.replace(" ", ""):
            raise SinCupo(r.text[:200])
        raise RuntimeError("Cloudflare %s: %s" % (r.status_code, r.text[:200]))
    if r.headers.get("content-type", "").startswith("image/"):
        return r.content
    return base64.b64decode(r.json()["result"]["image"])


def _vertical(datos, destino):
    """La foto del modelo (cuadrada) → 1080×1920 centrada, con un toque de nitidez para que no quede blanda."""
    from PIL import Image, ImageFilter
    im = Image.open(BytesIO(datos)).convert("RGB")
    w, h = im.size
    objetivo = ANCHO / ALTO
    if w / h > objetivo:
        nw = int(h * objetivo); x = (w - nw) // 2
        im = im.crop((x, 0, x + nw, h))
    else:
        nh = int(w / objetivo); y = (h - nh) // 2
        im = im.crop((0, y, w, y + nh))
    im = im.resize((ANCHO, ALTO), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.6, percent=55, threshold=2))
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    im.save(destino, quality=86, optimize=False, progressive=True)


def generar(cantidad=None):
    E = conf()
    if not E["activo"]:
        log("Fotos de escena apagadas (config.json → escenas.activo)."); return []
    if not activo():
        log("Fotos de escena: faltan los secretos CLOUDFLARE_ACCOUNT_ID y CLOUDFLARE_API_TOKEN. No se genera nada.")
        return []
    cantidad = int(cantidad or E["max_por_tanda"])
    ind = indice()
    hechas = []
    for g, n in faltantes(E)[:cantidad]:
        clave = "%s-%d" % (g, n)
        nota = (ind["fotos"].get(clave) or {}).get("indicacion")
        prompt = GRUPOS[g][n - 1] + (". " + nota if nota else "") + ". " + ESTILO
        try:
            datos = _imagen(prompt, E)
        except SinCupo as e:
            log("Fotos de escena: se terminó el cupo gratis de hoy de Cloudflare (%s). Sigue en la próxima tanda." % str(e)[:80])
            break
        except Exception as e:
            log("Fotos de escena: %s no salió (%s)" % (clave, str(e)[:150]))
            continue
        _vertical(datos, ruta(g, n))
        ind["fotos"][clave] = {"grupo": g, "n": n, "creada": iso(), "modelo": E["modelo"], "indicacion": nota, "revisada": False}
        hechas.append(clave)
        log("🖼️  Foto de escena %s lista" % clave)
        time.sleep(0.5)
    guardar(ind)
    if hechas:
        avisar_nuevas(hechas, ind)
    log("Fotos de escena: %d nuevas · faltan %d" % (len(hechas), len(faltantes(E))))
    return hechas


# ----------------------------------------------------------------------------- revisión del dueño (Issue)
def _url_foto(clave):
    from . import github
    g, n = clave.rsplit("-", 1)
    return "https://github.com/%s/blob/main/motor/img/escena/%s/%s.jpg?raw=true" % (github.repo(), g, n)


def avisar_nuevas(claves, ind):
    from . import github
    if not github.activo():
        return
    filas = []
    for i in range(0, len(claves), 4):
        fila = claves[i:i + 4]
        filas.append("| " + " | ".join("![%s](%s)" % (k, _url_foto(k)) for k in fila) + " |")
        filas.append("| " + " | ".join("`%s`" % k for k in fila) + " |")
    cab = "| " + " | ".join([" "] * min(4, len(claves))) + " |\n|" + "---|" * min(4, len(claves))
    texto = ("**%d fotos de escena nuevas** (generadas con IA: personas inventadas). Ya se pueden usar en los reels.\n\n"
             "%s\n%s\n\nSi alguna no va, respondé:\n- `borrar asado-2 cel-1` → se borran y se hacen de nuevo\n"
             "- `rehacer asado-2: más joven, de remera` → se rehace con tu indicación\n- `ok` → cierra el aviso"
             % (len(claves), cab, "\n".join(filas)))
    abierto = ind.get("issue")
    try:
        if abierto:
            github.comentar(abierto, texto); return
    except Exception:
        pass
    try:
        github._req("POST", "/repos/%s/labels" % github.repo(), json={"name": "fotos", "color": "7cc8ff"})
    except Exception:
        pass
    i = github.crear_issue("🖼️ Fotos de escena para revisar", texto, ["fotos"], pie="respondé **borrar …**, **rehacer …: indicación** u **ok**")
    ind["issue"] = i.get("number"); guardar(ind)


def _borrar(clave, ind, indicacion=None):
    g, n = clave.rsplit("-", 1)
    p = ruta(g, int(n))
    if os.path.exists(p):
        os.remove(p)
    ind["fotos"][clave] = dict(ind["fotos"].get(clave) or {"grupo": g, "n": int(n)}, borrada=iso(),
                               indicacion=indicacion or (ind["fotos"].get(clave) or {}).get("indicacion"))


def leer_respuesta(texto, ind):
    """Devuelve lo que se hizo. Formato: 'borrar a-1 b-2' · 'rehacer a-1: indicación' (una por línea) · 'ok'."""
    hecho = []
    for linea in texto.splitlines():
        l = linea.strip().strip(">").strip()
        if not l or l.startswith("El ") and "escribió" in l:
            break   # lo que sigue es el mail citado
        m = re.match(r"(?i)rehacer\s+([a-z0-9-]+-\d+)\s*[:,-]\s*(.+)", l)
        if m and m.group(1) in ind["fotos"]:
            _borrar(m.group(1), ind, m.group(2).strip()[:200]); hecho.append("rehacer " + m.group(1)); continue
        m = re.match(r"(?i)(borrar|sacar|eliminar)\s+(.+)", l)
        if m:
            for k in re.findall(r"[a-z0-9-]+-\d+", m.group(2).lower()):
                if k in ind["fotos"]:
                    _borrar(k, ind); hecho.append("borrar " + k)
            continue
        if re.match(r"(?i)^(ok|listo|bien|aprobad[ao]s?)\b", l):
            hecho.append("ok")
    return hecho


def revisar():
    from . import github
    ind = indice()
    if not (github.activo() and ind.get("issue")):
        return
    vistos = set(ind.get("comentarios_vistos", []))
    duenio = github.repo().split("/")[0].lower()
    cambios = []
    for com in github.comentarios(ind["issue"]):
        if com["id"] in vistos or (com.get("user") or {}).get("login", "").lower() != duenio:
            continue
        vistos.add(com["id"])
        cambios += leer_respuesta(com.get("body") or "", ind)
    ind["comentarios_vistos"] = sorted(vistos)[-300:]
    if cambios:
        hechos = [c for c in cambios if c != "ok"]
        if hechos:
            github.comentar(ind["issue"], "✅ Anotado: %s. Las nuevas salen en la próxima tanda de fotos." % ", ".join(hechos))
        if "ok" in cambios and not hechos:
            github.cerrar(ind["issue"], ["fotos"]); ind["issue"] = None
    guardar(ind)


# ----------------------------------------------------------------------------- para el reel
def para_reel(frases, tiempos, c=None):
    """Lista [[t, foto], ...]: una foto nueva cada ~cada_seg segundos, siempre de la escena de la frase que se está diciendo.
    None si alguna frase no tiene fotos todavía (mejor un reel sin fotos que uno con huecos)."""
    E = conf(c)
    if not E["activo"]:
        return None
    pools = []
    for f in frases:
        g = grupo_de(f)
        fotos = disponibles(g) if g else []
        if not fotos:
            return None
        pools.append(fotos)
    usadas, cambios = set(), []
    for fotos, (t0, d) in zip(pools, tiempos):
        n = max(1, int(round(d / E["cada_seg"])))
        libres = [x for x in fotos if x not in usadas] or list(fotos)
        random.shuffle(libres)
        for k in range(n):
            foto = libres[k % len(libres)]
            if cambios and cambios[-1][1] == foto:
                continue
            usadas.add(foto)
            cambios.append([-1 if not cambios else round(t0 + k * d / n - (0.15 if k == 0 else 0), 2), foto])
    return cambios


def resumen():
    E = conf()
    return {g: len(disponibles(g)) for g in GRUPOS}, len(faltantes(E))


if __name__ == "__main__":
    acc = sys.argv[1] if len(sys.argv) > 1 else "estado"
    if acc == "generar":
        generar(sys.argv[2] if len(sys.argv) > 2 and sys.argv[2].strip() else None)
    elif acc == "revisar":
        revisar()
    else:
        por, falta = resumen()
        print(json.dumps(por, ensure_ascii=False, indent=1)); print("faltan:", falta)
