// Deck de soutenance DARQA : 02_Presentation_DARQA.pptx (12 diapositives, 14 min 30).
// Plan, orateurs et durées : livrable L6 du dossier. Chiffres : deck_data.json, exporté par
// deck_data.py depuis modele.py et build_dossier.py ; aucun chiffre financier n'est retapé ici.
// Lancer : python deck_data.py && node build_deck.js
"use strict";
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..");
const OUT = path.join(ROOT, "02_Presentation_DARQA.pptx");
const D = JSON.parse(fs.readFileSync(path.join(__dirname, "deck_data.json"), "utf8"));
const P = Object.fromEntries(Object.entries(D.palette).map(([k, v]) => [k, v.replace("#", "")]));

// ---------------------------------------------------------------- nombres au format français
const NB = " ";
function n(x, dec = 0) {
  const [i, d] = Math.abs(x).toFixed(dec).split(".");
  const g = i.replace(/\B(?=(\d{3})+(?!\d))/g, NB);
  return (x < 0 ? "−" : "") + g + (d ? "," + d : "");
}
const k = (x) => n(x / 1000);                       // milliers
const M = (x, dec = 2) => n(x / 1e6, dec);          // millions
const pct = (x, dec = 0) => n(100 * x, dec) + NB + "%";
/** Typographie française : espace insécable avant ? ! ; : » % et unités, après «, entre groupes de chiffres. */
function fr(t) {
  if (typeof t !== "string") return t;
  return t.replace(/ (?=[?!;:»%])/g, NB).replace(/« /g, "«" + NB).replace(/(\d) (?=\d{3})/g, "$1" + NB)
    .replace(/(\d) (?=(MAD|MDH|M|k|\$))/g, "$1" + NB);
}
const frAll = (t) => Array.isArray(t) ? t.map((r) => ({ ...r, text: fr(r.text) })) : fr(t);

// ---------------------------------------------------------------- thème
const THEME = {
  name: "DARQA",
  headFontFace: "Georgia",
  bodyFontFace: "Segoe UI",
  colors: {
    dk1: P.bg, lt1: P.fg, dk2: P.bg2, lt2: P.muted,
    accent1: P.accent, accent2: P.line, accent3: P.muted, accent4: P.fg, accent5: P.bg2, accent6: P.line,
    hlink: P.accent, folHlink: P.muted,
  },
};
const MONO = "IBM Plex Mono";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";            // 13,333 x 7,5 pouces
pres.title = "DARQA, le bouclier anti-arnaque des TPE et PME marocaines";
pres.subject = "Atelier « Imaginez votre startup », soutenance du 14 décembre 2026";
pres.author = "Équipe DARQA";
pres.company = "Ingénierie IA et cybersécurité, 5e année";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
// alias lisibles : fond sombre (dk1), texte clair (lt1)
const K = { bg: C.text1, bg2: C.text2, fg: C.background1, muted: C.background2, accent: C.accent1, line: C.accent2 };

const W = 13.333, H = 7.5, MX = 0.65;      // marges latérales
const CW = W - 2 * MX;                       // largeur utile

// ---------------------------------------------------------------- layouts
pres.defineSlideMaster({
  title: "DARQA_TITRE",
  background: { color: K.bg },
  objects: [],
});
pres.defineSlideMaster({
  title: "DARQA_CONTENU",
  background: { color: K.bg },
  margin: [0.5, MX, 0.6, MX],
  objects: [
    { placeholder: { options: { name: "kicker", type: "body", x: MX, y: 0.45, w: 9, h: 0.3, fontFace: MONO, fontSize: 11,
      color: K.muted, charSpacing: 2, margin: 0, valign: "middle" }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: MX, y: 0.8, w: CW, h: 0.95, fontFace: "Georgia", fontSize: 34,
      color: K.fg, margin: 0, valign: "top", align: "left", bold: false }, text: "" } },
    { text: { text: "DARQA · IMAGINEZ VOTRE STARTUP · SOUTENANCE DU 14/12/2026",
      options: { x: MX, y: H - 0.48, w: 8, h: 0.25, fontFace: MONO, fontSize: 9, color: K.muted, charSpacing: 1.5, margin: 0, isTextBox: true } } },
  ],
  slideNumber: { x: W - MX - 0.8, y: H - 0.48, w: 0.8, h: 0.25, fontFace: MONO, fontSize: 9, color: K.muted, align: "right", margin: 0 },
});

// ---------------------------------------------------------------- aides de composition
let objN = 0;
const id = (s) => `${s}-${++objN}`;
function text(slide, t, o) {
  slide.addText(frAll(t), { isTextBox: true, margin: 0, fontFace: "Segoe UI", color: K.fg, fontSize: 15, valign: "top", objectName: id("txt"), ...o });
}
function mono(slide, t, o) {
  text(slide, t, { fontFace: MONO, fontSize: 10.5, color: K.muted, charSpacing: 1, ...o });
}
function rule(slide, x, y, w, color = K.line) {
  slide.addShape(pres.shapes.LINE, { x, y, w, h: 0, line: { color, width: 0.75 }, objectName: id("filet") });
}
function vrule(slide, x, y, h, color = K.line) {
  slide.addShape(pres.shapes.LINE, { x, y, w: 0, h, line: { color, width: 0.75 }, objectName: id("filet") });
}
function ring(slide, cx, cy, r, color = K.line, width = 0.75) {
  slide.addShape(pres.shapes.OVAL, { x: cx - r, y: cy - r, w: 2 * r, h: 2 * r, fill: { type: "none" }, line: { color, width }, objectName: id("anneau") });
}
// grand chiffre + légende
function stat(slide, x, y, w, value, label, { accent = false, size = 40, src } = {}) {
  text(slide, value, { x, y, w, h: size / 60, fontFace: MONO, fontSize: size, color: accent ? K.accent : K.fg });
  text(slide, label, { x, y: y + size / 60 + 0.08, w, h: 0.75, fontSize: 13.5, color: K.fg });
  if (src) mono(slide, src, { x, y: y + size / 60 + 0.85, w, h: 0.3, fontSize: 10 });
}
function content(section, kicker, title) {
  const s = pres.addSlide({ masterName: "DARQA_CONTENU", sectionTitle: section });
  s.addText(kicker, { placeholder: "kicker" });
  s.addText(fr(title), { placeholder: "title" });
  return s;
}
const notes = (s, who, time, body) => s.addNotes(`${who} · ${time}\n\n${body}`);
const TOP = 2.0;   // haut de la zone de contenu
const HAIR = [{ type: "solid", pt: 0.75, color: P.line }, { type: "none" }, { type: "solid", pt: 0.75, color: P.line }, { type: "none" }];
const cells = (rows) => rows.map((r) => r.map((c) => (typeof c === "string" ? { text: fr(c) } : { ...c, text: fr(c.text) })));

