# nom: Fiche perso (menu sous 👤, 7 styles)
# groupe: 5-Productivité
# duree: 36
# flou: non
clip() {
  local F="$HOME/FichePerso" s c
  garde "$F/choix.txt"; echo A > "$F/choix.txt"
  titre "Ma fiche perso" "un menu collé sous 👤 dans la Waybar" 2; sleep 1
  clic_sur PROFIL "$S/ProfilCard.sh"; sleep 3.5
  titre "7 styles" "touches A à G" 2; sleep 0.5
  for s in B C D E F G; do ferme_py FicheMenu.py; echo "$s" > "$F/choix.txt"; lance python3 "$U/FicheMenu.py"; sleep 3.2; done
  titre "Elle suit la couleur Cava" "en direct" 2.2
  for c in "#c678dd" "#f5c66d" wallust; do cfg cava_couleur "$c"; python3 "$U/ChorusTheme.py" >/dev/null 2>&1
    ferme_py FicheMenu.py; lance python3 "$U/FicheMenu.py"; sleep 3.2; done
  ferme_py FicheMenu.py; rend
}
