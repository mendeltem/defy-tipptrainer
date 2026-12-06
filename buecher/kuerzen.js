// Teilt die Abschnitte eines Buchs in kurze Häppchen zum Tippen: je ein Satz, lange Sätze an ; : oder , geteilt.
// Aufruf: node buecher/kuerzen.js buecher/<id>.json [höchstens Zeichen, Standard 140]
// Ganze Sätze bleiben unverändert, so passen die vorhandenen Aufnahmen weiter (Schlüssel = Satztext).
const fs = require("fs"), path = require("path");
const html = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8");
const a = html.indexOf("const SATZ_ABK"), b = html.indexOf("const voiceLang");
const splitSentences = new Function(html.slice(a, b) + "; return splitSentences;")();
const datei = process.argv[2], MAX = +(process.argv[3] || 140), MIN = 40;
const buch = JSON.parse(fs.readFileSync(datei, "utf8"));
function teile(s) {                                  // ein zu langer Satz: an der letzten Satzpause vor MAX teilen
  const out = [];
  while (s.length > MAX) {
    let cut = -1;
    for (const re of [/[;:] /g, /, /g]) {           // erst Semikolon/Doppelpunkt, dann Komma
      let m; while ((m = re.exec(s))) { const e = m.index + 1; if (e >= MIN && e <= MAX && s.length - e >= MIN) cut = e; }
      if (cut > 0) break;
    }
    if (cut < 0) break;                              // keine passende Pause: Satz bleibt ganz
    out.push(s.slice(0, cut)); s = s.slice(cut + 1);
  }
  out.push(s);
  return out;
}
let vor = 0, nach = 0;
for (const kap of buch.kapitel) {
  const neu = [];
  for (const t of kap.abschnitte) {
    vor++;
    for (const [x, y] of splitSentences(t)) for (const h of teile(t.slice(x, y).trim())) if (h.trim()) neu.push(h.trim());
  }
  kap.abschnitte = neu; nach += neu.length;
}
fs.writeFileSync(datei, JSON.stringify(buch, null, 1) + "\n");
console.log(`${path.basename(datei)}: ${vor} Abschnitte -> ${nach} Häppchen (höchstens ${MAX} Zeichen, wo eine Pause passt)`);
