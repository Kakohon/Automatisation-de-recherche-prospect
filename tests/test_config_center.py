import json
import os
import unittest
from unittest.mock import patch

import config_center


ENV_COMPLET = {
    "YALLAH_ENV": "production",
    "YALLAH_PUBLIC_URL": "https://app.yallah.example",
    "YALLAH_ADMIN_PASSWORD": "mot-de-passe-de-16-caracteres",
    "YALLAH_ENABLE_LIVE": "1",
    "RESEND_API_KEY": "re_secret_a_ne_jamais_afficher",
    "YALLAH_FROM_EMAIL": "Yallah <contact@yallah.example>",
    "IMAP_HOST": "imap.yallah.example",
    "IMAP_USER": "contact@yallah.example",
    "IMAP_PASSWORD": "secret-imap",
    "WHATSAPP_ACCESS_TOKEN": "secret-meta-token",
    "WHATSAPP_PHONE_NUMBER_ID": "123456789012345",
    "WHATSAPP_TEMPLATE_NAME": "yallah_prise_en_charge",
    "WHATSAPP_TEMPLATE_LANGUAGE": "fr",
    "WHATSAPP_TEMPLATE_REVIEWED": "1",
    "WHATSAPP_VERIFY_TOKEN": "verif-secret",
    "WHATSAPP_APP_SECRET": "app-secret",
    "RESEND_WEBHOOK_SECRET": "whsec_secret",
    "YALLAH_RESEARCH_ENABLED": "1",
    "TAVILY_API_KEY": "tvly-secret",
    "GROQ_API_KEY": "gsk_secret",
    "YALLAH_DIGEST_EMAIL": "proprietaire@yallah.example",
    "YALLAH_DIGEST_AUTO": "1",
}


class ConfigurationCenterTests(unittest.TestCase):
    def rapport(self, env=None, contexte=None):
        with patch.dict(os.environ, env or {}, clear=True):
            return config_center.rapport_configuration(contexte or {"comptes_admin": 0, "pages_seo": 35})

    def test_sans_configuration_tout_est_signale_sans_secret(self):
        rapport = self.rapport({})
        self.assertFalse(rapport["secrets_exposes"])
        ids = [s["id"] for s in rapport["sections"]]
        self.assertEqual(ids, ["securite", "email", "whatsapp", "webhooks", "recherche",
                               "digest", "reseaux_sociaux", "donnees", "ia_b2c", "site"])
        self.assertGreater(rapport["resume"]["manquants"], 0)
        email = next(s for s in rapport["sections"] if s["id"] == "email")
        self.assertEqual(email["statut"], "a_configurer")
        self.assertIn("fournisseur_email", email["manquants"])
        self.assertIn("YALLAH_FROM_EMAIL", email["manquants"])
        self.assertEqual(next(i for i in email["items"] if i["cle"] == "RESEND_API_KEY")["etat"], "optionnel")

    def test_configuration_complete_rend_les_bloquants_prets(self):
        rapport = self.rapport(ENV_COMPLET)
        par_id = {s["id"]: s for s in rapport["sections"]}
        self.assertEqual(par_id["securite"]["statut"], "pret")
        self.assertEqual(par_id["email"]["statut"], "pret")
        self.assertEqual(par_id["whatsapp"]["statut"], "pret")
        self.assertEqual(par_id["webhooks"]["statut"], "pret")
        self.assertEqual(par_id["recherche"]["statut"], "pret")
        self.assertEqual(par_id["digest"]["statut"], "pret")
        self.assertEqual(rapport["resume"]["bloquants_prets"], rapport["resume"]["bloquants_total"])
        self.assertEqual(rapport["resume"]["manquants"], 0)

    def test_aucune_valeur_secrete_dans_le_rapport(self):
        texte = json.dumps(self.rapport(ENV_COMPLET), ensure_ascii=False)
        for secret in ("re_secret_a_ne_jamais_afficher", "secret-meta-token", "tvly-secret",
                       "gsk_secret", "secret-imap", "whsec_secret", "app-secret", "verif-secret"):
            self.assertNotIn(secret, texte)
        self.assertIn("https://app.yallah.example", texte)  # valeur publique, utile au diagnostic

    def test_compte_admin_ou_mot_de_passe_long(self):
        sans = self.rapport({"YALLAH_PUBLIC_URL": "https://app.example.ma"})
        self.assertIn("compte_admin", next(s for s in sans["sections"] if s["id"] == "securite")["manquants"])
        avec_compte = self.rapport({"YALLAH_PUBLIC_URL": "https://app.example.ma"}, {"comptes_admin": 1})
        self.assertNotIn("compte_admin", next(s for s in avec_compte["sections"] if s["id"] == "securite")["manquants"])
        court = self.rapport({"YALLAH_ADMIN_PASSWORD": "trop-court", "YALLAH_PUBLIC_URL": "https://app.example.ma"})
        securite = next(s for s in court["sections"] if s["id"] == "securite")
        item = next(i for i in securite["items"] if i["cle"] == "compte_admin")
        self.assertEqual(item["etat"], "invalide")


