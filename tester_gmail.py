#!/usr/bin/env python3
"""Teste SMTP et IMAP avec la configuration privée data/gmail.env.

Aucun message n'est envoyé. Aucun secret n'est affiché.
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV_FILE = ROOT / "data" / "gmail.env"


def main() -> int:
    if not ENV_FILE.is_file():
        print("Fichier data/gmail.env absent.")
        print("Lancez d'abord « Configurer Gmail.bat ».")
        return 1

    # Charge le fichier dans l'environnement du processus.
    for ligne in ENV_FILE.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#") or "=" not in ligne:
            continue
        cle, valeur = ligne.split("=", 1)
        if cle.strip():
            os.environ[cle.strip()] = valeur.strip()

    import config_center

    resultats = []
    print("Test des connexions Gmail (aucun message envoyé)...")
    for nom in ("smtp", "imap"):
        resultat = config_center.tester_connecteur(nom)
        resultats.append(resultat)
        etat = "OK" if resultat["ok"] else "ÉCHEC"
        print(f"[{etat}] {nom.upper()} — {resultat['message']}")
    if all(resultat["ok"] for resultat in resultats):
        print("Statut : Gmail est correctement configuré.")
        return 0
    print("Statut : au moins une connexion a échoué. Relancez « Configurer Gmail.bat ».")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
