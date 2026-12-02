# Yallah Services — vos premiers pas, sans jargon

> Ce guide remplace les liens `*.e2b.app` que je vous ai donnés : **ces URL ne sont pas
> des liens publics signés**, elles ne fonctionnent pas depuis votre navigateur. Voici
> comment ouvrir l'application et quoi faire des éléments « manquants ».
>
> **Sur PC (Windows / Mac / Linux)** : suivez plutôt **`INSTALLATION_PC.md`**, qui contient
> les scripts `Configurer Gmail.bat` et `Demarrer Yallah.bat`. Le présent guide explique
> le contexte et les autres fournisseurs.

---

## 1. Pourquoi vous êtes arrivé sur la documentation E2B

L'aperçu de cette session tourne dans un **bac à sable E2B**. Les adresses du type
`https://8000-id….e2b.app` ne sont accessibles que via le **panneau Aperçu d'Arena**,
qui ajoute une signature. Recopier l'adresse à la main ne marche pas : E2B vous renvoie
vers sa page de facturation. **N'utilisez plus ces liens.**

### Comment ouvrir l'application, concrètement

| Situation | Ce qu'il faut faire |
|---|---|
| **Vous êtes dans Arena** | Ouvrez le **panneau Aperçu** (à droite de la conversation), entrée **« Yallah Services »**. C'est le seul chemin fiable vers le bac à sable. |
| **Le panneau Aperçu affiche aussi E2B** | L'aperçu n'est pas disponible sur votre offre/session. Utilisez la solution locale ou Render ci-dessous. |
| **Vous avez un ordinateur** | Téléchargez le dépôt GitHub, puis dans un terminal : `python3 webapp.py --port 8000` et ouvrez `http://127.0.0.1:8000`. |
| **Vous voulez une adresse en ligne stable** | Déployez sur Render avec `render.yaml` (voir §4). |

> **Important :** l'aperçu Arena est une **démonstration**. Les secrets ne peuvent pas
> y être saisis de façon durable. Pour une vraie configuration, utilisez votre ordinateur
> ou Render.

---

## 2. Ce que signifient les « 17 éléments manquants »

La page Configuration ne sert **pas** à saisir les secrets. Elle **diagnostique** ce qui
manque dans l'environnement du serveur. Les valeurs se mettent :

- sur **Render** : *Dashboard → votre service → Environment → Add Environment Variable* ;
- sur **votre ordinateur** : `export NOM=valeur` avant de lancer `python3 webapp.py` ;
- avec **Docker** : un fichier `env` privé passé avec `--env-file`.

### Les 17 éléments, expliqués simplement

| Élément manquant | Qui le fournit | Où le mettre | Utile pour |
|---|---|---|---|
| `compte_admin` | **Vous** | `python3 manage.py user-add admin --role admin` | Protéger l'accès en production |
| `YALLAH_PUBLIC_URL` | Votre domaine | `YALLAH_PUBLIC_URL=https://votre-domaine` | Liens de désinscription, campagnes |
| `fournisseur_email`, `YALLAH_FROM_EMAIL` | **Gmail** ou Resend | voir §3 | Envoyer de vrais emails |
| `YALLAH_ENABLE_LIVE` | **Vous** | `=1` seulement après les tests | Autoriser les envois réels |
| `WHATSAPP_*` (5 variables) | Meta | voir §5 | Envoyer sur WhatsApp |
| `TAVILY_API_KEY`, `GROQ_API_KEY`, `YALLAH_RESEARCH_ENABLED` | Tavily et Groq | voir §5 | Recherche B2B autonome |
| `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_APP_SECRET`, `RESEND_WEBHOOK_SECRET` | Meta et Resend | voir §5 | Statuts de livraison et STOP |

**Vous n'avez pas besoin de tout faire maintenant.** Pour utiliser l'application en
préparation (fiches, messages, formulaire, pages SEO, CRM, simulations), **zéro
configuration est nécessaire**.

---

## 3. Le chemin le plus rapide : activer l'email avec votre Gmail

Votre compte Gmail connecté est **`johndoenooon@gmail.com`**. C'est l'adresse la plus
simple pour envoyer vos premiers emails réels, sans domaine ni carte bancaire.

### Étape A — créer un « mot de passe d'application » Google

1. Ouvrez **https://myaccount.google.com/security**.
2. Vérifiez que la **validation en deux étapes** est activée (obligatoire).
3. Ouvrez **https://myaccount.google.com/apppasswords**.
4. Nom : `Yallah Services` → **Créer**.
5. Google affiche **16 caractères** (souvent par groupes de 4). Copiez-les.
   ⚠️ Ne me les envoyez pas dans la conversation. Ne les mettez pas dans Git.

### Étape B — les 8 valeurs à configurer

```bash
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=johndoenooon@gmail.com
SMTP_PASSWORD=les-16-caracteres-google
YALLAH_FROM_EMAIL=johndoenooon@gmail.com

IMAP_HOST=imap.gmail.com
IMAP_PORT=993
IMAP_USER=johndoenooon@gmail.com
IMAP_PASSWORD=les-16-caracteres-google
```

### Étape C — où coller ces valeurs

