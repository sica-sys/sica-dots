# nom: Panneau Super+X
# groupe: 7-Mes outils
# duree: 10
# flou: non
clip() {
  titre "◧ Le panneau" "Super+X · boutons rapides, son, musique, état du PC" 2.5; sleep 2
  lance python3 "$U/Panneau.py"; sleep 6; ferme_py Panneau.py
}
