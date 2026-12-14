# -*- coding: utf-8 -*-
"""
Saca el YT_REFRESH_TOKEN una sola vez, EN TU COMPUTADORA (no en GitHub).
Uso (desde la carpeta sistema):  python -m nx.youtube_token TU_CLIENT_ID TU_CLIENT_SECRET
Se abre el navegador: elegí la cuenta y, cuando pregunte el canal, elegí **Nexsal (@Nexsal-ar)**. Aceptá los permisos.
Al final te muestra el token para pegar en GitHub como secret YT_REFRESH_TOKEN.
"""
import sys, http.server, urllib.parse, webbrowser, requests

PUERTO = 8765


def main():
    if len(sys.argv) < 3:
        print(__doc__); return
    cid, sec = sys.argv[1], sys.argv[2]
    redir = "http://127.0.0.1:%d" % PUERTO
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": cid, "redirect_uri": redir, "response_type": "code", "access_type": "offline", "prompt": "select_account consent",
        "scope": "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly "
                 "https://www.googleapis.com/auth/youtube"})
    codigo = {}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            codigo["c"] = (q.get("code") or [""])[0]
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers()
            self.wfile.write("<h2>Listo. Volvé a la ventana negra.</h2>".encode())

        def log_message(self, *a):
            pass

    print("Abriendo el navegador… si no se abre, copiá este link:\n" + url)
    webbrowser.open(url)
    http.server.HTTPServer(("127.0.0.1", PUERTO), H).handle_request()
    r = requests.post("https://oauth2.googleapis.com/token", data={"code": codigo["c"], "client_id": cid, "client_secret": sec,
                      "redirect_uri": redir, "grant_type": "authorization_code"}, timeout=60).json()
    if "refresh_token" not in r:
        print("No vino el token:", r); return
    ch = requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "snippet", "mine": "true"},
                      headers={"Authorization": "Bearer " + r["access_token"]}, timeout=60).json()
    sn = ((ch.get("items") or [{}])[0]).get("snippet", {})
    print("\nCanal autorizado: %s (%s)" % (sn.get("title"), sn.get("customUrl")))
    if "nexsal" not in (str(sn.get("title")) + str(sn.get("customUrl"))).lower():
        print("⚠️  OJO: ese no parece el canal de NexSal. Corré esto de nuevo y elegí el canal Nexsal (@Nexsal-ar).")
    import os
    archivo = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "TOKEN_YOUTUBE.txt")
    with open(archivo, "w", encoding="utf-8") as f:
        f.write("Canal: %s (%s)\nYT_REFRESH_TOKEN (pegalo en GitHub y después BORRÁ este archivo):\n\n%s\n" % (sn.get("title"), sn.get("customUrl"), r["refresh_token"]))
    print("\nPegá esto en GitHub como secret YT_REFRESH_TOKEN:\n\n" + r["refresh_token"] + "\n")
    print("También quedó guardado en: " + archivo + "  (borralo después de cargarlo en GitHub; NO lo subas)")


if __name__ == "__main__":
    main()
