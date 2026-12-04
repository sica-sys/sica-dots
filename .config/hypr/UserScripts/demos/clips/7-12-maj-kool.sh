# nom: Mise à jour KooL sans risque
# groupe: 7-Mes outils
# duree: 20
# flou: non
clip() {
  titre "🛡️ Mise à jour KooL" "avant · après · ce qui a changé · remonter le temps" 2.8; sleep 2
  vu 7 "$U/MajKool.sh" menu
  titre "🩺 Tout dans la page Santé" "une carte pour la sauvegarde et la réparation" 2.5; sleep 1.5
  lance "$U/BilanSante.sh"; sleep 6; ferme_py Sante.py
}