class ConnexionFournisseursTests(unittest.TestCase):
    def test_connecteur_inconnu_refuse(self):
        with self.assertRaises(ValueError):
            config_center.tester_connecteur("ftp")

    def test_resend_sans_cle(self):
        with patch.dict(os.environ, {}, clear=True):
            resultat = config_center.tester_connecteur("resend")
        self.assertFalse(resultat["ok"])
        self.assertIn("RESEND_API_KEY", resultat["message"])

    def test_resend_cle_acceptee_sans_exposer_la_cle(self):
        with patch.dict(os.environ, {"RESEND_API_KEY": "re_secret"}, clear=True), \
                patch.object(config_center, "_http_json", return_value=(200, {"data": [{"name": "yallah.ma"}]})):
            resultat = config_center.tester_connecteur("resend")
        self.assertTrue(resultat["ok"])
        self.assertEqual(resultat["details"]["domaines"], 1)
        self.assertNotIn("re_secret", json.dumps(resultat))

    def test_resend_refus_explique_sans_details_personnels(self):
        with patch.dict(os.environ, {"RESEND_API_KEY": "re_secret"}, clear=True), \
                patch.object(config_center, "_http_json", return_value=(401, {"message": "invalid api key"})):
            resultat = config_center.tester_connecteur("resend")
        self.assertFalse(resultat["ok"])
        self.assertIn("Clé refusée", resultat["message"])

    def test_whatsapp_valide_le_numero_et_la_version(self):
        with patch.dict(os.environ, {"WHATSAPP_ACCESS_TOKEN": "jeton", "WHATSAPP_PHONE_NUMBER_ID": "abc",
                                     "WHATSAPP_GRAPH_VERSION": "v23.0"}, clear=True):
            resultat = config_center.tester_connecteur("whatsapp")
        self.assertFalse(resultat["ok"])
        self.assertIn("numérique", resultat["message"])
        with patch.dict(os.environ, {"WHATSAPP_ACCESS_TOKEN": "jeton", "WHATSAPP_PHONE_NUMBER_ID": "123456789012345",
                                     "WHATSAPP_GRAPH_VERSION": "v23.0"}, clear=True), \
                patch.object(config_center, "_http_json", return_value=(200, {"verified_name": "Yallah", "display_phone_number": "+212 6 91 73 35 85"})):
            resultat = config_center.tester_connecteur("whatsapp")
        self.assertTrue(resultat["ok"])
        self.assertEqual(resultat["details"]["nom_verifie"], "Yallah")
        self.assertNotIn("jeton", json.dumps(resultat))

    def test_smtp_sans_hote(self):
        with patch.dict(os.environ, {}, clear=True):
            resultat = config_center.tester_connecteur("smtp")
        self.assertFalse(resultat["ok"])
        self.assertIn("SMTP_HOST", resultat["message"])

    def test_smtp_port_465_utilise_tls_implicite(self):
        class FauxClient:
            instances = []

            def __init__(self, *args, **kwargs):
                self.args, self.kwargs = args, kwargs
                FauxClient.instances.append(self)
                self.connecte = False

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def login(self, *args):
                self.connecte = True

        with patch.dict(os.environ, {"SMTP_HOST": "smtp.example.ma", "SMTP_PORT": "465",
                                     "SMTP_USER": "contact@example.ma", "SMTP_PASSWORD": "secret"}, clear=True), \
                patch.object(config_center.smtplib, "SMTP_SSL", FauxClient):
            resultat = config_center.tester_connecteur("smtp")
        self.assertTrue(resultat["ok"])
        self.assertEqual(len(FauxClient.instances), 1)
        self.assertTrue(FauxClient.instances[0].connecte)

    def test_tavily_et_groq_sans_cle(self):
        with patch.dict(os.environ, {}, clear=True):
            for nom in ("tavily", "groq"):
                resultat = config_center.tester_connecteur(nom)
                self.assertFalse(resultat["ok"])
                self.assertIn("absente", resultat["message"])


if __name__ == "__main__":
    unittest.main()
