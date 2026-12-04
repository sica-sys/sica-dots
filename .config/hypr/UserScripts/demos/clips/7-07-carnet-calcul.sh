# nom: Carnet de calcul à variables
# groupe: 7-Mes outils
# duree: 24
# flou: non
clip() {
  local C="$HOME/Notes/Calculs" Dn="$HOME/.config/carnet-calcul/dernier"; garde "$Dn"
  mkdir -p "$C" "${Dn%/*}"; printf '# Démo\n' > "$C/Démo.txt"; echo "Démo" > "$Dn"     # un carnet de démo, effacé à la fin
  titre "🧮 Carnet de calcul" "Super+Alt+C · des variables, comme NerdCalci" 2.5; sleep 2
  lance python3 "$U/Carnet.py"; sleep 2.5
  wtype -M ctrl -k End -m ctrl; touche Return
  tape "loyer = 650"; touche Return; sleep 0.6
  tape "courses = 280 + 45,50"; touche Return; sleep 0.6
  tape "total = loyer + courses"; touche Return; sleep 0.6
  tape "total * 12"; touche Return; sleep 1.5
  titre "Les résultats arrivent pendant qu'on tape" "variables en violet" 2.5; sleep 1.5
  tape "20 € en \$"; touche Return; sleep 1; tape "1,5 Go en Mo"; touche Return; sleep 3
  ferme_py Carnet.py; rm -f "$C/Démo.txt"; rend
}
