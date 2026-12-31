#!/usr/bin/env python3
"""Teilbare Karten erzeugen. Neue Karte: Eintrag in KARTEN ergänzen, dann
    python3 scripts/karten.py
Braucht Playwright (pip install playwright)."""
import pathlib, urllib.parse
from html import escape
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = "https://www.rundfunkkritik.de"

KARTEN = [
  dict(id="ticker", rubrik="GEZ-Ticker · Rundfunkbeitrag", zahl="277 €",
       satz="Rundfunkbeitrag in jeder Sekunde", zusatz="Rund 23,9 Millionen Euro an jedem Tag.",
       quelle="Hochrechnung aus 8,72 Mrd. € Beitragserträgen 2025, Beitragsservice",
       ziel="/index.html", ziel_text="Zum Live-Ticker"),
  dict(id="beitrag", rubrik="Rundfunkbeitrag 2027", zahl="220,32 €",
       satz="kostet eine Wohnung im Jahr", zusatz="Das sind 18,36 Euro im Monat.",
       quelle="epd medien, Stand Dezember 2026. Urteil aus Karlsruhe steht aus",
       ziel="/BVerfG_Rundfunkbeitrag_Juni2026_Artikel.html", ziel_text="Zum Beitrag"),
  dict(id="gehalt", rubrik="ARD-Gehälter 2025", zahl="400.589 €",
       satz="Höchste Vergütung in der ARD-Liste", zusatz="SWR-Intendant Kai Gniffke, rund 33.400 Euro im Monat.",
       quelle="ARD-Angaben nach DWDL.de vom 02.11.2026",
       ziel="/ard-gehaltsliste-2025-intendanten.html", ziel_text="Zur Gehaltsliste"),
  dict(id="abgleich", rubrik="Meldedatenabgleich", zahl="455 Mio. €",
       satz="Mehrerträge 2023 gegenüber 2022", zusatz="Hauptursache laut Beitragsservice: der Abgleich 2022.",
       quelle="Beitragsservice, FAQ zum Jahresbericht 2023",
       ziel="/meldedatenabgleich-2026.html", ziel_text="Zum Meldedatenabgleich 2026"),
  dict(id="vollstreckung", rubrik="Offene Beiträge 2025", zahl="1,39 Mio.",
       satz="Vollstreckungsersuchen in einem Jahr", zusatz="2024 waren es 1,59 Millionen.",
       quelle="Beitragsservice, FAQ zum Jahresbericht 2025",
       ziel="/vollstreckung-beitragsservice.html", ziel_text="Zum Beitrag über die Vollstreckung"),
  dict(id="saeumnis", rubrik="Säumniszuschlag", zahl="+14,5 %",
       satz="Aufschlag auf ein verspätetes Quartal", zusatz="Mit Säumniszuschlag werden aus 55,08 Euro 63,08 Euro.",
       quelle="§ 11 Rundfunkbeitragssatzung: 1 Prozent, mindestens 8 €. Eigene Berechnung",
       ziel="/vollstreckung-beitragsservice.html", ziel_text="Zum Beitrag über die Vollstreckung"),
  dict(id="einzug", rubrik="Beitragseinzug 2025", zahl="191,4 Mio. €",
       satz="kostete das Einziehen des Beitrags", zusatz="Rund zwei Prozent der Beitragserträge.",
       quelle="Beitragsservice, Jahresbericht 2025, nach PC-Welt",
       ziel="/rundfunkbeitrag_relevanz_2026.html", ziel_text="Zum Rundfunkbeitrag"),
  dict(id="grimme", rubrik="Grimme-Preis", zahl="WDR + ZDF",
       satz="sind Gesellschafter des Grimme-Instituts", zusatz="Anteil: je zehn Prozent. Über die Preise entscheidet eine Jury.",
       quelle="Landesanstalt für Medien NRW, Beteiligungsbericht 2023",
       ziel="/preiskultur-oerr.html", ziel_text="Zur Preiskultur"),
]

FONTS = "".join(
  f"@font-face{{font-family:'{fam}';font-weight:{w};src:url('{(ROOT/'fonts'/f).as_uri()}')}}"
  for fam, w, f in [("P",700,"playfair-display-latin-700-normal.woff2"),
                    ("C",400,"crimson-pro-latin-400-normal.woff2"),
                    ("M",400,"jetbrains-mono-latin-400-normal.woff2"),
                    ("M",600,"jetbrains-mono-latin-600-normal.woff2")])

def bild_html(k, w, h):
    quer = w > h
    g = lambda a, b: a if quer else b
    return f"""<meta charset="utf-8"><style>{FONTS}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:{w}px;height:{h}px;background:#1a2744;color:#f5f0e8;font-family:C,serif;padding:{g(36,48)}px}}
.r{{height:100%;border:2px solid rgba(201,168,76,.55);padding:{g('40px 56px','64px 60px')};display:flex;flex-direction:column}}
.k{{font:600 {g(24,28)}px M;letter-spacing:.14em;text-transform:uppercase;color:#c9a84c}}
.m{{flex:1;display:flex;flex-direction:column;justify-content:center}}
.z{{font:600 {(g(140,150) if len(k['zahl']) < 11 else g(130,118))}px M;letter-spacing:-.04em;color:#fff;line-height:1.1;white-space:nowrap}}
.s{{font:700 {g(46,64)}px/1.2 P;margin-top:{g(14,30)}px}}
.strich{{width:110px;height:6px;background:#c0392b;margin:{g(22,40)}px 0}}
.t{{font-size:{g(32,42)}px;line-height:1.35}}
.q{{font-size:{g(21,27)}px;line-height:1.35;color:rgba(245,240,232,.65)}}
.u{{font:600 {g(24,28)}px M;margin-top:{g(14,26)}px}}
</style><div class="r"><div class="k">{escape(k['rubrik'])}</div><div class="m">
<div class="z">{escape(k['zahl'])}</div><div class="s">{escape(k['satz'])}</div><div class="strich"></div>
<div class="t">{escape(k['zusatz'])}</div></div><div class="q">Quelle: {escape(k['quelle'])}</div>
<div class="u">rundfunkkritik.de</div></div>"""

