"""Moteur de mise en page des documents PDF (HTML imprime par Chromium, en-tetes et pagination par PyMuPDF).

Usage : un module de contenu construit un objet Doc (blocs HTML, figures numerotees, sections),
puis Doc.render(pdf) produit le PDF en deux passes pour renseigner les numeros de page
du sommaire et de la table des figures.
"""
from __future__ import annotations

import html
import re
from pathlib import Path

import fitz  # PyMuPDF
from playwright.sync_api import sync_playwright

from common import ACCENT, ACCENT_INK, LIGHT

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
PLEX = Path.home() / "AppData/Local/Microsoft/Windows/Fonts/IBMPlexMono-Regular.ttf"
PLEXF = fitz.Font(fontfile=str(PLEX))

CSS = f"""
@page {{ size: A4; margin: 24mm 19mm 22mm 19mm; }}
:root {{
  --bg: oklch(99% 0.005 240); --bg-2: oklch(96% 0.008 240); --fg: oklch(11% 0.012 240);
  --fg-muted: oklch(45% 0.013 240); --line: oklch(88% 0.010 240);
  --accent: oklch(72% 0.18 38); --accent-ink: oklch(55% 0.17 38); --accent-soft: oklch(85% 0.08 38);
  --font-sans: "Segoe UI", system-ui, sans-serif; --font-display: Georgia, serif;
  --font-mono: "IBM Plex Mono", Consolas, monospace;
}}
* {{ box-sizing: border-box; }}
html {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
body {{ margin: 0; font: 10pt/1.55 var(--font-sans); letter-spacing: -0.005em; color: var(--fg);
  background: #fff; hyphens: auto; text-align: left; font-kerning: normal; }}
p {{ margin: 0 0 2.4mm; orphans: 3; widows: 3; }}
.justify p, p.justify {{ text-align: justify; }}
a {{ color: var(--accent-ink); text-decoration: none; }}
h1, h2, h3, h4 {{ font-weight: 400; break-after: avoid; }}
h1 {{ font: 400 40pt/1.02 var(--font-display); letter-spacing: -0.02em; margin: 0 0 6mm; hyphens: manual; }}
h2 {{ font: 400 22pt/1.12 var(--font-display); letter-spacing: -0.01em; margin: 0 0 5mm; padding-top: 3mm;
  border-top: 1px solid var(--fg); }}
h2 .num {{ font: 500 8pt var(--font-mono); letter-spacing: .12em; color: var(--accent-ink); display: block;
  margin-bottom: 2mm; text-transform: uppercase; }}
h3 {{ font: 400 13.5pt/1.25 var(--font-display); margin: 6mm 0 2.5mm; }}
h4 {{ font: 600 8pt var(--font-mono); letter-spacing: .1em; text-transform: uppercase; color: var(--fg-muted); margin: 4mm 0 1.5mm; }}
.section {{ break-before: page; }}
.keep {{ break-inside: avoid; }}
.lead {{ font: 400 12.5pt/1.5 var(--font-display); color: var(--fg); margin-bottom: 5mm; }}
.cols {{ column-count: 2; column-gap: 8mm; column-fill: balance; }}
.cols p {{ text-align: justify; }}
.cols h3:first-child, .cols h4:first-child {{ margin-top: 0; }}
.mono {{ font-family: var(--font-mono); }}
.muted {{ color: var(--fg-muted); }}
.small {{ font-size: 8.5pt; }}
.cap {{ font: 500 7.5pt var(--font-mono); letter-spacing: .1em; text-transform: uppercase; color: var(--fg-muted); }}
ul, ol {{ margin: 0 0 3mm; padding-left: 5mm; }}
li {{ margin-bottom: 1mm; }}
table {{ width: 100%; border-collapse: collapse; margin: 2mm 0 4mm; font-size: 8.6pt; line-height: 1.42; }}
thead th {{ font: 500 7pt var(--font-mono); letter-spacing: .08em; text-transform: uppercase; color: var(--fg-muted);
  text-align: left; border-bottom: 1px solid var(--fg); padding: 1.6mm 2mm 1.6mm 0; vertical-align: bottom; }}
td {{ border-bottom: 1px solid var(--line); padding: 1.7mm 2mm 1.7mm 0; vertical-align: top; }}
tr {{ break-inside: avoid; }}
td.n, th.n {{ text-align: right; font-family: var(--font-mono); font-variant-numeric: tabular-nums; white-space: nowrap; }}
tr.total td {{ border-top: 1px solid var(--fg); font-weight: 600; }}
td.hl {{ color: var(--accent-ink); font-weight: 600; }}
.score {{ font-family: var(--font-mono); text-align: center; }}
.s5 {{ background: color-mix(in oklab, var(--accent) 42%, var(--bg)); }}
.s4 {{ background: color-mix(in oklab, var(--accent) 26%, var(--bg)); }}
.s3 {{ background: color-mix(in oklab, var(--accent) 13%, var(--bg)); }}
.s2 {{ background: var(--bg-2); }}
.s1 {{ background: var(--bg); }}
figure {{ margin: 3mm 0 5mm; break-inside: avoid; }}
figure img, figure svg {{ max-width: 100%; display: block; }}
figure.shot img {{ border: 1px solid var(--line); }}
figcaption {{ font: 400 7.5pt/1.45 var(--font-mono); color: var(--fg-muted); margin-top: 2mm; padding-top: 1.5mm;
  border-top: 1px solid var(--line); }}
figcaption b {{ font-weight: 600; color: var(--fg); letter-spacing: .08em; font-variant: small-caps; }}
.note {{ border-left: 2px solid var(--accent); padding: 1mm 0 1mm 4mm; margin: 3mm 0 4mm; font-size: 9pt; }}
.note .cap {{ display: block; margin-bottom: 1mm; color: var(--accent-ink); }}
.box {{ border: 1px solid var(--line); background: var(--bg-2); padding: 4mm 5mm; margin: 3mm 0 5mm; break-inside: avoid; }}
.pull {{ margin: 6mm 0; padding: 5mm 0; border-top: 1px solid var(--fg); border-bottom: 1px solid var(--line); break-inside: avoid; }}
.pull .big {{ font: 400 54pt/1 var(--font-display); letter-spacing: -0.03em; color: var(--fg); }}
.pull .big em {{ font-style: normal; color: var(--accent-ink); }}
.pull p {{ font: 400 12pt/1.45 var(--font-display); max-width: 125mm; margin-top: 2mm; }}
.kpis {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 0; border-top: 1px solid var(--fg); margin: 4mm 0 5mm; }}
.kpis.k4 {{ grid-template-columns: repeat(4, 1fr); }}
.kpi {{ padding: 3mm 4mm 3mm 0; border-bottom: 1px solid var(--line); }}
.kpi .v {{ font: 400 22pt/1.05 var(--font-display); letter-spacing: -0.01em; }}
.kpi .v.acc {{ color: var(--accent-ink); }}
.kpi .l {{ font-size: 8pt; color: var(--fg-muted); margin-top: 1mm; line-height: 1.35; }}
.keep {{ break-inside: avoid; }}
tr {{ break-inside: avoid; }}
.grid2 {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 6mm; }}
.grid3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 5mm; }}
.tag {{ font: 500 7pt var(--font-mono); letter-spacing: .08em; text-transform: uppercase; border: 1px solid var(--line);
  border-radius: 999px; padding: .3mm 2mm; color: var(--fg-muted); white-space: nowrap; }}
.tag.acc {{ border-color: var(--accent); color: var(--accent-ink); }}
pre, code {{ font-family: var(--font-mono); font-size: 8pt; }}
pre {{ background: var(--bg-2); border: 1px solid var(--line); padding: 3mm 4mm; white-space: pre-wrap; break-inside: avoid; }}
/* Sommaire et tables */
.toc {{ list-style: none; padding: 0; margin: 0 0 6mm; }}
.toc li {{ display: flex; align-items: baseline; gap: 2mm; border-bottom: 1px solid var(--line); padding: 1.5mm 0; margin: 0; }}
.toc li.l3 {{ padding-left: 7mm; font-size: 9pt; color: var(--fg-muted); }}
.toc .t {{ flex: 1; }}
.toc .pg {{ font-family: var(--font-mono); font-variant-numeric: tabular-nums; }}
.toc .no {{ font: 500 7.5pt var(--font-mono); color: var(--accent-ink); width: 13mm; flex: none; }}
h2, h3, figcaption {{ position: relative; }}
.anchor {{ position: absolute; right: 0; bottom: 0; font: 1px/1px var(--font-mono); color: var(--bg); white-space: nowrap; hyphens: none; letter-spacing: 0; }}
/* Couverture */
.cover {{ height: 249mm; display: flex; flex-direction: column; justify-content: space-between; position: relative; }}
.cover .top {{ display: flex; justify-content: space-between; font: 500 8pt var(--font-mono); letter-spacing: .14em; text-transform: uppercase; }}
.cover .brand {{ font: 400 15pt var(--font-mono); letter-spacing: .22em; }}
.cover .brand span {{ color: var(--accent); }}
.cover h1 {{ font-size: 50pt; max-width: 165mm; margin-bottom: 8mm; }}
.cover .rule {{ width: 34mm; height: 2px; background: var(--accent); margin: 0 0 8mm; }}
.cover .sub {{ font: 400 14pt/1.45 var(--font-display); max-width: 140mm; color: var(--fg-muted); }}
.cover dl {{ display: grid; grid-template-columns: 38mm 1fr; margin: 0; border-top: 1px solid var(--fg); }}
.cover dt, .cover dd {{ margin: 0; padding: 1.8mm 0; border-bottom: 1px solid var(--line); font: 400 8.5pt var(--font-mono); }}
.cover dt {{ color: var(--fg-muted); text-transform: uppercase; letter-spacing: .1em; font-size: 7.5pt; }}
.colophon {{ font: 400 8.5pt/1.6 var(--font-mono); }}
.colophon dt {{ color: var(--fg-muted); text-transform: uppercase; letter-spacing: .1em; font-size: 7.5pt; margin-top: 3mm; }}
.colophon dd {{ margin: 0; }}
"""


