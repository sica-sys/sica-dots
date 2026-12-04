# nom: Résumé du jour
# groupe: 7-Mes outils
# duree: 14
# flou: oui
clip() {
  titre "☀️ Résumé du jour" "s'ouvre tout seul au 1er démarrage du jour" 2.5; sleep 2
  lance python3 "$U/Resume.py"; flou_fenetre 1.5; sleep 7; flou_fin; ferme_py Resume.py     # tes tâches et rendez-vous sont floutés
}
