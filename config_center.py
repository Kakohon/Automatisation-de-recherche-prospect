"""Centre de configuration Yallah — diagnostic des fonctionnalités, sans secret exposé.

Ce module ne modifie rien : il lit l'environnement du serveur et répond à trois
questions pour chaque fonctionnalité :

1. est-elle configurée ?
2. que manque-t-il exactement ?
3. peut-on vérifier le fournisseur sans envoyer de message ?

Les valeurs des clés, jetons et mots de passe ne sont JAMAIS renvoyées : seuls
leur présence et leur validité de forme sont indiquées. Les tests de connexion
(`tester_connecteur`) n'envoient aucun message : ils lisent une ressource ou
ouvrent une session puis se déconnectent.

Bibliothèque standard uniquement, comme le reste de l'application.
"""
from __future__ import annotations

import imaplib
import json
import os
import re
import smtplib
import ssl
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

import social_integrations

STATUTS = {
    "pret": {"libelle": "Prêt", "ton": "ok"},
    "partiel": {"libelle": "Partiel", "ton": "warn"},
    "a_configurer": {"libelle": "À configurer", "ton": "ko"},
    "non_configure": {"libelle": "Non configuré (optionnel)", "ton": "gray"},
}

SECRET_MARKERS = ("KEY", "TOKEN", "SECRET", "PASSWORD", "PASS")
NIVEAUX = ("bloquant", "recommande", "optionnel")


def _env(nom: str) -> str:
    return os.environ.get(nom, "").strip()


def _defini(nom: str) -> bool:
    return bool(_env(nom))


def _item(cle: str, libelle: str, etat: str, *, requis: bool = False, aide: str = "", detail: str = "") -> dict[str, Any]:
    """Un item de configuration. `etat` vaut ok | manquant | invalide | info | optionnel."""
    return {"cle": cle, "libelle": libelle, "etat": etat, "requis": requis, "aide": aide, "detail": detail}


def _secret(cle: str, libelle: str, *, requis: bool = True, aide: str = "") -> dict[str, Any]:
    present = _defini(cle)
    return _item(cle, libelle, "ok" if present else ("manquant" if requis else "optionnel"),
                 requis=requis, aide=aide, detail="défini" if present else "absent")


def _entier_valide(nom: str, defaut: int, mini: int, maxi: int) -> dict[str, Any]:
    brut = _env(nom)
    if not brut:
        return _item(nom, nom, "optionnel", aide=f"Valeur par défaut : {defaut}.", detail="défaut")
    try:
        val = int(brut)
    except ValueError:
        return _item(nom, nom, "invalide", aide=f"Nombre entier attendu ({mini}–{maxi}).", detail="valeur non numérique")
    if not mini <= val <= maxi:
        return _item(nom, nom, "invalide", aide=f"Valeur attendue entre {mini} et {maxi}.", detail=str(val))
    return _item(nom, nom, "ok", detail=str(val))


def _url_https_valide(nom: str, *, requis: bool = True) -> dict[str, Any]:
    brut = _env(nom)
    if not brut:
        return _item(nom, nom, "manquant" if requis else "optionnel", requis=requis,
                     aide="URL HTTPS publique, sans query ni fragment (ex. https://app.exemple.ma).")
    parsed = urlparse(brut)
    if parsed.scheme != "https" or not parsed.netloc or parsed.query or parsed.fragment or parsed.username:
        return _item(nom, nom, "invalide", requis=requis,
                     aide="HTTPS requis, sans identifiants, query ni fragment.", detail="format invalide")
    return _item(nom, nom, "ok", requis=requis, detail=brut)


def _statut(required_ok: int, required_total: int, configured: int) -> str:
    if required_total and required_ok == required_total:
        return "pret"
    if required_ok or configured:
        return "partiel"
    return "a_configurer"


