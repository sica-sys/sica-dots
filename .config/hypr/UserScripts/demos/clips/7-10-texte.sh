# nom: Texte : lire une zone, traduire
# groupe: 7-Mes outils
# duree: 14
# flou: non
clip() {
  titre "🔤 Texte" "Super+Alt+T · lire le texte d'une image · traduire" 2.5; sleep 2
  vu 4 "$U/Texte.sh" menu
  printf '%s' "Good morning! This is my Hyprland setup, made with love." | wl-copy --primary
  titre "Traduire la sélection" "Super+Ctrl+T" 2; lance "$U/Texte.sh" traduire; sleep 6; ferme
}