// ================================================================ 1. titre
pres.addSection({ title: "Ouverture" });
{
  const s = pres.addSlide({ masterName: "DARQA_TITRE", sectionTitle: "Ouverture" });
  // motif : la درقة est un bouclier rond ; trois anneaux concentriques en filet
  const cx = 10.45, cy = 2.95;
  ring(s, cx, cy, 2.3); ring(s, cx, cy, 1.65); ring(s, cx, cy, 1.0);
  text(s, "درقة", { x: cx - 1.0, y: cy - 0.42, w: 2.0, h: 0.84, fontSize: 40, align: "center", valign: "middle", color: K.muted, rtlMode: true, lang: "ar-MA" });
  mono(s, "ATELIER « IMAGINEZ VOTRE STARTUP » · PISTE PME · IA ET CYBERSÉCURITÉ", { x: MX, y: 0.6, w: 9, h: 0.3, fontSize: 11 });
  text(s, "DARQA", { x: MX - 0.05, y: 1.35, w: 7.4, h: 1.75, fontFace: "Georgia", fontSize: 120, charSpacing: -2, valign: "middle" });
  text(s, [
    { text: "Le bouclier anti-arnaque des TPE et PME marocaines, " },
    { text: "en darija.", options: { italic: true, color: K.accent } },
  ], { x: MX, y: 3.35, w: 7.2, h: 1.5, fontFace: "Georgia", fontSize: 30, lineSpacingMultiple: 1.05 });
  rule(s, MX, 5.6, CW);
  const team = [["MEMBRE A", "CEO et CFO"], ["MEMBRE B", "CTO"], ["MEMBRE C", "RSSI et PI"], ["MEMBRE D", "CMO"]];
  team.forEach(([a, b], i) => {
    const x = MX + i * (CW / 4);
    mono(s, a, { x, y: 5.8, w: 2.8, h: 0.28, color: K.fg });
    text(s, b, { x, y: 6.1, w: 2.8, h: 0.3, fontSize: 13, color: K.muted });
  });
  mono(s, "INGÉNIERIE IA ET CYBERSÉCURITÉ, 5E ANNÉE · RECHERCHE ET INNOVATION · PR. A. ABOUHILAL · 14/12/2026",
    { x: MX, y: 6.75, w: CW, h: 0.28, fontSize: 9.5 });
  notes(s, "Membre A", "0:15", "Bonjour. Nous sommes DARQA, « bouclier » en darija. Nous protégeons les TPE et PME marocaines contre les arnaques par message, là où elles arrivent : WhatsApp, SMS et e-mail. Membre D vous présente le problème.");
}

// ================================================================ 2. problème
pres.addSection({ title: "Problème" });
{
  const s = content("Problème", "02 · LE PROBLÈME", "Les arnaques arrivent chaque jour, personne ne les arrête");
  text(s, "Les dirigeants de TPE et PME marocaines, sans informaticien ni budget de sécurité, ne savent pas si leurs salariés reconnaîtront un SMS, un message WhatsApp ou un e-mail frauduleux. Une seule erreur peut coûter un virement, des données clients ou l'activité. Les offres existantes visent les grandes entreprises, en anglais ou en français.",
    { x: MX, y: TOP, w: 4.6, h: 3.1, fontSize: 16, lineSpacingMultiple: 1.2 });
  const gx = MX + 5.3, gw = 3.3;
  const cells = [
    ["6,4" + NB + "M", "tentatives de phishing bloquées au Maroc en 2024, par un seul éditeur", "KASPERSKY, 2024", false],
    ["2" + NB + "317", "attaques par organisation et par semaine au Maroc, contre 1" + NB + "963 dans le monde", "CHECK POINT, 2025", false],
    ["88" + NB + "%", "des violations subies par les PME impliquent un rançongiciel, contre 39" + NB + "% pour les grandes", "VERIZON DBIR 2025", true],
    ["62" + NB + "%", "des violations de données impliquent le facteur humain", "VERIZON DBIR 2026", false],
  ];
  cells.forEach(([v, l, src, acc], i) => {
    const x = gx + (i % 2) * (gw + 0.4), y = TOP + Math.floor(i / 2) * 2.05;
    rule(s, x, y, gw);
    stat(s, x, y + 0.18, gw, v, l, { accent: acc, size: 36, src });
  });
  rule(s, MX, 6.15, 4.6);
  mono(s, "PERSONA HYPOTHÉTIQUE, À VALIDER", { x: MX, y: 6.25, w: 4.6, h: 0.25, fontSize: 10 });
  text(s, "Dirigeante d'une fiduciaire de 8 personnes, Casablanca : faux messages « de la DGI », peur d'un faux virement.",
    { x: MX, y: 6.5, w: 4.6, h: 0.5, fontSize: 12, color: K.muted });
  notes(s, "Membre D", "1:30", "Les chiffres de menace sont massifs : 6,4 millions de tentatives de phishing bloquées en 2024 par un seul éditeur, plus d'attaques par organisation qu'en moyenne mondiale. Pour une PME, une violation, c'est souvent un rançongiciel : 88 %. Et dans 62 % des cas, la porte d'entrée est un humain. Précision honnête : ces chiffres mesurent des tentatives ou des violations, pas les PME marocaines directement. C'est pourquoi nous avons fait notre propre mesure. Notre persona, une dirigeante de fiduciaire, reste une hypothèse que nos entretiens doivent valider.");
}

