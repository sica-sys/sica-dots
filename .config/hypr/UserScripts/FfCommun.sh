#!/usr/bin/env bash
# 🎞️ Fonctions communes aux outils ffmpeg (Vitesse.sh, Montage.sh, Outils.sh…). Ce fichier se « source » : il ne lance rien tout seul.
#   • ff_run : lance ffmpeg avec la fenêtre de progression (barre, %, temps restant, graphique, Annuler)
#   • « Fichier de sortie » (MP4 H.264, H.265, WebM, MKV, MOV, GIF, même format) : un réglage pour tous les outils
#   • ff_choisir_video : les vidéos récentes de ~/Videos, ou un chemin tapé
# La vidéo d'origine n'est JAMAIS modifiée : le résultat est créé à côté (nom-suffixe.ext).
U="$HOME/.config/hypr/UserScripts"
_FFT="$(bash "$HOME/.config/hypr/UserScripts/RofiMenus.sh")"; FFO=(); [ -f "$_FFT" ] && FFO=(-theme "$_FFT")
ff_menu()   { rofi -dmenu -i -no-custom -p "$1" "${FFO[@]}" -theme-str 'listview { lines: 12; } element-icon { enabled: false; }' ${2:+-mesg "$2"}; }
ff_saisie() { rofi -dmenu -p "$1" "${FFO[@]}" -theme-str 'listview { lines: 0; }' ${2:+-mesg "$2"} </dev/null; }
ff_notif()  { notify-send -a "Vidéo" "$@"; }
ff_duree()  { ffprobe -v error -show_entries format=duration -of csv=p=0 "$1" 2>/dev/null | awk 'NR==1{printf "%.2f", $1}'; }
ff_entier() { awk -v d="${1:-0}" 'BEGIN{printf "%d", d}'; }
ff_fmt()    { local s; s=$(ff_entier "$1"); [ "$s" -ge 3600 ] && printf '%d h %02d min' $((s/3600)) $((s%3600/60)) || { [ "$s" -ge 60 ] && printf '%d min %02d s' $((s/60)) $((s%60)) || printf '%d s' "$s"; }; }
ff_hms()    { local s; s=$(ff_entier "$1"); [ "$s" -ge 3600 ] && printf '%d:%02d:%02d' $((s/3600)) $((s%3600/60)) $((s%60)) || printf '%d:%02d' $((s/60)) $((s%60)); }
ff_audio()  { ffprobe -v error -select_streams a -show_entries stream=codec_type -of csv=p=0 "$1" 2>/dev/null | grep -q audio; }
ff_dims()   { ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=s=x:p=0 "$1" 2>/dev/null | head -1; }   # 1920x1080
ff_fps()    { ffprobe -v error -select_streams v:0 -show_entries stream=r_frame_rate -of csv=p=0 "$1" 2>/dev/null | awk -F/ 'NR==1{if($2+0>0) printf "%.0f", $1/$2; else print "?"}'; }   # 30, 60…
ff_nombre() { local v=${1//,/.}; v=${v//[[:space:]]/}; [[ "$v" =~ ^[0-9]+(\.[0-9]+)?$ ]] || return 1; echo "$v"; }

ff_temps() {     # « 90 » · « 1:30 » · « 1:02:03 » · « 90,5 » → secondes (code 1 si illisible)
  local t=${1//,/.}; t=${t//[[:space:]]/}
  if [[ "$t" =~ ^[0-9]+(\.[0-9]+)?$ ]]; then echo "$t"; return 0; fi
  if [[ "$t" =~ ^([0-9]+):([0-5]?[0-9](\.[0-9]+)?)$ ]]; then awk -v m="${BASH_REMATCH[1]}" -v s="${BASH_REMATCH[2]}" 'BEGIN{printf "%.3f", m*60+s}'; return 0; fi
  if [[ "$t" =~ ^([0-9]+):([0-5]?[0-9]):([0-5]?[0-9](\.[0-9]+)?)$ ]]; then awk -v h="${BASH_REMATCH[1]}" -v m="${BASH_REMATCH[2]}" -v s="${BASH_REMATCH[3]}" 'BEGIN{printf "%.3f", h*3600+m*60+s}'; return 0; fi
  return 1
}

ff_atempo() {    # chaîne de filtres audio pour la vitesse $1 (un filtre atempo n'accepte que 0,5 – 100)
  awk -v f="$1" 'BEGIN{ s=""; while (f < 0.5) { s = s "atempo=0.5,"; f *= 2 } printf "%satempo=%g", s, f }'
}

# ───────────── fichier de sortie ─────────────
FF_ETAT="$HOME/.local/state/ffmpeg-sortie.conf"; mkdir -p "${FF_ETAT%/*}"
ff_sortie()     { [ -n "${FF_FORCE:-}" ] && { echo "$FF_FORCE"; return; }; local s; s=$(cat "$FF_ETAT" 2>/dev/null); echo "${s:-mp4-h264}"; }   # FF_FORCE : un outil impose un format pour une fois
ff_sortie_nom() { case "$(ff_sortie)" in
    mp4-h264) echo "MP4 · H.264 (le plus compatible)" ;; mp4-h265) echo "MP4 · H.265 (fichier plus léger)" ;; webm) echo "WebM · VP9 (web ; plus lent à créer)" ;;
    mkv) echo "MKV" ;; mov) echo "MOV" ;; gif) echo "GIF (sans le son)" ;; origine) echo "Même format que l'original" ;; *) echo "MP4 · H.264" ;; esac; }
