# -*- coding: utf-8 -*-
"""
LOTE PARA SINCRONIZAR LABIOS (25/12)
====================================
Arma en avatares/lote/ un audio de voz sola (WAV) por guion, más avatares/lote/lote.json con:
  id, guion, publico, base (video del avatar en avatares/base/), voz, frases (texto + inicio/fin de cada una).

El cuaderno de Google Colab (avatares/NexSal_LatentSync.ipynb) baja este lote del repo, le pone los labios
de cada audio al video base con LatentSync (GPU gratis) y devuelve los videos. Esos videos van a
avatares/sincronizados/ con el mismo nombre (ID.mp4) y el sistema les agrega pregunta, subtítulos y tarjeta.

Uso:  python -m nx.avatar_lote
"""
import os, json, re, subprocess
from .comun import RAIZ, log
from .banco import BANCO
from .formato_foto import GUIONES
from .producir import ruta_voz, duracion

LOTE = os.path.join(RAIZ, "avatares", "lote")
INICIO, PAUSA, FINAL = 0.15, 0.16, 0.25

# qué avatar dice cada guion (la voz va con el avatar: mujer con la chica, hombre con el chico)
BASES_MUJER = ["laura-oficina", "laura-auto"]
BASE_HOMBRE = "hombre-gris"


def _base_y_voz(gid, publico, i):
    if publico == "embajador":
        return BASE_HOMBRE, "hombre"
    if publico == "cliente":
        return (BASE_HOMBRE, "hombre") if i % 2 == 0 else (BASES_MUJER[0], "mujer")
    return BASES_MUJER[i % 2], "mujer"


def texto(f):
    return re.sub(r"\s+", " ", BANCO[f]["texto"].replace("|", " ")).strip()


def armar_audio(frases, voz, destino):
    """Voz sola: las frases con pausas cortas. Devuelve [(t0, t1)] de cada frase y la duración total."""
    t, ins, flt, tiempos = INICIO, [], [], []
    for i, f in enumerate(frases):
        a = ruta_voz(f, voz)
        d = duracion(a)
        tiempos.append((round(t, 3), round(t + d, 3)))
        ins += ["-i", a]
        ms = int(t * 1000)
        flt.append("[%d:a]aresample=48000,aformat=channel_layouts=mono,adelay=%d|%d[a%d]" % (i, ms, ms, i))
        t += d + PAUSA
    total = t - PAUSA + FINAL
    mezcla = "".join("[a%d]" % i for i in range(len(frases)))
    flt.append("%samix=inputs=%d:normalize=0,apad,atrim=0:%.3f,loudnorm=I=-16:TP=-1.5[o]" % (mezcla, len(frases), total))
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", ";".join(flt), "-map", "[o]",
                    "-ar", "48000", "-ac", "1", destino], check=True)
    return tiempos, round(total, 3)


def main():
    os.makedirs(LOTE, exist_ok=True)
    items, cuenta = [], {}
    for gid, fr in GUIONES.items():
        if not gid.startswith("K-C-"):
            continue
        publico = BANCO[fr[0]]["publico"]
        i = cuenta.get(publico, 0); cuenta[publico] = i + 1
        base, voz = _base_y_voz(gid, publico, i)
        aid = "%s-%s" % (gid, base)
        wav = os.path.join(LOTE, aid + ".wav")
        tiempos, total = armar_audio(fr, voz, wav)
        items.append({"id": aid, "guion": gid, "publico": publico, "base": base, "voz": voz, "duracion": total,
                      "frases": [{"clave": f, "texto": texto(f), "texto_partes": BANCO[f]["texto"], "t0": a, "t1": b} for f, (a, b) in zip(fr, tiempos)]})
        log("Audio %s (%.1fs, %s)" % (aid, total, base))
    json.dump(items, open(os.path.join(LOTE, "lote.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log("Lote listo: %d audios en avatares/lote/" % len(items))


if __name__ == "__main__":
    main()
