#!/usr/bin/env python3
"""Configuration locale de Gmail pour Yallah Services.

Ce script :
1. demande votre adresse Gmail et le mot de passe d'application Google
   (saisie invisible, jamais affichée ni journalisée) ;
2. écrit data/gmail.env, un fichier privé ignoré par Git ;
3. teste SMTP et IMAP sans envoyer de message ;
4. propose un unique email de test vers votre propre adresse.

Bibliothèque standard uniquement. Aucun secret n'est imprimé.
"""
from __future__ import annotations

import getpass
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
ENV_FILE = DATA / "gmail.env"
DEFAULT_EMAIL = "johndoenooon@gmail.com"


def _titre(texte: str) -> None:
    print()
    print("=" * 64)
    print(texte)
    print("=" * 64)


def _demander_email() -> str:
    print("Cette adresse servira d'expéditeur. Elle doit être celle du compte Gmail")
    print("sur lequel vous avez créé le mot de passe d'application.")
    while True:
        valeur = input(f"Adresse Gmail [{DEFAULT_EMAIL}] : ").strip()
        email = valeur or DEFAULT_EMAIL
        if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            return email
        print("Adresse invalide. Exemple : nom@gmail.com")


def _demander_mot_de_passe() -> str:
    print()
    print("Collez le mot de passe d'application Google (16 caractères).")
    print("La saisie est invisible : rien ne s'affiche pendant que vous collez.")
    print("Sur Windows : clic droit dans la fenêtre pour coller, puis Entrée.")
    while True:
        try:
            brut = getpass.getpass("Mot de passe d'application : ")
        except (EOFError, KeyboardInterrupt):
            print("\nConfiguration annulée.")
            raise SystemExit(1)
        mot_de_passe = re.sub(r"\s+", "", brut)
        if len(mot_de_passe) == 16 and re.fullmatch(r"[A-Za-z0-9]+", mot_de_passe):
            return mot_de_passe
        print()
        print("Ce n'est pas un mot de passe d'application valide.")
        print("Google affiche 16 lettres/chiffres, parfois par groupes de 4.")
        print("Ne confondez pas avec votre mot de passe Gmail habituel.")


def _ecrire_env(email: str, mot_de_passe: str) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    contenu = f"""# Fichier privé Yallah Services — généré localement.
# Il contient un mot de passe d'application Gmail : ne le partagez jamais,
# ne le versionnez pas, ne le copiez pas dans un ticket ou une conversation.
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USE_TLS=1
SMTP_USER={email}
SMTP_PASSWORD={mot_de_passe}
YALLAH_FROM_EMAIL={email}
YALLAH_DIGEST_EMAIL={email}

IMAP_HOST=imap.gmail.com
IMAP_PORT=993
IMAP_USER={email}
IMAP_PASSWORD={mot_de_passe}

# 0 = aucun envoi réel. Le test ponctuel ci-dessous ne modifie pas ce fichier.
YALLAH_ENABLE_LIVE=0
"""
    ENV_FILE.write_text(contenu, encoding="utf-8")
    try:
        os.chmod(ENV_FILE, 0o600)
    except OSError:
        pass
    if os.name == "nt":
        _restreindre_windows(ENV_FILE)


def _restreindre_windows(chemin: Path) -> None:
    """Retire l'héritage ACL et ne laisse que l'utilisateur courant (best effort)."""
    utilisateur = getpass.getuser()
    for commande in (
        ["icacls", str(chemin), "/inheritance:r"],
        ["icacls", str(chemin), "/grant:r", f"{utilisateur}:F"],
    ):
        try:
            subprocess.run(commande, capture_output=True, text=True, timeout=10)
        except Exception:
            pass


def _charger_env() -> None:
    for ligne in ENV_FILE.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#") or "=" not in ligne:
            continue
        cle, valeur = ligne.split("=", 1)
        os.environ[cle.strip()] = valeur.strip()


