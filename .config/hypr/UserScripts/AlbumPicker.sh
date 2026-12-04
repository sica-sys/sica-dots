#!/usr/bin/env bash
# 💿 Albums : sans argument → la grande fenêtre musique sur l'onglet ♪ Albums (Lecteur.py albums).
#    --cache → pochettes des albums depuis tes dossiers (automatique quand ta musique change, via Bibliotheque.py)
#    --cache --en-ligne → cherche aussi sur Internet (iTunes) celles qui manquent (seulement si tu le lances)
# (17/11 : l'ancienne grille Rofi et la fenêtre Albums.py sont retirées, tout est dans le Lecteur)
[ "$1" = "--cache" ] || exec python3 "$HOME/.config/hypr/UserScripts/Lecteur.py" albums
T0=$(date +%s%N)
MUSIC="$(xdg-user-dir MUSIC 2>/dev/null)"; [ -d "$MUSIC" ] || MUSIC="$HOME/Music"
CACHE="$HOME/.cache/album-covers"; mkdir -p "$CACHE"
AUDIO='.*\.(mp3|flac|ogg|opus|m4a|wav|webm|aac|wma|mka|alac|aiff?)$'
# ⚡ index des sons en cache : on ne refait la recherche que si un dossier de ~/Musique a changé
INDEX="$CACHE/index.txt"; MAP="$CACHE/pochettes.txt"
if [ -s "$INDEX" ] && [ -z "$(find "$MUSIC" -type d -newer "$INDEX" -print -quit 2>/dev/null)" ]; then :
else find "$MUSIC" -type f -regextype posix-extended -iregex "$AUDIO" | sort -f > "$INDEX.t" && mv "$INDEX.t" "$INDEX"; rm -f "$MAP"; fi
mapfile -t FILES < "$INDEX"
mapfile -t DIRS < <(sed 's#/[^/]*$##' "$INDEX" | sort -u)
[ ${#DIRS[@]} -eq 0 ] && { notify-send "AlbumPicker" "Aucune musique dans $MUSIC"; exit 1; }

cover_for() { # $2=1 : autorise la recherche en ligne
  local d="$1" out img f q url
  out="$CACHE/$(printf '%s' "$d" | md5sum | cut -c1-16).jpg"
  [ -s "$out" ] && { echo "$out"; return; }
  if [ -e "$out.sans" ] && [ "$2" != 1 ]; then echo "audio-x-generic"; return; fi   # déjà cherché, rien trouvé : on ne recommence pas à chaque ouverture
  img=$(find "$d" -maxdepth 1 -type f -regextype posix-extended -iregex '.*\.(jpe?g|png|webp)$' | sort | head -1)
  [ -n "$img" ] && ffmpeg -loglevel quiet -y -i "$img" -vf scale=300:-1 "$out"
  if [ ! -s "$out" ]; then
    while IFS= read -r f; do
      ffmpeg -loglevel quiet -y -i "$f" -an -frames:v 1 -vf scale=300:-1 "$out" && [ -s "$out" ] && break
    done < <(find "$d" -maxdepth 1 -type f -regextype posix-extended -iregex "$AUDIO" | head -5)
  fi
  [ -s "$out" ] || touch "$out.sans"
  if [ ! -s "$out" ] && [ "$2" = 1 ] && [ ! -e "$out.none" ]; then
    q=$(basename "$d" | tr '_' ' ')
    url=$(curl -s -G https://itunes.apple.com/search --data-urlencode "term=$q" -d entity=album -d limit=1 | python3 -c 'import sys,json;r=json.load(sys.stdin)["results"];print(r[0]["artworkUrl100"].replace("100x100","600x600") if r else "")' 2>/dev/null)
    [ -n "$url" ] && curl -s "$url" -o "$out"
    [ -s "$out" ] || touch "$out.none"
  fi
  [ -s "$out" ] && echo "$out" || echo "audio-x-generic"
}

if [ "$1" = "--cache" ]; then
  rm -f "$MAP"; n=0; for d in "${DIRS[@]}"; do cover_for "$d" "$([ "$2" = --en-ligne ] && echo 1)" >/dev/null; n=$((n+1)); printf '\rPochettes : %d/%d' $n ${#DIRS[@]} >&2; done; echo >&2; exit 0
fi
