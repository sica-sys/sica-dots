#!/usr/bin/env python3
"""🧪 Tests de la syntaxe des Notes : chaque test dit « si j'écris ceci, j'attends cela ».
Lancer tous les tests : bash ~/.config/hypr/UserScripts/tests/lancer.sh
Un test qui échoue = une fonction ne répond plus comme avant (le message dit laquelle et ce qu'elle a répondu)."""
import os, sys, unittest, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # le dossier UserScripts
from notes_syntaxe import (parse_jour, parse_heure, analyser, progres, barre_prog, terminer, reactiver,
                           diff_texte, prio_de, sans_prio, rappel_datetime, dessin_cadre, dessin_bulle, dessin_titre,
                           dessin_ligne, fleche_auto, largeur, DESSIN_RE)
from notes_cyber import cartes_de_note, slug, remplir_modele

DIM = dt.date(2026, 11, 8)                      # un dimanche, pour des dates qui ne bougent pas
AUJ = dt.date.today()
def dans(n): return AUJ + dt.timedelta(days=n)


class Dates(unittest.TestCase):
    def test_jours(self):
        for mot, attendu in [("demain", "2026-11-09"), ("lundi", "2026-11-09"), ("dimanche", "2026-11-15"),
                             ("3j", "2026-11-11"), ("2sem", "2026-11-22"), ("20/12", "2026-12-20"),
                             ("20/10", "2027-10-20"),            # date déjà passée cette année → l'an prochain
                             ("2026-12-25", "2026-12-25")]:
            with self.subTest(mot=mot):
                self.assertEqual(str(parse_jour(mot, DIM)), attendu)

    def test_jours_impossibles(self):
        for mot in ("31/02", "n'importe"):
            with self.subTest(mot=mot):
                self.assertIsNone(parse_jour(mot, DIM))

    def test_heures(self):
        for mot, attendu in [("14h", (14, 0)), ("14h30", (14, 30)), ("9:05", (9, 5)), ("2pm", (14, 0)), ("12am", (0, 0))]:
            with self.subTest(mot=mot):
                self.assertEqual(parse_heure(mot), attendu)
        self.assertIsNone(parse_heure("bof"))


class Lignes(unittest.TestCase):
    def test_tache_complete(self):
        titre, i = analyser("- [ ] Appeler la banque @demain 14h ~30m @@Paris rem:1h 1!")
        self.assertEqual(titre, "Appeler la banque")
        self.assertEqual((i["date"], i["heure"], i["lieu"], i["duree_min"], i["rappel"], i["prio"]),
                         (dans(1), (14, 0), "Paris", 30, "1h", "1"))

    def test_debut_recurrence_prio_cfait(self):
        titre, i = analyser("Réviser nmap #cyber ^demain @chaque lundi !2")
        self.assertEqual(titre, "Réviser nmap #cyber")             # le #tag reste dans le titre
        self.assertEqual((i["debut"], i["recur"], i["prio"]), (dans(1), "chaque lundi", "2"))

    def test_plusieurs_rappels_et_duree(self):
        titre, i = analyser("Courses ~1h30 rem:in 5m rem:8:00")
        self.assertEqual((titre, i["duree_min"], i["rappels"]), ("Courses", 90, ["in 5m", "8:00"]))

    def test_mise_en_forme_retiree(self):
        titre, i = analyser("Texte <!-- caché --> {rouge: mot} ~~barré~~ 🚩")
        self.assertEqual(titre, "Texte mot barré")
        self.assertTrue(i["flag"])

    def test_priorite_pas_prise_pour_une_heure(self):
        titre, i = analyser("Appeler la banque @demain @@La_Poste 2!")     # « 2! » = priorité, pas 2 h du matin
        self.assertEqual((titre, i["date"], i["heure"], i["lieu"], i["prio"]), ("Appeler la banque", dans(1), None, "La Poste", "2"))
        self.assertEqual(analyser("RDV @demain 9 !2")[1]["heure"], (9, 0))   # « 9 » seul reste bien une heure

    def test_titre(self):
        self.assertEqual(analyser("## Titre simple")[0], "Titre simple")

    def test_rappel_avant_echeance(self):
        self.assertEqual(rappel_datetime({"date": DIM, "heure": (14, 0)}, None, "1h"), dt.datetime(2026, 11, 8, 13, 0))


