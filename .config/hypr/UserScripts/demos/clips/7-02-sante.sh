# nom: Page Santé + Remonter le temps
# groupe: 7-Mes outils
# duree: 22
# flou: non
clip() {
  titre "Santé de la config" "😄 dans la barre · score, mises à jour, sauvegardes" 2.5; sleep 2
  lance "$U/BilanSante.sh"; sleep 7; ferme_py Sante.py
  titre "🛡️ Avant la MAJ Hyprland" "une photo complète avant chaque mise à jour" 2.5; sleep 2
  titre "⏪ Remonter le temps" "Super+Ctrl+Z · revenir à n'importe quelle heure" 2; sleep 1
  vu 6 "$U/SauvegardeConfig.sh" menu
}
