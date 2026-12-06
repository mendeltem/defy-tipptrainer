# Baut die Buchtexte für den Buch-Modus des Tipptrainers: holen, säubern, in Abschnitte teilen.
# Aufruf im Ordner des Trainers:  python3 buecher/bauen.py            (alle Bücher aus quellen.json)
#                                 python3 buecher/bauen.py kafka-verwandlung   (nur dieses Buch)
# Eingabe:  buecher/quellen.json  (von Hand gepflegt: Buch, Autor, Todesjahr, Quelle, Lizenzhinweis)
# Ausgabe:  buecher/<id>.json     (Kapitel und Abschnitte zum Tippen)
#           buecher/index.json    (Liste für die Auswahl, wird beim Öffnen der Bücherliste geladen)
#           buecher/QUELLEN.md    (Quelle, Stand, Abrufdatum und Lizenz je Buch, zum Nachlesen)
# Nur die Python-Standardbibliothek. Das Netz wird über die Umgebungsvariable https_proxy erreicht, falls gesetzt.
# Die Rohdateien liegen im Zwischenspeicher (--roh ORDNER, Standard: Temp-Ordner); --neu holt sie neu.
import datetime
import html.parser
import json
import pathlib
import re
import sys
import tempfile
import time
import unicodedata
import urllib.parse
import urllib.error
import urllib.request

ORDNER = pathlib.Path(__file__).resolve().parent
AGENT = "book-text-fetch/1.0 (typing practice texts)"
SCHUTZFRIST = 70          # Jahre nach dem Tod des Autors (Deutschland, EU)
MAX = 320                 # so lang darf ein Abschnitt höchstens sein; nur ein einzelner längerer Satz bleibt ganz
MIN = 140                 # am Absatzende wird der Abschnitt erst ab dieser Länge geschlossen

# Zeichen, die der Trainer auf BEIDEN Tastaturen kennt (Defy Ebene 1 und normale QWERTZ, siehe DEFY_COLS in index.html)
ERLAUBT = set("abcdefghijklmnopqrstuvwxyzäöüß" "ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÜ" "0123456789" " !\"§$%&/()=?<>+*#',;.:-_@€")

# ---------- Holen ----------
def holen(url):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    for versuch in range(6):                  # Wikisource bremst bei vielen Abfragen (429): warten und erneut
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                text = r.read().decode("utf-8")
            time.sleep(1)
            return text
        except urllib.error.HTTPError as e:
            if e.code != 429 or versuch == 5: raise
            time.sleep(int(e.headers.get("Retry-After") or 0) or 10 * (versuch + 1))

def roh(buch, roh_ordner, neu):
    """Rohdaten eines Buchs: {"stand", "abgerufen", "teile": [[name, html], ...]}; aus dem Zwischenspeicher oder aus dem Netz."""
    datei = roh_ordner / (buch["id"] + ".json")
    if datei.exists() and not neu:
        alt = json.loads(datei.read_text(encoding="utf-8"))
        if not buch.get("stand") or json.dumps(buch["stand"], sort_keys=True) == json.dumps(alt["stand"], sort_keys=True) or str(buch["stand"]) == str(alt["stand"]):
            return alt
    heute = datetime.date.today().isoformat()
    if buch["quelle"] == "wikisource":
        def seite_holen(seite, stand):
            q = {"action": "parse", "prop": "text|revid", "format": "json", "formatversion": "2"}
            if stand: q["oldid"] = str(stand)
            else: q["page"] = seite
            return json.loads(holen(f"https://{buch['sprache']}.wikisource.org/w/api.php?" + urllib.parse.urlencode(q)))["parse"]
        if buch.get("seiten"):                    # Sammlung: jede Seite ein Kapitel (Märchen), Stand je Seite
            staende, teile = {}, []
            for seite in buch["seiten"]:
                d = seite_holen(seite, (buch.get("stand") or {}).get(seite))
                staende[seite] = d["revid"]; teile.append([seite, d["text"]])
            daten = {"stand": staende, "abgerufen": heute, "teile": teile}
        else:
            d = seite_holen(buch["seite"], buch.get("stand"))
            daten = {"stand": d["revid"], "abgerufen": heute, "teile": [[buch["seite"], d["text"]]]}
    elif buch["quelle"] == "standardebooks":
        repo = buch["seite"]
        stand = buch.get("stand") or json.loads(holen(f"https://api.github.com/repos/standardebooks/{repo}/commits?per_page=1"))[0]["sha"]
        basis = f"https://raw.githubusercontent.com/standardebooks/{repo}/{stand}/src/epub/"
        opf = holen(basis + "content.opf")
        namen = [n for n in re.findall(r'<itemref idref="([^"]+)"', opf) if n.split(".")[0] not in SE_OHNE]
        daten = {"stand": stand, "abgerufen": heute, "teile": [[n, holen(basis + "text/" + n)] for n in namen]}
    else:
        raise SystemExit(f"{buch['id']}: unbekannte Quelle {buch['quelle']}")
    roh_ordner.mkdir(parents=True, exist_ok=True)
    datei.write_text(json.dumps(daten, ensure_ascii=False), encoding="utf-8")
    return daten