// ================================================================ 3. preuve DMARC
{
  const s = content("Problème", "03 · NOTRE PREUVE", "La majorité des grands domaines marocains reste usurpable");
  text(s, "56,1" + NB + "%", { x: MX, y: TOP + 0.1, w: 4.4, h: 1.3, fontFace: MONO, fontSize: 80, color: K.accent });
  text(s, "32 des 57 grandes organisations mesurées n'empêchent pas l'envoi d'un e-mail qui usurpe leur adresse : aucune politique DMARC, ou observation seule.",
    { x: MX, y: TOP + 1.55, w: 4.3, h: 1.4, fontSize: 15, lineSpacingMultiple: 1.15 });
  text(s, "Si les grands acteurs sont exposés, les PME sans informaticien le sont au moins autant.",
    { x: MX, y: TOP + 3.05, w: 4.3, h: 0.9, fontFace: "Georgia", italic: true, fontSize: 16 });
  const cats = ["Aucune politique DMARC", "DMARC p=none (observation)", "DMARC p=quarantine", "DMARC p=reject"];
  const vals = [18, 14, 10, 15];
  s.addChart(pres.charts.BAR, [{ name: "Domaines", labels: cats.map((c, i) => `${c} · ${n(100 * vals[i] / 57, 1)}${NB}%`), values: vals }], {
    x: MX + 4.9, y: TOP, w: CW - 4.9, h: 3.4, barDir: "bar", catAxisOrientation: "maxMin", barGapWidthPct: 55,
    chartColors: [P.accent, P.accent, P.line, P.line],
    showValue: true, dataLabelPosition: "outEnd", dataLabelColor: P.fg, dataLabelFontSize: 14, dataLabelFontFace: "+mn-lt",
    catAxisLabelColor: P.fg, catAxisLabelFontSize: 13, catAxisLabelFontFace: "+mn-lt", catAxisLineShow: false,
    valAxisHidden: true, valAxisMaxVal: 21, valGridLine: { style: "none" }, catGridLine: { style: "none" },
    showLegend: false, showTitle: false, objectName: "graphique-dmarc",
  });
  mono(s, "ORANGE : USURPATION POSSIBLE. MESURE DE L'ÉQUIPE PAR DNS-OVER-HTTPS, 07/12/2026, N = 57 (BANQUES, ASSURANCES, TÉLÉCOMS, INDUSTRIE, ÉNERGIE, DISTRIBUTION...). NOMS NON PUBLIÉS. MÉTHODE : ANNEXE C DU DOSSIER.",
    { x: MX + 4.9, y: TOP + 3.6, w: CW - 4.9, h: 0.75, fontSize: 10, lineSpacingMultiple: 1.2 });
  notes(s, "Membre C", "1:00", "Faute de chiffre sur les PME marocaines, nous avons mesuré. Le 7 décembre, nous avons interrogé le DNS public de 57 grandes organisations marocaines. 18 n'ont aucune politique DMARC, 14 se contentent d'observer : 56,1 % laissent un fraudeur envoyer un e-mail à leur nom exact. Nous ne publions pas les noms : l'objectif est d'informer, pas d'exposer. Membre B vous présente la réponse.");
}

// ================================================================ 4. solution
pres.addSection({ title: "Solution" });
{
  const s = content("Solution", "04 · LA SOLUTION", "Trois outils, sans installation, en darija et en français");
  const cols = [
    ["DARQA SCAN · GRATUIT", "Votre domaine peut-il être usurpé ?", "Audit passif : SPF, DMARC, DNSSEC, HTTPS, en-têtes. Note sur 100 et correctifs en français et en darija."],
    ["DARQA COACH", "Ce message est-il une arnaque ?", "Analyse d'un message suspect en français, darija ou arabe, réponse explicable en quelques secondes. Micro-formations et simulations consenties sur WhatsApp."],
    ["DARQA CONFORMITÉ", "Êtes-vous en règle avec la loi 09-08 ?", "Kit prêt à l'emploi : registre, mentions, contrat de sous-traitance, procédure d'incident."],
  ];
  const cw = (CW - 2 * 0.45) / 3;
  cols.forEach(([kick, q, body], i) => {
    const x = MX + i * (cw + 0.45);
    rule(s, x, TOP, cw);
    mono(s, kick, { x, y: TOP + 0.18, w: cw, h: 0.28, color: K.fg });
    text(s, q, { x, y: TOP + 0.55, w: cw, h: 0.8, fontFace: "Georgia", fontSize: 20 });
    text(s, body, { x, y: TOP + 1.4, w: cw, h: 1.3, fontSize: 14, color: K.muted, lineSpacingMultiple: 1.15 });
  });
  // quatre critères du cours
  const y2 = 4.95;
  rule(s, MX, y2, 6.3);
  mono(s, "GRILLE DU COURS · NOTE SUR 5", { x: MX, y: y2 + 0.15, w: 6.3, h: 0.25 });
  [["Désirable", 4], ["Faisable", 4], ["Viable", 4], ["Responsable", 4]].forEach(([c, v], i) => {
    const x = MX + i * 1.6;
    text(s, String(v), { x, y: y2 + 0.5, w: 1.4, h: 0.65, fontFace: MONO, fontSize: 34 });
    text(s, c, { x, y: y2 + 1.15, w: 1.5, h: 0.3, fontSize: 13, color: K.muted });
  });
  text(s, "Seule piste sur six à obtenir au moins 4 sur chaque critère (16 sur 20).", { x: MX, y: y2 + 1.55, w: 6.3, h: 0.3, fontSize: 12, color: K.muted });
  // maturité technologique
  const tx = MX + 7.0, tw = CW - 7.0;
  rule(s, tx, y2, tw);
  mono(s, "MATURITÉ TECHNOLOGIQUE (TRL)", { x: tx, y: y2 + 0.15, w: tw, h: 0.25 });
  const steps = [["4", "aujourd'hui", "MVP validé en laboratoire", true], ["6", "mois 3", "pilote chez 5 PME", false], ["7", "vers le mois 9", "clients payants", false]];
  const sw = tw / 3;
  steps.forEach(([t, when, what, acc], i) => {
    const x = tx + i * sw;
    text(s, "TRL " + t, { x, y: y2 + 0.5, w: sw - 0.1, h: 0.65, fontFace: MONO, fontSize: 26, color: acc ? K.accent : K.fg });
    text(s, when, { x, y: y2 + 1.15, w: sw - 0.1, h: 0.3, fontSize: 13 });
    text(s, what, { x, y: y2 + 1.45, w: sw - 0.1, h: 0.3, fontSize: 12, color: K.muted });
  });
  notes(s, "Membre B", "1:15", "DARQA tient en trois outils. Le scan, gratuit, dit en une minute si un domaine peut être usurpé, avec les correctifs en français et en darija. Le coach analyse un message suspect et explique pourquoi il est dangereux. Le kit de conformité couvre la loi 09-08. Sur la grille du cours, c'est la seule de nos six pistes à obtenir au moins 4 sur chaque critère. Le MVP est au TRL 4 ; le pilote vise le TRL 6 au mois 3.");
}