def esc(s: str) -> str:
    return html.escape(s, quote=False)


class Doc:
    def __init__(self, title: str, short: str, header_right: str):
        self.title, self.short, self.header_right = title, short, header_right
        self.blocks: list[str] = []
        self.sections: list[tuple[str, str, str, int]] = []  # (anchor, numero, titre, niveau)
        self.figs: list[tuple[str, str, str]] = []  # (anchor, numero, titre)
        self.fig_keys: dict[str, str] = {}
        self._n = 0

    # ------------------------------------------------------------------ blocs
    def add(self, *parts: str):
        self.blocks.extend(parts)

    def _anchor(self) -> str:
        self._n += 1
        return f"zq{self._n:03d}k"

    def h2(self, num: str, title: str, new_page: bool = True, kicker: str = "") -> str:
        a = self._anchor()
        self.sections.append((a, num, title, 2))
        cls = ' class="section"' if new_page else ""
        return (f'<div{cls}></div><h2><span class="num">{esc(kicker or num)}</span>{esc(title)}'
                f'<span class="anchor">{a}</span></h2>')

    def h3(self, title: str, toc: bool = False, num: str = "") -> str:
        if not toc:
            return f"<h3>{esc(title)}</h3>"
        a = self._anchor()
        self.sections.append((a, num, title, 3))
        return f'<h3>{esc(title)}<span class="anchor">{a}</span></h3>'

    def figure(self, key: str, title: str, body: str, source: str = "", cls: str = "") -> str:
        num = f"FIG. {len(self.figs) + 1:02d}"
        a = self._anchor()
        self.figs.append((a, num, title))
        self.fig_keys[key] = num
        src = f" Source : {esc(source)}" if source else ""
        return (f'<figure class="{cls}">{body}<figcaption><b>{num}</b> · {esc(title)}.{src}'
                f'<span class="anchor">{a}</span></figcaption></figure>')

    def ref(self, key: str) -> str:
        return f"{{{{FIG:{key}}}}}"

    # ------------------------------------------------------------------ rendu
    def toc_html(self, pages: dict[str, int] | None = None) -> str:
        pages = pages or {}
        rows = []
        for a, num, title, lvl in self.sections:
            rows.append(f'<li class="l{lvl}"><span class="no">{esc(num) if lvl == 2 else ""}</span>'
                        f'<span class="t">{esc(title)}</span><span class="pg">{pages.get(a, 0):02d}</span></li>')
        return '<ol class="toc">' + "".join(rows) + "</ol>"

    def tof_html(self, pages: dict[str, int] | None = None) -> str:
        pages = pages or {}
        rows = [f'<li class="l2"><span class="no">{num}</span><span class="t">{esc(t)}</span>'
                f'<span class="pg">{pages.get(a, 0):02d}</span></li>' for a, num, t in self.figs]
        return '<ol class="toc">' + "".join(rows) + "</ol>"

    def html(self, pages=None) -> str:
        body = "\n".join(self.blocks)
        body = body.replace("{{TOC}}", self.toc_html(pages)).replace("{{TOF}}", self.tof_html(pages))
        body = re.sub(r"\{\{FIG:(\w+)\}\}", lambda m: self.fig_keys[m.group(1)], body)
        body = typo(body)
        return (f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>{esc(self.title)}</title>'
                f"<style>{CSS}</style></head><body>{body}</body></html>")

    def render(self, pdf_path: Path, html_path: Path | None = None):
        html_path = html_path or pdf_path.with_suffix(".html")
        tmp = pdf_path.with_suffix(".pass1.pdf")
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            pages = None
            for pass_no in (1, 2):
                html_path.write_text(self.html(pages), encoding="utf-8")
                page.goto(html_path.as_uri())
                page.wait_for_load_state("networkidle")
                page.emulate_media(media="print")
                out = tmp if pass_no == 1 else pdf_path
                page.pdf(path=str(out), format="A4", print_background=True, prefer_css_page_size=True)
                if pass_no == 1:
                    pages = self._locate(out)
            browser.close()
        tmp.unlink(missing_ok=True)
        html_path.unlink(missing_ok=True)
        self._stamp(pdf_path)
        return pages

    def _locate(self, pdf: Path) -> dict[str, int]:
        found: dict[str, int] = {}
        doc = fitz.open(pdf)
        for i, pg in enumerate(doc):
            for tok in re.findall(r"zq\d{3}", pg.get_text()):  # le dernier caractere peut etre rogne
                found.setdefault(tok + "k", i + 1)
        doc.close()
        missing = [a for a, *_ in self.sections + self.figs if a not in found]
        if missing:
            raise RuntimeError(f"Ancres introuvables : {missing}")
        return found

    def _stamp(self, pdf: Path):
        """En-tete et pied de page (mono, filets), sauf sur la couverture ; supprime les ancres du texte."""
        doc = fitz.open(pdf)
        n = len(doc)
        fg = tuple(int(LIGHT["fg"][k:k + 2], 16) / 255 for k in (1, 3, 5))
        mu = tuple(int(LIGHT["muted"][k:k + 2], 16) / 255 for k in (1, 3, 5))
        ln = tuple(int(LIGHT["line"][k:k + 2], 16) / 255 for k in (1, 3, 5))
        ac = tuple(int(ACCENT[k:k + 2], 16) / 255 for k in (1, 3, 5))
        for i, pg in enumerate(doc):
            # efface les ancres techniques (texte de 1 px) par redaction
            for tok in set(re.findall(r"zq\d{3}k?", pg.get_text())):
                for rect in pg.search_for(tok):
                    pg.add_redact_annot(rect, fill=None)
            pg.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE, graphics=fitz.PDF_REDACT_LINE_ART_NONE)
            if i == 0:
                # grain de 4 % sur la couverture, pleine page : pose ici plutot qu'en CSS, car un calque
                # qui deborde des marges pousse Chromium a reduire toute la mise en page
                pg.insert_image(pg.rect, stream=_grain_png(), overlay=True)
                continue
            w, h = pg.rect.width, pg.rect.height
            pg.insert_font(fontname="plex", fontfile=str(PLEX))
            x0, x1 = 19 * 72 / 25.4, w - 19 * 72 / 25.4
            ytop, ybot = 15 * 72 / 25.4, h - 13 * 72 / 25.4
            pg.insert_text((x0, ytop), self.short.upper(), fontname="plex", fontsize=6.6, color=fg)
            rt = self.header_right.upper()
            tw = PLEXF.text_length(rt, fontsize=6.6)
            pg.insert_text((x1 - tw, ytop), rt, fontname="plex", fontsize=6.6, color=mu)
            pg.draw_line((x0, ytop + 4), (x1, ytop + 4), color=ln, width=0.6)
            pg.draw_line((x0, ybot - 9), (x1, ybot - 9), color=ln, width=0.6)
            pg.draw_line((x0, ybot - 9), (x0 + 22, ybot - 9), color=ac, width=1.2)
            left = "ING. IA & CYBER 5A · RECHERCHE ET INNOVATION · PR. A. ABOUHILAL · 2026-2027"
            pg.insert_text((x0, ybot), left, fontname="plex", fontsize=6.3, color=mu)
            num = f"{i + 1:02d} / {n:02d}"
            tw = PLEXF.text_length(num, fontsize=7.5)
            pg.insert_text((x1 - tw, ybot), num, fontname="plex", fontsize=7.5, color=fg)
        doc.set_metadata({"title": self.title, "author": "Équipe DARQA", "subject": "Atelier « Imaginez votre startup »",
                          "creator": "", "producer": ""})
        doc.save(pdf.with_suffix(".tmp.pdf"), garbage=4, deflate=True)
        doc.close()
        pdf.with_suffix(".tmp.pdf").replace(pdf)


