#!/usr/bin/env python3
"""Assemble le site ENGES SARL : src/ -> public/.

Chaque page de src/pages/ commence par un bloc d'en-tête :
    <!--
    title: ...
    description: ...
    nav: services | realisations | entreprise | contact | accueil | none
    path: services.html
    -->
L'en-tête et le pied de page communs sont dans src/layout.html.

Usage : python3 outils/build.py
Aucune dépendance : Python 3 standard uniquement.
"""
import hashlib
import html
import re
import shutil
from datetime import date
from pathlib import Path

BASE_URL = "https://www.enges-sarl.com"
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
OUT = ROOT / "public"
NAV_KEYS = ["services", "realisations", "entreprise", "contact"]

META_RE = re.compile(r"\A<!--\s*\n(.*?)\n-->\s*\n", re.S)


def parse(page_text, name):
    m = META_RE.match(page_text)
    if not m:
        raise SystemExit(f"{name} : bloc d'en-tête manquant")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    for key in ("title", "description", "nav", "path"):
        if key not in meta:
            raise SystemExit(f"{name} : champ « {key} » manquant")
    return meta, page_text[m.end():]


def version_hash():
    h = hashlib.sha256()
    for p in sorted((SRC / "assets").rglob("*")):
        if p.is_file():
            h.update(p.read_bytes())
    return h.hexdigest()[:10]


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(SRC / "assets", OUT / "assets")
    shutil.copytree(SRC / "static", OUT, dirs_exist_ok=True)

    layout = (SRC / "layout.html").read_text(encoding="utf-8")
    ver = version_hash()
    urls = []

    for page in sorted((SRC / "pages").glob("*.html")):
        meta, body = parse(page.read_text(encoding="utf-8"), page.name)
        out = layout
        repl = {
            "title": html.escape(meta["title"], quote=True),
            "description": html.escape(meta["description"], quote=True),
            "canonical": meta["path"],
            "base": BASE_URL,
            "version": ver,
            "content": body.rstrip(),
        }
        for key in NAV_KEYS:
            repl[f"cur_{key}"] = ' aria-current="page"' if meta["nav"] == key else ""
        for k, v in repl.items():
            out = out.replace("{{" + k + "}}", v)
        leftover = re.findall(r"\{\{\w+\}\}", out)
        if leftover:
            raise SystemExit(f"{page.name} : variables non remplacées {leftover}")
        (OUT / page.name).write_text(out, encoding="utf-8")
        if page.name != "404.html":
            urls.append(meta["path"])

    today = date.today().isoformat()
    items = "\n".join(
        f"  <url><loc>{BASE_URL}/{u}</loc><lastmod>{today}</lastmod></url>" for u in urls
    )
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{items}\n</urlset>\n",
        encoding="utf-8",
    )
    print(f"{len(urls) + 1} pages générées dans {OUT.relative_to(ROOT)}/ (version {ver})")


if __name__ == "__main__":
    main()