// ================================================================ 5. démonstration
{
  const s = content("Solution", "05 · DÉMONSTRATION DU MVP", "Le MVP fonctionne aujourd'hui");
  const ih = 4.15, y = TOP - 0.05;
  const w1 = ih * (1324 / 1380), w2 = ih * (1344 / 1600);
  const x1 = MX, x2 = MX + w1 + 0.45;
  s.addImage({ path: path.join(ROOT, "assets", "deck_scan.png"), x: x1, y, w: w1, h: ih, altText: "Darqa Scan : audit du domaine public wikipedia.org, note 65 sur 100 et correctifs en français et en darija", objectName: "capture-scan" });
  s.addImage({ path: path.join(ROOT, "assets", "deck_coach.png"), x: x2, y, w: w2, h: ih, altText: "Darqa Coach : faux SMS de la CNSS en darija, risque 100 sur 100 et signaux expliqués", objectName: "capture-coach" });
  [[x1, w1], [x2, w2]].forEach(([x, w]) => s.addShape(pres.shapes.RECTANGLE, { x, y, w, h: ih, fill: { type: "none" }, line: { color: K.line, width: 0.75 }, objectName: id("cadre") }));
  mono(s, "FIG. A · DARQA SCAN : DOMAINE PUBLIC, NOTE 65/100, CORRECTIFS EN DARIJA", { x: x1, y: y + ih + 0.12, w: w1, h: 0.45, fontSize: 10 });
  mono(s, "FIG. B · DARQA COACH : FAUX SMS « CNSS » EN DARIJA, RISQUE 100/100", { x: x2, y: y + ih + 0.12, w: w2, h: 0.45, fontSize: 10 });
  const rx = x2 + w2 + 0.5, rw = W - MX - rx;
  const facts = [["10", "tests automatisés"], ["0", "message conservé après analyse"], ["10", "contrôles de domaine notés sur 100"]];
  facts.forEach(([v, l], i) => {
    const yy = y + i * 1.4;
    rule(s, rx, yy, rw);
    text(s, v, { x: rx, y: yy + 0.15, w: rw, h: 0.6, fontFace: MONO, fontSize: 30 });
    text(s, l, { x: rx, y: yy + 0.75, w: rw, h: 0.5, fontSize: 13, color: K.muted });
  });
  notes(s, "Membre B", "2:00", "Démonstration en direct ; une vidéo de secours est prête si le réseau manque. Un : je saisis un domaine public, le scan lit seulement le DNS et la page d'accueil, puis donne une note et les correctifs, en français et en darija. Deux : je colle un faux SMS de la CNSS écrit en darija. Le coach repère l'urgence, la demande de code, l'usurpation d'institution et le faux lien, et répond en darija : ne cliquez pas. Le message n'est jamais conservé. Ce qui n'est pas encore fait : WhatsApp Business, tableau de bord du dirigeant, paiement en ligne.");
}

// ================================================================ 6. hypothèses
{
  const s = content("Solution", "06 · CE QUE NOUS ALLONS MESURER", "Sept hypothèses, un seuil chacune, une règle de pivot");
  const head = ["#", "Hypothèse", "Seuil de validation", "Échéance"].map((t) => ({ text: t.toUpperCase(), options: { fontFace: MONO, fontSize: 10, color: K.muted, charSpacing: 1 } }));
  const rows = [
    ["H1", "Les dirigeants ont subi une tentative de fraude par message dans l'année", "≥ 6 sur 10 entretiens", "13/12/2026"],
    ["H2", "Le scan gratuit suscite l'intérêt", "≥ 30 % des scans suivis d'un contact", "Mois 2"],
    ["H3", "Les fiduciaires acceptent de prescrire", "≥ 2 sur 3 signent à 20 %", "Mois 3"],
    ["H4", "199 MAD par mois est un prix acceptable", "≥ 2 PME pilotes sur 5 signent une lettre d'intention", "Mois 3"],
    ["H5", "WhatsApp est un bon canal de formation", "≥ 60 % terminent 3 micro-formations en 4 semaines", "Mois 3"],
    ["H6", "DARQA change les comportements", "Taux de clic en simulation −30 % entre les semaines 1 et 8", "Mois 5"],
    ["H7", "Le coach est fiable", "Précision ≥ 85 %, faux positifs ≤ 10 % sur 200 messages", "Mois 2"],
  ].map((r) => r.map((t, j) => ({ text: t.replace(/ (?=[%≥≤])|(?<=[≥≤]) /g, NB), options: j === 0 || j === 3 ? { fontFace: MONO } : {} })));
  const tw = 8.75;
  s.addTable(cells([head, ...rows]), {
    x: MX, y: TOP - 0.05, w: tw, colW: [0.55, 3.7, 3.25, 1.25], fontFace: "Segoe UI", fontSize: 13, color: P.fg,
    border: HAIR, fill: { color: P.bg }, margin: [0.05, 0.08, 0.05, 0], valign: "middle",
    rowH: 0.56, objectName: "tableau-hypotheses",
  });
  const px = MX + tw + 0.5, pw = W - MX - px;
  rule(s, px, TOP - 0.05, pw, K.accent);
  mono(s, "RÈGLE DE PIVOT", { x: px, y: TOP + 0.12, w: pw, h: 0.28, color: K.accent });
  text(s, [
    { text: "Si H1 ou H4 échouent", options: { bold: true, breakLine: true } },
    { text: "offre vendue aux fiduciaires et aux assureurs (B2B2C) avant tout autre développement.", options: { color: K.muted, breakLine: true } },
    { text: " ", options: { fontSize: 8, breakLine: true } },
    { text: "Si H7 échoue", options: { bold: true, breakLine: true } },
    { text: "le coach reste un moteur de règles ; l'IA ne donne qu'un second avis.", options: { color: K.muted } },
  ], { x: px, y: TOP + 0.55, w: pw, h: 2.9, fontSize: 14, lineSpacingMultiple: 1.15 });
  notes(s, "Membre C", "0:45", "Nous ne présentons aucun résultat d'entretien : chaque hypothèse a un seuil et une date. Les deux qui décident tout sont H1, le problème vécu, et H4, le prix. Si l'une échoue, nous vendons aux fiduciaires et aux assureurs plutôt qu'aux PME directement. Si le coach n'atteint pas 85 % de précision, l'IA reste en second avis.");
}

