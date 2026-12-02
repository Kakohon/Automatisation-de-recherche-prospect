# Bilan fonctionnel — Yallah Services

> **Date du bilan :** 2 décembre 2026 · **Dépôt :** `Kakohon/Automatisation-de-recherche-prospect`
> **Branche auditée :** `arena/2c563fed-automatisation-de-recherche-pr` (base `0a18986`)
> **Périmètre :** application web privée, moteur d'acquisition autonome, CRM, campagnes,
> pages publiques et connecteurs. Aucun secret réel n'a été utilisé ; aucun envoi réel
> n'a été effectué depuis cet environnement.

---

## 1. Synthèse en une page

L'application est **un produit complet et cohérent**, pas une maquette : serveur HTTP
sans dépendance externe, base SQLite, dix-neuf pages d'interface, trente-trois routes
API, trente-cinq pages SEO publiques, moteur de scoring multilingue, CRM, recrutement,
campagnes simulées et connecteurs prêts à configurer.

**Verdict :**

| Question | Réponse |
|---|---|
| L'application démarre-t-elle et fonctionne-t-elle ? | **Oui**, vérifié : serveur, interface, formulaires, pages publiques, imports, scoring, CRM. |
| Les fonctions de base sont-elles utilisables tout de suite ? | **Oui**, sans aucune variable : consultation, saisie, qualification, messages, simulation, digest généré. |
| Les envois réels sont-ils actifs ? | **Non** — par conception (`YALLAH_ENABLE_LIVE=0`) tant qu'aucun fournisseur n'est configuré. |
| La recherche web autonome fonctionne-t-elle ? | **Non tant que Tavily et Groq ne sont pas configurés** ; le code est complet et testé en simulation. |
| Les tests passent-ils ? | **297 tests Python + 21 tests DOM : OK** (un test en échec au départ, corrigé — voir §7). |
| Que manque-t-il pour une mise en service réelle ? | Administrateur fort, URL HTTPS publique, fournisseur email (ou SMTP), clés Tavily/Groq, puis WhatsApp et webhooks. Un diagnostic intégré liste tout. |
| Y a-t-il des fonctionnalités annoncées mais non branchées ? | **Oui, quatre**, documentées comme telles : synchronisation de leads sociaux, réponse B2C automatique, APIs Google Places/Brave/SerpAPI, base PostgreSQL/Supabase. |

**Ce qui a été ajouté dans cette session pour rendre la configuration « effective » :**

1. Une page **Configuration** dans l'application (admin) qui diagnostique 10 domaines,
   liste les variables manquantes et teste chaque fournisseur **sans envoyer de message**.
2. Une API `/api/config/status` et `/api/config/test`, sans jamais exposer un secret.
3. Deux commandes CLI : `manage.py config-check` et `manage.py config-test <fournisseur>`.
4. Un guide pas-à-pas : **`CONFIGURATION_EFFECTIVE.md`**.
5. La correction d'une faille de conformité dans la recherche web (particuliers) et la
   mise à jour de `.env.example`.

---

## 2. Ce qui a été vérifié, et comment

| Vérification | Résultat |
|---|---|
| Suite Python complète | **297 tests, 0 échec** (`python3 -m unittest discover -s tests`) |
| Suite DOM (jsdom) | **21 tests, 0 échec** (`npm test`) |
| Démarrage du serveur | OK, écoute sur `0.0.0.0`, pages privées et publiques servies |
| Catalogue SEO | `/services` répond en 200, **35 pages** `/services/<slug>` générées |
| Formulaire public | `/demande` répond en 200 ; soumission test acceptée |
| Capture B2C de bout en bout | Demande `DEM-20261202-0001`, score **90/100**, classe **A** |
| Diagnostic de configuration | 10 sections, 17 éléments requis manquants par défaut (normal) |
| Connecteurs sans clé | Tests explicites : « clé absente », aucun appel réseau, aucun envoi |
| Données de démonstration | 48 fiches B2B sourcées, 1 fiche B2C d'exemple, 1 besoin d'emploi d'exemple |
| Secrets dans le rapport de configuration | **Aucun** — vérifié par test automatisé |

**Limite de cette vérification :** l'environnement d'audit n'a pas accès aux domaines
Resend/Meta/Tavily/Groq. Les tests de connexion réels doivent être lancés depuis votre
serveur déployé, après avoir renseigné vos clés. C'est précisément le rôle de la page
Configuration et de `manage.py config-test`.

