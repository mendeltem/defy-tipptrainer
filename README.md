# Defy Tipptrainer

Zehnfinger-Trainer für die Dygma Defy (Ebene 1, QWERTZ, deutsche Texte).

**Online:** https://mendeltem.github.io/defy-tipptrainer/

**Normale Tastatur:** https://mendeltem.github.io/defy-tipptrainer/klassisch/ (Knopf oben links auf der Seite).
Gleiche 23 Stufen, gleiche Regeln (Genauigkeit zuerst, Vergleich, Verlauf), aber eine normale deutsche QWERTZ-Tastatur
mit klassischer Fingerzuordnung; Sonderzeichen mit Shift oder Alt Gr statt Superkeys. Eigener Fortschritt.

## Was er kann

- 23 Stufen von der Grundreihe bis zu Zahlen, Satz- und Sonderzeichen
- Bildschirmtastatur der Defy mit Fingerfarben und Superkeys
- Schwerpunkt „Genauigkeit zuerst“ (98 %) oder „ausgewogen“ (95 % und volles Tempo)
- Fehlerursachen, Rhythmus, langsamste Übergänge und fehlerfreie Wörter je Runde
- Verlauf, Fortschritt je Stufe und Empfehlung für die nächste Stufe
- Vergleich mit Alltags-, Büro- und Spitzenwerten in Anschlägen/min oder WPM
- eigene Tastenbelegung: Bazecor-Backup laden, Assistent fragt jede Taste ab, oder einzelne Tasten anklicken (B)
- komplett per Tastatur bedienbar (Esc öffnet das Menü)
- Bücher: gemeinfreie Bücher auf Deutsch und Englisch lesen und dabei tippen, Abschnitt für Abschnitt, mit gemerktem Lesestand
- eigener Text: eine .txt-Datei laden oder Text einfügen; er bleibt im Browser und wird nirgendwohin hochgeladen

Der Fortschritt wird nur im eigenen Browser gespeichert (localStorage).

## Vorlesen (Hörbuch beim Tippen)

Rechts im Feld **Vorlesen** oder im Menü mit der Taste **A**:

- **Aus**: nichts wird vorgelesen.
- **Danach**: jeder Satz wird vorgelesen, sobald du ihn fertig getippt hast.
- **Vorher**: der nächste Satz wird vorgelesen, bevor du ihn tippst.
- **Wort**: jedes fertig getippte Wort wird vorgelesen.

**Tab** liest beim Tippen jederzeit den aktuellen Satz vor. Tempo und Stimme sind einstellbar, die Sprache folgt dem Buch
(Deutsch oder Englisch). Es spricht die Stimme des Browsers (Web Speech API): nichts wird hochgeladen, aber die
Auswahl hängt vom System ab. Unter Linux hat Chrome oft nur Online-Stimmen von Google; Edge und Chrome unter Windows
bringen gute deutsche und englische Stimmen mit.

**Eingesprochene Bücher:** Grimms Märchen (alle 18), die erste Sherlock-Holmes-Geschichte und die ersten drei Kapitel
von Pride and Prejudice sind vorab eingesprochen: Erzähler und Figuren haben eigene Stimmen (Wolf tief, Kinder hell,
Holmes eigene Stimme). Beim Fertigtippen eines Satzes spielt die Seite seine Datei aus `buecher/ton/<buch>/`; fehlt
sie, liest der Browser. Gebaut mit `buecher/vertonen.py` (lokal, CPU): Piper thorsten-high und kerstin-low für
Deutsch, Kokoro-82M (Apache-2.0) für Englisch. Wer spricht, rät das Skript aus "sprach der Wolf", "said Holmes" und
dem Wechsel der Rede; es irrt sich manchmal. Lizenzen der Stimmen: Kokoro-82M Apache-2.0; Piper thorsten und
kerstin mit Datensätzen unter CC0, aber weitertrainiert aus den englischen Piper-Stimmen lessac und ryan, deren Datensätze
nur nichtkommerziell genutzt werden dürfen. Die Tonaufnahmen sind deshalb nur für diesen kostenlosen Trainer gedacht. Weitere Kapitel: `python buecher/vertonen.py <buch> --kapitel 3,4`.