NB = " "  # espace insecable (IBM Plex Mono n'a pas l'espace fine U+202F)
_SKIP = re.compile(r"(<style.*?</style>|<pre.*?</pre>|<code.*?</code>|<svg.*?</svg>|<[^>]+>)", re.S)


def typo(body: str) -> str:
    """Typographie francaise sur le texte seul : apostrophe courbe, espaces insecables avant : ; ! ? et dans les guillemets."""
    out = []
    for part in _SKIP.split(body):
        if not part or part.startswith("<"):
            out.append(part)
            continue
        t = re.sub(r"(?<=\w)'(?=\w)", "’", part)
        t = re.sub(r" ([:;!?»])", lambda m: NB + m.group(1), t)
        t = t.replace("« ", "«" + NB)
        out.append(t)
    return "".join(out)


def svg_inline(name: str) -> str:
    """Insere un SVG matplotlib en ligne (texte vectoriel, polices du document)."""
    s = (ASSETS / name).read_text(encoding="utf-8")
    s = s[s.index("<svg"):]
    return re.sub(r'<svg ([^>]*?)width="[^"]+" height="[^"]+"', r'<svg \1style="width:100%;height:auto"', s, count=1)


def img(name: str, width: str = "100%") -> str:
    return f'<img src="{(ASSETS / name).as_uri()}" style="width:{width}" alt="">'


