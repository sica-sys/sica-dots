#!/usr/bin/env bash
# 🎞️ Fonds d'écran animés (Super+Shift+W → 🎞️ Fonds animés · Super+Z → 🎨 Apparence)
#   FondAnime.sh            → menu : grille des vidéos + options
#   FondAnime.sh restaurer  → au démarrage : relance le dernier fond animé s'il y en avait un
#   FondAnime.sh fixe       → revenir au fond fixe
#   FondAnime.sh jouer VID  → lancer directement cette vidéo (utilisé par les démos)
# Vidéos (.mp4 .webm .mkv .mov .gif) dans ~/Vidéos/Fonds-animés · joué par mpvpaper, en boucle, sans le son
# Léger : décodage par la puce graphique (hwdec), 30 images/s en mode léger · pause en plein écran
# Options (gardées) : mode léger · pause sur batterie · pause écran verrouillé · couleurs Cava/bordures depuis le fond (wallust)
U="$HOME/.config/hypr/UserScripts"; S="$HOME/.config/hypr/scripts"; R="$HOME/.config/hypr/rofi"
D="$(xdg-user-dir VIDEOS 2>/dev/null || echo "$HOME/Vidéos")/Fonds-animés"; mkdir -p "$D"
C="$HOME/.cache/fond-anime"; mkdir -p "$C/mini"; OPT="$C/options"; SOCK="$C/mpv.sock"
T="$(bash "$HOME/.config/hypr/UserScripts/RofiMenus.sh")"; O=(); [ -f "$T" ] && O=(-theme "$T")
get() { local v; v=$(grep -E "^$1=" "$OPT" 2>/dev/null | tail -1 | cut -d= -f2-); echo "${v:-$2}"; }
set_() { touch "$OPT"; sed -i "/^$1=/d" "$OPT"; echo "$1=$2" >> "$OPT"; }
oui() { [ "$(get "$1" "$2")" = oui ]; }
W=$(command -v awww || command -v swww)
VID='.*\.\(mp4\|webm\|mkv\|mov\|gif\)'

mini() {  # image de la vidéo (1re seconde), pour la grille et pour wallust
  local m="$C/mini/$(printf '%s' "$1" | md5sum | cut -c1-16).png"
  [ -s "$m" ] || ffmpeg -loglevel quiet -y -ss 1 -i "$1" -frames:v 1 -vf scale=1920:-2 "$m" 2>/dev/null || ffmpeg -loglevel quiet -y -i "$1" -frames:v 1 -vf scale=1920:-2 "$m" 2>/dev/null
  echo "$m"; }

arreter() { pkill -f "FondAnime.sh _veille" 2>/dev/null; pkill -x mpvpaper 2>/dev/null; rm -f "$SOCK"; }

lancer() {  # $1 = vidéo
  local v="$1" img o
  command -v mpvpaper >/dev/null || { notify-send -a "Fond animé" "❌ mpvpaper n'est pas installé" "Regarde la section 63 du recap pour la commande"; exit 1; }
  img=$(mini "$v")
  # on garde le fond fixe actuel pour pouvoir y revenir
  [ -f "$C/actif" ] || { $W query 2>/dev/null | sed -n 's/.*image: //p' | head -1 > "$C/fond-fixe"; }
  arreter
  # la 1re image sert de fond « dessous » (écran de verrouillage, wallust…)
  [ -s "$img" ] && $W img "$img" --transition-type fade --transition-duration 0.8 >/dev/null 2>&1
  oui couleurs oui && [ -s "$img" ] && [ -x "$S/WallustSwww.sh" ] && "$S/WallustSwww.sh" "$img" >/dev/null 2>&1 &
  o="no-audio loop hwdec=auto-safe input-ipc-server=$SOCK"
  case "$(get cadrage entier)" in                 # entier = toute la vidéo (bandes si besoin) · remplir = zoom pour couvrir l'écran · etirer = déformée
    remplir) o="$o panscan=1.0" ;;  etirer) o="$o keepaspect=no" ;;  *) o="$o panscan=0.0" ;;
  esac
  oui leger oui && o="$o vf=fps=30 profile=fast vd-lavc-threads=2"
  setsid -f mpvpaper -p -o "$o" '*' "$v" >/dev/null 2>&1      # -p : pause toute seule quand le fond est caché (plein écran)
  echo "$v" > "$C/actif"
  { oui pause_batterie non || oui pause_verrou oui; } && setsid -f "$0" _veille >/dev/null 2>&1
  notify-send -a "Fond animé" -t 2500 "🎞️ $(basename "${v%.*}")" "$(oui leger oui && echo "mode léger · ")pause en plein écran"
}

