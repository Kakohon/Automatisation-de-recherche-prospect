# Configuration effective — activer toutes les fonctionnalités

> Guide opérationnel pour passer de la **simulation sécurisée** aux **envois réels**,
> fournisseur par fournisseur. Chaque étape se vérifie dans l'interface (page
> **Configuration**) ou en ligne de commande, **sans envoyer de message de test**.
>
> Application : Yallah Services · Dépôt : `Kakohon/Automatisation-de-recherche-prospect`
> Bilan fonctionnel associé : [`BILAN_FONCTIONNEL.md`](BILAN_FONCTIONNEL.md)

---

## 0. Règles d'or avant de commencer

1. **Les secrets ne vont jamais dans Git, dans l'interface, ni dans une conversation.**
   Ils se saisissent uniquement dans l'environnement de l'hébergeur (Render → Environment,
   Docker `--env-file` hors dépôt, systemd, coffre-fort de secrets).
2. **Le serveur ne charge pas `.env` automatiquement.** `.env.example` est un modèle :
   il faut exporter les variables (`export NOM=valeur`) ou les injecter par la plateforme.
3. **`YALLAH_ENABLE_LIVE=1` se met en dernier**, après avoir testé chaque fournisseur.
   Tant qu'il vaut `0`, aucune campagne ne peut partir, même mal configurée.
4. **Un test de connexion n'envoie rien.** Les boutons de la page Configuration ouvrent
   une session ou lisent une ressource, puis se déconnectent.
5. **Sauvegardez la base avant toute activation** (`python3 manage.py backup`).

### Les trois modes de l'application

| Mode | Condition | Effet |
|---|---|---|
| Local de confiance | pas de compte admin ni de mot de passe, `YALLAH_ENV=development` | Tout est accessible sans authentification. **Ne jamais exposer sur Internet.** |
| Simulation sécurisée | admin + HTTPS, `YALLAH_ENABLE_LIVE=0` | Toutes les fonctions de préparation, aucun envoi réel. |
| Production réelle | admin + HTTPS + fournisseurs + `YALLAH_ENABLE_LIVE=1` | Envois réels, sous plafonds, consentements et validation humaine. |

---

## 1. Démarrage local en 5 minutes

```bash
# 1. Lancer le serveur (aucune dépendance Python à installer)
python3 webapp.py --port 8000
# ou double-clic : Lancer_Yallah.command (macOS/Linux) / Lancer_Yallah.bat (Windows)

# 2. Ouvrir http://127.0.0.1:8000
# 3. Créer un compte administrateur fort (16 caractères minimum)
python3 manage.py user-add admin --role admin

# 4. Vérifier la configuration détectée
python3 manage.py config-check
```

À ce stade, tout fonctionne **sans fournisseur** : fiches, messages préparés, formulaire
public, pages SEO, CRM, campagnes en simulation, digest généré.

> Sans compte ni `YALLAH_ADMIN_PASSWORD`, l'application est en mode local de confiance.
> Créez le compte avant de publier l'application.

---

## 2. Déploiement (choisir une option)

### Option A — Render, un clic (recommandé)

1. *Render → New → Blueprint* → connecter le dépôt GitHub.
2. Le fichier `render.yaml` crée :
   - le service `yallah-services` (plan **starter**, requis pour le disque) ;
   - le disque persistant `/var/data` et `YALLAH_DB=/var/data/yallah.sqlite3` ;
   - `YALLAH_ENV=production`, `YALLAH_AUTO_BACKUP=1`, `YALLAH_SITE_WEB` ;
   - `YALLAH_ADMIN_PASSWORD` **généré automatiquement** (visible dans *Environment*) ;
   - `YALLAH_PUBLIC_URL` déduit de `RENDER_EXTERNAL_URL`.
3. Attendre le déploiement, ouvrir l'URL `https://…onrender.com` : identifiant `admin`,
   mot de passe généré.
4. Ajouter les variables fournisseurs dans *Environment* (section 4 et suivantes), puis
   *Manual Deploy → Deploy latest commit* pour redémarrer.
