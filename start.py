# Startet den Defy Tipptrainer im Browser.
# Aufruf im Ordner mit index.html:  python3 start.py   (beenden mit Strg+C)
import functools
import http.server
import pathlib
import socketserver
import threading
import webbrowser

ORDNER = pathlib.Path(__file__).resolve().parent
PORT = 8765
ADRESSE = f"http://127.0.0.1:{PORT}/index.html"

socketserver.TCPServer.allow_reuse_address = True
handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ORDNER))
server = socketserver.TCPServer(("127.0.0.1", PORT), handler)
threading.Timer(0.5, lambda: webbrowser.open(ADRESSE)).start()
print(f"Tipptrainer läuft auf {ADRESSE}  (beenden mit Strg+C)")
try:
    server.serve_forever()
except KeyboardInterrupt:
    print("beendet")
