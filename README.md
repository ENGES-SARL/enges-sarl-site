# Site web ENGES SARL

Site vitrine d'ENGES SARL (Douala) — *Construire · Connecter · Durer*.
Site **statique** : HTML, CSS et un petit script, sans framework, sans base de données, sans serveur applicatif, sans service tiers. Rien à pirater côté serveur, rien à mettre à jour côté dépendances.

## Arborescence

```
src/
  layout.html        en-tête, menu et pied de page communs
  pages/             une page = un fichier (accueil, services, réalisations, entreprise, contact, mentions légales, 404)
  assets/            css, js, polices (auto-hébergées), images
  static/            fichiers copiés tels quels (_headers, .htaccess, robots.txt, security.txt…)
public/              site généré, prêt à mettre en ligne (ne pas modifier à la main)
outils/build.py      génère public/ à partir de src/
outils/test_site.py  tests dans un vrai navigateur
ressources/          logo original et versions détourées
```

## Modifier le site

1. Modifier le texte dans `src/pages/…` (ou `src/layout.html` pour le menu et le pied de page).
2. Régénérer : `python3 outils/build.py`
3. Tester : `python3 outils/test_site.py` (nécessite `pip install playwright` puis `playwright install chromium`).

## Mettre en ligne

Le dossier à publier est **`public/`**.

| Hébergement | Réglage | En-têtes de sécurité |
|---|---|---|
| Cloudflare Pages (gratuit, recommandé) | Dossier de sortie : `public`, commande de build : `python3 outils/build.py` | appliqués via `public/_headers` |
| Netlify (gratuit) | Publish directory : `public` | appliqués via `public/_headers` |
| Hébergement Apache (mutualisé, cPanel) | Envoyer le contenu de `public/` dans `public_html/` | appliqués via `public/.htaccess` |
| GitHub Pages | Possible, mais les en-têtes HTTP ne sont pas configurables (la CSP passe par la balise meta) | partiels |

Après la mise en ligne : compléter l'hébergeur dans `src/pages/mentions-legales.html`, puis vérifier le score sur https://securityheaders.com et https://observatory.mozilla.org.

## Sécurité

Voir [SECURITY.md](SECURITY.md).
