# nom: Ma journée (Super+O)
# groupe: 5-Productivité
# duree: 10
# flou: oui
clip() {
  titre "☀️ Ma journée" "Super+O · aujourd'hui, objectif, progression, défi" 2.5; sleep 2
  lance python3 "$U/Journee.py"; flou_fenetre 1.5; sleep 5; flou_fin; ferme_py Journee.py
}