// ================================================================ 7. marché
pres.addSection({ title: "Marché" });
{
  const s = content("Marché", "07 · MARCHÉ ET SEGMENTS", "380 230 entreprises à protéger, abordées par vagues");
  const sw = (CW - 2 * 0.45) / 3;
  const stats = [
    [n(D.n_pm), "entreprises personnes morales au Maroc en 2024, dont 86,1" + NB + "% des déclarantes ont moins de 10 salariés", "OMTPME, 2024", true],
    [n(D.tam / 1e6, 0) + NB + "M" + NB + "MAD", "plafond théorique annuel si chacune payait l'offre Essentiel (199 MAD × 12)", "CALCUL DE L'ÉQUIPE", false],
    [n(100 * D.clients["36"] / D.n_pm, 2) + NB + "%", "part visée fin 2029 : " + n(D.clients["36"]) + " clients. Le plan ne suppose pas de conquérir le marché", "HYPOTHÈSE DE L'ÉQUIPE", false],
  ];
  stats.forEach(([v, l, src, acc], i) => {
    const x = MX + i * (sw + 0.45);
    rule(s, x, TOP, sw);
    stat(s, x, TOP + 0.18, sw, v, l, { accent: acc, size: 36, src });
  });
  const y2 = 4.55;
  const waves = [
    ["VAGUE 1 · MOIS 4 À 12", "Fiduciaires, commerce et e-commerce, immobilier et notaires, agences de voyage", "joignables par les fiduciaires, sans données sensibles"],
    ["VAGUE 2 · MOIS 13 À 24", "Cabinets médicaux, écoles privées, transport, BTP et industrie", "après le test d'intrusion et la mise à jour CNDP"],
    ["VAGUE 3 · MOIS 25 ET SUIVANTS", "Coopératives agricoles, agents de paiement, associations", "en marque blanche, par API et contrats de réseau"],
  ];
  waves.forEach(([kick, who, cond], i) => {
    const x = MX + i * (sw + 0.45);
    rule(s, x, y2, sw);
    mono(s, kick, { x, y: y2 + 0.15, w: sw, h: 0.28, color: K.fg });
    text(s, who, { x, y: y2 + 0.5, w: sw, h: 0.85, fontSize: 15 });
    text(s, cond, { x, y: y2 + 1.4, w: sw, h: 0.5, fontSize: 12.5, color: K.muted });
  });
  notes(s, "Membre D", "1:15", "Notre population de référence : 380 230 entreprises personnes morales, dont une immense majorité de très petites structures. Si chacune payait l'offre d'entrée, ce serait 908 millions de dirhams par an ; ce n'est qu'un plafond théorique. Notre plan vise 398 clients fin 2029, soit 0,10 %. Nous commençons par les secteurs que les fiduciaires touchent déjà et qui ne traitent pas de données sensibles ; la santé et l'éducation viennent après le test d'intrusion.");
}

// ================================================================ 8. mise sur le marché
{
  const s = content("Marché", "08 · MISE SUR LE MARCHÉ ET CONCURRENCE", "Entrer gratuitement, vendre par les fiduciaires");
  const lw = 4.7;
  const ch = [
    ["SCAN GRATUIT", "Objectif au mois 12 : 1" + NB + "000 scans par mois, 25" + NB + "% de contacts, 3" + NB + "% de conversion"],
    ["FIDUCIAIRES", "Commission récurrente de 20" + NB + "% ; la moitié des clients supposée venir de ce canal"],
    ["ASSUREURS", "DARQA comme service de prévention, inclus ou remisé"],
    ["COMMUNAUTÉ", "Kit grand public libre, LinkedIn, événements CGEM et APEBI"],
  ];
  ch.forEach(([kick, body], i) => {
    const y = TOP + i * 1.12;
    rule(s, MX, y, lw);
    mono(s, kick, { x: MX, y: y + 0.13, w: lw, h: 0.26, color: K.fg });
    text(s, body, { x: MX, y: y + 0.43, w: lw, h: 0.62, fontSize: 13.5, color: K.muted });
  });
  const tx = MX + lw + 0.55, tw = W - MX - tx;
  const hdr = ["Acteur", "Darija", "Prix public PME", "Canal"].map((t) => ({ text: t.toUpperCase(), options: { fontFace: MONO, fontSize: 10, color: K.muted, charSpacing: 1 } }));
  const comp = [
    ["DARQA", "Oui", "199 MAD par mois", "Fiduciaires, scan gratuit"],
    ["KnowBe4", "Non trouvé", "Oui, en dollars", "Direct, revendeurs"],
    ["Cyber Guru (Casablanca)", "Non trouvé", "Non trouvé", "Direct"],
    ["DataProtect", "Non", "Non", "Direct"],
    ["Offres des opérateurs (MSSP)", "Non", "Non", "Force de vente"],
    ["ISSROAD", "Non trouvé", "Non", "Direct"],
  ].map((r, i) => r.map((t) => ({ text: t, options: i === 0 ? { bold: true, fill: { color: P.bg2 } } : {} })));
  s.addTable(cells([hdr, ...comp]), {
    x: tx, y: TOP - 0.05, w: tw, colW: [2.35, 1.15, 1.6, tw - 5.1], fontFace: "Segoe UI", fontSize: 13, color: P.fg,
    border: HAIR, fill: { color: P.bg }, margin: [0.05, 0.08, 0.05, 0.08], valign: "middle",
    rowH: 0.56, objectName: "tableau-concurrence",
  });
  mono(s, "« NON TROUVÉ » : ABSENT DE NOS SOURCES (SITES ET ARTICLES, DÉC. 2026), PAS ABSENT DU MARCHÉ.", { x: tx, y: TOP + 4.1, w: tw, h: 0.3, fontSize: 10 });
  notes(s, "Membre D", "1:15", "Le scan gratuit est notre porte d'entrée, sur le modèle de la croissance par le produit. Mais la vente se fait par ceux qui ont déjà la confiance des PME : les fiduciaires, rémunérées 20 % sur la durée du contrat, et les assureurs, qui ont intérêt à ce que leurs assurés soient formés. Face aux plateformes internationales et aux prestataires orientés grands comptes, nous n'avons trouvé aucune offre de sensibilisation en darija, avec un prix public pour PME.");
}