---

## 3. Carte fonctionnelle et état réel

Légende : ✅ opérationnel sans configuration · 🟡 opérationnel après configuration ·
🧪 préparation/simulation uniquement · 🧱 socle technique · ⛔ non branché · 🔧 corrigé ici.

### 3.1 Socle et sécurité

| Fonction | État | Détail |
|---|---|---|
| Serveur web (bibliothèque standard, zéro dépendance pip) | ✅ | `webapp.py`, 33 routes API, pages publiques et privées, en-têtes CSP/nosniff. |
| Authentification HTTP Basic + comptes locaux PBKDF2 | ✅ / 🟡 | Mode local de confiance en développement ; compte admin requis pour la production. |
| Rôles : admin, commercial, recrutement, recruteur, lecture | ✅ | Contrôles côté serveur par action, pas seulement dans l'interface. |
| Jeton anti-CSRF sur les écritures | ✅ | `X-Yallah-Token` exigé sur chaque POST privé. |
| Contrôles de démarrage production | 🟡 | Refus si HTTPS ou administrateur absents (`YALLAH_ENV=production`). |
| Base SQLite privée, permissions 600 | ✅ | `data/yallah.sqlite3` par défaut, chemin `YALLAH_DB`. |
| Sauvegarde quotidienne + restauration | ✅ | `YALLAH_AUTO_BACKUP=1`, `manage.py backup/restore`. |
| Journal d'audit | ✅ | 49 entrées visibles dès l'initialisation, export CSV/JSON admin. |
| Limitation des tentatives de connexion / 2FA | ⛔ | Non intégrée : à assurer au niveau du proxy. Documenté dans `WEB_APP.md`. |

### 3.2 Acquisition B2C — demandes clients

| Fonction | État | Détail |
|---|---|---|
| Formulaire public `/demande` | ✅ | 2 cases de consentement distinctes, non précochées, mention STOP. |
| 35 pages SEO `/services/<slug>` + catalogue `/services` | ✅ | Quartier × besoin, reliées au formulaire et à WhatsApp. |
| Capture entrante `/api/public/intake` | ✅ | Limitation 10 demandes/heure/IP, preuve de consentement (date, heure, canal, IP, version). |
| Analyse FR / Darija / Arabe sans invention | ✅ | Extraction avec preuves textuelles, champs absents laissés vides. |
| Score Besoin Client 0–100 (A/B/C/Exclu) | ✅ | Testé de bout en bout : score 90, classe A. |
| Pipeline Familles en 8 étapes | ✅ | `demande_recue` → `gagnee` / `perdue`. |
| Traitement STOP immédiat et définitif | ✅ | Mots-clés multilingues, blocage, annulation des envois et relances. |
| Réponse de prise en charge préparée | ✅ | 2 à 4 questions, aucune invention, mention STOP. |
| Envoi de cette réponse | 🧪 | Volontairement manuel (validation humaine) ; l'envoi réel exige un fournisseur. |
| Alerte instantanée à chaque nouvelle demande | ⛔ | Pas de notification temps réel : la demande apparaît dans le tableau de bord, le digest et la file. À prévoir si besoin. |

### 3.3 Prospection B2B

| Fonction | État | Détail |
|---|---|---|
| Catalogue sourcé de 48 établissements | ✅ | URL source + date de consultation obligatoires, 12 sources A1–C. |
| Scoring Prospect Pro 0–100 et niveaux A/B/C | ✅ | Blocage des sources interdites et des particuliers. |
| File du jour plafonnée à 15 contacts | ✅ | Relances J+3 / J+7 / J+14 avant les premiers contacts. |
| Messages FR / Darija / Arabe + garde-fou | ✅ | Prix, délais, garanties, numéros inventés bloqués automatiquement. |
| Actualisation obligatoire des fiches | ✅ | Une fiche non revérifiée le jour même n'est plus « prête ». |
| État actuel des 48 fiches | ⚠️ | Toutes « À ACTUALISER » (dernière vérification 24/10/2026). **0 message prêt** tant que la vérification du jour n'est pas faite : c'est la règle, pas une panne. |
| Suivi du temps opérateur et ROI réel (MAD/h) | ✅ | Uniquement sur factures/encaissements réels saisis. |

### 3.4 Moteur d'acquisition autonome

