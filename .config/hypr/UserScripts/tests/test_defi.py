"""🏔️ Tests du Défi (Defi.py) : défi de l'année, frise des mois, résumé. Rien n'est écrit dans ton vrai fichier."""
import os, sys, unittest, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import Defi as D

AUJ = dt.date(2026, 11, 9)


class TestAnnee(unittest.TestCase):
    def test_ancien_fichier_garde(self):
        brut = {"debut": "2026-10-28", "fin": "2027-01-27", "objectifs": {"2026-10": [{"t": "commencer Python et bash", "fait": False, "echeance": "2026-12-15"}]}}
        d = D.nettoyer(brut, AUJ)
        self.assertEqual(d["objectifs"]["2026-10"][0]["t"], "commencer Python et bash")
        self.assertEqual(d["annees"], {})

    def test_objectifs_case_et_chiffre(self):
        d = D.defaut(AUJ)
        self.assertTrue(D.ajouter_objectif_annee(d, 2026, "Entrer au Cnam", "🎓", ""))
        self.assertTrue(D.ajouter_objectif_annee(d, 2026, "Salles TryHackMe", "🛡️", "60"))
        self.assertFalse(D.ajouter_objectif_annee(d, 2026, "Mauvais", "", "abc"))
        self.assertFalse(D.ajouter_objectif_annee(d, 2026, "  ", "", ""))
        D.basculer_objectif_annee(d, 2026, 0)
        self.assertTrue(D.maj_objectif_annee(d, 2026, 1, "34"))
        self.assertFalse(D.maj_objectif_annee(d, 2026, 0, "3"))          # une case ne prend pas de chiffre
        o = D.nettoyer(d, AUJ)["annees"]["2026"]["objectifs"]           # relu comme depuis le fichier
        self.assertEqual((o[0]["type"], o[0]["fait"]), ("case", 1))
        self.assertEqual((o[1]["type"], o[1]["fait"], o[1]["cible"]), ("chiffre", 34, 60))
        self.assertEqual(D.avances(d, 2026), (2, 2))

    def test_maximum(self):
        d = D.defaut(AUJ)
        for i in range(D.MAX_ANNUELS): self.assertTrue(D.ajouter_objectif_annee(d, 2026, f"o{i}"))
        self.assertFalse(D.ajouter_objectif_annee(d, 2026, "de trop"))

    def test_progression_annee(self):
        p = D.progression_annee(2026, AUJ)
        self.assertEqual((p["jour"], p["total"], p["restants"]), (313, 365, 52))
        self.assertEqual(D.progression_annee(2027, AUJ)["etat"], "avant")

    def test_frise(self):
        d = D.defaut(AUJ)
        D.ajouter_objectif(d, "2026-10", "a"); D.ajouter_objectif(d, "2026-10", "b"); D.basculer_objectif(d, "2026-10", 0)
        f = D.frise(d, 2026)
        self.assertEqual(len(f), 12)
        self.assertEqual(f[9], (1, 2)); self.assertEqual(f[10], (0, 0))

    def test_resume(self):
        d = D.nettoyer({"debut": "2026-10-28", "fin": "2027-01-27"}, AUJ)
        self.assertTrue(D.resume(d, AUJ).startswith("🏔️ Défi : jour 13 / 92"))
        D.ajouter_objectif_annee(d, 2026, "Salles", "🛡️", "60"); D.maj_objectif_annee(d, 2026, 0, 5)
        D.ajouter_objectif_annee(d, 2026, "Cnam")
        self.assertEqual(D.resume(d, AUJ), "🏔️ 2026 : 1/2 objectifs avancés · nov. 0/0")


if __name__ == "__main__":
    unittest.main()
