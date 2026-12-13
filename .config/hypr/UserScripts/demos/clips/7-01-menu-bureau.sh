# nom: Menu principal Super+Z + sous-menus
# groupe: 7-Mes outils
# duree: 24
# flou: non
clip() {
  titre "Un seul menu pour tout" "Super+Z · 12 lignes, le reste dans des sous-menus" 2.5; sleep 2
  vu 5 "$U/BureauMenu.sh"
  titre "🎵 Musique · 🛠️ Outils · 📅 Agenda" "chaque sous-menu s'ouvre en liste verticale" 2.2; sleep 1
  vu 4 "$U/BureauMenu.sh" musique
  vu 4 "$U/BureauMenu.sh" outils
  lance "$U/BureauMenu.sh" video; sleep 4; ferme_py Bureau.py
  titre "🎨 Personnalisation" "tout ce qui change le look" 2; sleep 1
  vu 4 "$U/BureauMenu.sh" perso
}