# ---------- Lesen: HTML -> Blöcke ("k" Kapitelüberschrift, "p" Absatz, "v" Strophe mit Zeilen, "z" zentrierte Zeile) ----------
LEER = {"br", "hr", "img", "meta", "link", "input", "source", "wbr"}
SE_OHNE = {"titlepage", "imprint", "halftitlepage", "frontispiece", "loi", "colophon", "uncopyright", "endnotes", "toc"}

class Leser(html.parser.HTMLParser):
    """Gemeinsamer Leser für Wikisource (gerenderte Seite) und Standard Ebooks (XHTML je Kapitel)."""
    def __init__(self, art):
        super().__init__(convert_charrefs=True)
        self.art = art
        self.stapel = []          # offene Elemente: (tag, rolle)
        self.aus = None           # Tiefe, ab der übersprungen wird (Seitenzahlen, Fußnoten, Tabellen, Lizenzkasten)
        self.bloecke = []
        self.offen = None         # [art, text]
        self.vers = 0             # Tiefe eines Gedichts
        self.zeile = 0            # Tiefe einer Tabellenzeile (Dialog in Tabellenform): eine Zeile ist ein Absatz
        self.weggelassen = []     # was nicht in den Tipptext kommt, für das Protokoll

    def ueberspringen(self, tag, a):
        kl = a.get("class", "")
        typ = a.get("epub:type", "")
        if tag in ("head", "figure", "audio", "style", "script", "h1"): return True
        if self.art == "ws" and tag in ("table", "ol", "ul"): return True                   # Hinweiskästen, Druckfehlerliste, Anmerkungen
        if a.get("id") == "textdaten" or "ws-noexport" in kl or "mw-editsection" in kl or "mw-heading" in kl: return True
        if "PageNumber" in kl or "pagenum" in kl or "reference" in kl: return True          # Seitenzahlen, Fußnotenzeichen
        if "noteref" in typ or "endnote" in typ: return True
        if a.get("style", "").replace(" ", "").startswith("display:none"): return True
        return False

    def schliessen(self):
        if self.offen:
            art, text = self.offen
            text = re.sub(r"[ \t\r\f\v\u00a0]+", " ", text)
            if self.vers or (art == "p" and "\n" in text.strip()):          # Gedicht: Zeilen bleiben, Leerzeile trennt Strophen
                zeilen = [z.strip() for z in text.split("\n")]
                strophe = []
                for z in zeilen + [""]:
                    if z: strophe.append(z)
                    elif strophe: self.bloecke.append(("v", strophe)); strophe = []
            else:
                text = re.sub(r"\s+", " ", text).strip()
                if text: self.bloecke.append((art, text))
        self.offen = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in LEER:
            if self.aus is None and tag == "br" and self.offen: self.offen[1] += "\n"
            if self.aus is None and tag == "hr": self.schliessen(); self.bloecke.append(("s", ""))
            return
        if self.get_starttag_text().endswith("/>"): return                                 # leeres Element wie <td/>
        self.stapel.append(tag)
        if self.aus is not None: return
        if self.ueberspringen(tag, a): self.aus = len(self.stapel); return
        kl, stil = a.get("class", ""), a.get("style", "").replace(" ", "")
        typ = a.get("epub:type", "")
        if self.zeile: return                                                              # in einer Tabellenzeile zählt nur der Text
        if tag == "div" and "poem" in kl: self.schliessen(); self.vers = len(self.stapel)
        elif tag == "blockquote" and re.search("verse|poem|song", typ): self.schliessen(); self.vers = len(self.stapel)
        elif tag == "tr": self.schliessen(); self.offen = ["p", ""]; self.zeile = len(self.stapel)
        elif tag == "p" and "title" in typ and not self.vers: self.schliessen(); self.offen = ["k", ""]
        elif tag == "div" and "text-align:center" in stil: self.schliessen(); self.offen = ["z", ""]
        elif tag in ("h2", "h3", "h4", "h5", "h6"): self.schliessen(); self.offen = ["k", ""]
        elif tag == "p": self.schliessen(); self.offen = ["p", ""]
        elif tag in ("div", "section", "header", "footer", "blockquote", "li"): self.schliessen()

    def handle_endtag(self, tag):
        if tag in LEER or tag not in self.stapel: return
        while self.stapel:
            tiefe = len(self.stapel)
            t = self.stapel.pop()
            if self.aus is not None and tiefe == self.aus: self.aus = None
            elif self.aus is None:
                if self.zeile:
                    if tiefe == self.zeile: self.schliessen(); self.zeile = 0
                    elif t == "td" and self.offen: self.offen[1] = self.offen[1].strip() + (": " if self.offen[1].strip() and ":" not in self.offen[1] else " ")
                elif self.vers and tiefe == self.vers: self.schliessen(); self.vers = 0
                elif t in ("p", "div", "h2", "h3", "h4", "h5", "h6", "section", "header", "footer", "blockquote", "li"): self.schliessen()
            if t == tag: break

    def handle_data(self, data):
        if self.aus is not None: return
        if not self.offen:
            if not data.strip(): return
            self.offen = ["p", ""]            # Text außerhalb eines Absatzes
        self.offen[1] += data.replace("\n", " ")