// ================================================================ 9. modèle économique
pres.addSection({ title: "Modèle" });
{
  const s = content("Modèle", "09 · MODÈLE ÉCONOMIQUE", "Trois offres, plus de 80 % de contribution chacune");
  const ue = D.ue, h = D.H;
  const offers = [
    ["ESSENTIEL", n(h.prix_E), "MAD HT par mois", "forfait TPE jusqu'à 10 postes", ue.E],
    ["PME", n(h.prix_P), "MAD HT par utilisateur et par mois", `moyenne retenue : ${h.postes_P} postes`, ue.P],
    ["PRO", n(h.prix_Pro), "MAD HT par utilisateur et par mois", `${h.postes_Pro} postes en moyenne, mise en service ${n(h.mes_Pro)}${NB}MAD`, ue.Pro],
  ];
  const ow = (CW - 2 * 0.45) / 3;
  offers.forEach(([name, price, unit, note, u], i) => {
    const x = MX + i * (ow + 0.45);
    rule(s, x, TOP, ow);
    mono(s, name, { x, y: TOP + 0.15, w: ow, h: 0.28, color: K.fg });
    text(s, price, { x, y: TOP + 0.5, w: ow, h: 0.85, fontFace: MONO, fontSize: 44, color: i === 0 ? K.accent : K.fg });
    text(s, unit, { x, y: TOP + 1.38, w: ow, h: 0.3, fontSize: 13 });
    text(s, note, { x, y: TOP + 1.68, w: ow, h: 0.3, fontSize: 12, color: K.muted });
    const lines = [
      ["Revenu par client et par mois", n(u.prix)],
      ["Contribution par mois", n(u.contrib)],
      ["Attrition mensuelle", n(100 * u.churn, 1) + NB + "%"],
      ["Valeur client sur 36 mois", n(u.ltv)],
      ["Valeur client / coût d'acquisition", n(u.ltv / D.cac_y2, 1)],
    ];
    lines.forEach(([l, v], j) => {
      const y = TOP + 2.1 + j * 0.4;
      rule(s, x, y, ow);
      text(s, l, { x, y: y + 0.06, w: ow - 1.2, h: 0.32, fontSize: 12.5, color: K.muted, valign: "middle" });
      text(s, v, { x: x + ow - 1.2, y: y + 0.06, w: 1.2, h: 0.32, fontFace: MONO, fontSize: 13, align: "right", valign: "middle" });
    });
  });
  mono(s, `MAD HT. CONTRIBUTION = PRIX − COMMISSION MOYENNE (10 %) − COÛT VARIABLE (${n(h.cout_poste, 1)} MAD PAR POSTE). COÛT D'ACQUISITION 2028 : ${n(h.marketing[1] * 12)} MAD / ${n(D.H.marketing[1] * 12 / D.cac_y2)} CLIENTS = ${n(D.cac_y2)} MAD. PRIX PME ALIGNÉ SUR KNOWBE4 (2,40 $ PAR POSTE). À VALIDER PAR H3 ET H4.`,
    { x: MX, y: 6.3, w: CW, h: 0.5, fontSize: 10, lineSpacingMultiple: 1.15 });
  notes(s, "Membre A", "1:15", `Trois offres. Essentiel, 199 dirhams par mois, forfaitaire, pour qu'une TPE n'ait pas à compter ses postes. PME, 25 dirhams par utilisateur, aligné sur le prix catalogue de KnowBe4 mais avec la darija, WhatsApp et l'audit. Pro, 35 dirhams avec simulations vocales et conformité. Le coût variable est plafonné à 2,5 dirhams par poste, une enveloppe prudente qui couvre l'IA et la messagerie. Même l'offre d'entrée rapporte 5,5 fois son coût d'acquisition sur 36 mois. Ce sont des hypothèses : H3 et H4 les testent.`);
}

// ================================================================ 10. plan financier
{
  const s = content("Modèle", "10 · PLAN FINANCIER SUR 36 MOIS", "Premier mois bénéficiaire en octobre 2029");
  const MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];
  const labels = D.tresorerie.map((_, i) => `${MOIS[i % 12]} ${27 + Math.floor(i / 12)}`);
  const cw = 8.2;
  s.addChart(pres.charts.LINE, [
    { name: "Trésorerie", labels, values: D.tresorerie.map((v) => Math.round(v / 1000)) },
    { name: "Chiffre d'affaires mensuel", labels, values: D.ca.map((v) => Math.round(v / 1000)) },
  ], {
    x: MX - 0.1, y: TOP - 0.1, w: cw, h: 4.15, chartColors: [P.accent, P.fg], lineSize: 2, lineDataSymbol: "none",
    catAxisLabelColor: P.muted, valAxisLabelColor: P.muted, catAxisLabelFontSize: 11, valAxisLabelFontSize: 11,
    catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", catAxisLabelFrequency: 6, catAxisLineShow: false,
    valAxisLineShow: false, valGridLine: { color: P.line, size: 0.75 }, catGridLine: { style: "none" }, valAxisLabelFormatCode: "# ##0",
    showLegend: true, legendPos: "t", legendColor: P.fg, legendFontSize: 12, legendFontFace: "+mn-lt",
    showTitle: false, objectName: "graphique-tresorerie",
  });
  mono(s, "MILLIERS DE MAD · JANVIER 2027 À DÉCEMBRE 2029 · FINANCEMENTS REÇUS AUX MOIS 1, 4, 10 ET 12", { x: MX, y: TOP + 4.1, w: cw, h: 0.28, fontSize: 10 });
  const rx = MX + cw + 0.45, rw = W - MX - rx;
  const ys = D.years;
  const kp = [
    ["Chiffre d'affaires 2027 · 2028 · 2029, MAD", `${k(ys.ca[0])}${NB}k · ${k(ys.ca[1])}${NB}k · ${M(ys.ca[2])}${NB}M`],
    ["Clients fin 2029", n(D.clients["36"])],
    ["Revenu annuel récurrent fin 2029", M(D.arr_end[2]) + NB + "M MAD"],
    ["Point bas de trésorerie, mois " + D.cash_min_month, n(D.cash_min) + NB + "MAD"],
    ["Marge brute 2029", pct(D.marge[2])],
  ];
  kp.forEach(([l, v], i) => {
    const y = TOP - 0.05 + i * 0.85;
    rule(s, rx, y, rw);
    text(s, v, { x: rx, y: y + 0.1, w: rw, h: 0.42, fontFace: MONO, fontSize: 20 });
    text(s, l, { x: rx, y: y + 0.5, w: rw, h: 0.3, fontSize: 12, color: K.muted });
  });
  notes(s, "Membre A", "1:15", `Le chiffre d'affaires passe de 77 000 dirhams en 2027 à 1,66 million en 2029, avec 398 clients. Le premier mois bénéficiaire est octobre 2029, le mois 34. Le risque principal est au mois 3 : la trésorerie descend à 30 600 dirhams avant le versement attendu du Tech Start ; nous le couvrons en ne versant les salaires des fondateurs qu'à partir du mois 4. Le classeur Excel reproduit ce modèle à l'identique et toutes les hypothèses y sont modifiables.`);
}

