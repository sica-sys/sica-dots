# nom: Centre de contrôle
# groupe: 7-Mes outils
# duree: 10
# flou: non
clip() {
  titre "🎛️ Centre de contrôle" "Super+Shift+C · réglages rapides au même endroit" 2.5; sleep 2
  lance python3 "$U/Centre.py"; sleep 6; ferme_py Centre.py
}