def bloecke_lesen(buch, daten):
    """Liefert Kapitel [(titel, [blöcke])] und die Liste dessen, was weggelassen wurde."""
    kapitel, weg = [], []
    if buch["quelle"] == "wikisource" and buch.get("seiten"):
        for name, text in daten["teile"]:
            le = Leser("ws"); le.feed(text); le.schliessen()
            weg += [b[1] for b in le.bloecke if b[0] in ("z", "k") and b[1]]
            inhalt = [b for b in le.bloecke if b[0] in ("p", "v")]
            if inhalt: kapitel.append((re.sub(r"\s*\(\d{4}\)$", "", name), inhalt))
    elif buch["quelle"] == "wikisource":
        le = Leser("ws"); le.feed(daten["teile"][0][1]); le.schliessen()
        muster = re.compile(buch["kapitel"]) if buch.get("kapitel") else None
        bloecke = le.bloecke
        if buch.get("beginn"):                                        # alles vor dem ersten Satz des Werks ist Titelei
            erster = next(i for i, b in enumerate(bloecke) if b[0] == "p" and b[1].startswith(buch["beginn"]))
            weg += [b[1] if isinstance(b[1], str) else " / ".join(b[1]) for b in bloecke[:erster] if b[1]]
            bloecke = bloecke[erster:]
        ganz = []                                                     # Absatz, der über einen Seitenwechsel läuft, wieder verbinden
        for b in bloecke:
            if b[0] == "p" and ganz and ganz[-1][0] == "p" and re.search(r"[^\W\d_,]$|,$", ganz[-1][1]):
                ganz[-1] = ("p", ganz[-1][1] + " " + b[1])
            else: ganz.append(b)
        for art, inhalt in ganz:
            if art == "s":                                            # Trennstrich im Druck
                if buch.get("teile_am_strich") and kapitel and kapitel[-1][1]: kapitel.append((f"Teil {len(kapitel) + 1}", []))
            elif art in ("z", "k"):
                if muster and muster.search(inhalt): kapitel.append((inhalt.strip(" ."), []))
                else: weg.append(inhalt)                              # Titelblatt, Widmung, Verlagsangaben
            else:
                if not kapitel:
                    if muster: weg.append(inhalt if art == "p" else " / ".join(inhalt)); continue
                    kapitel.append(("Teil 1" if buch.get("teile_am_strich") else buch["titel"], []))
                kapitel[-1][1].append((art, inhalt))
    else:
        for name, text in daten["teile"]:
            le = Leser("se"); le.feed(text); le.schliessen()
            titel = [b[1] for b in le.bloecke if b[0] == "k"]
            inhalt = [b for b in le.bloecke if b[0] in ("p", "v")]
            if titel and len(titel) > 1 and re.fullmatch(r"[IVXLC]+\.?", titel[1]): titel = titel[:1]   # "A Scandal in Bohemia: I"
            if inhalt: kapitel.append((": ".join(titel[:2]) if titel else name.split(".")[0].capitalize(), inhalt))
    return kapitel, weg

