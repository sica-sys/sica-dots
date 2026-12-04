#!/usr/bin/env bash
# 🖼️ Diaporama : plusieurs photos → une vidéo (menu Démos Super+Alt+Z ou Diaporama.sh)
#   1. photos (un dossier entier ou choisies une par une) · 2. durée par photo · 3. effet · 4. musique · 5. format (menu 🎬)
#   → ~/Videos/Diaporamas/diapo-JJ-MM_HHhMM.mp4 (+ version au format choisi à côté)
# Les photos en hauteur gardent tout leur cadre, avec un fond flouté autour.
U="$HOME/.config/hypr/UserScripts"; OUT="$HOME/Videos/Diaporamas"; mkdir -p "$OUT"
T="$(bash "$HOME/.config/hypr/UserScripts/RofiMenus.sh")"; O=(); [ -f "$T" ] && O=(-theme "$T")
menu() { rofi -dmenu -i -no-custom -p "$1" "${O[@]}" -theme-str 'listview { lines: 10; } element-icon { enabled: false; }' ${2:+-mesg "$2"}; }
notif() { notify-send -a "Diaporama" "$@"; }
IMG='.*\.\(jpe?g\|png\|webp\|heic\|bmp\|tiff?\|gif\)'
command -v ffmpeg >/dev/null || { notif "❌ ffmpeg manquant" "sudo apt install ffmpeg"; exit 1; }
MAGICK=magick; command -v magick >/dev/null || MAGICK=convert
command -v $MAGICK >/dev/null || { notif "❌ ImageMagick manquant" "sudo apt install imagemagick"; exit 1; }
pkill -x rofi && exit 0