5. Vérifier : `https://VOTRE-DOMAINE/api/health` puis la page **Configuration**.

> Le plan gratuit de Render met le service en veille : le worker de campagnes et le
> planificateur de recherche s'arrêtent avec lui. Utiliser le plan starter pour un usage réel.

### Option B — Docker

```bash
docker build -t yallah .
docker run -d --name yallah \
  -p 8000:8000 \
  -v yallah_data:/data \
  --env-file /chemin/prive/yallah.env \
  yallah
```

- `YALLAH_DB=/data/yallah.sqlite3` est déjà défini dans l'image.
- Placez un **reverse proxy TLS** (Caddy, Nginx, Traefik) devant le conteneur : l'application
  ne gère pas HTTPS elle-même.
- `YALLAH_PUBLIC_URL` doit être l'URL HTTPS publique du proxy.
- Le worker et le planificateur tournent dans le conteneur : un seul réplica, pas de scale horizontal.

### Option C — Serveur classique (systemd)

```ini
[Service]
WorkingDirectory=/opt/yallah
EnvironmentFile=/etc/yallah.env
ExecStart=/usr/bin/python3 webapp.py --port 8000
Restart=always
User=yallah
```

Variables dans `/etc/yallah.env` (permissions `600`, propriétaire root). Proxy TLS devant.

---

## 2 bis. Où ouvrir la page Configuration (chemin exact)

**Dans l'interface :** barre latérale gauche, **tout en bas**, entre
**« ⚙ Supervision »** et **« ◷ Historique »** → bouton **« ☰ Configuration »**.
La page n'apparaît que pour un compte de rôle **admin**.

**Par URL directe :** ajoutez `/configuration` à l'adresse de l'application :

- en local : `http://127.0.0.1:8000/configuration`
- en ligne : `https://votre-domaine/configuration`
- aperçu Arena de cette session : `https://8000-id5a4kkn73c7kzwzpmcsd.e2b.app/configuration`

**Sur la page :** 4 compteurs en haut, puis 10 cartes (Accès, Email, WhatsApp,
Webhooks, Recherche, Digest, Réseaux sociaux, Données, IA B2C, Site). Chaque carte
liste les variables, les étapes et les boutons **Tester**. Sur cet aperçu de
démonstration, le mode local de confiance est actif : pas de mot de passe. En
production, l'identifiant est `admin` avec le mot de passe défini côté serveur.

---

## 3. Accès, administrateur et URL publique (obligatoire)

| Variable | Valeur attendue | Pourquoi |
|---|---|---|
| `YALLAH_ENV` | `production` | Active les contrôles de démarrage (HTTPS + admin). |
| `YALLAH_ADMIN_PASSWORD` | ≥ 16 caractères, aléatoire | Compte `admin` de secours. Alternative : `manage.py user-add`. |
| `YALLAH_PUBLIC_URL` | `https://votre-domaine` | Liens de désinscription signés, callbacks. Sans query ni fragment. |
| `YALLAH_AUTO_BACKUP` | `1` | Sauvegarde quotidienne de la base. |
| `YALLAH_DB` | chemin persistant | Render `/var/data/…`, Docker `/data/…`. |

**Créer des comptes et des rôles :**

```bash
python3 manage.py user-add youssef --role commercial
python3 manage.py user-add recruteur1 --role recruteur
python3 manage.py user-add lecture1 --role lecture
```

Rôles : `admin`, `commercial`, `recrutement`, `recruteur`, `lecture`.
Le mot de passe est demandé interactivement (jamais sur la ligne de commande).

**Vérification :** `python3 manage.py config-check` doit montrer la section
« Accès, comptes et HTTPS » **Prêt** (sauf `YALLAH_ENV` informatif en local).

> En production, le serveur refuse de démarrer si `YALLAH_PUBLIC_URL` n'est pas HTTPS ou
> si aucun administrateur fort n'existe.

---

## 4. Email — deux options, une seule à choisir

### 4.1 Option recommandée : Resend

