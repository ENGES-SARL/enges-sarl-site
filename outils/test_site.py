#!/usr/bin/env python3
"""Tests du site dans un vrai navigateur (Playwright + Chrome).

- sert public/ en local avec les en-têtes de sécurité de public/_headers ;
- vérifie chaque page : HTTP 200, aucune erreur console, aucune violation CSP,
  aucune ressource externe chargée, liens internes valides ;
- teste le menu mobile et le formulaire de contact ;
- enregistre des captures dans outils/captures/.

Usage : python3 outils/build.py && python3 outils/test_site.py [chemin_chrome]
"""
import re
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import tempfile
from urllib.parse import urljoin, urlparse, unquote

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public"
SHOTS = ROOT / "outils" / "captures"
CHROME = sys.argv[1] if len(sys.argv) > 1 else None


def load_headers():
    headers, current = {}, None
    for line in (PUB / "_headers").read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line.startswith(" "):
            current = line.strip()
            headers[current] = []
        else:
            k, v = line.strip().split(":", 1)
            headers[current].append((k.strip(), v.strip()))
    return headers["/*"]


SEC_HEADERS = load_headers()


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        for k, v in SEC_HEADERS:
            if k != "Strict-Transport-Security":
                self.send_header(k, v)
        super().end_headers()

    def send_error(self, code, message=None, explain=None):
        if code == 404 and (PUB / "404.html").exists():
            body = (PUB / "404.html").read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().send_error(code, message, explain)

    def log_message(self, *a):
        pass