# ── 1. les photos ─────────────────────────────────────────────
PHOTOS=()
c=$(printf '%s\n' ${MENU_RETOUR:+"↩️  Retour au menu"} "📁  Choisir un dossier (n'importe où)" "📂  Un de mes dossiers de photos" "🖱  Choisir les photos une par une" | menu "🖼️ Diaporama · 1/5 photos") || exit 0
aide_retour() { case "$1" in "❓"*) setsid -f python3 "$HOME/.config/hypr/UserScripts/Guide.py" video >/dev/null 2>&1; exit 0 ;; "↩️"*) setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1; exit 0 ;; esac; }
aide_retour "$c"
case "$c" in
  *"n'importe où"*)
    if command -v zenity >/dev/null; then
      d=$(zenity --file-selection --directory --title="Dossier de photos du diaporama" --filename="$HOME/Images/" 2>/dev/null) || exit 0
    else
      d=$(find "$HOME" -maxdepth 4 -type d ! -path '*/.*' 2>/dev/null | sed "s#^$HOME/##" | sort | menu "Dossier") || exit 0; d="$HOME/$d"
    fi
    mapfile -t PHOTOS < <(find "$d" -maxdepth 1 -type f -iregex "$IMG" | sort -V)
    [ ${#PHOTOS[@]} -gt 0 ] || mapfile -t PHOTOS < <(find "$d" -type f -iregex "$IMG" | sort -V)   # rien à la racine : on prend les sous-dossiers
    ;;
  *"mes dossiers"*)
    mapfile -t DOS < <(find "$HOME/Pictures" "$HOME/Images" "$HOME/Téléchargements" "$HOME/Downloads" "$HOME/Bureau" "$HOME/Desktop" -maxdepth 3 -type f -iregex "$IMG" -printf '%h\n' 2>/dev/null | sort | uniq -c | sort -k2 | awk '{n=$1; $1=""; sub(/^ /,""); print $0 "\t" n}')
    [ ${#DOS[@]} -gt 0 ] || { notif "Aucun dossier de photos trouvé" "Range-les dans ~/Images ou ~/Pictures"; exit 1; }
    d=$(printf '%s\n' "${DOS[@]}" | sed "s#^$HOME/##" | awk -F'\t' '{printf "%s   (%s photos)\n", $1, $2}' | menu "Dossier") || exit 0
    d="$HOME/${d%   (*}"
    mapfile -t PHOTOS < <(find "$d" -maxdepth 1 -type f -iregex "$IMG" | sort -V) ;;
  *"une par une"*)
    if command -v zenity >/dev/null; then
      s=$(zenity --file-selection --multiple --separator=$'\n' --title="Photos du diaporama (Ctrl+clic pour en prendre plusieurs)" \
          --filename="$HOME/Images/" --file-filter="Images | *.jpg *.jpeg *.png *.webp *.heic *.JPG *.JPEG *.PNG *.gif *.bmp" 2>/dev/null) || exit 0
      while IFS= read -r p; do                                   # un dossier choisi = toutes ses photos
        if [ -d "$p" ]; then mapfile -t -O "${#PHOTOS[@]}" PHOTOS < <(find "$p" -maxdepth 1 -type f -iregex "$IMG" | sort -V)
        elif [ -n "$p" ]; then PHOTOS+=("$p"); fi
      done <<<"$s"
    else
      mapfile -t L < <(find "$HOME/Pictures" "$HOME/Images" "$HOME/Téléchargements" "$HOME/Downloads" -maxdepth 3 -type f -iregex "$IMG" -printf '%T@\t%p\n' 2>/dev/null | sort -rn | head -300 | cut -f2 | sed "s#^$HOME/##")
      s=$(printf '%s\n' "${L[@]}" | rofi -dmenu -i -multi-select -p "Photos" "${O[@]}" -mesg "Maj+Entrée pour cocher, Entrée pour valider (dans l'ordre de la liste)" \
          -theme-str 'window { width: 900px; } listview { lines: 14; } element-icon { enabled: false; }') || exit 0
      while IFS= read -r l; do [ -n "$l" ] && PHOTOS+=("$HOME/$l"); done <<<"$s"
    fi ;;
  *) exit 0 ;;
esac
mapfile -t PHOTOS < <(printf '%s\n' "${PHOTOS[@]}" | sed '/^$/d')
[ ${#PHOTOS[@]} -ge 1 ] || { notif "Aucune photo choisie"; exit 1; }
[ ${#PHOTOS[@]} -gt 150 ] && { notif "⚠️ ${#PHOTOS[@]} photos" "On garde les 150 premières"; PHOTOS=("${PHOTOS[@]:0:150}"); }
N=${#PHOTOS[@]}

# ── 2. durée · 3. effet · 4. musique · 5. format ─────────────
c=$(printf '%s\n' "2 s par photo   (rythmé)" "3 s par photo   (normal)" "5 s par photo   (calme)" | menu "🖼️ 2/5 durée" "$N photos") || exit 0
D=${c%% *}
c=$(printf '%s\n' "✨  Fondu entre les photos" "🔍  Zoom lent (effet documentaire)" "➡️  Glissé vers la gauche" "▪️  Aucun (coupe nette)" | menu "🖼️ 3/5 effet") || exit 0
case "$c" in *Fondu*) EF=fondu ;; *Zoom*) EF=zoom ;; *Glissé*) EF=glisse ;; *) EF=aucun ;; esac
MUS=""
c=$(printf '%s\n' "🔇  Sans musique" "🎵  Choisir un son dans ~/Musique" | menu "🖼️ 4/5 musique") || exit 0
if [[ "$c" == *Choisir* ]]; then
  m=$(find "$HOME/Musique" "$HOME/Music" -type f -iregex '.*\.\(mp3\|flac\|ogg\|opus\|m4a\|wav\|aac\)' 2>/dev/null | sed "s#^$HOME/##" | sort | menu "Musique du diaporama") && MUS="$HOME/$m"
fi
"$U/FormatVideo.sh" choisir || exit 0
FMT=$("$U/FormatVideo.sh" actuel)

# ── fabrication ───────────────────────────────────────────────
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
notif -t 4000 "🖼️ Diaporama en cours…" "$N photos · $D s · effet $EF · format $FMT"
i=0; for p in "${PHOTOS[@]}"; do   # remet les photos droites (rotation du téléphone) et à une taille raisonnable
  i=$((i+1)); nice -n 10 $MAGICK "$p[0]" -auto-orient -resize '2560x2560>' -quality 92 "$TMP/$(printf '%04d' $i).jpg" 2>/dev/null || cp "$p" "$TMP/$(printf '%04d' $i).jpg"
done
FPS=30; TR=0.7; F=$((D*FPS)); [ "$EF" != aucun ] && [ $N -gt 1 ] && F=$(awk "BEGIN{print int(($D+$TR)*$FPS)}")
IN=(); FG=""
for ((k=0; k<N; k++)); do
  IN+=(-i "$TMP/$(printf '%04d' $((k+1))).jpg")
  if [ "$EF" = zoom ]; then Z="zoompan=z='min(zoom+0.0009,1.15)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=$F:s=1920x1080:fps=$FPS"
  else Z="zoompan=z=1:d=$F:s=1920x1080:fps=$FPS"; fi
  FG+="[$k:v]split[a$k][b$k];[a$k]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=30:2,eq=brightness=-0.1[f$k];[b$k]scale=1920:1080:force_original_aspect_ratio=decrease[p$k];[f$k][p$k]overlay=(W-w)/2:(H-h)/2,setsar=1,$Z,format=yuv420p[v$k];"
done
if [ $N -eq 1 ]; then FG+="[v0]copy[out]"; TOTAL=$D
elif [ "$EF" = aucun ]; then
  for ((k=0; k<N; k++)); do FG+="[v$k]"; done; FG+="concat=n=$N:v=1:a=0[out]"; TOTAL=$((N*D))
else
  X=fade; [ "$EF" = glisse ] && X=slideleft
  prev="v0"; for ((k=1; k<N; k++)); do
    off=$(awk "BEGIN{print $k*$D}"); nx="x$k"; [ $k -eq $((N-1)) ] && nx="out"
    FG+="[$prev][v$k]xfade=transition=$X:duration=$TR:offset=$off[$nx];"; prev="$nx"
  done; FG="${FG%;}"; TOTAL=$(awk "BEGIN{print $N*$D+$TR}")
fi
SON=(-an)
if [ -n "$MUS" ]; then
  IN+=(-i "$MUS"); FIN=$(awk "BEGIN{print $TOTAL-2.5}")
  FG+=";[$N:a]atrim=0:$TOTAL,afade=t=in:d=1,afade=t=out:st=$FIN:d=2.5[aud]"; SON=(-map "[aud]" -c:a aac -b:a 160k)
fi
VID="$OUT/diapo-$(date +%d-%m_%Hh%M).mp4"
if nice -n 10 ffmpeg -y -v error "${IN[@]}" -filter_complex "$FG" -map "[out]" "${SON[@]}" -c:v libx264 -preset veryfast -crf 20 -r $FPS -movflags +faststart -t "$TOTAL" "$VID" 2>"$TMP/err" && [ -s "$VID" ]; then
  [ "$FMT" != paysage ] && "$U/FormatVideo.sh" convertir "$VID" "$FMT"
  a=$(timeout 300 notify-send -a "Diaporama" -A voir="▶ Regarder" -A dossier="📂 Dossier" "✅ Diaporama prêt" "$(basename "$VID") · $N photos · $(du -h "$VID" | cut -f1)")
  case "$a" in voir) setsid -f mpv "$VID" >/dev/null 2>&1 ;; dossier) setsid -f xdg-open "$OUT" >/dev/null 2>&1 ;; esac
else
  cp "$TMP/err" "$HOME/.cache/diaporama-erreur.log" 2>/dev/null
  notif "❌ Diaporama raté" "Détails : ~/.cache/diaporama-erreur.log"
fi