| Fonction | État | Détail |
|---|---|---|
| 14 tables minimales + schéma PostgreSQL fourni | ✅ / ⛔ | Les 14 tables existent en SQLite. Le DDL PostgreSQL est fourni mais **non utilisé à l'exécution** (voir §6). |
| Dédoublonnage unifié | ✅ | Contacts, suppressions et fiches existantes. |
| Workflow de validation 5 étapes / 9 actions | ✅ | `valider`, `modifier_message`, `rejeter`, `bloquer`, `demander_verification`, `appeler`, `repondre_whatsapp`, `envoyer_maintenant`, `programmer_envoi`. |
| File d'envoi et relances J+3/J+7/J+14 | ✅ / 🟡 | Planification et traçabilité OK ; l'envoi réel dépend du fournisseur et de `YALLAH_ENABLE_LIVE=1`. |
| Mode manuel tracé | ✅ | Enregistre l'envoi et le fournisseur « manuel-… » sans appel réseau. |
| Daily Digest (email + WhatsApp) | ✅ / 🟡 | Génération et aperçu ✅ ; envoi après configuration du canal. |
| Mode Auto-pilot | ✅ / 🟡 | Désactivé par défaut, admin uniquement, dry-run, coupe-circuit, arrêt en un clic. |
| Recherche web Tavily + Groq toutes les 5 h | 🟡 | Code complet, budget journalier persistant, tests simulés ; inactif sans clés. |
| Exclusion des particuliers dans la recherche web | 🔧 | Corrigée : la recherche ne remonte plus aucune fiche famille/candidat (voir §7.1). |
| Tableau de bord Acquisition + audit exportable | ✅ | KPI, sources, ROI, pipelines, export CSV/JSON. |

### 3.5 Campagnes email et WhatsApp

| Fonction | État | Détail |
|---|---|---|
| Création et simulation de campagnes | ✅ | Aucun appel réseau en simulation, blocages expliqués. |
| Fournisseur email Resend | 🟡 | Adaptateur complet, idempotence, texte brut, désinscription. |
| Fournisseur email SMTP alternatif | 🟡 | Connexion TLS, authentification, envoi. |
| WhatsApp Business Cloud API | 🟡 | Opt-in obligatoire, modèle approuvé, contrat à une variable. |
| Autorisation par canal **et** coordonnée exacte | ✅ | Changer l'email ou le numéro invalide l'autorisation. |
| Désinscription signée GET/POST | ✅ | Le GET n'écrit rien (protection des scanners de liens). |
| Worker de file (5 s) + 15 envois/jour + 60 s | ✅ | En processus ; nécessite un serveur maintenu en marche. |
| Webhooks Resend / Meta | ✅ / 🟡 | Signatures vérifiées, statuts et STOP entrants ; secrets à configurer. |
| Réponse email entrante automatique | 🧱 | Lecture IMAP disponible en CLI (`manage.py imap-poll`), non planifiée. |
| Relances automatiques répétées | ⛔ | Non implémentées pour les campagnes (le moteur autonome gère ses propres relances J+3/J+7/J+14). |

### 3.6 CRM, recrutement et emploi

| Fonction | État | Détail |
|---|---|---|
| Pipeline commercial (opportunités, 8 étapes) | ✅ | Création, qualification, perte motivée, suivi. |
| Tâches et rappels | ✅ | Statuts, échéances, propriétaire. |
| Conversations et ingestion email | ✅ | Réponses, STOP, rebonds, chronologie. |
| Recrutement : candidats, candidatures, missions | ✅ | Matching besoin ↔ candidat, fiche de présentation anonymisée. |
| Besoins d'emploi confirmés | ✅ | Publication refusée sans confirmation employeur et sans source des chiffres. |
| Frais candidats | ✅ | Politique « aucun frais », verrou juridique armé. |
| Devis, propositions, grand livre | ✅ | Suivi encaissements, ROI par source. |
| Multi-équipes / multi-tenant | ⛔ | Mono-équipe, rôles locaux. |

### 3.7 Connecteurs et réseaux sociaux