// ================================================================ 11. protection
pres.addSection({ title: "Protection" });
{
  const s = content("Protection", "11 · PROTECTION", "Fermer ce qui se copie, ouvrir ce qui fait venir");
  const lw = 6.6;
  const hdr = ["Actif", "Protection choisie", "Échéance"].map((t) => ({ text: t.toUpperCase(), options: { fontFace: MONO, fontSize: 10, color: K.muted, charSpacing: 1 } }));
  const pi = [
    ["Marque DARQA", "OMPIC, classes 9, 41 et 42, après recherche d'antériorité", "Mois 1"],
    ["Moteur de règles, prompts", "Secret d'affaires : accès restreint, accords de confidentialité", "Mois 1"],
    ["Code de la plateforme", "Droit d'auteur (loi 2-00), cession des droits par le pacte", "Mois 1"],
    ["Corpus de messages marocains", "Droit sur la compilation, secret, conditions des contributeurs", "Mois 2"],
    ["Procédé de notation", "Brevet de procédé à étudier (option à 40 000 MAD)", "Mois 18 à 20"],
    ["Outil darqa-scan · kit grand public", "Apache 2.0 · CC BY 4.0 : diffusion et acquisition", "Mois 3"],
  ].map((r) => r.map((t, j) => ({ text: t, options: j === 2 ? { fontFace: MONO, fontSize: 12 } : {} })));
  s.addTable(cells([hdr, ...pi]), {
    x: MX, y: TOP - 0.05, w: lw, colW: [2.05, 3.15, 1.4], fontFace: "Segoe UI", fontSize: 12.5, color: P.fg,
    border: HAIR, fill: { color: P.bg }, margin: [0.05, 0.08, 0.05, 0], valign: "middle",
    rowH: 0.6, objectName: "tableau-pi",
  });
  const rx = MX + lw + 0.55, rw = W - MX - rx;
  const blocks = [
    ["DONNÉES · LOI 09-08", [
      "Message analysé en mémoire, jamais conservé",
      "Déclaration préalable à la CNDP (art. 12)",
      "Transfert vers l'API d'IA : masquage avant envoi et autorisation CNDP (art. 43-44)",
    ]],
    ["DOUBLE USAGE", [
      "Simulations seulement sur un domaine dont la propriété est prouvée par DNS",
      "Aucune page ne collecte de mot de passe ; aucune sanction individuelle",
    ]],
  ];
  let y = TOP - 0.05;
  blocks.forEach(([kick, items]) => {
    rule(s, rx, y, rw);
    mono(s, kick, { x: rx, y: y + 0.13, w: rw, h: 0.26, color: K.fg });
    s.addText(items.map((t, i) => ({ text: t, options: { bullet: { indent: 14 }, breakLine: i < items.length - 1 } })),
      { x: rx, y: y + 0.45, w: rw, h: items.length * 0.5, fontSize: 13.5, color: K.fg, margin: 0, paraSpaceAfter: 4, valign: "top", isTextBox: true, objectName: id("liste") });
    y += 0.6 + items.length * 0.52;
  });
  mono(s, "LA SOUTENANCE EST UNE DIVULGATION PUBLIQUE : NI PONDÉRATIONS, NI PROMPTS, NI DÉTAIL DU PROCÉDÉ NE SONT PRÉSENTÉS.",
    { x: rx, y: y + 0.1, w: rw, h: 0.55, fontSize: 10, color: K.accent, lineSpacingMultiple: 1.2 });
  notes(s, "Membre C", "1:30", "Ce qui fait notre valeur, le moteur de règles, les prompts et le corpus de messages marocains, reste secret. La marque est déposée à l'OMPIC dès le mois 1. Le logiciel n'est pas brevetable en tant que tel au Maroc ; seul un procédé technique pourrait l'être, d'où une décision au mois 18 et notre prudence aujourd'hui : cette soutenance est une divulgation. À l'inverse, l'outil d'audit et le kit grand public sont ouverts, sous Apache 2.0 et CC BY : ils font connaître DARQA. Côté données, rien n'est conservé, et les simulations ne visent que des domaines dont le client prouve la propriété.");
}

