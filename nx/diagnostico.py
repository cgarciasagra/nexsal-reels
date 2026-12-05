# -*- coding: utf-8 -*-
"""DIAGNÓSTICO · revisa que todo esté bien conectado. Se corre a mano desde GitHub → Actions → Diagnóstico."""
import os
from .comun import cfg, log
from . import meta, producir

def main():
    c = cfg()
    ok = True
    print("== Voces disponibles ==")
    disp = sorted(producir.voces_disponibles())
    print(len(disp), "frases:", ", ".join(disp))
    for pub in ("vendedor", "cliente"):
        e = producir.estructuras_disponibles(pub)
        print("Estructuras para %s: %s" % (pub, ", ".join(e) or "ninguna (faltan voces)"))
    print("\n== Secrets ==")
    for s in ("META_APP_SECRET", "META_USER_TOKEN"):
        print(s, "OK" if os.environ.get(s) else "FALTA")
    print("\n== Meta ==")
    try:
        tok = meta.token_pagina()
        p = meta.llamar("GET", c["meta"]["pagina_id"], tok, {"fields": "name,instagram_business_account{username}"})
        print("Página:", p.get("name"), "· Instagram:", p.get("instagram_business_account", {}).get("username"))
        print("Límite de publicación:", meta.limite_publicacion(tok))
    except Exception as e:
        ok = False
        print("ERROR:", e)
    print("\nRESULTADO:", "✅ Todo en orden" if ok else "❌ Hay que revisar lo de arriba")
    if not ok:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
