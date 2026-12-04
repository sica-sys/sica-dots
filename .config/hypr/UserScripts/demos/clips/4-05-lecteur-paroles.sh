# nom: Lecteur + Paroles
# groupe: 4-Musique
# duree: 16
# flou: non
clip() {
  playerctl play 2>/dev/null
  titre "🎧 Le Lecteur" "file d'attente, humeur, albums · en surimpression" 2.5; sleep 2
  lance python3 "$U/Lecteur.py" paroles; sleep 4
  titre "🎤 Paroles synchronisées" "la ligne chantée suit la couleur de la Cava" 2.5; sleep 8
  ferme_py Lecteur.py
}