ff_sortie_choisir() {
  local c; c=$(printf '%s\n' "↩️  Garder : $(ff_sortie_nom)" "🎬  MP4 · H.264        le plus compatible (partout)" "🪶  MP4 · H.265        fichier plus léger (~40 %)" \
    "🌐  WebM · VP9         web (plus lent à créer)" "📦  MKV" "🍎  MOV" "🎞️  GIF               sans le son" "♻️  Même format que l'original" \
    | ff_menu "📦 Fichier de sortie" "Pour tous les outils vidéo · actuel : $(ff_sortie_nom)") || return 1
  case "$c" in ""|"↩️"*) return 0 ;; *H.264*) echo mp4-h264 ;; *H.265*) echo mp4-h265 ;; *WebM*) echo webm ;; *MKV*) echo mkv ;; *MOV*) echo mov ;; *GIF*) echo gif ;; *Même*) echo origine ;; *) return 0 ;; esac > "$FF_ETAT"
}
ff_cible() {     # ff_cible FICHIER_ENTRÉE → prépare FF_EXT, FF_VC (vidéo), FF_AC (audio), FF_XC (conteneur)
  local s; s=$(ff_sortie)
  if [ "$s" = origine ]; then case "${1##*.}" in webm|WEBM) s=webm ;; mkv|MKV) s=mkv ;; mov|MOV) s=mov ;; *) s=mp4-h264 ;; esac; fi
  FF_GIF=0; FF_VC=(-c:v libx264 -preset veryfast -crf 21 -pix_fmt yuv420p); FF_AC=(-c:a aac -b:a 128k); FF_XC=(-movflags +faststart); FF_EXT=mp4
  case "$s" in
    mp4-h265) FF_VC=(-c:v libx265 -preset veryfast -crf 26 -tag:v hvc1 -x265-params log-level=error -pix_fmt yuv420p) ;;
    webm) FF_EXT=webm; FF_VC=(-c:v libvpx-vp9 -b:v 0 -crf 33 -row-mt 1 -deadline good -cpu-used 4 -pix_fmt yuv420p); FF_AC=(-c:a libopus -b:a 96k); FF_XC=() ;;
    mkv) FF_EXT=mkv; FF_XC=() ;;
    mov) FF_EXT=mov ;;
    gif) FF_EXT=gif; FF_GIF=1 ;;     # ff_run fabrique d'abord un mp4 temporaire, puis le GIF
  esac
}
ff_nom() {       # ff_nom BASE SUFFIXE → BASE-SUFFIXE.ext (jamais d'écrasement)
  local o="$1-$2.$FF_EXT"; [ -e "$o" ] && o="$1-$2-$(date +%H%M%S).$FF_EXT"; echo "$o"
}