def _section(
    identifiant: str,
    titre: str,
    objectif: str,
    niveau: str,
    items: list[dict[str, Any]],
    *,
    etapes: tuple[str, ...] = (),
    tests: tuple[str, ...] = (),
    doc: str = "WEB_APP.md",
    note: str = "",
) -> dict[str, Any]:
    requis = [i for i in items if i["requis"]]
    ok = [i for i in requis if i["etat"] == "ok"]
    configured = [i for i in items if i["etat"] == "ok"]
    if not requis:
        statut = "pret" if niveau != "optionnel" or configured else "non_configure"
    else:
        statut = _statut(len(ok), len(requis), len(configured))
        if niveau == "optionnel" and statut == "a_configurer":
            statut = "non_configure"
    return {
        "id": identifiant,
        "titre": titre,
        "objectif": objectif,
        "niveau": niveau,
        "statut": statut,
        "statut_libelle": STATUTS[statut]["libelle"],
        "ton": STATUTS[statut]["ton"],
        "items": items,
        "manquants": [i["cle"] for i in requis if i["etat"] != "ok"],
        "etapes": list(etapes),
        "tests": list(tests),
        "documentation": doc,
        "note": note,
    }


def _fournisseur_email() -> tuple[str, bool]:
    resend = bool(_env("RESEND_API_KEY") and _env("YALLAH_FROM_EMAIL"))
    smtp = bool(_env("SMTP_HOST") and _env("YALLAH_FROM_EMAIL"))
    if resend:
        return "resend", True
    if smtp:
        return "smtp", True
    return "aucun", False


def _admin_configure(contexte: dict[str, Any]) -> bool:
    comptes = contexte.get("comptes_admin")
    mot_de_passe = _env("YALLAH_ADMIN_PASSWORD")
    if isinstance(comptes, int) and comptes > 0:
        return True
    return len(mot_de_passe) >= 16


def _admin_item(contexte: dict[str, Any]) -> dict[str, Any]:
    comptes = contexte.get("comptes_admin")
    mot_de_passe = _env("YALLAH_ADMIN_PASSWORD")
    if isinstance(comptes, int) and comptes > 0:
        return _item("compte_admin", "Compte administrateur local", "ok", requis=True,
                     aide="Créé avec manage.py user-add (16 caractères minimum).",
                     detail=f"{comptes} compte(s) actif(s)")
    if mot_de_passe:
        if len(mot_de_passe) < 16:
            return _item("compte_admin", "Compte administrateur", "invalide", requis=True,
                         aide="16 caractères minimum pour les envois réels.", detail="mot de passe trop court")
        return _item("compte_admin", "Compte administrateur", "ok", requis=True, detail="mot de passe de secours défini")
    return _item("compte_admin", "Compte administrateur", "manquant", requis=True,
                 aide="Créer un compte (16 caractères minimum) avant toute mise en ligne.",
                 detail="aucun compte, aucun mot de passe")


def _public_url_item() -> dict[str, Any]:
    return _url_https_valide("YALLAH_PUBLIC_URL")


def _live_item() -> dict[str, Any]:
    live = _env("YALLAH_ENABLE_LIVE") == "1"
    return _item("YALLAH_ENABLE_LIVE", "Autorisation d'envoi réel", "ok" if live else "manquant",
                 requis=True,
                 aide="À activer en dernier, après tous les tests. 0 = simulation stricte.",
                 detail="1 (envoi réel autorisé)" if live else "0 (simulation)")