def seite(titel, beschreibung, pfad, bild, inhalt, noindex):
    robots = "noindex, follow" if noindex else "index, follow"
    return f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{escape(titel)}</title>
<meta name="description" content="{escape(beschreibung)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{URL}{pfad}">
<meta property="og:type" content="website">
<meta property="og:title" content="{escape(titel)}">
<meta property="og:description" content="{escape(beschreibung)}">
<meta property="og:url" content="{URL}{pfad}">
<meta property="og:image" content="{URL}/karten/{bild}-quer.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/fonts.css">
<style>
body{{margin:0;background:#faf7f2;color:#1c1c1c;font-family:'Crimson Pro',Georgia,serif;font-size:18px;line-height:1.6}}
main{{max-width:980px;margin:0 auto;padding:2rem 1.25rem}}
h1{{font-family:'Playfair Display',serif;color:#1a2744;margin:.5rem 0}}
a{{color:#1a2744}}
.raster{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(360px,100%),1fr));gap:2rem;margin-top:2rem}}
.raster img{{width:100%;height:auto;display:block}}
.knoepfe{{display:flex;flex-wrap:wrap;gap:.5rem;margin:.75rem 0}}
.knoepfe a,.knoepfe button{{font:inherit;font-size:.9rem;padding:.35rem .9rem;border:1px solid #1a2744;background:none;color:#1a2744;text-decoration:none;cursor:pointer}}
</style>
</head>
<body>
<main>
<a href="/index.html">← Rundfunkkritik.de</a>
{inhalt}
</main>
<footer style="text-align:center;padding:32px 16px;border-top:1px solid #d4c9b0;font-size:14px;color:#6b6b6b">
  <a href="/themen.html">Themen</a> &middot; <a href="/impressum.html">Impressum</a> &middot; <a href="/datenschutz.html">Datenschutz</a>
</footer>
<script src="/karten/teilen.js" defer></script>
</body>
</html>
"""

def block(k):
    link = f"{URL}/karten/{k['id']}.html"
    text = f"{k['zahl']} {k['satz']}"
    q = urllib.parse.quote
    return f"""<article>
<img src="/karten/{k['id']}-quadrat.png" width="1080" height="1080" alt="{escape(text + '. ' + k['zusatz'] + ' Quelle: ' + k['quelle'])}">
<div class="knoepfe">
<button type="button" hidden data-bild="/karten/{k['id']}-quadrat.png" data-text="{escape(text + ' ' + link)}">Bild teilen</button>
<a href="/karten/{k['id']}-quadrat.png" download>Herunterladen</a>
<a href="https://www.facebook.com/sharer/sharer.php?u={q(link, safe='')}" target="_blank" rel="noopener">Facebook</a>
<a href="https://www.pinterest.com/pin/create/button/?url={q(link, safe='')}&amp;media={q(URL + '/karten/' + k['id'] + '-pin.png', safe='')}&amp;description={q(text)}" target="_blank" rel="noopener">Pinterest</a>
<a href="https://wa.me/?text={q(text + ' ' + link)}" target="_blank" rel="noopener">WhatsApp</a>
<a href="https://t.me/share/url?url={q(link)}&amp;text={q(text)}" target="_blank" rel="noopener">Telegram</a>
<a href="https://twitter.com/intent/tweet?url={q(link)}&amp;text={q(text)}" target="_blank" rel="noopener">X</a>
</div>
<a href="{k['ziel']}">{escape(k['ziel_text'])}</a>
</article>"""

def main():
    out = ROOT / "karten"
    out.mkdir(exist_ok=True)
    tmp = out / "_tmp.html"
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        for k in KARTEN:
            for name, w, h in [("quadrat",1080,1080), ("quer",1200,630), ("pin",1000,1500)]:
                tmp.write_text(bild_html(k, w, h), encoding="utf-8")
                pg.set_viewport_size({"width": w, "height": h})
                pg.goto(tmp.as_uri()); pg.evaluate("document.fonts.ready")
                pg.screenshot(path=str(out / f"{k['id']}-{name}.png"))
        b.close()
    tmp.unlink()
    for k in KARTEN:
        (out / f"{k['id']}.html").write_text(seite(
            f"{k['zahl']} {k['satz']}", f"{k['zusatz']} Quelle: {k['quelle']}.",
            f"/karten/{k['id']}.html", k["id"],
            f'<h1>{escape(k["rubrik"])}</h1>\n<div class="raster">{block(k)}</div>\n<p><a href="/karten.html">Alle Karten</a></p>',
            True), encoding="utf-8")
    (ROOT / "karten.html").write_text(seite(
        "Karten zum Teilen – Rundfunkkritik.de", "Zahlen zum Rundfunkbeitrag als Karte, mit Quelle, zum Weiterschicken.",
        "/karten.html", "ticker",
        '<h1>Karten zum Teilen</h1>\n<p>Eine Zahl, eine Quelle, ein Klick. Für Instagram und TikTok: Bild herunterladen und in der App hochladen.</p>\n<div class="raster">' + "".join(map(block, KARTEN)) + "</div>",
        False), encoding="utf-8")

main()