# ───────────── moteur : processeur (CPU) ou carte graphique Intel (GPU, VA-API) ─────────────
# GPU = l'encodage H.264 / H.265 est fait par la puce vidéo du processeur : beaucoup plus rapide, chauffe moins, mais fichiers un peu plus gros à qualité égale.
# Si le GPU échoue (ou pour les outils qu'il ne sait pas faire : GIF, WebM, assemblages…), ça repasse tout seul sur le CPU.
FF_MOTEUR_ETAT="$HOME/.local/state/ffmpeg-moteur.conf"
ff_moteur()     { [ -n "${FF_MOTEUR_FORCE:-}" ] && { echo "$FF_MOTEUR_FORCE"; return; }; local s; s=$(cat "$FF_MOTEUR_ETAT" 2>/dev/null); echo "${s:-gpu}"; }
ff_gpu_dev()    { echo "${FF_VAAPI_DEV:-/dev/dri/renderD128}"; }
ff_gpu_dispo()  { [ -e "$(ff_gpu_dev)" ] && ffmpeg -hide_banner -encoders 2>/dev/null | grep -q h264_vaapi; }
ff_moteur_nom() { if [ "$(ff_moteur)" = gpu ]; then ff_gpu_dispo && echo "GPU Intel (rapide) · repli CPU" || echo "CPU (GPU introuvable)"; else echo "CPU (qualité maximale)"; fi; }
ff_moteur_choisir() {
  local c; c=$(printf '%s\n' "↩️  Garder : $(ff_moteur_nom)" \
    "⚡  GPU Intel   3 à 6 fois plus rapide, chauffe peu — fichier ~20 % plus gros à qualité égale" \
    "🎯  CPU   plus lent, chauffe plus — meilleure qualité par Mo" \
    "ℹ️  Le GPU fait : MP4 H.264 et H.265. Le CPU fait tout le reste (WebM, GIF, MKV…)" \
    | ff_menu "⚡ Moteur de conversion" "Actuel : $(ff_moteur_nom)") || return 1
  case "$c" in *"GPU Intel"*) echo gpu > "$FF_MOTEUR_ETAT"; ff_notif "⚡ Moteur : GPU" "Repli automatique sur le CPU si besoin" ;; *"CPU   plus"*) echo cpu > "$FF_MOTEUR_ETAT"; ff_notif "🎯 Moteur : CPU" ;; esac
}
ff_gpu_args() {  # ff_gpu_args ARGS_FFMPEG… → FF_GA (même commande, version VA-API) ; code 1 = pas applicable (on reste sur CPU)
  [ "$(ff_moteur)" = gpu ] && ff_gpu_dispo || return 1
  local a=("$@") n=$# i=0 enc=0 vf=0 dev x; FF_GA=(); dev=$(ff_gpu_dev)
  for x in "${a[@]}"; do case "$x" in -filter_complex|-lavfi|-c|-codec) return 1 ;; esac; done
  while [ $i -lt $n ]; do
    case "${a[$i]}" in
      -c:v|-vcodec) case "${a[$((i+1))]}" in libx264) FF_GA+=(-c:v h264_vaapi) ;; libx265) FF_GA+=(-c:v hevc_vaapi) ;; *) return 1 ;; esac; enc=1; i=$((i+2)) ;;
      -preset|-pix_fmt|-x265-params|-tune|-profile:v) i=$((i+2)) ;;
      -crf) FF_GA+=(-qp "${a[$((i+1))]}"); i=$((i+2)) ;;
      -vf|-filter:v) FF_GA+=(-vf "${a[$((i+1))]},format=nv12,hwupload"); vf=1; i=$((i+2)) ;;
      *) FF_GA+=("${a[$i]}"); i=$((i+1)) ;;
    esac
  done
  [ $enc = 1 ] || return 1
  [ $vf = 1 ] || FF_GA+=(-vf "format=nv12,hwupload")
  FF_GA=(-vaapi_device "$dev" -hwaccel vaapi -hwaccel_device "$dev" "${FF_GA[@]}")
}

# ───────────── lancer ffmpeg avec la fenêtre de progression ─────────────
ff_run() {       # ff_run "Titre" DURÉE_DE_SORTIE_EN_SECONDES FICHIER_SORTIE  ARGUMENTS_FFMPEG…  (tout ce qui précède le fichier de sortie)
  local titre=$1 dur=$2 out=$3; shift 3
  local real=$out gif=0 P r
  case "$out" in *.gif) [ "${FF_GIF:-0}" = 1 ] && { gif=1; real="${out%.gif}.tmp-gif.mp4"; } ;; esac     # GIF choisi comme format de sortie : un mp4 temporaire, puis la palette
  P=$(mktemp "${XDG_RUNTIME_DIR:-/tmp}/ffprog.XXXXXX"); rm -f "$P.fin"
  # --statut : fichier où CE script écrit le verdict final (ok / fail) ; --pid : ce script (la fenêtre sait qu'il travaille encore, ex. 2e étape du GIF)
  setsid -f python3 "$U/FfProgress.py" --fichier "$P" --duree "${dur:-0}" --titre "$titre" --sortie "$out" --statut "$P.fin" --pid "$$" >/dev/null 2>&1
  local E; E=$(mktemp "${XDG_RUNTIME_DIR:-/tmp}/fferr.XXXXXX")
  if ff_gpu_args "$@"; then
    nice -n 10 ffmpeg -y -v error -nostdin -progress "$P" "${FF_GA[@]}" "$real" 2>"$E"; r=$?
    if [ $r -ne 0 ] && [ -s "$E" ]; then rm -f "$real"; nice -n 10 ffmpeg -y -v error -nostdin -progress "$P" "$@" "$real"; r=$?; fi   # le GPU a échoué (erreur écrite) : on refait sur le CPU
  else
    nice -n 10 ffmpeg -y -v error -nostdin -progress "$P" "$@" "$real"; r=$?
  fi
  rm -f "$E"
  if [ $r -eq 0 ] && [ -s "$real" ] && [ $gif = 1 ]; then
    ffmpeg -y -v error -nostdin -i "$real" -vf "fps=12,scale=w='min(720,iw)':h=-2:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse=dither=bayer" "$out"; r=$?
    rm -f "$real"
  fi
  # Le verdict est écrit pour la fenêtre AVANT tout le reste. (Avant, ce script supprimait le fichier de suivi dès la fin de ffmpeg : la fenêtre
  # n'avait presque jamais le temps de voir « progress=end » et affichait « Échec » même quand la vidéo était bien créée.)
  # La fenêtre efface elle-même ces fichiers quand elle se ferme ; le ménage de secours ci-dessous passe derrière si elle n'a pas pu.
  local ok=0; [ $r -eq 0 ] && [ -s "$out" ] && ok=1
  [ $ok = 1 ] || rm -f "$real" "$out"
  { [ $ok = 1 ] && echo ok || echo fail; } > "$P.fin"
  setsid -f bash -c 'sleep 900; rm -f "$1" "$1.fin"' _ "$P" >/dev/null 2>&1
  if [ $ok = 1 ]; then [ -n "${FF_SILENCE:-}" ] || ff_notif "✅ $titre" "$(basename "$out") · $(du -h "$out" | cut -f1)"; return 0; fi
  [ -n "${FF_SILENCE:-}" ] || ff_notif "❌ $titre : arrêté" "L'original est intact"; return 1
}