# ---------- Sätze ----------
# gerade Anführungszeichen stehen in beiden Listen: sie kommen in eigenen Texten vor (dieselben Regeln stehen in index.html, txSaetze)
AUF = {"de": "„»‚›\"'", "en": "“‘\"'"}
ZU = {"de": "“«‘‹”\"'", "en": "”’\"'"}
ABK = {"mr", "mrs", "ms", "dr", "st", "prof", "esq", "nr", "no", "vs", "bzw", "ca", "hr", "frl", "co", "messrs", "rev", "hon", "jr", "sr",
       "mt", "vol", "pp", "viz", "cf", "str", "sog", "vgl", "evtl", "geb", "gest", "ggf", "inkl", "zzgl", "u", "s", "z", "d", "i", "e", "o"}

SATZANFANG = set("""He She It They We The A An And But Then There This That These Those So In On At As When While After Before For His Her
Their My Our You Here Now However Just Once Presently If What How Why Who Where Oh Well Yes No Not To With By All One Some Every Each Its Nobody
Nothing Perhaps Still Yet Or Nor Of From Is Was Do Did Have Had""".split())

def saetze(text, sprache):
    """Teilt einen Absatz in Sätze. Im Zweifel wird NICHT geteilt: lieber zwei Sätze zusammen als ein Satz zerrissen."""
    auf, zu = AUF[sprache], ZU[sprache]
    teile, anfang = [], 0
    for m in re.finditer(r"([.!?…]+)([" + re.escape(zu) + r")\]]*)\s+", text):
        ende, zeichen, schluss = m.end(1) + len(m.group(2)), m.group(1), m.group(2)
        rest = text[m.end():]
        if not rest: break
        if "…" in zeichen or len(zeichen) > 1: continue                               # Auslassung: kein sicheres Satzende
        strich = re.match(r"[–—] (?=[" + re.escape(auf) + r"A-ZÄÖÜ])", rest)          # Gedankenstrich vor neuem Satz
        danach = rest[strich.end():] if strich else rest
        erstes = danach[:1]
        rede = erstes in auf and danach[1:2].strip() != ""                            # ein Anführungszeichen vor Leerzeichen schließt, es öffnet nicht
        if not (erstes.isupper() or rede): continue
        if schluss and zeichen in "!?" and not rede:                        # "Halt!" Alice ran / "Halt!" He ran
            # deutsch: nach wörtlicher Rede steht im selben Satz das Verb (klein), groß beginnt ein neuer Satz;
            # englisch: nur teilen, wenn ein Wort folgt, das mitten im Satz klein wäre
            if sprache != "de" and re.match(r"[^\W\d_]*", rest).group(0) not in SATZANFANG: continue
        if not schluss and zeichen == ".":
            wort = re.search(r"([^\W_]+)$", text[anfang:m.start()])
            w = wort.group(1) if wort else ""
            if len(w) == 1 or w.lower() in ABK: continue                              # Abkürzung, Initiale
            if sprache == "de" and w.isdigit(): continue                              # Ordnungszahl: am 3. Mai
        teile.append(text[anfang:ende].strip()); anfang = m.end()
    teile.append(text[anfang:].strip())
    return [t for t in teile if t]

