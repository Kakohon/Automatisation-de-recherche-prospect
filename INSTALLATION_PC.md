# Installer Yallah Services sur votre PC

> Objectif : lancer l'application **sur votre ordinateur**, avec votre Gmail, en
> quelques minutes. Aucune carte bancaire, aucun domaine, aucun serveur distant.
>
> Vous aurez besoin de : un PC Windows (ou Mac/Linux), une connexion Internet, et
> votre compte **`johndoenooon@gmail.com`**.

---

## Ce que vous allez obtenir

- L'application ouverte dans votre navigateur à l'adresse **http://127.0.0.1:8000**
- La page **Configuration** à l'adresse **http://127.0.0.1:8000/configuration**
- L'envoi d'emails via Gmail qui fonctionne réellement
- Toutes les autres fonctions (fiches, CRM, messages, pages SEO, simulations) déjà utilisables
- **Aucun prospect contacté** tant que vous ne l'avez pas demandé explicitement

---

## Étape 1 — Installer Python (une seule fois)

1. Ouvrez **https://www.python.org/downloads/windows/**
2. Cliquez sur **« Windows installer (64-bit) »** (Python 3.12 ou plus récent).
3. Lancez l'installateur.
4. **Cochez « Add python.exe to PATH »** en bas de la première fenêtre.
5. Cliquez sur **Install Now**, puis fermez.

### Vérifier

Appuyez sur **Windows + R**, tapez `cmd`, Entrée, puis :

```bat
py -3 --version
```

Vous devez voir `Python 3.12.x` (ou plus récent). Si Windows ouvre le Microsoft
Store à la place, Python n'est pas installé : recommencez l'étape 1 en cochant
bien « Add python.exe to PATH ».

---

## Étape 2 — Télécharger l'application

Téléchargez le dossier compressé :

**https://github.com/Kakohon/Automatisation-de-recherche-prospect/archive/refs/heads/arena/2c563fed-automatisation-de-recherche-pr.zip**

1. Décompressez le fichier ZIP.
2. Renommez le dossier obtenu en **`Yallah`**.
3. Placez-le dans **`C:\Users\<votre nom>\Documents\Yallah`**.
4. Ouvrez le dossier : vous devez voir `webapp.py`, `Configurer Gmail.bat`,
   `Demarrer Yallah.bat`, etc.

> Ne lancez pas les fichiers depuis l'intérieur du ZIP : Windows crée un dossier
> temporaire et la base de données serait perdue. Décompressez vraiment.

---

## Étape 3 — Créer le mot de passe d'application Google

C'est l'étape que **vous seul** pouvez faire : Google ne le permet pas à distance.

1. Ouvrez **https://myaccount.google.com/security**
2. Vérifiez que **« Validation en deux étapes »** est bien **activée**.
   Sans elle, Google n'affiche pas l'option « Mots de passe des applications ».
3. Ouvrez **https://myaccount.google.com/apppasswords**
4. Dans « Nom de l'application », tapez **`Yallah Services`**.
5. Cliquez sur **Créer**.
6. Google affiche **16 caractères** (souvent par groupes de 4, avec des espaces).
   Copiez-les. Les espaces seront ignorés par le script.

> ⚠️ Ce n'est **pas** votre mot de passe Gmail habituel. C'est un mot de passe
> spécial, révocable à tout moment depuis la même page.

---

## Étape 4 — Configurer Gmail (2 minutes)

1. Dans le dossier `Yallah`, **double-cliquez sur `Configurer Gmail.bat`**.
2. Si Windows affiche « Windows a protégé votre PC » :
   cliquez sur **« Informations complémentaires »** → **« Exécuter quand même »**.
   (Le fichier n'est pas signé numériquement, c'est normal pour un script local.)
3. Le script affiche votre adresse par défaut. Appuyez sur **Entrée** pour accepter
   `johndoenooon@gmail.com`, ou tapez une autre adresse Gmail.
4. Collez le mot de passe d'application :
   - **clic droit** dans la fenêtre noire → **Coller** ;
   - puis **Entrée**.
   - La saisie est **invisible** : c'est normal, rien ne s'affiche.
5. Le script teste SMTP et IMAP **sans envoyer de message**. Attendu :

```text
[OK] SMTP — Connexion SMTP et authentification réussies — aucun message envoyé.
[OK] IMAP — Connexion IMAP et authentification réussies — aucune boîte modifiée.
```

6. Il propose ensuite **« Envoyer un email de test à cette même adresse ? [O/n] »**.
   Tapez `O` puis Entrée.
7. Vérifiez votre boîte de réception **et le dossier Spam**. Le message a pour objet
   « Test Yallah Services — configuration Gmail ».

Le script a écrit un fichier privé : **`data\gmail.env`**. Il contient votre mot de
passe d'application. Il est ignoré par Git et ne doit jamais être partagé.

---

## Étape 5 — Démarrer l'application

1. **Double-cliquez sur `Demarrer Yallah.bat`**.
2. Une fenêtre noire s'ouvre et votre navigateur doit afficher
   **http://127.0.0.1:8000**.
3. Si le navigateur ne s'ouvre pas tout seul, ouvrez-le et tapez l'adresse à la main.
4. **Laissez la fenêtre noire ouverte** : c'est le serveur. Pour arrêter, faites
   `Ctrl+C` ou fermez la fenêtre.

### Ouvrir la page Configuration

Dans le menu de gauche, cliquez sur **« ☰ Configuration »**, ou ouvrez directement :

**http://127.0.0.1:8000/configuration**