# ───────────── choisir une vidéo ─────────────
ff_parcourir_yazi() {   # → sur stdout le chemin choisi (vide si annulé) ; $1 = dossier de départ
  command -v yazi >/dev/null || { ff_notif "❌ yazi n'est pas installé" "sudo apt install yazi"; return 1; }
  local tmp; tmp=$(mktemp)
  local KB="$HOME/.local/kitty.app/bin/kitty"; [ -x "$KB" ] || KB=kitty
  "$KB" --class yazi-choisir -e yazi --chooser-file="$tmp" "${1:-$HOME}" >/dev/null 2>&1
  local v; v=$(head -1 "$tmp" 2>/dev/null); rm -f "$tmp"
  [ -n "$v" ] && [ -f "$v" ] && printf '%s' "$v"
}

ff_choisir_video() {    # → VID (code 1 si on abandonne)
  local L c v RET=(); [ -n "${MENU_RETOUR:-}${FF_RETOUR_LOCAL:-}" ] && RET=("↩️  Retour au menu")
  mapfile -t L < <(find "$HOME/Videos" -type f \( -iname '*.mp4' -o -iname '*.mkv' -o -iname '*.webm' -o -iname '*.mov' -o -iname '*.avi' \) \
      ! -path '*/.originaux/*' ! -path "$HOME/Videos/Demos/*" -printf '%T@\t%p\n' 2>/dev/null | sort -rn | head -40 | cut -f2)
  c=$(printf '%s\n' "❓  Comment ça marche ?" "${RET[@]}" "🗂️  Parcourir avec yazi…" "📁  Autre fichier (taper le chemin)…" "${L[@]#$HOME/Videos/}" \
      | ff_menu "🎞️ Vidéo" "${1:-Les plus récentes de ~/Videos, Demos non inclus · l'original n'est jamais modifié}") || return 1
  case "$c" in
    "") return 1 ;;
    "❓"*) setsid -f python3 "$U/Guide.py" video >/dev/null 2>&1; return 1 ;;
    "↩️  Retour au menu") [ -n "${FF_RETOUR_LOCAL:-}" ] || setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1; return 1 ;;   # FF_RETOUR_LOCAL (Outils.sh) : on revient juste au menu Vidéo, sans relancer le menu parent
    "🗂️"*) v=$(ff_parcourir_yazi "$HOME/Videos") || return 1; [ -n "$v" ] || return 1 ;;
    "📁"*) v=$(ff_saisie "Chemin" "ex. ~/Videos/ma-video.mp4") || return 1; v="${v/#\~/$HOME}"
           [ -f "$v" ] || { ff_notif "❌ Fichier introuvable" "$v"; return 1; } ;;
    *) v="$HOME/Videos/$c" ;;
  esac
  VID=$v
}

ff_vc_crf() {    # ff_vc_crf VALEUR : remplace le « -crf N » de FF_VC (qualité : plus petit = plus beau et plus lourd)
  local i; for i in "${!FF_VC[@]}"; do [ "${FF_VC[$i]}" = -crf ] && FF_VC[$((i+1))]=$1; done; }
