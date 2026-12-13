# nom: Menus collés à la barre (Temps d'écran, Claude, Signal)
# groupe: 3-Ma déco
# duree: 20
# flou: non
clip() {
  titre "Des menus collés à la barre" "ils sortent de leur pastille, coins en oreilles" 2.5; sleep 2
  lance python3 "$U/TempsEcran.py" panneau; sleep 4.5; ferme_py TempsEcran.py
  lance python3 "$U/UsageClaude.py" fenetre; sleep 4.5; ferme_py UsageClaude.py
  lance python3 "$U/Signal.py" fenetre; sleep 4.5; ferme_py 'Signal.py fenetre'
}