def _sections(contexte: dict[str, Any]) -> list[dict[str, Any]]:
    sections: list[dict[str, Any]] = []

    # 1. Accès et sécurité -----------------------------------------------------
    env_val = _env("YALLAH_ENV") or "development"
    sections.append(_section(
        "securite",
        "Accès, comptes et HTTPS",
        "Protéger l'espace privé et permettre les liens de désinscription signés.",
        "bloquant",
        [
            _item("YALLAH_ENV", "Mode d'exploitation", "ok" if env_val == "production" else "info",
                  aide="production active les contrôles de démarrage (HTTPS, administrateur).",
                  detail=env_val),
            _admin_item(contexte),
            _public_url_item(),
            _item("YALLAH_AUTO_BACKUP", "Sauvegarde automatique", "ok" if _env("YALLAH_AUTO_BACKUP") != "0" else "optionnel",
                  aide="Laisser à 1 : sauvegarde quotidienne de la base.",
                  detail="activée" if _env("YALLAH_AUTO_BACKUP") != "0" else "désactivée"),
        ],
        etapes=(
            "Définir YALLAH_ENV=production et YALLAH_PUBLIC_URL=https://votre-domaine.",
            "Créer un compte fort : python3 manage.py user-add admin --role admin (16 caractères minimum) "
            "ou définir YALLAH_ADMIN_PASSWORD.",
            "Activer HTTPS chez l'hébergeur (Render le fournit ; Docker : proxy TLS devant le conteneur).",
        ),
        doc="WEB_APP.md",
        note="Sans administrateur, le mode local de confiance n'est pas protégé : ne jamais l'exposer sur Internet.",
    ))

    # 2. Email -----------------------------------------------------------------
    fournisseur, pret_fournisseur = _fournisseur_email()
    live = _env("YALLAH_ENABLE_LIVE") == "1"
    email_items = [
        _item("fournisseur_email", "Fournisseur d'envoi", "ok" if pret_fournisseur else "manquant", requis=True,
              aide="Resend (API) ou SMTP sortant, avec un expéditeur validé.",
              detail=fournisseur if pret_fournisseur else "aucun (RESEND_API_KEY ou SMTP_HOST + YALLAH_FROM_EMAIL)"),
        _secret("RESEND_API_KEY", "Resend — clé API", requis=False,
                aide="Alternative recommandée : domaine validé, clé serveur d'envoi."),
        _secret("SMTP_HOST", "SMTP — hôte sortant", requis=False,
                aide="Alternative sans Resend (ex. smtp.gmail.com avec mot de passe d'application)."),
        _secret("YALLAH_FROM_EMAIL", "Expéditeur (YALLAH_FROM_EMAIL)", requis=True,
                aide="Adresse sur un domaine validé chez le fournisseur, ex. Yallah <contact@domaine.ma>."),
        _secret("IMAP_HOST", "IMAP — hôte entrant (optionnel)", requis=False,
                aide="Permet manage.py imap-poll : réponses entrantes et STOP par email."),
        _live_item(),
    ]
    if _env("YALLAH_EMAIL_TRACKING") == "1":
        email_items.append(_item("YALLAH_EMAIL_TRACKING", "Tracking email", "info",
                                 aide="Désactivé par défaut ; les pixels invasifs ne sont pas utilisés.",
                                 detail="1 (à justifier)"))
    sections.append(_section(
        "email",
        "Envoi d'emails et réponses entrantes",
        "Envoyer les campagnes et messages validés depuis l'application, et lire les réponses.",
        "bloquant",
        email_items,
        etapes=(
            "Créer un compte Resend, valider le domaine (SPF/DKIM) puis générer une clé serveur.",
            "Définir RESEND_API_KEY et YALLAH_FROM_EMAIL (ou SMTP_HOST/SMTP_USER/SMTP_PASSWORD).",
            "Ajouter IMAP_HOST/IMAP_USER/IMAP_PASSWORD pour importer les réponses et les STOP.",
            "Tester la connexion depuis la page Configuration, puis activer YALLAH_ENABLE_LIVE=1.",
        ),
        tests=("resend", "smtp", "imap"),
        doc="WEB_APP.md",
        note="Sans fournisseur, les liens mailto préremplis restent utilisables à la main : aucun envoi automatique. "
             "La carte reste « Partiel » tant que YALLAH_ENABLE_LIVE=0 : le fournisseur est prêt, les envois restent simulés. "
             "Les campagnes automatiques exigent en plus YALLAH_PUBLIC_URL (section Accès) pour le lien de désinscription ; "
             "l'administrateur et l'URL publique sont suivis dans cette section.",
    ))

    # 3. WhatsApp --------------------------------------------------------------
    phone_id = _env("WHATSAPP_PHONE_NUMBER_ID")
    template = _defini("WHATSAPP_TEMPLATE_NAME")
    reviewed = _env("WHATSAPP_TEMPLATE_REVIEWED") == "1"
    wa_items = [
        _secret("WHATSAPP_ACCESS_TOKEN", "Jeton d'accès Meta", requis=True,
                aide="Jeton serveur du compte WhatsApp Business (Cloud API)."),
        _item("WHATSAPP_PHONE_NUMBER_ID", "Identifiant du numéro expéditeur",
              "ok" if phone_id.isdigit() else ("invalide" if phone_id else "manquant"), requis=True,
              aide="Identifiant numérique (Phone number ID) trouvé dans Meta Business.", detail="défini" if phone_id else "absent"),
        _secret("WHATSAPP_TEMPLATE_NAME", "Modèle approuvé", requis=True,
                aide="Modèle marketing approuvé, corps à exactement une variable texte."),
        _item("WHATSAPP_TEMPLATE_LANGUAGE", "Langue du modèle",
              "ok" if _defini("WHATSAPP_TEMPLATE_LANGUAGE") else "optionnel",
              aide="Code exact de la traduction approuvée (fr par défaut).",
              detail=_env("WHATSAPP_TEMPLATE_LANGUAGE") or "fr"),
        _item("WHATSAPP_TEMPLATE_REVIEWED", "Modèle vérifié",
              "ok" if reviewed else "manquant", requis=True,
              aide="Passer à 1 seulement après vérification réelle du contrat du modèle.",
              detail="1" if reviewed else "0"),
        _item("WHATSAPP_GRAPH_VERSION", "Version Graph",
              "ok" if re.fullmatch(r"v\d+\.\d+", _env("WHATSAPP_GRAPH_VERSION") or "v23.0") else "invalide",
              aide="Version prise en charge par le compte (ex. v23.0).",
              detail=_env("WHATSAPP_GRAPH_VERSION") or "v23.0"),
        _live_item(),
    ]
    sections.append(_section(
        "whatsapp",
        "WhatsApp Business (Meta Cloud API)",
        "Envoyer les messages validés sur WhatsApp, avec opt-in et modèle approuvé.",
        "bloquant",
        wa_items,
        etapes=(
            "Créer/vérifier le compte WhatsApp Business, ajouter le numéro expéditeur.",
            "Créer un modèle marketing avec UNE variable de corps, attendre l'approbation Meta.",
            "Définir WHATSAPP_ACCESS_TOKEN, WHATSAPP_PHONE_NUMBER_ID, WHATSAPP_TEMPLATE_NAME, "
            "WHATSAPP_TEMPLATE_LANGUAGE ; vérifier le contrat puis WHATSAPP_TEMPLATE_REVIEWED=1.",
            "Tester la connexion depuis la page Configuration avant d'activer YALLAH_ENABLE_LIVE=1.",
        ),
        tests=("whatsapp",),
        doc="WEB_APP.md",
        note="Aucun envoi WhatsApp sans opt-in documenté ; hors fenêtre 24 h, le modèle approuvé est obligatoire.",
    ))

    # 4. Webhooks --------------------------------------------------------------
    webhook_items = [
        _secret("WHATSAPP_VERIFY_TOKEN", "Jeton de vérification Meta", requis=True,
                aide="Chaîne libre choisie par vous, à recopier dans la configuration du webhook Meta."),
        _secret("WHATSAPP_APP_SECRET", "Secret d'application Meta", requis=True,
                aide="Vérifie la signature X-Hub-Signature-256 des événements entrants."),
        _secret("RESEND_WEBHOOK_SECRET", "Secret de signature Resend", requis=True,
                aide="Clé whsec_… fournie par Resend pour les événements de livraison/rebond."),
        _public_url_item(),
    ]
    sections.append(_section(
        "webhooks",
        "Retours fournisseurs (livraisons, rebonds, STOP)",
        "Mettre à jour les statuts de livraison et arrêter immédiatement un contact qui écrit STOP.",
        "recommande",
        webhook_items,
        etapes=(
            "Meta : URL https://votre-domaine/webhooks/meta, jeton WHATSAPP_VERIFY_TOKEN, "
            "abonnement aux champs messages et message_status.",
            "Resend : URL https://votre-domaine/webhooks/resend avec le secret de signature (whsec_…).",
            "Vérifier la poignée de main GET /webhooks/meta puis envoyer un événement de test.",
        ),
        doc="IMPLEMENTATION.md",
        note="Sans webhooks, les statuts restent « acceptés par l'API » ; les STOP WhatsApp ne sont pas traités automatiquement.",
    ))

    # 5. Recherche web B2B -----------------------------------------------------
    recherche_items = [
        _item("YALLAH_RESEARCH_ENABLED", "Recherche activée",
              "ok" if _env("YALLAH_RESEARCH_ENABLED") == "1" else "manquant", requis=True,
              aide="Passer à 1 uniquement quand Tavily et Groq sont configurés.",
              detail="1" if _env("YALLAH_RESEARCH_ENABLED") == "1" else "0 ou absent"),
        _secret("TAVILY_API_KEY", "Tavily — clé API", requis=True,
                aide="Découverte des pages publiques (résultats + URL sources)."),
        _secret("GROQ_API_KEY", "Groq — clé API", requis=True,
                aide="Classement des résultats, sans invention de coordonnées."),
        _item("GROQ_MODEL", "Modèle Groq", "ok" if _defini("GROQ_MODEL") else "optionnel",
              aide="Modèle de classement ; défaut openai/gpt-oss-20b.",
              detail=_env("GROQ_MODEL") or "openai/gpt-oss-20b"),
        _entier_valide("YALLAH_RESEARCH_MAX_PER_DAY", 50, 0, 5000),
        _entier_valide("YALLAH_RESEARCH_INTERVAL_HOURS", 5, 1, 168),
        _entier_valide("YALLAH_RESEARCH_QUERIES_PER_CYCLE", 5, 1, 50),
    ]
    sections.append(_section(
        "recherche",
        "Recherche web B2B autonome (Tavily + Groq)",
        "Découvrir des professionnels publics toutes les 5 h, sans jamais contacter un particulier.",
        "recommande",
        recherche_items,
        etapes=(
            "Créer une clé Tavily et une clé Groq, puis les définir côté serveur.",
            "Définir YALLAH_RESEARCH_ENABLED=1 ; le budget journalier est partagé et persisté.",
            "Vérifier les deux fournisseurs depuis la page Configuration.",
            "Le cycle démarre seul (toutes les 5 h par défaut) : découverte et préparation uniquement.",
        ),
        tests=("tavily", "groq"),
        doc="PROSPECTION_AUTONOME.md",
        note="Les particuliers et candidats sont écartés de la recherche web (règle appliquée dans le code).",
    ))

    # 6. Digest quotidien ------------------------------------------------------
    digest_email = _env("YALLAH_DIGEST_EMAIL") or _env("YALLAH_DIGEST_TO")
    digest_wa = _env("YALLAH_DIGEST_WHATSAPP")
    digest_provider = (pret_fournisseur and bool(digest_email)) or (bool(_env("WHATSAPP_ACCESS_TOKEN")) and bool(digest_wa))
    sections.append(_section(
        "digest",
        "Rapport quotidien (Daily Digest)",
        "Recevoir chaque matin les demandes et prospects prioritaires, sans coordonnées sensibles sur WhatsApp.",
        "recommande",
        [
            _item("destinataire_digest", "Destinataire interne", "ok" if (digest_email or digest_wa) else "manquant",
                  requis=True,
                  aide="Adresse email et/ou numéro WhatsApp du propriétaire (jamais un prospect).",
                  detail="email + WhatsApp" if digest_email and digest_wa else ("email" if digest_email else ("WhatsApp" if digest_wa else "aucun"))),
            _item("fournisseur_digest", "Canal d'envoi prêt", "ok" if digest_provider and live else "manquant",
                  requis=True,
                  aide="Un fournisseur configuré, un destinataire et YALLAH_ENABLE_LIVE=1.",
                  detail="prêt" if digest_provider and live else "en attente"),
            _item("YALLAH_DIGEST_AUTO", "Envoi automatique", "ok" if _env("YALLAH_DIGEST_AUTO") == "1" else "optionnel",
                  aide="1 = envoi automatique après génération ; sinon génération et envoi manuels dans l'interface.",
                  detail="1" if _env("YALLAH_DIGEST_AUTO") == "1" else "manuel"),
            _entier_valide("YALLAH_DIGEST_HOUR", 8, 0, 23),
        ],
        etapes=(
            "Définir YALLAH_DIGEST_EMAIL (et/ou YALLAH_DIGEST_WHATSAPP).",
            "Configurer le fournisseur email ou WhatsApp et activer YALLAH_ENABLE_LIVE=1.",
            "Choisir YALLAH_DIGEST_AUTO=1 pour l'envoi automatique, ou garder le bouton « Envoyer ».",
        ),
        doc="GUIDE_ACQUISITION_AUTONOME.md",
        note="Le digest est toujours consultable dans « Acquisition autonome », même sans fournisseur configuré.",
    ))

    # 7. Réseaux sociaux -------------------------------------------------------
    try:
        readiness = social_integrations.integration_readiness(os.environ)
    except Exception:
        readiness = {}
    social_items = []
    for plateforme, libelle in (("facebook", "Meta — Facebook"), ("instagram", "Meta — Instagram"),
                                ("tiktok", "TikTok"), ("linkedin", "LinkedIn")):
        etat = readiness.get(plateforme) or {}
        configure = bool(etat.get("configured"))
        social_items.append(_item(
            f"social_{plateforme}", libelle,
            "ok" if configure else "optionnel",
            requis=False,
            aide="Socle de quotas uniquement : aucune synchronisation de leads n'est branchée dans cette version.",
            detail="configuration locale complète" if configure else "non configuré",
        ))
    sections.append(_section(
        "reseaux_sociaux",
        "Leads réseaux sociaux (Meta, TikTok, LinkedIn)",
        "Préparer les quotas et l'approbation officielle ; ce socle ne récupère pas encore de leads.",
        "optionnel",
        social_items,
        etapes=(
            "Obtenir les accès officiels (Lead Forms) et les permissions exactes.",
            "Définir les jetons et *_LEADS_APPROVED=1 seulement après validation réelle.",
            "Tester sur des leads de test avant toute activation commerciale.",
        ),
        doc="GUIDE_ACQUISITION_AUTONOME.md",
        note="Aucun scraping ni DM non sollicité : les variables seules ne prouvent pas l'approbation de la plateforme.",
    ))

    # 8. Données et sauvegardes ------------------------------------------------
    db_path = contexte.get("db") or os.environ.get("YALLAH_DB") or "data/yallah.sqlite3"
    dernier_backup = str(contexte.get("dernier_backup") or "")
    sections.append(_section(
        "donnees",
        "Base de données, sauvegardes et persistance",
        "Conserver les fiches, consentements, refus et l'audit sur un stockage durable.",
        "recommande",
        [
            _item("YALLAH_DB", "Chemin de la base SQLite", "ok", detail=str(db_path),
                  aide="Sur Render : /var/data/yallah.sqlite3 avec disque persistant. Docker : volume /data."),
            _item("YALLAH_AUTO_BACKUP", "Sauvegarde quotidienne",
                  "ok" if _env("YALLAH_AUTO_BACKUP") != "0" else "optionnel",
                  detail="activée" if _env("YALLAH_AUTO_BACKUP") != "0" else "désactivée"),
            _item("dernier_backup", "Dernière sauvegarde", "ok" if dernier_backup else "info",
                  detail=dernier_backup or "aucune encore"),
            _item("volume_persistant", "Volume persistant", "info",
                  detail=contexte.get("volume") or "à vérifier chez l'hébergeur",
                  aide="Sans disque persistant, la base est perdue à chaque redéploiement."),
        ],
        etapes=(
            "Vérifier que YALLAH_DB pointe vers un volume persistant.",
            "Conserver YALLAH_AUTO_BACKUP=1 et copier régulièrement les sauvegardes hors du serveur.",
            "Tester une restauration : python3 manage.py restore <fichier> --confirm.",
        ),
        doc="WEB_APP.md",
        note="La base contient des données personnelles (consentements, coordonnées) : accès et durée de conservation à encadrer.",
    ))

    # 9. IA contenus B2C (CLI) -------------------------------------------------
    sections.append(_section(
        "ia_b2c",
        "Génération de contenus B2C par IA (ligne de commande)",
        "Produire des textes de publication locaux avec le garde-fou anti-invention.",
        "optionnel",
        [_secret("ANTHROPIC_API_KEY", "Anthropic — clé API", requis=False,
                 aide="Utilisée uniquement par yallah_b2c.py ; le garde-fou bloque prix, délais et garanties inventés.")],
        etapes=(
            "Définir ANTHROPIC_API_KEY dans l'environnement du poste qui lance yallah_b2c.py.",
            "Lancer d'abord python3 yallah_b2c.py --dry-run (matrice et liens, sans IA).",
        ),
        doc="README.md",
        note="Non nécessaire au fonctionnement de l'interface web.",
    ))

    # 10. Site et pages publiques ----------------------------------------------
    site = _env("YALLAH_SITE_WEB") or "https://yallahservices-one.vercel.app"
    sections.append(_section(
        "site",
        "Site officiel et pages SEO locales",
        "Relier les 35 pages quartier × besoin au formulaire entrant et au WhatsApp officiel.",
        "recommande",
        [
            _url_https_valide("YALLAH_PUBLIC_URL"),
            _item("YALLAH_SITE_WEB", "Site vitrine officiel", "ok" if urlparse(site).scheme == "https" else "invalide",
                  aide="Inclus dans les messages B2B/B2C ; ne jamais utiliser un autre lien.", detail=site),
            _item("pages_seo", "Pages locales publiées", "ok" if (contexte.get("pages_seo") or 0) >= 1 else "info",
                  detail=f"{contexte.get('pages_seo', '—')} page(s) générées", aide="Générées automatiquement : /services et /services/<slug>."),
        ],
        etapes=(
            "Définir YALLAH_PUBLIC_URL (domaine public) et YALLAH_SITE_WEB (site vitrine).",
            "Vérifier /services et une page /services/<slug> depuis l'extérieur.",
            "Relier le bouton WhatsApp officiel et le formulaire /demande sur le site vitrine.",
        ),
        doc="IMPLEMENTATION.md",
    ))
    return sections