La carte **« Envoi d'emails »** doit maintenant indiquer **« Fournisseur d'envoi : smtp »**
et **« Expéditeur : défini »**. Elle reste **jaune/partielle** tant que
`YALLAH_ENABLE_LIVE=0` : c'est volontaire, cela signifie « prêt mais en simulation ».

Les éléments `YALLAH_PUBLIC_URL` et « compte administrateur » restent signalés dans
la section **Accès, comptes et HTTPS** : c'est normal en local, ils ne servent qu'à
une mise en ligne publique ou aux campagnes automatiques.

---

## Étape 6 — Vérifier que tout est en place

Double-cliquez sur **`Verifier Configuration.bat`**. Attendu :

```text
Variables chargées : 12
  SMTP_HOST              : défini
  SMTP_PORT              : défini
  SMTP_USER              : défini
  SMTP_PASSWORD          : défini
  YALLAH_FROM_EMAIL      : défini
  IMAP_HOST              : défini
  IMAP_PORT              : défini
  IMAP_USER              : défini
  IMAP_PASSWORD          : défini
Statut : les 9 variables Gmail sont présentes.
```

Aucun secret n'est affiché : seulement « défini » ou « MANQUANT ».

Pour tester les vraies connexions à tout moment, double-cliquez sur
**`Tester Gmail.bat`** :

```text
[OK] SMTP — Connexion SMTP et authentification réussies — aucun message envoyé.
[OK] IMAP — Connexion IMAP et authentification réussies — aucune boîte modifiée.
Statut : Gmail est correctement configuré.
```

---

## Envoyer réellement un email à un prospect

Par sécurité, l'application démarre avec **`YALLAH_ENABLE_LIVE=0`** : tous les
envois sont simulés. Le test de l'étape 4 est une exception ponctuelle.

Pour autoriser les envois réels :

1. Ouvrez **`data\gmail.env`** avec le Bloc-notes.
2. Remplacez `YALLAH_ENABLE_LIVE=0` par `YALLAH_ENABLE_LIVE=1`.
3. Enregistrez, puis relancez `Demarrer Yallah.bat`.
4. Dans l'application, vérifiez le destinataire avant chaque envoi.
5. Pour revenir en simulation, remettez `0` et relancez.

> Les campagnes automatiques exigent en plus une URL publique HTTPS
> (`YALLAH_PUBLIC_URL`) pour le lien de désinscription. En local, utilisez les
> envois manuels et les digests internes.

---

## Si quelque chose ne marche pas

| Problème | Solution |
|---|---|
| `'py' n'est pas reconnu` | Réinstallez Python en cochant **Add python.exe to PATH**, ou utilisez `python` à la place de `py -3`. |
| Le Microsoft Store s'ouvre | Python n'est pas installé : utilisez l'installateur officiel python.org. |
| `[ÉCHEC] SMTP` | Mot de passe d'application mal copié, 2FA désactivée, ou port 587 bloqué. Recommencez l'étape 3. |
| `[ÉCHEC] IMAP` | Vérifiez Gmail → Paramètres → **Transfert et POP/IMAP** → **Activer IMAP**. |
| « Le serveur est déjà actif » | Une autre fenêtre `Demarrer Yallah.bat` tourne déjà. Utilisez celle-là. |
| Le port 8000 est occupé | Ouvrez `cmd` dans le dossier et lancez `py -3 demarrer_local.py --port 8001`. |
| L'email de test n'arrive pas | Vérifiez Spam, puis la page https://myaccount.google.com/apppasswords (mot de passe révoqué ?). |
| La page reste blanche | Attendez 5 secondes, rechargez avec `Ctrl+F5`. Vérifiez que la fenêtre noire est toujours ouverte. |

---

## Sur Mac ou Linux

1. Vérifiez Python : `python3 --version` (3.10 minimum).
   Sur macOS, si c'est 3.9, installez Python depuis python.org.
2. Dans le dossier de l'application :

```bash
chmod +x configurer_gmail.sh demarrer_yallah.sh tester_gmail.sh
./configurer_gmail.sh
./demarrer_yallah.sh
```

3. Ouvrez **http://127.0.0.1:8000**.
4. Le fichier privé est `data/gmail.env` (droits 600).

---

## Ce qui reste optionnel

| Fonction | Ce qu'il faut | Quand |
|---|---|---|
| Envoi d'emails | Gmail (fait) | Maintenant |
| WhatsApp Business | Compte Meta, numéro, modèle approuvé | Plus tard |
| Recherche B2B autonome | Clés Tavily et Groq | Plus tard |
| Mise en ligne publique | Render ou un VPS + domaine HTTPS | Plus tard |
| Réception des réponses | IMAP (fait) + planification | Plus tard |

---

## Sécurité — à retenir

- `data\gmail.env` contient un secret : **ne l'envoyez à personne**, ne le mettez
  pas sur GitHub, ne le collez pas dans une conversation.
- Le script n'affiche jamais le mot de passe et ne l'envoie qu'à Gmail.
- `YALLAH_ENABLE_LIVE=0` par défaut : aucun envoi réel sans votre action.
- Vous pouvez révoquer le mot de passe d'application à tout moment sur
  https://myaccount.google.com/apppasswords ; l'application cessera d'envoyer.
- Gmail limite à environ **500 destinataires par jour**. Pour de la prospection
  régulière, passez à Resend avec un domaine professionnel.

---

## En cas de blocage

Dites-moi **le message exact** affiché par le script (sans le mot de passe), et
précisez si vous êtes sur **Windows 10, Windows 11, Mac ou Linux**. Je vous donne
la correction correspondante.