| Fonction | État | Détail |
|---|---|---|
| Email sortant Resend/SMTP + entrant IMAP | 🟡 | Test de connexion intégré, sans envoi de message. |
| WhatsApp Cloud API | 🟡 | Test du numéro via Graph API intégré. |
| Découverte web publique (robots.txt, réseaux privés bloqués) | ✅ | Extraction HTML de coordonnées **professionnelles publiées**. |
| Quotas sociaux persistants et backoff 429 | 🧱 | Socle testé ; **aucune récupération de leads** Facebook/Instagram/TikTok/LinkedIn. |
| Google Places / Brave Search / SerpAPI | ⛔ | Variables seulement signalées dans l'état des connecteurs, jamais utilisées. |
| Réponse automatique B2C (`YALLAH_AUTO_REPLY`) | ⛔ | Documentée comme non reliée à un worker ; laissée à 0. |

---

## 4. Ce qui marche immédiatement, sans rien configurer

1. Ouvrir l'interface et parcourir les 19 pages.
2. Consulter, créer et modifier les fiches B2B/B2C/emploi.
3. Vérifier une fiche, préparer les messages, copier les liens mailto/WhatsApp.
4. Recevoir une demande via `/demande` et la voir qualifiée automatiquement.
5. Consulter les 35 pages SEO et le catalogue public.
6. Gérer le pipeline, les tâches, les candidats et les missions.
7. Créer des campagnes **en simulation** et voir précisément pourquoi un contact est bloqué.
8. Générer le Daily Digest et l'exporter (sans l'envoyer).
9. Exporter l'audit et les messages en CSV.
10. Ouvrir la page **Configuration** : elle montre exactement ce qui manque.

**Ce qui ne peut pas fonctionner sans configuration :** envoi réel d'emails, envoi
WhatsApp, recherche web autonome, envoi du digest, webhooks et désinscriptions
publiques (HTTPS), campagnes réelles.

---

## 5. Matrice de configuration — état par défaut et impact

Diagnostic réel du dépôt, sans variable :

| Section | État par défaut | Éléments requis manquants | Ce que la configuration débloque |
|---|---|---|---|
| Accès, comptes et HTTPS | Partiel | compte admin, `YALLAH_PUBLIC_URL` | Accès protégé, production, liens de désinscription |
| Envoi d'emails | À configurer | fournisseur, `YALLAH_FROM_EMAIL`, `YALLAH_ENABLE_LIVE` (admin et URL suivis dans Accès) | Campagnes et messages email, digest |
| WhatsApp Business | Partiel | token, numéro, modèle, `REVIEWED`, live (admin et URL suivis dans Accès) | Envois WhatsApp, digest WhatsApp |
| Webhooks | À configurer | jeton Meta, secret app, secret Resend, URL | Statuts de livraison, STOP entrants |
| Recherche web B2B | À configurer | `YALLAH_RESEARCH_ENABLED`, Tavily, Groq | Découverte autonome toutes les 5 h |
| Digest quotidien | À configurer | destinataire, fournisseur prêt | Envoi automatique du rapport du matin |
| Réseaux sociaux | Non configuré (optionnel) | accès officiels | Aucun flux métier dans cette version |
| Données et sauvegardes | Prêt | — | Sauvegarde quotidienne déjà active |
| IA contenus B2C (CLI) | Non configuré (optionnel) | `ANTHROPIC_API_KEY` | Génération de publications B2C en CLI |
| Site et pages SEO | Partiel | `YALLAH_PUBLIC_URL` | 35 pages publiques reliées au formulaire |

Total par défaut : **10 sections, 1 prête, 0/3 bloquantes prêtes, 17 éléments requis
manquants**. C'est normal : ce dépôt est livré en mode simulation sécurisé.

La procédure complète, fournisseur par fournisseur, est dans
**[`CONFIGURATION_EFFECTIVE.md`](CONFIGURATION_EFFECTIVE.md)**.

---

## 6. Écarts, limites et points d'attention

### 6.1 PostgreSQL / Supabase non branché

`schema_postgresql.sql` décrit les 14 tables, mais **aucun code ne se connecte à
PostgreSQL** : pas de pilote, pas de `DATABASE_URL`, toutes les requêtes sont SQLite
(`sqlite3`, `json_extract`, `INSERT OR REPLACE`). Un projet Supabase connecté à cette
conversation n'est donc **pas utilisé par l'application**.

Deux options :

- **Recommandé à ce stade :** rester sur SQLite avec disque persistant (Render starter
  `/var/data`, Docker volume `/data`). Le volume attendu (centaines à milliers de fiches)
  est largement dans les capacités de SQLite, et le code est déjà testé ainsi.