fixe() {
  arreter; local f; f=$(cat "$C/fond-fixe" 2>/dev/null)
  if [ -s "$f" ]; then $W img "$f" --transition-type fade --transition-duration 0.8 >/dev/null 2>&1; [ -x "$S/WallustSwww.sh" ] && "$S/WallustSwww.sh" "$f" >/dev/null 2>&1 & fi
  rm -f "$C/actif"; notify-send -a "Fond animé" -t 2000 "🖼️ Fond fixe remis"
}

veille() {  # met le fond animé en pause sur batterie / écran verrouillé (selon les options), toutes les 5 s
  local avant="" etat
  while [ -f "$C/actif" ] && pgrep -x mpvpaper >/dev/null; do
    etat=non
    oui pause_batterie non && grep -qx Discharging /sys/class/power_supply/BAT*/status 2>/dev/null && etat=oui
    oui pause_verrou oui && pgrep -x hyprlock >/dev/null && etat=oui
    if [ "$etat" != "$avant" ] && [ -S "$SOCK" ]; then
      python3 -c "import socket,sys;s=socket.socket(socket.AF_UNIX);s.connect('$SOCK');s.send(b'{\"command\":[\"set_property\",\"pause\",$( [ $etat = oui ] && echo true || echo false )]}\n')" 2>/dev/null
      avant=$etat
    fi
    sleep 5
  done
}