def rapport_configuration(contexte: dict[str, Any] | None = None) -> dict[str, Any]:
    """Rapport complet, sans aucune valeur secrète."""
    contexte = dict(contexte or {})
    sections = _sections(contexte)
    bloquants = [s for s in sections if s["niveau"] == "bloquant"]
    prets = [s for s in sections if s["statut"] == "pret"]
    manquants: list[str] = []
    for section in sections:
        for cle in section["manquants"]:
            if cle not in manquants:
                manquants.append(cle)
    return {
        "genere_le": contexte.get("maintenant") or "",
        "environnement": _env("YALLAH_ENV") or "development",
        "mode_envoi": "réel autorisé" if _env("YALLAH_ENABLE_LIVE") == "1" else "simulation / manuel",
        "sections": sections,
        "resume": {
            "sections_total": len(sections),
            "sections_pretes": len(prets),
            "bloquants_total": len(bloquants),
            "bloquants_prets": sum(1 for s in bloquants if s["statut"] == "pret"),
            "manquants": len(manquants),
        },
        "a_faire_en_priorite": manquants[:12],
        "secrets_exposes": False,
    }


# ---------------------------------------------------------------------------
# Tests de connexion fournisseurs — aucune donnée sensible renvoyée
# ---------------------------------------------------------------------------
def _http_json(methode: str, url: str, *, headers: dict[str, str] | None = None,
               payload: dict[str, Any] | None = None, timeout: int = 15) -> tuple[int, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(url, data=data, headers=headers or {}, method=methode)
    try:
        with urlopen(request, timeout=timeout) as response:
            raw = response.read(200_000).decode("utf-8", "replace")
            return response.status, (json.loads(raw) if raw else {})
    except HTTPError as exc:
        raw = exc.read(8000).decode("utf-8", "replace")[:800]
        try:
            return exc.code, json.loads(raw)
        except (TypeError, ValueError):
            return exc.code, {"message": raw}
    except URLError as exc:
        raise ValueError(f"Réseau inaccessible : {exc.reason}") from exc


def _reponse(connecteur: str, ok: bool, message: str, **details: Any) -> dict[str, Any]:
    return {"connecteur": connecteur, "ok": ok, "message": message, "details": details}


def _erreur_provider(connecteur: str, code: int, data: Any) -> dict[str, Any]:
    message = ""
    if isinstance(data, dict):
        message = str(data.get("message") or data.get("error") or "")
    message = message[:300] or "réponse sans détail"
    return _reponse(connecteur, False, f"Refusé par le fournisseur (HTTP {code}) : {message}")


def tester_connecteur(nom: str) -> dict[str, Any]:
    """Vérifie un fournisseur SANS envoyer de message. Aucun secret n'est renvoyé."""
    nom = (nom or "").strip().lower()
    if nom == "resend":
        cle = _env("RESEND_API_KEY")
        if not cle:
            return _reponse(nom, False, "RESEND_API_KEY absente.")
        code, data = _http_json("GET", "https://api.resend.com/domains", headers={"Authorization": "Bearer " + cle})
        if code == 200:
            domaines = data.get("data") if isinstance(data, dict) else []
            nombre = len(domaines) if isinstance(domaines, list) else 0
            return _reponse(nom, True, f"Clé acceptée par Resend — {nombre} domaine(s) visible(s).", domaines=nombre)
        if code in (401, 403):
            return _reponse(nom, False,
                            "Clé refusée par Resend, ou clé « envoi seul » sans droit de lister les domaines. "
                            "Un envoi de test contrôlé reste nécessaire.")
        return _erreur_provider(nom, code, data)

    if nom == "smtp":
        hote, port = _env("SMTP_HOST"), _env("SMTP_PORT") or "587"
        if not hote:
            return _reponse(nom, False, "SMTP_HOST absente.")
        try:
            port_num = int(port)
            utilisateur, mot_de_passe = _env("SMTP_USER"), os.environ.get("SMTP_PASSWORD", "")
            if port_num == 465:
                with smtplib.SMTP_SSL(hote, port_num, timeout=12,
                                      context=ssl.create_default_context()) as client:
                    if utilisateur:
                        client.login(utilisateur, mot_de_passe)
            else:
                with smtplib.SMTP(hote, port_num, timeout=12) as client:
                    client.ehlo()
                    if _env("SMTP_USE_TLS") != "0":
                        client.starttls(context=ssl.create_default_context())
                        client.ehlo()
                    if utilisateur:
                        client.login(utilisateur, mot_de_passe)
            return _reponse(nom, True, "Connexion SMTP et authentification réussies — aucun message envoyé.")
        except Exception as exc:  # noqa: BLE001 — message synthétique uniquement
            return _reponse(nom, False, f"Échec SMTP ({type(exc).__name__}). Vérifiez hôte, port, TLS et identifiants.")

    if nom == "imap":
        hote, port = _env("IMAP_HOST"), _env("IMAP_PORT") or "993"
        utilisateur, mot_de_passe = _env("IMAP_USER"), os.environ.get("IMAP_PASSWORD", "")
        if not hote or not utilisateur or not mot_de_passe:
            return _reponse(nom, False, "IMAP_HOST, IMAP_USER et IMAP_PASSWORD requis.")
        try:
            with imaplib.IMAP4_SSL(hote, int(port), timeout=12) as client:
                client.login(utilisateur, mot_de_passe)
                client.logout()
            return _reponse(nom, True, "Connexion IMAP et authentification réussies — aucune boîte modifiée.")
        except Exception as exc:  # noqa: BLE001
            return _reponse(nom, False, f"Échec IMAP ({type(exc).__name__}). Vérifiez l'hôte, le port et le mot de passe d'application.")

    if nom == "whatsapp":
        jeton, phone_id = _env("WHATSAPP_ACCESS_TOKEN"), _env("WHATSAPP_PHONE_NUMBER_ID")
        version = _env("WHATSAPP_GRAPH_VERSION") or "v23.0"
        if not jeton or not phone_id.isdigit():
            return _reponse(nom, False, "WHATSAPP_ACCESS_TOKEN et WHATSAPP_PHONE_NUMBER_ID numérique requis.")
        if not re.fullmatch(r"v\d+\.\d+", version):
            return _reponse(nom, False, "WHATSAPP_GRAPH_VERSION invalide (attendu vXX.Y).")
        code, data = _http_json(
            "GET",
            f"https://graph.facebook.com/{version}/{phone_id}?fields=verified_name,display_phone_number",
            headers={"Authorization": "Bearer " + jeton},
        )
        if code == 200 and isinstance(data, dict):
            return _reponse(nom, True, "Numéro WhatsApp Business accessible.",
                            nom_verifie=str(data.get("verified_name") or ""),
                            numero=str(data.get("display_phone_number") or ""))
        return _erreur_provider(nom, code, data)

    if nom == "tavily":
        cle = _env("TAVILY_API_KEY")
        if not cle:
            return _reponse(nom, False, "TAVILY_API_KEY absente.")
        code, data = _http_json("POST", "https://api.tavily.com/search", payload={
            "api_key": cle,
            "query": "Yallah Services Casablanca",
            "search_depth": "basic",
            "max_results": 1,
            "include_answer": False,
        })
        if code == 200:
            resultats = data.get("results") if isinstance(data, dict) else []
            return _reponse(nom, True, "Clé Tavily acceptée — recherche de contrôle effectuée.",
                            resultats=len(resultats) if isinstance(resultats, list) else 0)
        return _erreur_provider(nom, code, data)

    if nom == "groq":
        cle = _env("GROQ_API_KEY")
        if not cle:
            return _reponse(nom, False, "GROQ_API_KEY absente.")
        code, data = _http_json("GET", "https://api.groq.com/openai/v1/models", headers={"Authorization": "Bearer " + cle})
        if code == 200:
            modeles = data.get("data") if isinstance(data, dict) else []
            return _reponse(nom, True, "Clé Groq acceptée.",
                            modeles=len(modeles) if isinstance(modeles, list) else 0)
        return _erreur_provider(nom, code, data)

    raise ValueError("Connecteur inconnu (resend, smtp, imap, whatsapp, tavily, groq)")