class Cases(unittest.TestCase):
    def test_progression(self):
        self.assertEqual(progres("- [x] a\n- [ ] b\n- [X] c\ntexte"), (2, 3))
        self.assertEqual(barre_prog(2, 3), "▰▰▰▱▱")

    def test_terminer_puis_reactiver(self):
        apres = terminer(["- [x] a", "- [ ] b"], 0)
        self.assertEqual(apres, ["- [ ] b", "", "---gris ✓ Terminé (1)", "- [x] a"])
        self.assertEqual(reactiver(apres, 3, 0), ["- [x] a", "- [ ] b"])

    def test_priorites(self):
        self.assertEqual(prio_de("a 3!\n- [x] b 1!\nc 2!"), "2")    # une case cochée ne compte plus
        self.assertEqual(sans_prio("tâche 2!"), "tâche")

    def test_diff(self):
        self.assertEqual(diff_texte("bonjour Sica", "bonsoir Sica"), (3, 6, "soi"))


class Dessiner(unittest.TestCase):
    def test_cadres(self):
        self.assertEqual(dessin_cadre(["Port SSH"], "arrondi"), ["╭──────────╮", "│ Port SSH │", "╰──────────╯"])
        self.assertEqual(dessin_cadre(["  a", "  bcd"], "double"), ["  ╔════════╗", "  ║ a      ║", "  ║ bcd    ║", "  ╚════════╝"])  # retrait gardé

    def test_bulles_titre_ligne(self):
        self.assertEqual(dessin_bulle(["Salut"]), ["╭───────╮", "│ Salut │", "╰─┬─────╯", "  ╰─▸"])
        self.assertEqual(dessin_bulle(["idée"], parole=False)[-2:], ["  ○", "   ○"])
        self.assertEqual(dessin_titre(["nmap"]), ["╔══════════╗", "║   NMAP   ║", "╚══════════╝"])
        self.assertEqual(dessin_ligne("═", 5), "═════")

    def test_emoji_compte_double(self):
        self.assertEqual(largeur("🎯 ok"), 5)
        self.assertEqual(len({largeur(l) for l in dessin_cadre(["🎯 cible", "port 80"])}), 1)   # toutes les lignes ont la même largeur

    def test_fleches_auto(self):
        self.assertEqual(fleche_auto("port 22 -", ">"), (1, "→"))
        self.assertEqual(fleche_auto("a =", ">"), (1, "⇒"))
        self.assertEqual(fleche_auto("b <", "-"), (1, "←"))
        self.assertEqual(fleche_auto("c ←", ">"), (1, "↔"))
        self.assertIsNone(fleche_auto("dans `code -", ">"))              # jamais dans du code
        self.assertIsNone(fleche_auto("", ">"))                           # « > » en début de ligne = citation

    def test_lignes_de_dessin_reperees(self):
        self.assertTrue(DESSIN_RE.search("╰─┬───╯") and DESSIN_RE.search("   ○"))
        self.assertIsNone(DESSIN_RE.search("- [ ] une tâche normale"))


class Cyber(unittest.TestCase):
    def test_cartes(self):
        note = "# Intro\nx ; y\n## Cartes à retenir\n- Port SSH ; 22\n- [ ] Port HTTP → 80\n<!-- a ; b -->\nab ; c"
        self.assertEqual(cartes_de_note(note), [("Port SSH", "22"), ("Port HTTP", "80")])

    def test_modele(self):
        self.assertEqual(slug("  Salle Pickle Rick! "), "salle-pickle-rick")
        self.assertEqual(remplir_modele("{{nom}} {{ip}} {{monip}} {{source}}", "Box", "", "thm", "08/11"),
                         "Box à remplir VPN coupé thm")


if __name__ == "__main__":
    unittest.main(verbosity=2)
