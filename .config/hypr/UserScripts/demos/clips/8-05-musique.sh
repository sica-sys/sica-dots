# nom: IA : parle-moi de ce titre + playlist d'humeur
# groupe: 8-IA locale
# duree: 30
# flou: non
clip() {
  ia_prete
  local lance_ici=0 f
  if ! playerctl -p mpv,%any status 2>/dev/null | grep -q Playing; then         # rien en lecture : un titre au hasard de ta musique
    f=$(shuf -n1 "$HOME/.cache/album-covers/index.txt" 2>/dev/null)
    [ -n "$f" ] && { setsid -f mpv --no-video --title=AlbumPicker "$f" >/dev/null 2>&1; lance_ici=1; sleep 2; }
  fi
  titre "🎵 Parle-moi de ce titre" "artiste, genre, artistes proches" 2.5; sleep 1.5
  lance python3 "$U/IA.py" titre; sleep 16; ferme_ia
  titre "🎧 Playlist d'humeur" "l'IA choisit dans ta musique" 2.5; sleep 1
  vu 5 python3 "$U/IA.py" humeur
  [ "$lance_ici" = 1 ] && pkill -f 'mpv.*--title=AlbumPicker'
  true
}