**Sur Render :** *Environment* → ajoutez chaque ligne une par une (Name / Value), puis
*Manual Deploy → Deploy latest commit*.

**Sur votre ordinateur (macOS/Linux) :**

```bash
export SMTP_HOST=smtp.gmail.com
export SMTP_PORT=587
export SMTP_USER=johndoenooon@gmail.com
export SMTP_PASSWORD='les-16-caracteres-google'
export YALLAH_FROM_EMAIL=johndoenooon@gmail.com
export IMAP_HOST=imap.gmail.com
export IMAP_PORT=993
export IMAP_USER=johndoenooon@gmail.com
export IMAP_PASSWORD='les-16-caracteres-google'

python3 webapp.py --port 8000
```

### Étape D — tester sans envoyer d'email

```bash
python3 manage.py config-test smtp
python3 manage.py config-test imap
```

Attendu : `"ok": true` et « Connexion SMTP et authentification réussies — aucun message envoyé ».

### Étape E — envoyer un vrai email de test à vous-même

1. Ajoutez temporairement `YALLAH_ENABLE_LIVE=1`.
2. Dans l'application : **Acquisition autonome → Générer le digest → Envoyer le digest**
   (destinataire `johndoenooon@gmail.com`).
   Ou en ligne de commande :

```bash
YALLAH_ENABLE_LIVE=1 python3 manage.py daily-digest --send --email johndoenooon@gmail.com
```

3. Vérifiez la réception. En cas d'échec, lisez le message : mot de passe d'application
   invalide, 2FA désactivée, ou port bloqué.
4. Remettez `YALLAH_ENABLE_LIVE=0` tant que vous n'avez pas votre URL HTTPS.

> **Limites Gmail :** environ 500 destinataires/jour, délivrabilité moyenne pour de la
> prospection à froid. Pour un usage commercial régulier, passez à Resend avec un
> domaine professionnel (guide complet : `CONFIGURATION_EFFECTIVE.md`, §4).

---

## 4. Mettre l'application en ligne (recommandé pour la suite)

1. Connectez le dépôt GitHub à **https://dashboard.render.com** → *New → Blueprint*.
2. Render lit `render.yaml` et crée le service + le disque persistant.
3. Dans *Environment*, ajoutez les variables Gmail de §3.
4. Render fournit `RENDER_EXTERNAL_URL` (converti automatiquement en `YALLAH_PUBLIC_URL`
   par l'application) et génère `YALLAH_ADMIN_PASSWORD`.
5. Ouvrez l'URL Render, puis **Configuration** : la carte « Envoi d'emails » doit
   indiquer le fournisseur et l'expéditeur. Elle reste partielle tant que
   `YALLAH_ENABLE_LIVE=0` (simulation) — c'est le comportement attendu.
6. Créez votre compte admin : `python3 manage.py user-add admin --role admin`.

---

## 5. Le reste, plus tard

### WhatsApp (délai Meta de 1 à 3 jours)

1. **https://business.facebook.com** → compte Business + application.
2. Ajouter WhatsApp → numéro dédié → vérifier l'entreprise.
3. Créer un modèle avec **une seule variable** `{{1}}`.
4. Attendre l'approbation, puis renseigner :
   `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_TEMPLATE_NAME`,
   `WHATSAPP_TEMPLATE_LANGUAGE=fr`, `WHATSAPP_TEMPLATE_REVIEWED=1`.
5. Tester : `python3 manage.py config-test whatsapp`.

### Recherche B2B autonome

1. Clé Tavily : tableau de bord Tavily → `TAVILY_API_KEY`.
2. Clé Groq : **https://console.groq.com/keys** → `GROQ_API_KEY`.
3. `YALLAH_RESEARCH_ENABLED=1`, puis redémarrer.
4. Tester : `python3 manage.py config-test tavily` et `config-test groq`.

### Webhooks (plus tard)

- Meta : `https://votre-domaine/webhooks/meta` + `WHATSAPP_VERIFY_TOKEN` + `WHATSAPP_APP_SECRET`.
- Resend : `https://votre-domaine/webhooks/resend` + `RESEND_WEBHOOK_SECRET`.

---

## 6. Ce qu'il faut retenir

1. **Les liens e2b ne marchent pas** : utilisez le panneau Aperçu, ou installez/Render.
2. **La page Configuration ne saisit pas les secrets** : elle vous dit quoi mettre et où.
3. **Le plus simple maintenant** : Gmail (8 valeurs), puis `config-test smtp` et `config-test imap`.
4. **Ne me communiquez jamais** le mot de passe d'application : il se met uniquement
   dans l'environnement de votre serveur.
5. **Rien n'est bloqué** : l'application fonctionne déjà en préparation sans aucune clé.

---

## 7. Si vous voulez que je vous guide en direct

Dites-moi simplement :

- **« je suis sur Render »**, **« je suis sur mon ordinateur »** ou **« je reste dans Arena »** ;
- **« je commence par Gmail »** ou **« je commence par Resend »**.

Je vous donnerai alors la liste exacte, champ par champ, adaptée à votre situation — sans
jamais vous demander de secret dans la conversation.
