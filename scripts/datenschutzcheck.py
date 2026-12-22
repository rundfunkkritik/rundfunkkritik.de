#!/usr/bin/env python3
"""Datenschutz-Prüfung: Keine Seite darf beim Öffnen Inhalte von fremden Servern laden.

Die Datenschutzerklärung verspricht, dass Schriften, Skripte und Bilder vom eigenen
Server kommen. Gemeldet werden daher Google Fonts, Google Analytics, fremde Skripte,
Bilder und Stylesheets sowie sofort ladende Videos (iframe).
Normale Links (<a href>) sind erlaubt.

Aufruf: python3 -I scripts/datenschutzcheck.py
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EIGENE = {"rundfunkkritik.de", "www.rundfunkkritik.de", "dunkelfeld.report", "www.dunkelfeld.report"}
FREMD = re.compile(r"^\s*(?:https?:)?//([^/\s?#:]+)", re.I)
CSS = re.compile(r"""(?:@import\s+(?:url\()?|url\()\s*['"]?((?:https?:)?//[^'")\s]+)""", re.I)
TRACKER = re.compile(r"googletagmanager\.com|google-analytics\.com|fonts\.googleapis\.com|fonts\.gstatic\.com", re.I)
LADEN = {"stylesheet", "preconnect", "dns-prefetch", "preload", "prefetch", "modulepreload", "icon",
         "apple-touch-icon", "manifest"}


def fremder_host(url):
    m = FREMD.match(url or "")
    host = m.group(1).lower() if m else ""
    return host if host and host not in EIGENE else ""


class Seite(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.funde = []
        self.in_style = False
        self.in_script = False

    def melde(self, art, url, zeile=None):
        host = fremder_host(url)
        if host:
            self.funde.append((zeile or self.getpos()[0], f"{art} lädt von {host}"))

    def css(self, text, art):
        start = self.getpos()[0]
        for m in CSS.finditer(text or ""):
            self.melde(art, m.group(1), start + text.count("\n", 0, m.start()))

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.in_style = tag == "style"
        self.in_script = tag == "script"
        if tag == "link" and LADEN & set((a.get("rel") or "").lower().split()):
            self.melde("<link>", a.get("href"))
        if tag in {"script", "iframe", "img", "audio", "video", "source", "embed", "track", "input"}:
            self.melde(f"<{tag}>", a.get("src"))
        if tag == "video":
            self.melde("<video poster>", a.get("poster"))
        if tag == "object":
            self.melde("<object>", a.get("data"))
        for teil in (a.get("srcset") or "").split(","):
            self.melde("srcset", teil)
        self.css(a.get("style"), "style-Attribut")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.in_style = self.in_script = False

    def handle_endtag(self, tag):
        self.in_style = self.in_script = False

    def handle_data(self, data):
        if self.in_style:
            self.css(data, "CSS")
        elif self.in_script:
            for m in TRACKER.finditer(data):
                self.funde.append((self.getpos()[0] + data.count("\n", 0, m.start()), f"Skript nutzt {m.group(0)}"))


def pruefe(pfad):
    text = pfad.read_text(encoding="utf-8", errors="replace")
    if pfad.suffix == ".html":
        s = Seite()
        s.feed(text)
        s.close()
        return s.funde
    funde = []
    if pfad.suffix == ".css":
        for m in CSS.finditer(text):
            host = fremder_host(m.group(1))
            if host:
                funde.append((text.count("\n", 0, m.start()) + 1, f"CSS lädt von {host}"))
    else:
        for m in TRACKER.finditer(text):
            funde.append((text.count("\n", 0, m.start()) + 1, f"Skript nutzt {m.group(0)}"))
    return funde


def main():
    dateien = [p for p in sorted(ROOT.rglob("*")) if p.suffix in {".html", ".css", ".js"}
               and not {".git", "node_modules", "vendor", "scripts"} & set(p.relative_to(ROOT).parts)]
    anzahl = 0
    for p in dateien:
        for zeile, text in sorted(set(pruefe(p))):
            anzahl += 1
            name = p.relative_to(ROOT).as_posix()
            print(f"::error file={name},line={zeile},title=Datenschutz::{text}")
    print(f"{len(dateien)} Dateien geprüft, {anzahl} Verstöße.")
    if anzahl:
        print("Lösung: Schriften über /fonts.css einbinden, Skripte und Bilder ins eigene Repo legen, "
              "Videos nur verlinken oder erst nach Klick laden.")
    return 1 if anzahl else 0


if __name__ == "__main__":
    sys.exit(main())