**Pourquoi :** domaine professionnel, clé dédiée serveur, webhooks de livraison/rebond,
bonne délivrabilité, pas de mot de passe de boîte personnelle.

**Étapes :**

1. Créer un compte sur Resend et ajouter votre **domaine d'envoi** (ex. `yallah.ma`).
2. Chez votre registrar DNS, ajouter les enregistrements fournis par Resend :
   - **SPF** (TXT) — autorise Resend à envoyer pour le domaine ;
   - **DKIM** (TXT) — signe les messages ;
   - recommandé : **DMARC** (TXT, `p=none` au début) sur `_dmarc`.
3. Attendre la vérification du domaine dans Resend (statut *Verified*).
4. Créer une **clé API** avec le droit d'envoi. Copier la clé (`re_…`).
5. Définir côté serveur :

```bash
export RESEND_API_KEY="re_..."
export YALLAH_FROM_EMAIL="Yallah Services <contact@yallah.ma>"
```

6. **Tester sans envoyer** : page Configuration → *Tester resend*, ou

```bash
python3 manage.py config-test resend
```

> Une clé « sending only » peut être refusée par le test de listing des domaines : ce
> n'est pas nécessairement une clé invalide. Un envoi contrôlé vers votre propre adresse,
> après activation, reste la preuve finale.

7. Webhook de livraison/rebond (recommandé, voir §8) : URL
   `https://VOTRE-DOMAINE/webhooks/resend`, secret `whsec_…` dans `RESEND_WEBHOOK_SECRET`.

### 4.2 Option rapide : Gmail / Google Workspace en SMTP

**Pourquoi :** aucun domaine à configurer, immédiat. **Limites :** quotas Google
(≈ 500 destinataires/jour en Gmail gratuit, ≈ 2 000 en Workspace, variables), délivrabilité moins bonne pour de la prospection
à froid, règles anti-spam Google, et l'adresse d'envoi doit être le compte ou un alias
autorisé. À réserver au **démarrage et aux échanges relationnels**, pas à des volumes.

1. Activer la **validation en deux étapes** sur le compte Google.
2. *Compte Google → Sécurité → Mots de passe des applications* → créer un mot de passe
   pour « Messagerie (IMAP/SMTP) ». Copier les **16 caractères**.
3. Définir :

```bash
export SMTP_HOST="smtp.gmail.com"
export SMTP_PORT="587"
export SMTP_USE_TLS="1"
export SMTP_USER="votre.adresse@gmail.com"
export SMTP_PASSWORD="motdepasseapplication16"
export YALLAH_FROM_EMAIL="Yallah Services <votre.adresse@gmail.com>"

# Réponses entrantes (optionnel mais utile)
export IMAP_HOST="imap.gmail.com"
export IMAP_PORT="993"
export IMAP_USER="votre.adresse@gmail.com"
export IMAP_PASSWORD="motdepasseapplication16"
```

4. Tester : page Configuration → *Tester smtp* puis *Tester imap*, ou
   `python3 manage.py config-test smtp` / `config-test imap`.

> **Si vous avez plusieurs comptes** : le mot de passe d'application est propre au compte.
> Ne réutilisez jamais votre mot de passe Google principal.
> Resend reste recommandé dès que le volume ou la délivrabilité comptent.

### 4.3 Autre SMTP professionnel

OVH, Infomaniak, Brevo, Mailjet, Proton Business… : mêmes variables
`SMTP_HOST/PORT/USER/PASSWORD/TLS` et `YALLAH_FROM_EMAIL` sur un domaine vérifié.
Vérifiez les quotas et l'authentification SPF/DKIM chez le fournisseur.

### 4.4 Réponses entrantes et STOP par email

- `IMAP_HOST/IMAP_USER/IMAP_PASSWORD` permettent d'importer les réponses.
- Import manuel : `python3 manage.py imap-poll`.
- **Pas encore planifié automatiquement** : à lancer par cron si nécessaire
  (`*/15 * * * * cd /opt/yallah && /usr/bin/python3 manage.py imap-poll`),
  en veillant à ne pas dupliquer les traitements.