## Offline nutzen

```bash
python3 start.py
```

Startet einen kleinen Webserver auf http://127.0.0.1:8765 und öffnet den Browser.

## Bücher

Knopf „Bücher“ oben oder U im Menü (Esc). Ein Buch wird mit seiner Ziffer oder per Klick gewählt und Abschnitt für Abschnitt
in Lesereihenfolge getippt; nach jedem Abschnitt kommt sofort der nächste. Angezeigt werden Titel, Autor, Kapitel, Abschnitt und
der gelesene Anteil. Der Lesestand wird je Buch im Browser gespeichert, beim nächsten Besuch geht es dort weiter.
Im Menü: ← und → einen Abschnitt zurück oder vor, mit Shift ein Kapitel. Die Buchrunden zählen zur Übungszeit und zu den
schwachen Tasten, aber nicht zum Verlauf der Stufen. Ein Klick auf eine Stufe führt zurück zu den Übungen.

- **Sprache:** Der Schalter Deutsch / Englisch in der Auswahl (Taste S) filtert die Bücherliste und wird gemerkt.
  Die Oberfläche und die 23 Stufen gibt es nur auf Deutsch.
- **Geladen wird erst bei Bedarf:** die Liste (`buecher/index.json`) beim Öffnen der Auswahl, ein Buch erst, wenn es gewählt ist.
- **Zeichen:** Die Texte enthalten nur Zeichen, die es auf beiden Tastaturen des Trainers gibt. Typografische Anführungszeichen
  werden zu `"` und `'`, Gedankenstriche zu `-`, Auslassungspunkte zu `...`, eckige Klammern zu runden; Akzente fallen weg
  (é wird e, å wird a), æ wird ae. Umlaute und ß bleiben. Gedichtzeilen sind mit ` / ` getrennt.
- **Abschnitte:** höchstens 320 Zeichen; nie mitten im Satz geteilt. Ein einzelner längerer Satz bleibt deshalb ganz.
- **Quellen und Lizenzen:** `buecher/QUELLEN.md` (Titel, Autor, Todesjahr, Quelle, Adresse, Stand, Abrufdatum, Lizenz je Buch).
  Aufgenommen werden nur Werke, deren Autor seit mehr als 70 Jahren tot ist.

### Eigener Text

In der Auswahl unter „Eigener Text“: Titel eintragen, eine `.txt`-Datei wählen oder Text einfügen, „Text übernehmen“.
Der Text wird im Browser gesäubert und geteilt wie die Bücher (Satzregeln der gewählten Sprache; Zeilen wie „Kapitel 3“
oder „Chapter 3“ beginnen ein Kapitel) und in der IndexedDB dieses Browsers gespeichert (`tipptrainerEigeneTexte`),
mit eigenem Lesestand. Er wird nicht hochgeladen und verlässt den Rechner nicht. Die Seite zeigt, wie viele Zeichen nicht auf
der Tastatur lagen und was aus ihnen wurde. Höchstens 3.000.000 Zeichen je Text. „Entfernen“ (zweimal klicken) löscht Text und Lesestand.
So lassen sich auch Bücher üben, die nicht gemeinfrei sind und deshalb nicht in dieses Repository gehören.

### Ein Buch hinzufügen

1. Prüfen, dass der Autor seit mehr als 70 Jahren tot ist und der Text frei verfügbar ist (Wikisource, Standard Ebooks).
   Bei Übersetzungen zählt auch der Übersetzer. Im Zweifel weglassen.
2. Einen Eintrag in `buecher/quellen.json` ergänzen: `id`, `titel`, `autor`, `gestorben`, `erschienen`, `sprache` (`de` oder `en`),
   `quelle` (`wikisource` oder `standardebooks`), `quelle_name`, `seite` (Seitentitel bei Wikisource, Name des GitHub-Repositorys bei
   Standard Ebooks), `url`, `lizenz`. Wahlweise: `kapitel` (Muster für Kapitelüberschriften bei Wikisource), `beginn` (Anfang des
   ersten Satzes, alles davor ist Titelei), `teile_am_strich` (Trennstriche im Druck als Kapitelgrenzen), `ersetzen` (eigene
   Zeichenersetzungen), `stand` (Version der Quelle festhalten: Revisionsnummer oder Commit).
