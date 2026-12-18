# -*- coding: utf-8 -*-
"""DIAGNÓSTICO · revisa que todo esté bien conectado. Se corre a mano desde GitHub → Actions → Diagnóstico."""
import os
from .comun import cfg, log
from . import meta, producir

def main():
    c = cfg()
    ok = True
    print("== Voces disponibles ==")
    for voz in producir.VOZ_CARPETAS:
        disp = sorted(producir.voces_disponibles(voz))
        print("Voz de %s: %d frases%s" % (voz, len(disp), (": " + ", ".join(disp)) if disp else " (todavía no grabada)"))
    for pub in ("vendedor", "cliente", "embajador"):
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
        # 18/12: los reels de prueba piden 200 seguidores y que la cuenta se pueda recomendar
        ig = meta.llamar("GET", c["meta"]["instagram_id"], tok, {"fields": "username,followers_count,follows_count,media_count"})
        print("Instagram @%s: %s seguidores · %s publicaciones" % (ig.get("username"), ig.get("followers_count"), ig.get("media_count")))
        if (ig.get("followers_count") or 0) < 200:
            print("  → Con menos de 200 seguidores Instagram no permite reels de prueba.")
        try:
            pg = meta.llamar("GET", c["meta"]["pagina_id"], tok, {"fields": "followers_count,fan_count"})
            print("Facebook: %s seguidores de la página" % (pg.get("followers_count") or pg.get("fan_count")))
        except Exception as e:
            print("Facebook seguidores: no disponible (%s)" % str(e)[:80])
    except Exception as e:
        ok = False
        print("ERROR:", e)
    print("\n== YouTube ==")
    from . import youtube
    if not c.get("youtube", {}).get("activo"):
        print("Desactivado en config.json (youtube.activo = false)")
    elif not youtube.activo():
        ok = False
        print("Faltan secrets:", ", ".join(k for k in youtube.SECRETS if not os.environ.get(k)))
    else:
        try:
            print("Canal: %s (%s)" % youtube.canal())
        except Exception as e:
            ok = False
            print("ERROR:", e)
    print("\n== Fotos de escena (Cloudflare) ==")
    from . import fotos_escena
    por, falta = fotos_escena.resumen()
    print("Secretos de Cloudflare:", "OK" if fotos_escena.activo() else "FALTAN (CLOUDFLARE_ACCOUNT_ID y CLOUDFLARE_API_TOKEN)")
    print("Fotos listas: %d · faltan %d · grupos sin ninguna: %s" % (sum(por.values()), falta,
          ", ".join(g for g, n in por.items() if not n) or "ninguno"))
    if fotos_escena.activo():
        try:
            fotos_escena._imagen("a small green plant on a wooden table, soft daylight", fotos_escena.conf(c))
            print("Cloudflare responde: OK")
        except fotos_escena.SinCupo:
            print("Cloudflare responde: OK (el cupo gratis de hoy ya se usó; se renueva a las 21:00)")
        except Exception as e:
            ok = False
            print("ERROR de Cloudflare:", str(e)[:200])
    print("\nRESULTADO:", "✅ Todo en orden" if ok else "❌ Hay que revisar lo de arriba")
    if not ok:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
