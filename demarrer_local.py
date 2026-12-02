#!/usr/bin/env python3
"""Démarrage local de Yallah Services avec la configuration Gmail privée.

Lit data/gmail.env (s'il existe), fixe un environnement de développement local,
puis lance webapp.py sur le port 8000 et ouvre le navigateur.

Usage :
    python3 demarrer_local.py
    python3 demarrer_local.py --check     # vérifie sans démarrer
    python3 demarrer_local.py --port 8001
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV_FILE = ROOT / "data" / "gmail.env"
VARIABLES_ATTENDUES = (
    "SMTP_HOST",
    "SMTP_PORT",
    "SMTP_USER",
    "SMTP_PASSWORD",
    "YALLAH_FROM_EMAIL",
    "IMAP_HOST",
    "IMAP_PORT",
    "IMAP_USER",
    "IMAP_PASSWORD",
)


def charger_env(chemin: Path) -> int:
    """Charge un fichier KEY=VALUE. Retourne le nombre de variables lues."""
    if not chemin.is_file():
        return 0
    lues = 0
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#") or "=" not in ligne:
            continue
        cle, valeur = ligne.split("=", 1)
        cle = cle.strip()
        if not cle:
            continue
        os.environ[cle] = valeur.strip()
        lues += 1
    return lues


def verifier() -> int:
    print(f"Dossier de l'application : {ROOT}", flush=True)
    print(f"Fichier de configuration : {ENV_FILE}", flush=True)
    if not ENV_FILE.is_file():
        print("Statut : fichier absent — lancez d'abord « Configurer Gmail.bat ».", flush=True)
        return 1
    lues = charger_env(ENV_FILE)
    print(f"Variables chargées : {lues}", flush=True)
    manquantes = [nom for nom in VARIABLES_ATTENDUES if not os.environ.get(nom)]
    for nom in VARIABLES_ATTENDUES:
        etat = "défini" if os.environ.get(nom) else "MANQUANT"
        print(f"  {nom:22s} : {etat}")
    if manquantes:
        print("Statut : incomplet — relancez la configuration Gmail.")
        return 1
    print("Statut : les 9 variables Gmail sont présentes.", flush=True)
    print("Aucun secret n'est affiché. Test réel : manage.py config-test smtp", flush=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Démarrage local de Yallah Services")
    parser.add_argument("--port", type=int, default=int(os.getenv("YALLAH_PORT", "8000")))
    parser.add_argument("--check", action="store_true", help="vérifie la configuration sans démarrer")
    args = parser.parse_args()

    if sys.version_info < (3, 10):
        print(f"Python 3.10 ou plus récent est requis (version détectée : {sys.version.split()[0]}).")
        print("Téléchargez-le sur https://www.python.org/downloads/")
        return 1

    if args.check:
        return verifier()

    lues = charger_env(ENV_FILE)
    os.environ.setdefault("YALLAH_ENV", "development")
    os.environ.setdefault("YALLAH_DB", str(ROOT / "data" / "yallah.sqlite3"))
    os.environ.setdefault("YALLAH_ENABLE_LIVE", "0")

    print("=" * 64, flush=True)
    print("Yallah Services — démarrage local", flush=True)
    print("=" * 64, flush=True)
    if lues:
        print(f"Configuration Gmail chargée ({lues} variables) depuis data/gmail.env.", flush=True)
    else:
        print("Aucune configuration Gmail : l'application démarre en mode préparation.", flush=True)
        print("Pour activer l'envoi : double-cliquez sur « Configurer Gmail.bat ».", flush=True)
    print(f"Adresse : http://127.0.0.1:{args.port}", flush=True)
    print(f"Configuration : http://127.0.0.1:{args.port}/configuration", flush=True)
    print("Pour arrêter : Ctrl+C dans cette fenêtre, ou fermez-la.", flush=True)
    print(flush=True)

    commande = [
        sys.executable,
        str(ROOT / "webapp.py"),
        "--port",
        str(args.port),
        "--open",
    ]
    try:
        return subprocess.call(commande, cwd=str(ROOT))
    except KeyboardInterrupt:
        print("\nArrêt demandé.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
