# nom: Fond d'écran animé
# groupe: 3-Ma déco
# duree: 16
# flou: non
clip() {
  local C="$HOME/.cache/fond-anime" avant v
  avant=$(cat "$C/actif" 2>/dev/null)
  v=$(find "$(xdg-user-dir VIDEOS 2>/dev/null || echo "$HOME/Vidéos")/Fonds-animés" -maxdepth 1 -type f \( -iname '*.mp4' -o -iname '*.webm' -o -iname '*.mkv' -o -iname '*.mov' \) 2>/dev/null | shuf -n1)
  titre "🎞️ Fond d'écran animé" "une vidéo en fond · pause en plein écran" 2.5; sleep 2
  vu 5 "$U/FondAnime.sh"
  if [ -n "$v" ]; then
    "$U/FondAnime.sh" jouer "$v"; sleep 1; titre "Couleurs Cava prises sur la vidéo" "cadrage entier · remplir · étirer" 2.5; sleep 6
    if [ -f "$avant" ]; then "$U/FondAnime.sh" jouer "$avant"; else "$U/FondAnime.sh" fixe; fi      # remis comme avant
  fi
}
