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

Der Fortschritt wird nur im eigenen Browser gespeichert (localStorage).

## Offline nutzen

```bash
python3 start.py
```

Startet einen kleinen Webserver auf http://127.0.0.1:8765 und öffnet den Browser.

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