# ---------- Säubern: auf den Zeichensatz des Trainers bringen ----------
ERSATZ = {
    "“": '"', "”": '"', "„": '"', "‟": '"', "»": '"', "«": '"', "‘": "'", "’": "'", "‚": "'", "‛": "'", "›": "'", "‹": "'", "′": "'", "´": "'", "`": "'",
    "…": "...", "[": "(", "]": ")", "{": "(", "}": ")", "æ": "ae", "Æ": "Ae", "œ": "oe", "Œ": "Oe", "ſ": "s", "ẞ": "SS", "ø": "o", "Ø": "O",
    "½": "1/2", "¼": "1/4", "¾": "3/4", "×": "x", "£": "Pfund ", "°": " Grad", "−": "-", "‐": "-", "‑": "-", "‒": "-", "·": ".", "|": "/",
}
def saeubern(text, eigen=None):
    for von, nach in (eigen or {}).items(): text = text.replace(von, nach)
    text = re.sub(r"[\u00a0\u2000-\u200a\u202f\u205f\u3000]", " ", text)             # geschützte und schmale Leerzeichen
    text = re.sub(r"[\u200b-\u200d\u2060\ufeff\u00ad]", "", text)                    # unsichtbare Zeichen, weiche Trennung
    text = re.sub(r"\s*[—―⸺⸻]+\s*", " - ", text)                                     # langer Gedankenstrich -> Bindestrich mit Leerzeichen
    text = re.sub(r"\s+–\s+", " - ", text).replace("–", "-")                         # Halbgeviertstrich
    text = re.sub(r"£\s?(\d[\d.,]*\d|\d)", r"\1 pounds", text)                       # Betrag in Pfund
    for von, nach in ERSATZ.items(): text = text.replace(von, nach)
    aus = []
    for ch in text:
        if ch in ERLAUBT: aus.append(ch); continue
        zerlegt = unicodedata.normalize("NFKD", ch)                                  # Akzente und Ligaturen: é -> e, ﬁ -> fi
        aus.append("".join(c for c in zerlegt if not unicodedata.combining(c)))
    text = "".join(aus)
    text = re.sub(r'(^|[\s(])(["\']) - ', r"\1\2- ", text)                           # "- so beginnt eine Rede
    text = re.sub(r' - (["\'])(?=$|[\s,.;:!?)])', r" -\1", text)                     # und so bricht sie ab -"
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"(?<=[^\W_]) (?=[,;:!?.](\s|$))", "", text)                         # Leerzeichen vor Satzzeichen (Auszeichnung in der Quelle)
    text = re.sub(r"(?:- )+-(?=\s|$)", "-", text)                                     # doppelter Gedankenstrich
    return text

# ---------- Abschnitte ----------
def abschnitte(bloecke, sprache, eigen):
    aus, akt = [], []
    lang = lambda teile: len(" ".join(teile))
    def zu():
        if akt: aus.append(" ".join(akt)); akt.clear()
    for art, inhalt in bloecke:
        if art == "v" and sum(map(len, inhalt)) / len(inhalt) < 12:                  # Figurengedicht aus einzelnen Wörtern: wie Prosa
            art, inhalt = "p", " ".join(inhalt)
        if art == "v": einheiten = [saeubern(" / ".join(inhalt), eigen)]             # eine Strophe bleibt zusammen, Zeilen mit /
        else: einheiten = [saeubern(s, eigen) for s in saetze(inhalt, sprache)]
        for e in einheiten:
            if not e: continue
            if akt and lang(akt + [e]) > MAX: zu()
            akt.append(e)
        if lang(akt) >= MIN: zu()
    if akt and aus and len(aus[-1]) + 1 + lang(akt) <= MAX: aus[-1] += " " + " ".join(akt); akt.clear()
    zu()
    return aus