- **Migration PostgreSQL/Supabase :** chantier séparé (couche d'accès, adaptation des
  requêtes `json_extract`/`INSERT OR REPLACE`, migrations, sauvegardes, tests). Ce n'est
  pas un simple réglage de variable. À planifier seulement si un accès multi-instances
  ou multi-utilisateurs simultané devient nécessaire.

### 6.2 Fonctionnalités documentées comme non branchées

- Synchronisation des leads Facebook/Instagram/TikTok/LinkedIn : seul le socle de quotas
  existe ; il faut les accès officiels et un connecteur dédié.
- Réponse automatique B2C (`YALLAH_AUTO_REPLY`) : la réponse est **préparée**, jamais
  envoyée automatiquement.
- Google Places / Brave / SerpAPI : variables informatives sans implémentation.
- Lecture IMAP des réponses : disponible uniquement en commande, pas dans le planificateur.

### 6.3 Risques opérationnels

| Risque | Impact | Mitigation |
|---|---|---|
| Aucun compte admin / HTTP sans TLS | Accès total aux données personnelles | `YALLAH_ENV=production`, admin ≥ 16 caractères, HTTPS obligatoire |
| Disque non persistant | Perte de la base au redéploiement | Volume persistant + sauvegardes hors serveur |
| Processus unique | Arrêt du worker, relances et scheduler si le serveur s'arrête | Service maintenu en marche, supervision, redémarrage automatique |
| Délivrabilité email | Messages en spam, domaine grillé | Domaine dédié, SPF/DKIM/DMARC, volumes faibles, désinscription |
| Modèle WhatsApp non conforme | Envoi refusé par Meta | Modèle à une variable, approbation réelle, `TEMPLATE_REVIEWED=1` après vérification |
| Données personnelles (Loi 09-08) | Sanction, perte de confiance | Consentements prouvés, STOP, minimisation, durée de conservation, accès restreint |
| Secrets dans Git ou dans un chat | Compromission des comptes fournisseurs | Uniquement dans l'environnement de l'hébergeur ; rotation en cas de doute |

### 6.4 Dettes techniques constatées (non bloquantes)