def _tester_connexions() -> bool:
    import config_center

    print()
    print("Test des connexions (aucun message envoyé)...")
    resultats = []
    for nom in ("smtp", "imap"):
        resultat = config_center.tester_connecteur(nom)
        resultats.append(resultat)
        etat = "OK" if resultat["ok"] else "ÉCHEC"
        print(f"  [{etat}] {nom.upper()} — {resultat['message']}")
    return all(resultat["ok"] for resultat in resultats)


def _envoyer_test(email: str) -> None:
    # Le test doit passer par Gmail, même si une clé Resend traîne dans le shell.
    resend_absent = os.environ.pop("RESEND_API_KEY", None)
    os.environ["YALLAH_ENABLE_LIVE"] = "1"
    try:
        from yallah_connectors import EmailConnector

        resultat = EmailConnector.send(
            email,
            "Test Yallah Services — configuration Gmail",
            (
                "Bonjour,\n\n"
                "Ce message confirme que l'envoi d'emails de Yallah Services "
                "fonctionne depuis votre ordinateur.\n\n"
                "Aucun prospect n'a été contacté. Aucun envoi ne se fera sans "
                "votre action et sans YALLAH_ENABLE_LIVE=1.\n\n"
                "— Yallah Services"
            ),
        )
        print()
        print(f"Email de test envoyé à {email}.")
        print(f"Identifiant fournisseur : {resultat.get('provider_id', '')}")
        print("Vérifiez la boîte de réception ET le dossier Spam.")
    except Exception as exc:  # noqa: BLE001 — message utile, sans secret
        print()
        print(f"Échec de l'envoi : {exc}")
        print("Le fichier data/gmail.env a bien été enregistré : vous pourrez réessayer.")
    finally:
        os.environ["YALLAH_ENABLE_LIVE"] = "0"
        if resend_absent is not None:
            os.environ["RESEND_API_KEY"] = resend_absent


def main() -> int:
    _titre("Yallah Services — configuration Gmail sur ce PC")
    print("Avant de continuer, vous devez avoir créé un mot de passe d'application :")
    print("  1. https://myaccount.google.com/security  (validation en deux étapes active)")
    print("  2. https://myaccount.google.com/apppasswords")
    print("  3. Nom : Yallah Services → Créer → copier les 16 caractères")
    print()
    print("Ce script n'envoie votre mot de passe nulle part : il l'écrit uniquement")
    print("dans data/gmail.env sur cet ordinateur.")

    email = _demander_email()

    while True:
        mot_de_passe = _demander_mot_de_passe()
        _ecrire_env(email, mot_de_passe)
        _charger_env()
        print()
        print(f"Fichier privé écrit : {ENV_FILE}")
        if _tester_connexions():
            break

        print()
        print("La connexion a échoué. Causes les plus fréquentes :")
        print("  • mot de passe d'application mal copié (recommencez la création) ;")
        print("  • validation en deux étapes désactivée sur le compte Google ;")
        print("  • le mot de passe utilisé est celui du compte, pas celui de l'application ;")
        print("  • réseau d'entreprise bloquant les ports 587/993.")
        try:
            reponse = input("Réessayer la saisie du mot de passe ? [O/n] ").strip().lower()
        except EOFError:
            reponse = "n"
        if reponse in ("n", "non"):
            print()
            print("Fichier conservé. Vous pourrez relancer ce script après correction.")
            return 1

    print()
    print("Les connexions SMTP et IMAP fonctionnent.")
    print("Le fichier data/gmail.env reste en mode simulation (YALLAH_ENABLE_LIVE=0).")
    try:
        reponse = input("Envoyer un email de test à cette même adresse ? [O/n] ").strip().lower()
    except EOFError:
        reponse = "n"
    if reponse not in ("n", "non"):
        _envoyer_test(email)

    print()
    print("Prochaine étape : double-cliquez sur « Demarrer Yallah.bat »")
    print("(ou lancez : python3 demarrer_local.py).")
    print("La page Configuration sera sur http://127.0.0.1:8000/configuration")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