3. `python3 buecher/bauen.py <id>` holt den Text, säubert und teilt ihn und schreibt `buecher/<id>.json`, `buecher/index.json`
   und `buecher/QUELLEN.md`. Das Skript bricht ab, wenn der Autor noch geschützt ist oder ein Zeichen keine Taste hat.
   Nur Python-Standardbibliothek; das Netz geht über `https_proxy`, falls gesetzt. `--neu` holt die Quelle neu.
4. `python3 buecher/pruefen.py` prüft alle Bücher gegen die Tasten in `index.html` (fremde Zeichen, leere oder zu lange Abschnitte).
5. Den Stand aus `buecher/QUELLEN.md` als `stand` in `quellen.json` eintragen, damit der Bau wiederholbar ist.

Die Säuberung gibt es zweimal mit denselben Regeln: in `buecher/bauen.py` (Bücher) und in `index.html` (eigene Texte, `txSauber`,
`txSaetze`). Wer eine Regel ändert, ändert beide.

## Quellen der Vergleichswerte

- Dhakal, Feit, Kristensson & Oulasvirta (2018), Aalto-Universität: 168 000 Teilnehmende, Durchschnitt 52 WPM
- Universität Cambridge (2018), Zusammenfassung derselben Studie
- Feit, Weir & Oulasvirta (2016), CHI: How We Type
- Bürowerte: Stellenanzeigen und Ratgeber, keine Norm

## Bazecor-Import

Gelesen werden vollständige Bazecor-Backups (`…-Defy.json` mit `keymap.custom` und `superkeys.map`) und Ebenen-Exporte (`keymap`).
Übernommen wird die Standard-Ebene mit Tippen- und Halten-Funktion der Superkeys und Dual-Function-Tasten,
ausgewertet für ein deutsches Tastaturlayout im Betriebssystem. Daumentasten werden nicht übernommen.
Die Code-Bereiche stammen aus dem Bazecor-Quellcode (`src/api/keymap/db`, GPL-3.0).
Getestet mit öffentlichen Backups aus github.com/M-thias/DygmaDefy und github.com/eikowagenknecht/keyboard-config.

## Zwei Seiten, eine Datei

`klassisch/index.html` ist eine Kopie von `index.html`; welche Tastatur gezeigt wird, entscheidet die Adresse
(`/klassisch/`, oder `?tastatur=klassisch`). Nach jeder Änderung an `index.html`: `cp index.html klassisch/index.html`.

## Test: TaleTyper (Zehn-Finger-Hörspiel)

Unter [`taletyper/`](https://mendeltem.github.io/defy-tipptrainer/taletyper/) liegt eine Testfassung, die nur Geschichten zeigt (vorerst Pride and Prejudice und Sherlock Holmes, britisch eingesprochen mit Kokoro: Isabella erzählt, jede Hauptfigur hat ihre eigene Stimme; keine Browserstimme, keine Übungsstufen). Dazu: normale
Länder-Tastaturen (DE, UK, US, FR, ES), Start mit der Bücherwahl, Buch-Themen, Pride and Prejudice Kapitel 1 bis 3
als Hörspiel mit Figurenstimmen und CC0-Geräuschen. Fehler statt Tempo: Ein fehlerfreier Satz kommt als Hörspiel,
mit einem Fehler schlicht vorgelesen, mit mehr Fehlern gar nicht; ein Abschnitt mit zu vielen Fehlern kommt noch
einmal. Bei Büchern wird jeder neue Abschnitt zuerst vorgelesen (Hörspiel, wo eingesprochen), dann getippt; wer ihn schafft, hört den nächsten. Die Bedienung gibt es auf Deutsch und Englisch (Knopf DE/EN oben, Taste D im Menü), die Übungstexte der Stufen folgen der gewählten Sprache. Sie nutzt dieselben Bücher unter `buecher/` (Hörspiel-Skripte in `buecher/hoerspiel/`, Erzeugung mit
`buecher/hoerspiel.py`, Geräusche mit `buecher/geraeusche.py`).