# ---------- Bauen ----------
def bauen(buch, roh_ordner, neu):
    jahr = datetime.date.today().year
    if jahr - int(buch["gestorben"]) <= SCHUTZFRIST:
        raise SystemExit(f"{buch['id']}: {buch['autor']} starb {buch['gestorben']}, das ist weniger als {SCHUTZFRIST} Jahre her. Nicht gemeinfrei, wird nicht gebaut.")
    daten = roh(buch, roh_ordner, neu)
    kapitel, weg = bloecke_lesen(buch, daten)
    eigen = buch.get("ersetzen")
    aus = {"id": buch["id"], "titel": buch["titel"], "autor": buch["autor"], "sprache": buch["sprache"], "kapitel": []}
    for titel, bl in kapitel:
        ab = abschnitte(bl, buch["sprache"], eigen)
        if ab: aus["kapitel"].append({"titel": titel, "abschnitte": ab})
    alle = [a for k in aus["kapitel"] for a in k["abschnitte"]]
    fremd = sorted({c for a in alle for c in a if c not in ERLAUBT})
    if fremd:
        raise SystemExit(f"{buch['id']}: Zeichen außerhalb des Tastensatzes: {' '.join(fremd)} "
                         f"({', '.join('U+%04X' % ord(c) for c in fremd)}). In ERSATZ oder unter \"ersetzen\" in quellen.json festlegen.")
    if not alle or any(not a.strip() for a in alle): raise SystemExit(f"{buch['id']}: leerer Abschnitt oder kein Text")
    (ORDNER / (buch["id"] + ".json")).write_text(json.dumps(aus, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    ueber = [a for a in alle if len(a) > MAX]
    info = {"id": buch["id"], "titel": buch["titel"], "autor": buch["autor"], "sprache": buch["sprache"], "jahr": buch["erschienen"],
            "kapitel": len(aus["kapitel"]), "abschnitte": len(alle), "zeichen": sum(len(a) for a in alle)}
    if buch.get("thema"): info["thema"] = buch["thema"]                 # Aussehen der Seite beim Lesen (regency, maerchen, viktorianisch)
    ton = ORDNER / "ton" / buch["id"] / "index.json"            # eingesprochene Sätze (buecher/vertonen.py)
    if ton.exists(): info["ton"] = len(json.loads(ton.read_text(encoding="utf-8")).get("saetze", {}))
    print(f"{buch['id']}: {info['kapitel']} Kapitel, {info['abschnitte']} Abschnitte, {info['zeichen']} Zeichen, "
          f"längster Abschnitt {max(map(len, alle))}, {len(ueber)} einzelne Sätze über {MAX} Zeichen, weggelassen: {len(weg)} Blöcke")
    for w in weg: print("   weggelassen:", w[:90])
    return info, daten

def quellen_md(buecher, staende):
    z = ["# Quellen und Lizenzen der Buchtexte", "",
         "Erzeugt von `buecher/bauen.py` aus `buecher/quellen.json`. Nicht von Hand ändern.", "",
         f"Aufgenommen werden nur Werke, deren Autor seit mehr als {SCHUTZFRIST} Jahren tot ist (gemeinfrei in Deutschland und der EU).",
         "Die Texte wurden für das Tippen verändert: Anführungszeichen, Striche, Auslassungspunkte und Akzente sind auf die Tasten",
         "des Trainers gebracht, Seitenzahlen, Fußnotenzeichen, Titelblatt und Anmerkungen der Herausgeber sind entfernt.", ""]
    for b in buecher:
        s = staende.get(b["id"], {})
        z += [f"## {b['titel']}", "",
              f"- Autor: {b['autor']} (gestorben {b['gestorben']})",
              f"- Erstveröffentlichung: {b['erschienen']}",
              f"- Sprache: {'Deutsch' if b['sprache'] == 'de' else 'Englisch'}",
              f"- Quelle: {b['quelle_name']}",
              f"- Adresse: {b['url']}",
              f"- Stand der Quelle: {s.get('stand', b.get('stand', 'unbekannt'))}",
              f"- Abgerufen am: {s.get('abgerufen', 'unbekannt')}",
              f"- Lizenz: {b['lizenz']}",
              f"- Datei: `buecher/{b['id']}.json`", ""]
    (ORDNER / "QUELLEN.md").write_text("\n".join(z), encoding="utf-8")

if __name__ == "__main__":
    arg = sys.argv[1:]
    neu = "--neu" in arg
    roh_ordner = pathlib.Path(arg[arg.index("--roh") + 1]) if "--roh" in arg else pathlib.Path(tempfile.gettempdir()) / "defy-tipptrainer-buecher"
    nur = [a for i, a in enumerate(arg) if not a.startswith("--") and (i == 0 or arg[i - 1] != "--roh")]
    buecher = json.loads((ORDNER / "quellen.json").read_text(encoding="utf-8"))
    index_datei = ORDNER / "index.json"
    index = {e["id"]: e for e in (json.loads(index_datei.read_text(encoding="utf-8")) if index_datei.exists() else [])}
    staende = {}
    for b in buecher:
        if nur and b["id"] not in nur:
            alt = roh_ordner / (b["id"] + ".json")
            if alt.exists(): staende[b["id"]] = json.loads(alt.read_text(encoding="utf-8"))
            continue
        index[b["id"]], staende[b["id"]] = bauen(b, roh_ordner, neu)
    index_datei.write_text(json.dumps([index[b["id"]] for b in buecher if b["id"] in index], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    quellen_md(buecher, staende)
