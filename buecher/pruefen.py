# Prüft die gebauten Buchtexte gegen den Trainer. Aufruf im Ordner des Trainers:  python3 buecher/pruefen.py
# - jedes Zeichen muss auf beiden Tastaturen des Trainers liegen (Tasten werden aus index.html gelesen)
# - kein leerer Abschnitt; länger als MAX darf nur ein einzelner Satz (oder eine Strophe) sein
# - Zahlen in index.json stimmen mit den Buchdateien überein
# Ende mit Code 1, wenn etwas nicht stimmt.
import json
import pathlib
import re
import sys

ORDNER = pathlib.Path(__file__).resolve().parent
sys.dont_write_bytecode = True          # kein __pycache__ im Repository
sys.path.insert(0, str(ORDNER))
import bauen

seite = (ORDNER.parent / "index.html").read_text(encoding="utf-8")
def tasten(von, bis, ruf):
    block = seite[seite.index(von):seite.index(bis)]
    zeichen = set(" ")
    for arg in re.findall(ruf + r'\(((?:"(?:[^"\\]|\\.)*"|[^()"])*)\)', block):
        teile = re.findall(r'"((?:[^"\\]|\\.)*)"|\b(0|1)\b', arg)
        werte = [t[0].replace('\\"', '"').replace("\\\\", "\\") if t[0] or not t[1] else None for t in teile]
        for w in werte[1:]:                       # Grundzeichen, Shift-Zeichen, Halten oder Alt Gr; die Beschriftung zählt nicht
            if w and len(w) == 1: zeichen.add(w)
    return zeichen
defy = tasten("const DEFY_COLS", "const THUMBS_L", r"\bk")
klassisch = tasten("const CLASSIC_ROWS", "const CLASSIC_COLS", r"\bka")
fehler = []
for name, satz in (("Defy", defy), ("normale Tastatur", klassisch)):
    fehlt = bauen.ERLAUBT - satz
    print(f"{name}: {len(satz)} Zeichen im Trainer, davon in ERLAUBT nicht abgedeckt: {''.join(sorted(satz - bauen.ERLAUBT)) or 'keine'}")
    if fehlt: fehler.append(f"ERLAUBT enthält Zeichen, die es auf {name} nicht gibt: {''.join(sorted(fehlt))}")

# die Seite säubert eigene Texte selbst: ihr Zeichensatz muss derselbe sein wie hier
js = re.search(r'const TX_OK = new Set\("((?:[^"\\]|\\.)*)"\)', seite).group(1).replace('\\"', '"')
print(f"Zeichensatz für eigene Texte in index.html: {len(set(js))} Zeichen, gleich wie in bauen.py: {set(js) == bauen.ERLAUBT}")
if set(js) != bauen.ERLAUBT: fehler.append("TX_OK in index.html und ERLAUBT in bauen.py sind verschieden")
if (ORDNER.parent / "klassisch" / "index.html").read_text(encoding="utf-8") != seite: fehler.append("klassisch/index.html ist keine Kopie von index.html")

index = {e["id"]: e for e in json.loads((ORDNER / "index.json").read_text(encoding="utf-8"))}
for q in json.loads((ORDNER / "quellen.json").read_text(encoding="utf-8")):
    b = json.loads((ORDNER / (q["id"] + ".json")).read_text(encoding="utf-8"))
    alle = [a for k in b["kapitel"] for a in k["abschnitte"]]
    fremd = sorted({c for a in alle for c in a if c not in defy or c not in klassisch})
    leer = sum(1 for a in alle if not a.strip() or a != a.strip())
    lang = [a for a in alle if len(a) > bauen.MAX]
    # ein überlanger Abschnitt darf sich nicht weiter teilen lassen: sonst wäre er kein einzelner Satz
    teilbar = [a for a in lang if " / " not in a and len(bauen.saetze(a, q["sprache"])) > 1]
    e = index[q["id"]]
    zahlen = e["abschnitte"] == len(alle) and e["zeichen"] == sum(map(len, alle)) and e["kapitel"] == len(b["kapitel"])
    print(f"{q['id']}: {len(b['kapitel'])} Kapitel, {len(alle)} Abschnitte, {sum(map(len, alle))} Zeichen; fremde Zeichen {len(fremd)}, leer {leer}, "
          f"über {bauen.MAX}: {len(lang)} (längster {max(map(len, alle))}), davon teilbar {len(teilbar)}; index.json {'stimmt' if zahlen else 'FALSCH'}")
    print(f"   Anfang: {alle[0][:70]}\n   Ende:   {alle[-1][-70:]}")
    if q["sprache"] == "en" and any(c in "äöüßÄÖÜ§€" for x in alle for c in x): fehler.append(f"{q['id']}: englischer Text mit deutschen Sonderzeichen")
    if fremd: fehler.append(f"{q['id']}: Zeichen außerhalb des Tastensatzes: {' '.join(fremd)}")
    if leer: fehler.append(f"{q['id']}: {leer} leere Abschnitte oder Leerzeichen am Rand")
    if teilbar: fehler.append(f"{q['id']}: {len(teilbar)} überlange Abschnitte mit mehr als einem Satz")
    if not zahlen: fehler.append(f"{q['id']}: index.json passt nicht zur Buchdatei")
for f in fehler: print("FEHLER:", f)
print("Ergebnis:", f"{len(fehler)} Fehler" if fehler else "alles in Ordnung")
sys.exit(1 if fehler else 0)