def main():
    # Servi sous un sous-dossier, comme sur GitHub Pages (utilisateur.github.io/enges-sarl-site/)
    tmp = Path(tempfile.mkdtemp())
    (tmp / "enges-sarl-site").symlink_to(PUB)
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(tmp)))
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    root = f"http://127.0.0.1:{port}"
    base = f"{root}/enges-sarl-site"
    SHOTS.mkdir(parents=True, exist_ok=True)
    pages = sorted(p.name for p in PUB.glob("*.html"))
    failures = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=CHROME) if CHROME else pw.chromium.launch()
        for label, vp, mobile in (("bureau", {"width": 1366, "height": 900}, False),
                                  ("mobile", {"width": 390, "height": 844}, True)):
            ctx = browser.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile)
            ctx.add_init_script("""
                window.__csp = [];
                document.addEventListener('securitypolicyviolation',
                  e => window.__csp.push(e.violatedDirective + ' ' + e.blockedURI));
            """)
            for name in pages:
                page = ctx.new_page()
                errors, external = [], []
                page.on("console", lambda m, errors=errors: m.type == "error" and errors.append(m.text))
                page.on("pageerror", lambda e, errors=errors: errors.append(str(e)))
                page.on("request", lambda r, external=external: not r.url.startswith(base)
                        and not r.url.startswith("data:") and external.append(r.url))
                resp = page.goto(f"{base}/{'' if name == 'index.html' else name}", wait_until="networkidle")
                if name != "404.html" and page.evaluate("document.styleSheets.length") == 0:
                    failures.append(f"[{label}] {name} : feuille de style non chargée")
                expected = 404 if name == "404.html" else 200
                if name == "404.html":
                    resp = page.goto(f"{base}/page-inexistante", wait_until="networkidle")
                if resp.status != expected:
                    failures.append(f"[{label}] {name} : HTTP {resp.status}")
                csp = page.evaluate("window.__csp")
                if name == "404.html":  # le 404 du document lui-même est attendu
                    errors = [e for e in errors if "status of 404" not in e]
                if errors:
                    failures.append(f"[{label}] {name} : erreurs console {errors}")
                if csp:
                    failures.append(f"[{label}] {name} : violations CSP {csp}")
                if external:
                    failures.append(f"[{label}] {name} : ressources externes {external}")
                overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                if overflow > 1:
                    failures.append(f"[{label}] {name} : débordement horizontal de {overflow}px")
                fonts_ok = page.evaluate("document.fonts.check('700 20px Sora')")
                if not fonts_ok:
                    failures.append(f"[{label}] {name} : police Sora non chargée")
                page.screenshot(path=str(SHOTS / f"{label}-{name.replace('.html', '')}.png"), full_page=True)
                page.close()
            ctx.close()

        # Liens internes
        ctx = browser.new_context()
        page = ctx.new_page()
        seen = set()
        for name in pages:
            if name == "404.html":
                continue
            page_url = f"{base}/{name}"
            page.goto(page_url)
            for href in page.eval_on_selector_all("a[href]", "els => els.map(e => e.getAttribute('href'))"):
                if href.startswith("/"):
                    failures.append(f"chemin absolu {href} (depuis {name}) : cassé sur GitHub Pages")
                    continue
                if not re.match(r"^[a-z]+:", href):
                    full = urljoin(page_url, href)
                    path, frag = urlparse(full).path, urlparse(full).fragment
                    if (path, frag) in seen:
                        continue
                    seen.add((path, frag))
                    r = page.request.get(root + path)
                    if r.status != 200:
                        failures.append(f"lien cassé {href} (depuis {name}) : {r.status}")
                    if frag:
                        target = path.split("/enges-sarl-site/", 1)[1] or "index.html"
                        html_text = (PUB / target).read_text()
                        if f'id="{frag}"' not in html_text:
                            failures.append(f"ancre introuvable {href} (depuis {name})")
        for f in ("robots.txt", "sitemap.xml", "site.webmanifest", ".well-known/security.txt"):
            if page.request.get(f"{base}/{f}").status != 200:
                failures.append(f"{f} inaccessible")

        # En-têtes de sécurité
        r = page.request.get(base + "/")
        for k in ("content-security-policy", "x-content-type-options", "x-frame-options", "referrer-policy"):
            if k not in r.headers:
                failures.append(f"en-tête {k} absent")

        # Menu mobile
        mctx = browser.new_context(viewport={"width": 390, "height": 844})
        mp = mctx.new_page()
        mp.goto(base + "/")
        if mp.is_visible("#nav a[href='services.html']"):
            failures.append("menu mobile : liens visibles avant ouverture")
        mp.click(".nav-toggle")
        if not mp.is_visible("#nav a[href='services.html']"):
            failures.append("menu mobile : ne s'ouvre pas")
        if mp.get_attribute(".nav-toggle", "aria-expanded") != "true":
            failures.append("menu mobile : aria-expanded non mis à jour")
        mp.keyboard.press("Escape")
        if mp.is_visible("#nav a[href='services.html']"):
            failures.append("menu mobile : Échap ne referme pas")
        mp.screenshot(path=str(SHOTS / "mobile-menu.png"))
        mctx.close()

        # Formulaire de contact
        page.goto(base + "/contact.html")
        page.click("button[type=submit]")
        for fld in ("nom", "tel", "service", "message"):
            if page.get_attribute(f"#{fld}", "aria-invalid") != "true":
                failures.append(f"formulaire : champ vide {fld} non signalé")
        page.fill("#nom", "Jean Test")
        page.fill("#tel", "abc")
        page.select_option("#service", "Énergie solaire ou backup")
        page.fill("#message", "Maison 4 chambres, 3 clims, je veux tenir 8 heures.")
        page.click("button[type=submit]")
        if page.get_attribute("#tel", "aria-invalid") != "true":
            failures.append("formulaire : téléphone invalide accepté")
        page.fill("#tel", "6 94 09 45 74")
        page.fill("#lieu", "Logpom, Douala")
        ctx.route("https://wa.me/**", lambda route: route.fulfill(status=200, body="ok"))
        with page.expect_popup() as pop:
            page.click("button[type=submit]")
        url = unquote(pop.value.url)
        for part in ("wa.me/237694094574", "Projet : Énergie solaire ou backup", "Lieu : Logpom, Douala",
                     "tenir 8 heures", "Jean Test — 6 94 09 45 74"):
            if part not in url:
                failures.append(f"formulaire WhatsApp : « {part} » absent de {url}")
        opener = pop.value.evaluate("window.opener === null")
        if not opener:
            failures.append("formulaire WhatsApp : window.opener non coupé")
        pop.value.close()
        page.evaluate("""() => { window.__nav = []; }""")
        mail_urls = []
        page.on("framenavigated", lambda f: mail_urls.append(f.url))
        page.on("request", lambda r: r.url.startswith("mailto:") and mail_urls.append(r.url))
        page.click("#send-mail")
        page.wait_for_timeout(500)
        status = page.text_content("#form-status")
        if "messagerie" not in status:
            failures.append(f"formulaire e-mail : statut inattendu « {status} »")
        # Champ piège rempli -> rien ne part
        page.goto(base + "/contact.html")
        page.fill("#nom", "Robot"); page.fill("#tel", "694094574")
        page.select_option("#service", "Électricité"); page.fill("#message", "message de robot automatique")
        page.evaluate("document.getElementById('site').value = 'spam'")
        popups = []
        page.on("popup", lambda p: popups.append(p))
        page.click("button[type=submit]")
        page.wait_for_timeout(500)
        if popups:
            failures.append("formulaire : le champ piège n'a pas bloqué l'envoi")
        browser.close()
    server.shutdown()

    if failures:
        print("ÉCHECS :")
        for f in failures:
            print(" -", f)
        sys.exit(1)
    print(f"OK — {len(pages)} pages × 2 formats, liens, en-têtes, menu mobile et formulaire testés.")


if __name__ == "__main__":
    main()
