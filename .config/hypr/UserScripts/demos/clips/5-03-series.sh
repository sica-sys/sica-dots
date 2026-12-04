# nom: Mes séries
# groupe: 5-Productivité
# duree: 11
# flou: non
clip() {
  titre "📺 Mes séries" "carrousel d'affiches · reprise là où tu t'es arrêté · contour aux couleurs de la Cava" 2.8; sleep 2
  lance python3 "$U/Series.py"; sleep 7; ferme_py Series.py
}