- Les demandes d'arrêt reçues par email restent aussi enregistrables à la main via
  **Ne plus contacter**.

---

## 5. WhatsApp Business — Meta Cloud API

**Délai à prévoir :** vérification de l'entreprise et approbation du modèle par Meta,
généralement de quelques heures à quelques jours.

### 5.1 Obtenir les identifiants

1. Créer un **compte Meta Business** et une **application** (type Business).
2. Ajouter le produit **WhatsApp** et un **numéro d'expéditeur** (numéro dédié, pas un
   numéro personnel déjà utilisé sur l'application WhatsApp).
3. Vérifier l'entreprise et le numéro dans WhatsApp Manager.
4. Créer un **utilisateur système** (System User) avec accès à l'application, puis un
   **jeton permanent** (`WHATSAPP_ACCESS_TOKEN`). Un jeton temporaire expire en 24 h :
   ne l'utilisez pas en production.
5. Relever le **Phone number ID** (identifiant numérique, pas le numéro affiché) →
   `WHATSAPP_PHONE_NUMBER_ID`.
6. Vérifier la **version Graph** prise en charge par votre compte → `WHATSAPP_GRAPH_VERSION`
   (défaut `v23.0` du code ; adaptez si Meta impose une autre version).

### 5.2 Créer le modèle (template)

Le code envoie **un modèle avec une seule variable de corps**, sans média ni en-tête :

```
Bonjour, Yallah Services vous recontacte au sujet de votre demande.
{{1}}
Répondez STOP pour ne plus recevoir de messages.
```