// ================================================================ 12. demande
pres.addSection({ title: "Demande" });
{
  const s = content("Demande", "12 · LA DEMANDE", `2 MDH pour passer de 5 PME pilotes à ${n(D.clients["36"])} clients`);
  const fin = D.H.financement;
  const ext = fin.filter(([m]) => m > 1).reduce((a, [, , v]) => a + v, 0);
  text(s, n(ext / 1e6, 0) + NB + "MDH", { x: MX, y: TOP - 0.05, w: 5, h: 1.15, fontFace: MONO, fontSize: 64, color: K.accent });
  text(s, "de financement externe sur 12 mois, plus l'apport des fondateurs", { x: MX, y: TOP + 1.15, w: 5.2, h: 0.35, fontSize: 14, color: K.muted });
  const label = { 1: "Apport des fondateurs (capital)", 4: "Tech Start, Innov Invest", 10: "Seed : business angels, amorçage", 12: "Innov Risk, avance remboursable" };
  let y = TOP + 1.75;
  fin.forEach(([m, , v]) => {
    rule(s, MX, y, 5.4);
    mono(s, "M" + m, { x: MX, y: y + 0.08, w: 0.55, h: 0.3, fontSize: 11, valign: "middle" });
    text(s, label[m], { x: MX + 0.6, y: y + 0.08, w: 3.3, h: 0.3, fontSize: 13.5, valign: "middle" });
    text(s, n(v), { x: MX + 3.9, y: y + 0.08, w: 1.5, h: 0.3, fontFace: MONO, fontSize: 13.5, align: "right", valign: "middle" });
    y += 0.44;
  });
  rule(s, MX, y, 5.4, K.fg);
  text(s, "Total sur 36 mois, MAD", { x: MX + 0.6, y: y + 0.08, w: 3.3, h: 0.3, fontSize: 13.5, bold: true, valign: "middle" });
  text(s, n(D.financement_total), { x: MX + 3.9, y: y + 0.08, w: 1.5, h: 0.3, fontFace: MONO, fontSize: 13.5, bold: true, align: "right", valign: "middle" });
  // jalons
  const rx = MX + 6.2, rw = W - MX - rx;
  mono(s, "CE QUE L'ARGENT ACHÈTE", { x: rx, y: TOP - 0.05, w: rw, h: 0.28 });
  const ms = [
    ["Mois 3", "Pilote chez 5 PME, TRL 6, hypothèses H2 à H7 mesurées"],
    ["Mois 9", `Test d'intrusion externe, ${n(D.clients["9"])} clients, TRL 7`],
    ["Mois 24", `${n(D.clients["24"])} clients, revenu mensuel récurrent de ${n(D.mrr_end[1])} MAD`],
    ["Mois " + D.breakeven_month, "Premier mois bénéficiaire, octobre 2029"],
  ];
  ms.forEach(([when, what], i) => {
    const yy = TOP + 0.35 + i * 0.64;
    rule(s, rx, yy, rw);
    mono(s, when.toUpperCase(), { x: rx, y: yy + 0.12, w: 1.3, h: 0.3, color: K.fg, fontSize: 11 });
    text(s, what, { x: rx + 1.35, y: yy + 0.1, w: rw - 1.35, h: 0.55, fontSize: 13.5 });
  });
  const ty = TOP + 3.05;
  rule(s, rx, ty, rw);
  mono(s, "UNE ÉQUIPE, UN CRITÈRE CHACUN", { x: rx, y: ty + 0.13, w: rw, h: 0.26 });
  [["A · CEO, CFO", "Viable"], ["B · CTO", "Faisable"], ["C · RSSI, PI", "Responsable"], ["D · CMO", "Désirable"]].forEach(([who, crit], i) => {
    const x = rx + (i % 2) * (rw / 2), yy = ty + 0.45 + Math.floor(i / 2) * 0.6;
    text(s, who, { x, y: yy, w: rw / 2 - 0.1, h: 0.28, fontSize: 13.5 });
    text(s, crit, { x, y: yy + 0.28, w: rw / 2 - 0.1, h: 0.26, fontSize: 12, color: K.muted });
  });
  notes(s, "Membre A", "1:15", `Notre demande : 2 millions de dirhams de financement externe sur 12 mois, en trois temps. 200 000 dirhams du Tech Start pour le lancement, un seed de 1,2 million auprès de business angels et de fonds d'amorçage, puis l'avance remboursable Innov Risk, limitée à la moitié des apports. Cet argent couvre les pertes jusqu'à l'équilibre, atteint en octobre 2029, et laisse 965 000 dirhams de trésorerie de sécurité. Chaque membre de l'équipe porte un des quatre critères du cours et doit en apporter la preuve. Merci ; nous répondons à vos questions.`);
}

// ---------------------------------------------------------------- écriture puis thème
// pptxgenjs écrit la palette Office par défaut dans ppt/theme/theme1.xml : on y inscrit la palette
// DARQA pour que les couleurs du schéma (fond, texte, accent) se résolvent correctement.
async function applyTheme(file, theme) {
  const JSZip = require(require.resolve("jszip", { paths: [require.resolve("pptxgenjs")] }));
  const zip = await JSZip.loadAsync(fs.readFileSync(file));
  const part = "ppt/theme/theme1.xml";
  let xml = await zip.file(part).async("string");
  for (const [slot, hex] of Object.entries(theme.colors)) {
    const re = new RegExp("(<a:" + slot + ">)[^]*?(</a:" + slot + ">)");
    if (!re.test(xml)) throw new Error("emplacement de thème absent : " + slot);
    xml = xml.replace(re, `$1<a:srgbClr val="${hex}"/>$2`);
  }
  xml = xml.replace(/(<a:clrScheme name=")[^"]*/, "$1" + theme.name).replace(/(<a:theme [^>]*name=")[^"]*/, "$1" + theme.name);
  zip.file(part, xml);
  /* graphiques : PowerPoint refuse crossesAt="autoZero", la forme valide est <c:crosses val="autoZero"/> */
  for (const f of Object.keys(zip.files).filter((f) => /^ppt\/charts\/chart\d+\.xml$/.test(f))) {
    const c = await zip.file(f).async("string");
    zip.file(f, c.replace(/<c:crossesAt val="autoZero"\/>/g, '<c:crosses val="autoZero"/>'));
  }
  /* archive refaite sans entrées de dossier, que certains services en ligne refusent */
  const out = new JSZip();
  for (const name of Object.keys(zip.files).filter((f) => !zip.files[f].dir)) out.file(name, await zip.file(name).async("uint8array"), { createFolders: false });
  fs.writeFileSync(file, await out.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
}
(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("ok", OUT);
})().catch((e) => { console.error(e); process.exit(1); });
