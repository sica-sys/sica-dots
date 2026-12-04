# nom: IA : la commande ia dans le terminal
# groupe: 8-IA locale
# duree: 24
# flou: non
clip() {
  ia_prete; ws 9
  titre "ia dans le terminal" "on demande en français, il propose la commande" 2.5; sleep 1
  kit ia zsh -i; sleep 2
  tape 'ia "afficher les 5 plus gros fichiers de /var/log"'; sleep 0.5; touche Return
  sleep 15; tape "n"; touche Return                      # on ne l'exécute pas pendant la démo
  sleep 3; ferme_kits
}
