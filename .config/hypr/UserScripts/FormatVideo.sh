#!/usr/bin/env bash
# Format des vidéos pour les réseaux (enregistrement Super+Favoris et démos Super+Alt+Z).
#   FormatVideo.sh menu              → choisir le format puis lancer l'enregistrement (plus de raccourci depuis le 18/11)
#   FormatVideo.sh choisir           → choisir le format seulement (menu des démos)
#   FormatVideo.sh actuel            → affiche le format retenu (paysage par défaut)
#   FormatVideo.sh convertir VIDEO [format]  → crée la version au bon format à côté (l'original reste intact)
#   FormatVideo.sh existante         → choisir une vidéo déjà faite et la convertir
# Formats : paysage (rien à faire) · vertical (9:16 fond flouté) · carre (1:1 fond flouté) · leger (< 10 Mo) · gif
source "$HOME/.config/hypr/UserScripts/FfCommun.sh"
ETAT="$HOME/.local/state/video-format.conf"; mkdir -p "${ETAT%/*}"
REC="$HOME/.config/hypr/scripts/ToggleScreenRecording.sh"
T="$(bash "$HOME/.config/hypr/UserScripts/RofiMenus.sh")"; O=(); [ -f "$T" ] && O=(-theme "$T")
menu() { rofi -dmenu -i -no-custom -p "$1" "${O[@]}" -theme-str 'listview { lines: 7; } element-icon { enabled: false; }' ${2:+-mesg "$2"}; }
actuel() { local f; f=$(cat "$ETAT" 2>/dev/null); echo "${f:-paysage}"; }
notif() { notify-send -a "Vidéo" "$@"; }

choisir() {
  local c
  c=$(printf '%s\n' \
    ${MENU_RETOUR:+"↩️  Retour au menu"} \
    "▭  Paysage 16:9     · Reddit, YouTube, GitHub (comme avant)" \
    "▯  Vertical 9:16    · TikTok, Reels, Shorts (tout l'écran + fond flouté)" \
    "◻  Carré 1:1        · Instagram, X (tout l'écran + fond flouté)" \
    "⚡  Léger < 10 Mo    · Discord, WhatsApp" \
    "🎞  GIF              · README GitHub, aperçu" \
    | menu "🎬 Format" "Actuel : $(actuel) · l'original en plein écran est toujours gardé")
  case "$c" in
    "❓"*) setsid -f python3 "$HOME/.config/hypr/UserScripts/Guide.py" video >/dev/null 2>&1; return 1 ;;
    *Paysage*) echo paysage > "$ETAT" ;; *Vertical*) echo vertical > "$ETAT" ;;
    *Carré*) echo carre > "$ETAT" ;; *Léger*) echo leger > "$ETAT" ;; *GIF*) echo gif > "$ETAT" ;;
    "↩️  Retour au menu") setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1; return 1 ;;
    *) return 1 ;;
  esac
}

duree() { ffprobe -v error -show_entries format=duration -of csv=p=0 "$1" 2>/dev/null | cut -d. -f1; }

convertir() {
  local v="$1" f="${2:-$(actuel)}" base out r
  [ -s "$v" ] || return 1
  [ "$f" = paysage ] && return 0
  base="${v%.mp4}"
  case "$f" in
    vertical|carre)
      local W=1080 H=1920; [ "$f" = carre ] && H=1080
      out="$base-$f.mp4"
      notif "🎬 Conversion $f…" "$(basename "$out")"
      FF_SILENCE=1 ff_run "Format $f" "$(duree "$v")" "$out" -i "$v" -filter_complex \
        "[0:v]split[a][b];[a]scale=$W:$H:force_original_aspect_ratio=increase,crop=$W:$H,boxblur=24:2,eq=brightness=-0.08[fond];[b]scale=$W:-2[ecran];[fond][ecran]overlay=(W-w)/2:(H-h)/2" \
        -map 0:a? -c:v libx264 -preset veryfast -crf 21 -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart ;;
    leger)
      out="$base-leger.mp4"; local d b
      d=$(duree "$v"); [ -n "$d" ] && [ "$d" -gt 0 ] || d=60
      b=$(( (9 * 8 * 1024) / d - 64 )); [ "$b" -lt 150 ] && b=150; [ "$b" -gt 2500 ] && b=2500   # kbit/s : sous ~9,5 Mo, 2,5 Mb/s max
      notif "🎬 Conversion légère…" "$(basename "$out") (${b} kb/s)"
      FF_SILENCE=1 ff_run "Format $f" "$(duree "$v")" "$out" -i "$v" -vf "scale=1280:-2,fps=30" -c:v libx264 -preset veryfast \
        -b:v "${b}k" -maxrate "${b}k" -bufsize "$((b * 2))k" -pix_fmt yuv420p -c:a aac -b:a 64k -movflags +faststart ;;
    gif)
      out="$base.gif"
      notif "🎬 Création du GIF…" "$(basename "$out")"
      FF_SILENCE=1 ff_run "Format $f" "$(duree "$v")" "$out" -i "$v" -vf "fps=12,scale=720:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse=dither=bayer" ;;
    *) return 1 ;;
  esac
  r=$?
  if [ $r -eq 0 ] && [ -s "$out" ]; then
    notif "✅ Vidéo prête ($f)" "$(basename "$out") · $(du -h "$out" | cut -f1)"
    if [ "$f" = leger ] && [ "$(stat -c %s "$out")" -gt 10485760 ]; then notif "⚠️ Plus de 10 Mo" "Vidéo trop longue pour Discord : coupe-la ou fais un GIF"; fi
    return 0
  else
    notif "❌ Conversion ratée ($f)" "L'original est intact : $(basename "$v")"; return 1
  fi
}

existante() {   # sélecteur standard (récents + yazi + taper un chemin + Retour), comme partout ailleurs dans la boîte à outils
  ff_choisir_video "🎬 Vidéo à convertir au format réseaux (vertical, carré, léger, GIF)" || return 1
  choisir || return 1
  convertir "$VID" "$(actuel)"
}

case "${1:-menu}" in
  menu)
    if pgrep -x wf-recorder >/dev/null; then exec "$REC"; fi     # déjà en cours : on arrête
    choisir && exec "$REC" ;;
  choisir) choisir ;;
  actuel) actuel ;;
  convertir) shift; convertir "$@" ;;
  existante) existante ;;
esac
