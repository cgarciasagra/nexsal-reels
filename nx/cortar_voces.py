# -*- coding: utf-8 -*-
"""
CORTAR VOCES · de una grabación larga a una frase por archivo
=============================================================
Grabás cada bloque del guion de una sola vez en ElevenLabs (con las pausas <break time="1.5s" /> ya puestas)
y subís el mp3 a la carpeta voces/entrada/ con el nombre del bloque:
    bloque-clientes.mp3 · bloque-embajadores.mp3 · bloque-asesores.mp3
El sistema detecta las pausas largas, corta cada frase, le pone su nombre (cl-01.mp3, cl-02.mp3...)
y la deja en voces/. Si la cantidad de frases no coincide, avisa y no pisa nada.
Uso: python -m nx.cortar_voces

Voz de HOMBRE: mismo guion, pero el nombre del archivo tiene que incluir "hombre", por ejemplo
bloque-clientes-hombre.mp3 · bloque-embajadores-hombre.mp3 · bloque-asesores-hombre.mp3  → quedan en voces/hombre/.
"""
import os, re, glob, subprocess, shutil
from .comun import VOCES, log
from .banco import BANCO

def _de(prefijos, bloque=None):
    return [k for k in BANCO if k.startswith(prefijos) and BANCO[k].get("bloque") == bloque]


BLOQUES = {
    "nuevas": [k for k in BANCO if BANCO[k].get("bloque") == "nuevas"],   # BLOQUE 4 (19/12): bloque-nuevas.mp3
    "cortos": [k for k in BANCO if BANCO[k].get("bloque") == "cortos"],   # BLOQUE 5 (20/12): bloque-cortos.mp3
    "respuestas": [k for k in BANCO if BANCO[k].get("bloque") == "respuestas"],   # BLOQUE 6 (21/12): bloque-respuestas.mp3
    "clientes": _de("cl-"),
    "embajadores": _de("em-"),
    "asesores": _de("as-") + _de("pi-"),
}


def _dur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                                capture_output=True, text=True).stdout.strip())


def tramos_de_voz(archivo, min_pausa, umbral=-38):
    r = subprocess.run(["ffmpeg", "-i", archivo, "-af", "silencedetect=n=%sdB:d=%s" % (umbral, min_pausa), "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    ini = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", r)]
    fin = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", r)]
    total = _dur(archivo)
    # tramos con voz = lo que queda entre silencios
    cortes, t = [], 0.0
    pares = list(zip(ini, fin + [total] * (len(ini) - len(fin))))
    for a, b in pares:
        if a - t > 0.25:
            cortes.append((t, a))
        t = b
    if total - t > 0.25:
        cortes.append((t, total))
    return cortes


def _silencios(archivo, umbral=-50, minimo=0.12):
    r = subprocess.run(["ffmpeg", "-i", archivo, "-af", "silencedetect=n=%sdB:d=%s" % (umbral, minimo), "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    ini = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", r)]
    fin = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", r)]
    return list(zip(ini, fin))


def alinear(archivo, nombres):
    """Cuando ElevenLabs no respeta las pausas largas: elige, entre todos los silencios cortos, los cortes que mejor
    coinciden con el largo esperado de cada frase (programación dinámica)."""
    import math
    total = _dur(archivo)
    sil = [(a, b) for a, b in _silencios(archivo) if a > 0.3 and b < total - 0.05]
    lim = [0.0] + [(a + b) / 2 for a, b in sil] + [total]
    gap = [0.0] + [b - a for a, b in sil] + [0.0]
    chars = [len(re.sub(r"[*|]", "", BANCO[n].get("voz") or BANCO[n]["texto"])) + 6 for n in nombres]
    habla = total - sum(b - a for a, b in sil)
    esp = [c * habla / sum(chars) for c in chars]
    N, M = len(nombres), len(lim)
    INF = float("inf")
    dp = [[INF] * M for _ in range(N + 1)]
    pr = [[-1] * M for _ in range(N + 1)]
    dp[0][0] = 0.0
    for k in range(1, N + 1):
        for j in range(1, M):
            if k == N and j != M - 1:
                continue
            for i in range(j):
                if dp[k - 1][i] == INF:
                    continue
                d = lim[j] - lim[i]
                c = dp[k - 1][i] + math.log(max(0.05, d) / esp[k - 1]) ** 2 - (0.8 * gap[j] if j < M - 1 else 0)
                if c < dp[k][j]:
                    dp[k][j], pr[k][j] = c, i
    if dp[N][M - 1] == INF:
        return None
    cortes, j = [], M - 1
    for k in range(N, 0, -1):
        i = pr[k][j]; cortes.append((lim[i], lim[j])); j = i
    cortes.reverse()
    # cortar en la mitad de cada silencio: así no se muerde ninguna palabra (ni de esta frase ni de la vecina)
    return cortes