menu() {
  pkill -x rofi && exit 0
  mapfile -t V < <(find "$D" -maxdepth 2 -type f -iregex "$VID" 2>/dev/null | sort)
  local actif; actif=$(cat "$C/actif" 2>/dev/null)
  L=(); for v in "${V[@]}"; do n=$(basename "${v%.*}"); [ "$v" = "$actif" ] && n="▶ $n"; L+=("$n"$'\0icon\x1f'"$(mini "$v")"); done
  OP=("🖼️  Revenir au fond fixe" "🔲  Cadrage : $(get cadrage entier)   (entier · remplir · étirer)" "⚡  Mode léger (30 images/s) : $(get leger oui)" "🎨  Couleurs Cava / bordures depuis le fond : $(get couleurs oui)"
      "🔋  Pause sur batterie : $(get pause_batterie non)" "🔒  Pause écran verrouillé : $(get pause_verrou oui)"
      "➕  Ajouter une vidéo…" "📂  Ouvrir le dossier" "🌐  Trouver des fonds animés gratuits")
  RL=""; [ -n "$FA_RETOUR" ] && RL="↩️  Retour aux effets" || { [ -n "$MENU_RETOUR" ] && RL="↩️  Retour au menu"; }
  NR=0; [ -n "$RL" ] && NR=1
  [ ${#V[@]} -eq 0 ] && msg="Aucune vidéo pour l'instant : « ➕ Ajouter une vidéo… » ou « 🌐 Trouver des fonds animés gratuits »" || msg="${#V[@]} fond(s) animé(s) · pause automatique en plein écran"
  i=$( { [ "$NR" = 1 ] && echo "$RL"; for l in "${L[@]}"; do printf '%s\n' "$l"; done; for l in "${OP[@]}"; do printf '%s\n' "$l"; done; } | rofi -dmenu -i -show-icons -format i -no-custom -p "🎞️ Fonds animés" "${O[@]}" -mesg "$msg" \
      -theme-str 'listview { lines: 9; } element-icon { size: 64px; }') || exit 0
  [ -n "$i" ] || exit 0
  [ "$i" = 0 ] && { setsid -f python3 "$U/Guide.py" perso >/dev/null 2>&1; exit 0; }; if [ "$NR" = 1 ] && [ "$i" = 1 ]; then
    if [ -n "$FA_RETOUR" ]; then setsid -f "$FA_RETOUR" >/dev/null 2>&1; else setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1; fi; exit 0
  fi
  i=$((i - 1 - NR))
  if [ "$i" -lt ${#V[@]} ]; then lancer "${V[$i]}"; exit 0; fi
  case "${OP[$((i - ${#V[@]}))]}" in
    "🖼️"*) fixe ;;
    "🔲"*) c=$(printf '%s\n' "entier    · toute la vidéo, sans zoom (bandes noires si le format diffère)" "remplir   · zoom pour couvrir tout l'écran (coupe les bords)" "etirer    · remplit l'écran en déformant l'image" | rofi -dmenu -i -no-custom -p "🔲 Cadrage" "${O[@]}" -theme-str 'listview { lines: 3; }') || exec "$0"
           set_ cadrage "${c%% *}"; [ -f "$C/actif" ] && lancer "$(cat "$C/actif")"; exec "$0" ;;
    "⚡"*) oui leger oui && set_ leger non || set_ leger oui; [ -f "$C/actif" ] && lancer "$(cat "$C/actif")"; exec "$0" ;;
    "🎨"*) oui couleurs oui && set_ couleurs non || { set_ couleurs oui; a=$(cat "$C/actif" 2>/dev/null); [ -n "$a" ] && "$S/WallustSwww.sh" "$(mini "$a")" >/dev/null 2>&1 & }; exec "$0" ;;
    "🔋"*) oui pause_batterie non && set_ pause_batterie non || set_ pause_batterie oui; [ -f "$C/actif" ] && lancer "$(cat "$C/actif")"; exec "$0" ;;
    "🔒"*) oui pause_verrou oui && set_ pause_verrou non || set_ pause_verrou oui; [ -f "$C/actif" ] && lancer "$(cat "$C/actif")"; exec "$0" ;;
    "➕"*) f=$(zenity --file-selection --multiple --separator=$'\n' --title="Vidéos à ajouter aux fonds animés" --file-filter="Vidéos | *.mp4 *.webm *.mkv *.mov *.gif" 2>/dev/null) || exec "$0"
           while IFS= read -r x; do [ -f "$x" ] && cp -n "$x" "$D/"; done <<<"$f"; exec "$0" ;;
    "📂"*) setsid -f xdg-open "$D" >/dev/null 2>&1 ;;
    "🌐"*) s=$(printf '%s\n' "🎬  Pexels — vidéos gratuites (libres de droits)" "🎞️  Pixabay — vidéos gratuites (libres de droits)" | rofi -dmenu -i -no-custom -p "Où chercher" "${O[@]}" -mesg "Télécharge une vidéo, puis « ➕ Ajouter une vidéo… »") || exec "$0"
           case "$s" in *Pexels*) xdg-open "https://www.pexels.com/fr-fr/videos/" ;; *Pixabay*) xdg-open "https://pixabay.com/fr/videos/" ;; esac >/dev/null 2>&1 & ;;
    "←  Retour aux effets") setsid -f "$FA_RETOUR" >/dev/null 2>&1 ;;
    "←  Retour au menu") setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1 ;;
  esac
}

case "${1:-}" in
  restaurer) a=$(cat "$C/actif" 2>/dev/null); [ -f "$a" ] && { sleep 4; lancer "$a"; } ;;
  fixe) fixe ;;
  jouer) [ -f "${2:-}" ] && lancer "$2" ;;
  _veille) veille ;;
  *) menu ;;
esac
