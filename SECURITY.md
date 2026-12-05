# Sécurité du site ENGES SARL

## Choix de conception

- **Site statique** : aucune base de données, aucun code exécuté côté serveur, aucun mot de passe d'administration à voler.
- **Aucune ressource externe** : polices, images et scripts sont servis par le site lui-même. Pas de Google Fonts, pas de CDN, pas de traceur, pas de cookie.
- **Formulaire sans serveur** : le formulaire de contact compose un message dans le navigateur et l'ouvre dans WhatsApp ou la messagerie du visiteur. Aucune donnée n'est stockée ni transmise par le site. Champs validés et limités en longueur, caractères de contrôle retirés, champ piège anti-robots.
- **Aucun script ni style en ligne**, ce qui permet une politique CSP stricte.

## En-têtes HTTP appliqués

| En-tête | Effet |
|---|---|
| `Content-Security-Policy` | n'autorise que les fichiers du site ; bloque les scripts injectés, l'intégration dans un iframe, les envois de formulaire |
| `Strict-Transport-Security` | force HTTPS pendant un an |
| `X-Content-Type-Options: nosniff` | empêche l'interprétation détournée des fichiers |
| `X-Frame-Options: DENY` | empêche le détournement de clics (clickjacking) |
| `Referrer-Policy` | limite les informations transmises aux autres sites |
| `Permissions-Policy` | désactive caméra, micro, géolocalisation, paiement… |
| `Cross-Origin-Opener-Policy` / `Cross-Origin-Resource-Policy` | isole le site des autres origines |

Ils sont définis dans `src/static/_headers` (Cloudflare Pages, Netlify) et `src/static/.htaccess` (Apache). La CSP est aussi présente en balise meta dans chaque page.

## Règles pour la suite

- Ne jamais committer de clé API, de mot de passe ni de fichier `.env` (ignorés par `.gitignore`).
- Activer l'authentification à deux facteurs sur le compte GitHub et chez l'hébergeur.
- Si un jour un vrai formulaire avec serveur est ajouté : validation côté serveur, protection anti-spam, HTTPS obligatoire, et mise à jour de la CSP (`connect-src`, `form-action`).
- Renouveler la date `Expires` de `src/static/.well-known/security.txt` avant fin 2027.

## Signaler une faille

contact@enges-sarl.com