- Deux chemins de digest coexistent (`YALLAH_DIGEST_TO` + `YALLAH_FROM_EMAIL` pour la
  prospection ; `YALLAH_DIGEST_EMAIL`/`YALLAH_DIGEST_WHATSAPP` pour l'acquisition).
  Les deux sont supportés et documentés, mais il faut renseigner les deux jeux si vous
  voulez les deux rapports.
- `YALLAH_WEB_MIN_INTERVAL` et `SOCIAL_*_MAX_CALLS_PER_HOUR` ne sont pas lus par le code :
  les plafonds appliqués sont internes. Ils sont désormais marqués « réservé » dans
  `.env.example`.
- README annonçait « 98 tests » : corrigé à 295.
- Pas de limite de tentatives de connexion ni de récupération de mot de passe : à traiter
  au niveau du proxy.

---

## 7. Corrections apportées pendant cet audit

### 7.1 Faille de conformité dans la recherche web (corrigée)

**Constat.** `prospector.collecter_web()` pouvait remonter des fiches **famille** et
**candidat** trouvées sur le web. C'était contraire à la règle écrite dans
`PROSPECTION_AUTONOME.md` (« `collecter_web` écarte ces entrées sans les stocker ») et à
la règle d'or « aucune prospection froide de particuliers ». Deux tests se contredisaient :
l'un exigeait l'exclusion, l'autre l'inclusion — d'où **1 test en échec sur 281**.

**Correction.** Les segments `famille` et `candidat` sont désormais écartés au niveau de
la collecte, avant toute création de fiche. Le compteur `ecartes_hors_prospection` est
renvoyé dans le diagnostic du cycle pour l'audit. Le test contradictoire a été aligné sur
la politique documentée, et un test vérifie maintenant les deux profils.

**Effet :** la recherche web est strictement B2B ; les demandes B2C ne peuvent entrer que
par un canal volontaire (formulaire, WhatsApp entrant, email entrant, appel, campagne…).

### 7.2 Diagnostic et tests de configuration (ajoutés)

- `config_center.py` : 10 sections, statuts calculés, aucune valeur secrète renvoyée.
- `GET /api/config/status` (admin) et `POST /api/config/test` (admin, sans envoi).
- Page **Configuration** dans l'interface, avec boutons de test par fournisseur.
- `manage.py config-check [--json] [--strict]` et `manage.py config-test <fournisseur>`.
- 12 tests Python dédiés, 4 tests HTTP, 4 tests DOM ; aucun secret dans les réponses.

### 7.3 Documentation et exemple d'environnement (mis à jour)

- `.env.example` : doublon `YALLAH_DIGEST_WHATSAPP` supprimé, variables manquantes
  ajoutées (`GROQ_MODEL`, `ANTHROPIC_API_KEY`, `YALLAH_MODEL`, `YALLAH_PRENOM`), blocs
  clarifiés, variables non lues marquées comme réservées.
- `README.md` : nombre de tests corrigé, renvoi vers la page Configuration et vers les
  deux nouveaux documents.

---

## 8. Plan de mise en service recommandé

| Priorité | Action | Durée | Débloque |
|---|---|---|---|
| **P0** | Compte admin (≥ 16 caractères), `YALLAH_ENV=production`, URL HTTPS, vérifier le volume persistant | 30 min | Accès protégé, désinscriptions, production |
| **P0** | Vérifier les 48 fiches B2B du jour (bouton « Vérifié aujourd'hui ») | 30 min | Messages réellement « prêts » (0 aujourd'hui) |
| **P1** | Resend (domaine + SPF/DKIM + clé + expéditeur) ou SMTP, puis IMAP | 1 h | Emails réels, réponses, digest |
| **P1** | Tavily + Groq, `YALLAH_RESEARCH_ENABLED=1`, surveiller un cycle | 30 min | Découverte B2B autonome |
| **P2** | Destinataires du digest, `YALLAH_DIGEST_AUTO=1` | 15 min | Rapport quotidien |
| **P2** | Modèle WhatsApp approuvé, numéro, jeton, `TEMPLATE_REVIEWED=1` | 1 à 3 jours (Meta) | WhatsApp réel |
| **P3** | Webhooks Meta + Resend, puis `YALLAH_ENABLE_LIVE=1` | 45 min | Statuts, STOP entrants, envois réels |
| **P4** | Réseaux sociaux (accès officiels) ; PostgreSQL/Supabase | projet | Optionnel / montée en charge |

**Ordre impératif :** configurer et **tester** chaque fournisseur, puis activer
`YALLAH_ENABLE_LIVE=1` en dernier. Un retour arrière se fait en remettant le drapeau à 0
et en redémarrant.

---

## 9. Commandes de contrôle

```bash
# Santé technique
python3 -m unittest discover -s tests        # 297 tests
npm test                                      # 21 tests DOM

# Diagnostic de configuration (sans secret)
python3 manage.py config-check
python3 manage.py config-check --json
python3 manage.py config-check --strict       # code retour 1 si un bloquant manque

# Tests fournisseurs (aucun message envoyé)
python3 manage.py config-test resend
python3 manage.py config-test smtp
python3 manage.py config-test imap
python3 manage.py config-test whatsapp
python3 manage.py config-test tavily
python3 manage.py config-test groq

# Exploitation
python3 manage.py user-add admin --role admin
python3 manage.py backup
python3 manage.py check
```

Dans l'interface : **Configuration** (admin) → statuts, manquants, étapes, boutons de test.

---

## 10. Conclusion

Le dépôt contient une application **réellement fonctionnelle en mode sécurisé**, avec une
architecture et une discipline de conformité nettement au-dessus de la moyenne : aucun
envoi sans consentement, aucune donnée inventée, plafonds quotidiens, journal d'audit,
garde-fous testés. Le principal frein n'est pas le code : c'est **la configuration des
fournisseurs et la vérification des fiches**, désormais guidées pas à pas.

Trois décisions restent à prendre par le propriétaire :

1. **Fournisseur email** : Resend (recommandé, domaine professionnel) ou Gmail/SMTP
   (rapide, mais moins adapté à la prospection à froid).
2. **Priorité commerciale** : email d'abord (rapide, mesurable), ou WhatsApp d'abord
   (modèle Meta à faire approuver, délai de 1 à 3 jours).
3. **Base de données** : rester sur SQLite persistant (recommandé) ou lancer un chantier
   PostgreSQL/Supabase.

Une fois ces choix faits, la mise en service complète représente environ **une demi-journée
de configuration**, hors délai d'approbation Meta.
