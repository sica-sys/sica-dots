#!/usr/bin/env bash
# ❤️ J'aime : tes titres préférés (musique locale, Spotify, radios)
#   Jaime.sh basculer   → ajoute / retire le titre en cours (bouton 🤍/❤️ de la fenêtre « En lecture »)
#   Jaime.sh etat       → 1 si le titre en cours est aimé
#   Jaime.sh menu       → la liste (case ❤️ J'aime de la grille ♪ Albums) : tout jouer, jouer un titre, retirer
# Liste : ~/Musique/.jaime  (date ⇥ source ⇥ titre ⇥ artiste ⇥ fichier ou lien)
MUS="$(xdg-user-dir MUSIC 2>/dev/null)"; [ -d "$MUS" ] || MUS="$HOME/Music"
F="$MUS/.jaime"; touch "$F"
TH="$(bash "$HOME/.config/hypr/UserScripts/RofiMenus.sh")"
P=(playerctl -p mpv,%any)
r() { rofi -dmenu -i -p "$1" -theme "$TH" "${@:2}"; }

courant() {   # → source ⇥ titre ⇥ artiste ⇥ clé (fichier local, lien Spotify, ou « artiste — titre »)
  local t a u n cle src
  IFS=$'\x1f' read -r t a u n < <("${P[@]}" metadata --format $'{{title}}\x1f{{artist}}\x1f{{xesam:url}}\x1f{{playerName}}' 2>/dev/null)
  [ -n "$t$u" ] || return 1
  if [[ "$u" == file://* ]]; then cle=$(python3 -c 'import sys,urllib.parse;print(urllib.parse.unquote(sys.argv[1][7:]))' "$u"); src=local
    [ -n "$t" ] || { t=$(basename "${cle%.*}"); }; [ -n "$a" ] || a=$(basename "$(dirname "$cle")")
  elif [[ "$u" == *open.spotify.com/track/* ]] || [ "$n" = spotify ]; then cle="${u:-$a — $t}"; src=spotify
  else cle="$a — $t"; src=autre; fi
  printf '%s\x1f%s\x1f%s\x1f%s\n' "$src" "$t" "$a" "$cle"
}
aime() { awk -F'\t' -v c="$1" '$5==c{f=1} END{exit !f}' "$F"; }

case "${1:-menu}" in
  etat) IFS=$'\x1f' read -r _ _ _ c < <(courant) && aime "$c" && echo 1 || echo 0 ;;
  basculer)
    IFS=$'\x1f' read -r s t a c < <(courant) || { notify-send -a "J'aime" "Rien en lecture"; exit 0; }
    if aime "$c"; then awk -F'\t' -v c="$c" '$5!=c' "$F" > "$F.t" && mv "$F.t" "$F"; notify-send -a "J'aime" -t 2000 "💔 Retiré" "$t — $a"
    else printf '%s\t%s\t%s\t%s\t%s\n' "$(date +%F)" "$s" "$t" "$a" "$c" >> "$F"; notify-send -a "J'aime" -t 2000 "❤️ J'aime" "$t — $a"; fi ;;
  compte) grep -c . "$F" ;;
  menu)
    mapfile -t L < <(tac "$F" | grep . | tr '\t' '\037')
    [ ${#L[@]} -gt 0 ] || { notify-send -a "J'aime" "Pas encore de ❤️" "Clic sur la Cava → bouton 🤍 J'aime sur le titre en cours"; exit 0; }
    lignes=("▶️  Tout jouer (mélangé)" "▶️  Tout jouer (dans l'ordre)")
    for l in "${L[@]}"; do IFS=$'\x1f' read -r d s t a c <<<"$l"
      case "$s" in local) i="🎵";; spotify) i="🟢";; *) i="📻";; esac
      lignes+=("$i  $t — $a"); done
    NR=0; [ -n "${MENU_RETOUR:-}" ] && NR=1
    k=$(printf '%s\n' ${MENU_RETOUR:+"↩️  Retour"} "${lignes[@]}" | r "❤️ J'aime (${#L[@]})" -format i -mesg "🎵 ta musique · 🟢 Spotify (s'ouvre dans Spotify) · 📻 radio (noté seulement)")
    [ -n "$k" ] || exit 0
    if [ "$NR" = 1 ] && [ "$k" -eq 0 ]; then setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1; exit 0; fi
    k=$((k - NR))                # 01/12 : plus de ligne ❓ en tête, donc un décalage de moins
    if [ "$k" -le 1 ]; then      # tout jouer : la musique locale qui existe encore
      pl="/tmp/jaime-$UID.m3u"; tac "$F" | awk -F'\t' '$2=="local"{print $5}' | while read -r f; do [ -f "$f" ] && echo "$f"; done > "$pl"
      [ -s "$pl" ] || { notify-send -a "J'aime" "Aucun titre local à jouer" "Les ❤️ Spotify s'ouvrent un par un"; exit 0; }
      pkill -f 'mpv.*--no-video' 2>/dev/null; sleep 0.2
      setsid -f mpv --no-video --title=AlbumPicker --input-ipc-server=/tmp/mpv-sica.sock $([ "$k" = 0 ] && echo --shuffle) --playlist="$pl" >/dev/null 2>&1
      notify-send -a "J'aime" "▶️ ❤️ J'aime" "$(grep -c . "$pl") titres$([ "$k" = 0 ] && echo ' · mélangés')"; exit 0
    fi
    IFS=$'\x1f' read -r d s t a c <<<"${L[$((k-2))]}"
    q=$(printf '%s\n' "↩️  Retour" "▶️  Jouer" "💔  Retirer de J'aime" | r "$t — $a")
    case "$q" in
      ▶️*) case "$s" in
             local) pkill -f 'mpv.*--no-video' 2>/dev/null; sleep 0.2; setsid -f mpv --no-video --title=AlbumPicker --input-ipc-server=/tmp/mpv-sica.sock "$c" >/dev/null 2>&1 ;;
             spotify) id="${c##*/track/}"; id="${id%%\?*}"
                      if [[ "$c" == *open.spotify.com* ]] && playerctl -p spotify status >/dev/null 2>&1; then playerctl -p spotify open "spotify:track:$id"
                      else xdg-open "$c" >/dev/null 2>&1 & fi ;;
             *) notify-send -a "J'aime" "📻 $t — $a" "Titre entendu à la radio : il est seulement noté" ;;
           esac ;;
      💔*) awk -F'\t' -v c="$c" '$5!=c' "$F" > "$F.t" && mv "$F.t" "$F"; exec "$0" menu ;;
      ↩️*) exec "$0" menu ;;
    esac ;;
esac
