#!/usr/bin/env python3
"""🧪 Tests de la météo de la Waybar (Meteo.py), sans internet : données réelles de Paris du 08/11/2026 à 11 h 15."""
import os, sys, re, json, html, unittest
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(ICI))
from Meteo import infobulle, icone, direction, colonnes, soleil
from notes_syntaxe import largeur

D = json.load(open(os.path.join(ICI, "meteo-exemple.json"), encoding="utf8"))
def brut(t): return html.unescape(re.sub(r"<[^>]+>", "", t))


class Meteo(unittest.TestCase):
    def test_entete_en_francais(self):
        t = brut(infobulle(D, "Paris"))
        self.assertTrue(t.startswith("📍 Paris · ⛅ 5°  peu nuageux"))
        self.assertIn("ressenti 2° · humidité 87 % · vent 6 km/h SE", t)
        self.assertIn("🌅 07:48 · 🌇 17:19", t)

    def test_journee_et_prochains_jours(self):
        t = brut(infobulle(D, "Paris"))
        self.assertIn("  12h      15h      18h      21h", t)
        self.assertIn("  lun. 9   mar. 10  mer. 11  jeu. 12", t)
        self.assertIn("  💧48 %   💧75 %   💧67 %   💧35 %", t)

    def test_nuit_apres_le_coucher(self):
        self.assertFalse(soleil(D["daily"], "2026-11-08T18:00"))       # coucher à 17:19
        self.assertTrue(soleil(D["daily"], "2026-11-08T15:00"))
        self.assertEqual(icone(1, jour=False), "🌙")

    def test_sans_connexion(self):
        self.assertIn("⚠️ pas de connexion · météo de 11:15", brut(infobulle(D, "Paris", vieille=True)))

    def test_outils(self):
        self.assertEqual([direction(x) for x in (0, 147, 225, 350)], ["N", "SE", "SO", "N"])
        self.assertEqual(largeur(brut(colonnes([("5°", None), ("9°", "#f5c66d")]))), 2 + 9 + 2)   # colonnes de 9 cases
        self.assertIn("&lt;", colonnes([("<b>", None)]))                    # texte échappé pour la Waybar


if __name__ == "__main__":
    unittest.main(verbosity=2)