- Catégorie : **Marketing** (ou Utilitaire selon l'usage réel — vérifier les règles Meta).
- Langue : `fr` (ou la langue réellement approuvée) → `WHATSAPP_TEMPLATE_LANGUAGE`.
- Nom technique : ex. `yallah_prise_en_charge` → `WHATSAPP_TEMPLATE_NAME`.
- Attendre le statut **Approuvé**.
- Vérifier que le contrat correspond bien : **une** variable, message généré + lien de
  désinscription passés sur une ligne. Puis seulement :

```bash
export WHATSAPP_ACCESS_TOKEN="EAAG..."
export WHATSAPP_PHONE_NUMBER_ID="123456789012345"
export WHATSAPP_GRAPH_VERSION="v23.0"
export WHATSAPP_TEMPLATE_NAME="yallah_prise_en_charge"
export WHATSAPP_TEMPLATE_LANGUAGE="fr"
export WHATSAPP_TEMPLATE_REVIEWED="1"
```

> `WHATSAPP_TEMPLATE_REVIEWED=1` est une **déclaration de vérification humaine**. Ne la
> mettez à 1 qu'après avoir contrôlé le modèle réellement approuvé.

### 5.3 Tester sans envoyer

Page Configuration → *Tester whatsapp*, ou :

```bash
python3 manage.py config-test whatsapp
```

Le test lit le nom vérifié et le numéro affiché via Graph API ; il n'envoie aucun message.

### 5.4 Règles appliquées par l'application

- Aucun envoi sans **opt-in WhatsApp explicite** documenté.
- Hors fenêtre de 24 h, **modèle approuvé obligatoire**.
- STOP entrant → blocage immédiat et définitif.
- Plafonds et anti-spam (jamais deux messages le même jour au même contact) dans le
  moteur autonome.

---

## 6. Recherche web B2B — Tavily + Groq

**But :** découvrir des **professionnels** publics (hôtels, restaurants, cliniques,
agences…), avec URL source, sans jamais collecter de particulier ni inventer de coordonnée.

1. Créer une clé **Tavily** (tableau de bord Tavily) → `TAVILY_API_KEY`.
2. Créer une clé **Groq** (console Groq) → `GROQ_API_KEY`.
3. Facultatif : choisir le modèle de classement → `GROQ_MODEL` (défaut
   `openai/gpt-oss-20b`).
4. Définir les plafonds :

```bash
export TAVILY_API_KEY="tvly-..."
export GROQ_API_KEY="gsk_..."
export YALLAH_RESEARCH_ENABLED="1"
export YALLAH_RESEARCH_MAX_PER_DAY="50"          # résultats examinés / jour, partagés
export YALLAH_RESEARCH_INTERVAL_HOURS="5"        # un cycle toutes les 5 h
export YALLAH_RESEARCH_QUERIES_PER_CYCLE="5"     # rotation des requêtes
```

5. Tester : page Configuration → *Tester tavily* et *Tester groq*.
6. Redémarrer. Le planificateur lance un cycle au démarrage puis toutes les 5 h ; le
   budget journalier est **persisté** et partagé entre les cycles.
7. Vérifier dans **Acquisition autonome** : les fiches apparaissent en « à vérifier »,
   avec la source. Aucun message n'est envoyé.

**Sécurité appliquée :** robots.txt, blocage des réseaux privés, domaines sociaux
interdits pour l'extraction, et exclusion des particuliers/candidats (corrigée et testée).

---

## 7. Daily Digest — rapport quotidien

Deux rapports coexistent :

| Rapport | Destinataires | Variables | Envoi |
|---|---|---|---|
| Prospection (moteur `prospector`) | email interne | `YALLAH_DIGEST_TO` + `RESEND_API_KEY`/`YALLAH_FROM_EMAIL` | `YALLAH_DIGEST_AUTO=1` ou `manage.py prospector-digest` |
| Acquisition (moteur autonome) | email et/ou WhatsApp | `YALLAH_DIGEST_EMAIL`, `YALLAH_DIGEST_WHATSAPP` | bouton **Envoyer le digest** ou `YALLAH_DIGEST_AUTO=1` |

Configuration minimale :

```bash
export YALLAH_DIGEST_EMAIL="proprietaire@votre-domaine.ma"
export YALLAH_DIGEST_WHATSAPP="+2126..."          # optionnel
export YALLAH_DIGEST_TO="proprietaire@votre-domaine.ma"
export YALLAH_DIGEST_HOUR="8"
export YALLAH_DIGEST_AUTO="1"
```

**Vérification :** panneau *Acquisition autonome* → *Générer le digest du matin* →
aperçu, puis *Envoyer le digest*. Le WhatsApp masque automatiquement les coordonnées
sensibles ; le détail complet reste dans l'email et l'interface.

> Sans `YALLAH_ENABLE_LIVE=1`, le digest peut être **généré et consulté** mais l'envoi
> est refusé. C'est volontaire.

---

## 8. Webhooks — statuts, rebonds et STOP

### 8.1 Meta (WhatsApp)

- URL de callback : `https://VOTRE-DOMAINE/webhooks/meta`
- Jeton de vérification : la valeur de `WHATSAPP_VERIFY_TOKEN` (chaîne libre choisie par vous)
- Secret d'application : `WHATSAPP_APP_SECRET` (vérifie `X-Hub-Signature-256`)
- Champs à s'abonner : `messages` (messages entrants + statuts)

```bash
export WHATSAPP_VERIFY_TOKEN="une-chaine-aleatoire-longue"
export WHATSAPP_APP_SECRET="secret-app-meta"
```

La poignée de main `GET /webhooks/meta` répond au challenge si le jeton correspond.
Un message entrant contenant STOP est traité immédiatement.

### 8.2 Resend

- URL : `https://VOTRE-DOMAINE/webhooks/resend`
- Secret de signature fourni par Resend (`whsec_…`) → `RESEND_WEBHOOK_SECRET`
- Événements utiles : `email.delivered`, `email.bounced`, `email.complained`, `email.failed`

```bash
export RESEND_WEBHOOK_SECRET="whsec_..."
```

Un rebond ou une plainte inscrit automatiquement le contact au registre des refus.

### 8.3 Tester les webhooks en local

Les fournisseurs exigent une URL **HTTPS publique**. Utilisez un tunnel (ngrok,
cloudflared) ou déployez d'abord sur Render, puis testez avec un événement de test fourni
par Resend/Meta. Vérifiez ensuite que les statuts changent dans **Campagnes** ou
**Supervision**.

---

## 9. Activation finale — checklist dans l'ordre

- [ ] `python3 manage.py config-check` : sections Accès, Email, Recherche prêtes
- [ ] `python3 manage.py config-test resend` (ou `smtp` + `imap`) : OK
- [ ] `python3 manage.py config-test whatsapp` : OK (si WhatsApp)
- [ ] `python3 manage.py config-test tavily` et `groq` : OK (si recherche)
- [ ] Destinataire du digest renseigné et testé (génération + envoi vers vous-même)
- [ ] Webhooks configurés et événement de test reçu
- [ ] Sauvegarde récente : `python3 manage.py backup`
- [ ] **Seulement maintenant** : `YALLAH_ENABLE_LIVE=1`, redémarrage
- [ ] Premier envoi contrôlé vers **votre propre adresse / votre propre WhatsApp**
- [ ] Vérifier la réception, la désinscription et le STOP sur ce test
- [ ] Vérifier `python3 manage.py config-check` : mode « réel autorisé »
- [ ] Ouvrir les campagnes sur un petit volume, surveiller rebonds et réponses

> **Retour arrière immédiat :** `YALLAH_ENABLE_LIVE=0` + redémarrage. Les campagnes en
> cours sont interrompues ; un envoi déjà accepté par le fournisseur ne peut pas être rappelé.

---

## 10. Audit, sauvegardes et exploitation

```bash
python3 manage.py config-check            # état complet
python3 manage.py check                   # intégrité de la base et version
python3 manage.py backup                  # sauvegarde immédiate
python3 manage.py restore FICHIER --confirm
python3 manage.py audit-export --format csv --out audit.csv
python3 manage.py daily-digest --date 2026-12-02
python3 manage.py autopilot-run           # dry-run
```

- Les sauvegardes contiennent des **données personnelles** : stockage privé, accès limité,
  durée de conservation définie.
- Le journal d'audit est exportable en CSV/JSON depuis l'interface (admin).
- La page **Supervision** affiche l'état du worker et des sauvegardes ; une erreur y est
  signalée en rouge.
- Un seul processus serveur doit utiliser la base à la fois.

---

## 11. Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Page Configuration : « Accès administrateur requis » | Connecté avec un rôle non admin | Utiliser le compte `admin` |
| Le serveur refuse de démarrer en production | `YALLAH_PUBLIC_URL` absent/non HTTPS ou admin < 16 caractères | Corriger les variables puis redémarrer |
| Aucun message « prêt » dans Prospects | Fiches non revérifiées aujourd'hui (règle de fraîcheur) | Bouton « Vérifié aujourd'hui » sur chaque fiche |
| Campagne bloquée « Configuration à compléter » | Fournisseur, live, admin, URL ou autorisation manquants | Lire les erreurs affichées et `config-check` |
| Email accepté mais non reçu | SPF/DKIM, spam, adresse invalide | Vérifier le domaine, les indésirables, le statut Resend |
| `config-test resend` : clé refusée | Clé « sending only » ou révoquée | Créer une clé avec droit de lecture des domaines, ou faire un envoi contrôlé |
| `config-test smtp` échoue | Mot de passe d'application absent, 2FA désactivée, port bloqué | Recréer le mot de passe d'application, vérifier 587/TLS |
| WhatsApp 401/403 | Jeton temporaire expiré ou mauvais Phone number ID | Jeton permanent (utilisateur système), ID numérique |
| WhatsApp refuse l'envoi | Modèle non approuvé, langue erronée, hors fenêtre 24 h | Vérifier le modèle et `TEMPLATE_LANGUAGE`, garder l'opt-in |
| Recherche inactive | `YALLAH_RESEARCH_ENABLED=0`, clés absentes, plafond atteint | Page Configuration, puis attendre le prochain cycle |
| Digest non envoyé | `YALLAH_ENABLE_LIVE=0` ou fournisseur absent | Tester le canal, générer puis envoyer manuellement |
| Webhooks en 403 | Signature ou jeton de vérification incorrect | Recopier les secrets exacts, vérifier l'URL HTTPS |
| Base perdue après redéploiement | Disque non persistant | Monter `/var/data` (Render starter) ou un volume Docker |
| Scheduler inactif | Processus arrêté (plan gratuit en veille) | Service maintenu en marche / plan payant |

---

## 12. Référence des variables par fonctionnalité

| Fonctionnalité | Variables indispensables | Variables utiles |
|---|---|---|
| Accès / production | `YALLAH_ENV`, admin, `YALLAH_PUBLIC_URL` | `YALLAH_AUTO_BACKUP`, `YALLAH_DB` |
| Email Resend | `RESEND_API_KEY`, `YALLAH_FROM_EMAIL` | `RESEND_WEBHOOK_SECRET` |
| Email SMTP | `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD`, `YALLAH_FROM_EMAIL` | `SMTP_PORT`, `SMTP_USE_TLS` |
| Réponses email | `IMAP_HOST`, `IMAP_USER`, `IMAP_PASSWORD` | `IMAP_PORT` |
| WhatsApp | `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_TEMPLATE_NAME`, `WHATSAPP_TEMPLATE_LANGUAGE`, `WHATSAPP_TEMPLATE_REVIEWED=1` | `WHATSAPP_GRAPH_VERSION`, `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_APP_SECRET` |
| Envois réels | `YALLAH_ENABLE_LIVE=1` | admin + URL HTTPS |
| Recherche web | `YALLAH_RESEARCH_ENABLED=1`, `TAVILY_API_KEY`, `GROQ_API_KEY` | `GROQ_MODEL`, plafonds |
| Digest | `YALLAH_DIGEST_EMAIL` et/ou `YALLAH_DIGEST_WHATSAPP` (+ `YALLAH_DIGEST_TO` pour la prospection) | `YALLAH_DIGEST_AUTO`, `YALLAH_DIGEST_HOUR` |
| Réseaux sociaux | jetons + `*_LEADS_APPROVED=1` | quotas sociaux |
| Contenus B2C CLI | `ANTHROPIC_API_KEY` | `YALLAH_MODEL` |
| Site officiel | — | `YALLAH_SITE_WEB`, `YALLAH_PUBLIC_URL` |

Les variables marquées « réservé » dans `.env.example` (Google Places, Brave, SerpAPI,
`SOCIAL_*_MAX_CALLS_PER_HOUR`, `YALLAH_WEB_MIN_INTERVAL`, `YALLAH_AUTO_REPLY`) **ne sont
pas lues** par cette version : ne perdez pas de temps à les renseigner.

---

## 13. Et Supabase / PostgreSQL ?

Le dépôt fournit `schema_postgresql.sql`, mais l'application fonctionne **exclusivement
en SQLite** : il n'y a ni pilote PostgreSQL, ni variable `DATABASE_URL`, ni couche
d'abstraction. Un projet Supabase n'est donc pas utilisé par le serveur.

- **Pour démarrer :** gardez SQLite sur un disque persistant. C'est testé, sauvegardé et
  suffisant pour des milliers de fiches.
- **Pour migrer plus tard :** c'est un chantier de développement (adaptation des requêtes
  SQLite `json_extract`/`INSERT OR REPLACE`, migrations, tests, sauvegardes), pas une
  simple configuration. À planifier avec un objectif clair : accès concurrent,
  multi-instances ou reporting externe.

---

## 14. Ce qu'il reste à faire ensuite

1. Choisir **Resend** ou **SMTP Gmail** (section 4) et tester.
2. Vérifier les **48 fiches B2B** du jour pour rendre les messages réellement prêts.
3. Décider de la priorité : email d'abord (rapide) ou WhatsApp d'abord (approbation Meta).
4. Programmer un **cron IMAP** si les réponses email doivent être importées automatiquement.
5. Définir la **durée de conservation** des données et la politique de sauvegarde.
6. Planifier, ou non, la migration PostgreSQL/Supabase.

Pour toute étape, le diagnostic intégré reste la source de vérité :

```bash
python3 manage.py config-check
```

et dans l'interface : **Configuration** (compte admin).