def _grain_png(w: int = 1240, h: int = 1754, seed: int = 7) -> bytes:
    """Bruit noir semi-transparent (opacite moyenne 4 %), en PNG RGBA."""
    import io
    import numpy as np
    from PIL import Image
    rng = np.random.default_rng(seed)
    a = (rng.random((h, w)) * 0.08 * 255).astype("uint8")
    rgba = np.zeros((h, w, 4), dtype="uint8")
    rgba[..., 3] = a
    buf = io.BytesIO()
    Image.fromarray(rgba, "RGBA").save(buf, "PNG", optimize=True)
    return buf.getvalue()


def table(head: list[str], rows: list[list[str]], num_cols: tuple[int, ...] = (), cls: str = "", widths: list[str] | None = None,
          total_last: bool = False) -> str:
    cg = "".join(f'<col style="width:{w}">' for w in widths) if widths else ""
    th = "".join(f'<th class="{"n" if j in num_cols else ""}">{h}</th>' for j, h in enumerate(head))
    trs = []
    for i, r in enumerate(rows):
        tcls = ' class="total"' if total_last and i == len(rows) - 1 else ""
        tds = "".join(f'<td class="{"n" if j in num_cols else ""}">{c}</td>' for j, c in enumerate(r))
        trs.append(f"<tr{tcls}>{tds}</tr>")
    html = f'<table class="{cls}"><colgroup>{cg}</colgroup><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table>'
    # un tableau court ne se coupe pas entre deux pages ; un long se coupe entre deux lignes
    return f'<div class="keep">{html}</div>' if len(rows) <= 9 else html


__all__ = ["Doc", "svg_inline", "img", "table", "esc", "ACCENT", "ACCENT_INK"]