def cortar_bloque(archivo, nombres, carpeta=VOCES):
    for pausa in (1.2, 1.0, 0.9, 0.8, 0.7, 0.6, 1.5):
        for umbral in (-38, -42, -34):
            tr = tramos_de_voz(archivo, pausa, umbral)
            if len(tr) == len(nombres):
                break
        if len(tr) == len(nombres):
            break
    pad = (0.12, 0.15)
    if len(tr) != len(nombres):
        al = alinear(archivo, nombres)
        if al:
            log("  (pausas cortas: corté alineando por el largo de cada frase)")
            tr, pad = al, (0.0, 0.0)
    if len(tr) != len(nombres):
        return "En %s encontré %d frases y el guion tiene %d. Revisá que cada frase tenga su pausa larga y no haya frases repetidas o salteadas." % (
            os.path.basename(archivo), len(tr), len(nombres))
    total = _dur(archivo)
    for (a, b), n in zip(tr, nombres):
        a, b = max(0, a - pad[0]), min(total, b + pad[1])
        os.makedirs(carpeta, exist_ok=True)
        dest = os.path.join(carpeta, n + ".mp3")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "%.3f" % a, "-t", "%.3f" % (b - a), "-i", archivo,
                        "-af", "afade=t=in:d=0.02,afade=t=out:st=%.3f:d=0.05" % max(0, b - a - 0.05),
                        "-ac", "1", "-ar", "44100", "-c:a", "libmp3lame", "-b:a", "160k", dest], check=True)
        esperado = len(re.sub(r"[*|]", "", BANCO[n]["texto"])) / 15.0
        nota = "  ⚠ revisar (dura %.1fs, se esperaba ~%.1fs)" % (b - a, esperado) if not (0.5 * esperado < b - a < 2.0 * esperado) else ""
        log("  %s.mp3  %.1fs%s" % (n, b - a, nota))
    return None


def main():
    entrada = os.path.join(VOCES, "entrada")
    os.makedirs(entrada, exist_ok=True)
    errores, hechos = [], []
    # las grabaciones largas se pueden dejar en voces/entrada/ o directamente en voces/ (con nombre "bloque-…")
    archivos = sorted(glob.glob(os.path.join(entrada, "*.mp3")) + glob.glob(os.path.join(VOCES, "bloque-*.mp3")))
    for f in archivos:
        nombre = os.path.basename(f).lower()
        bloque = next((b for b in BLOQUES if b in nombre), None)
        if not bloque:
            errores.append("No sé a qué bloque corresponde %s (el nombre tiene que incluir clientes, embajadores, asesores, nuevas, cortos o respuestas)." % nombre); continue
        # voz de hombre: el nombre del archivo incluye "hombre" o "masculin" → voces/hombre/
        carpeta = os.path.join(VOCES, "hombre") if ("hombre" in nombre or "masculin" in nombre) else VOCES
        log("Cortando", nombre, "(voz de hombre)" if carpeta != VOCES else "")
        err = cortar_bloque(f, BLOQUES[bloque], carpeta)
        if err:
            errores.append(err)
        else:
            hechos.append(nombre)
            os.makedirs(os.path.join(entrada, "procesados"), exist_ok=True)
            shutil.move(f, os.path.join(entrada, "procesados", os.path.basename(f)))
    if hechos:
        log("Listo:", ", ".join(hechos))
    for e in errores:
        log("PROBLEMA:", e)
    if errores:
        try:
            from . import github
            github.avisar("⚠️ No pude cortar una grabación de voces", "\n\n".join(errores))
        except Exception:
            pass
        raise SystemExit(1)


if __name__ == "__main__":
    main()
