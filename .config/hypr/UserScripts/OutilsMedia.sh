#!/usr/bin/env bash
# 🔊 Audio et 🖼️ Image : outils ffmpeg pour les sons et les images (se « source » depuis Outils.sh ; rien ne se lance tout seul).
# Chaque outil crée une COPIE à côté (audio) ou dans ~/Pictures/… (images) : l'original n'est jamais modifié.

est_video() { case "${1##*.}" in mp4|mkv|webm|mov|avi|MP4|MKV|WEBM|MOV|AVI) return 0 ;; *) return 1 ;; esac; }
ff_numdb()  { local v=${1//,/.}; v=${v//[[:space:]]/}; [[ "$v" =~ ^[+-]?[0-9]+(\.[0-9]+)?$ ]] || return 1; echo "$v"; }

aud_fmt() {      # aud_fmt mp3|aac|flac|wav|opus|ogg → AUD_EXT + AUD_ARGS (codec)
  case "$1" in
    mp3) AUD_EXT=mp3; AUD_ARGS=(-c:a libmp3lame -q:a 2) ;;  aac|m4a) AUD_EXT=m4a; AUD_ARGS=(-c:a aac -b:a 192k) ;;
    flac) AUD_EXT=flac; AUD_ARGS=(-c:a flac) ;;             wav) AUD_EXT=wav; AUD_ARGS=(-c:a pcm_s16le) ;;
    opus) AUD_EXT=opus; AUD_ARGS=(-c:a libopus -b:a 128k) ;; ogg) AUD_EXT=ogg; AUD_ARGS=(-c:a libvorbis -q:a 5) ;;
    *) return 1 ;;
  esac
}
aud_fmt_de() { local e=${1##*.}; e=${e,,}; case "$e" in mp3) echo mp3 ;; m4a|aac|mp4) echo aac ;; flac) echo flac ;; wav) echo wav ;; ogg|oga) echo ogg ;; opus) echo opus ;; *) echo mp3 ;; esac; }
aud_nom() {      # aud_nom BASE SUFFIXE → BASE-SUFFIXE.ext (jamais d'écrasement)
  local o="$1-$2.$AUD_EXT"; [ -e "$o" ] && o="$1-$2-$(date +%H%M%S).$AUD_EXT"; echo "$o"
}
a_ok() { [ -s "$1" ] || { ff_notif "❌ Fichier introuvable" "$1"; return 1; }; ffprobe -v error -select_streams a -show_entries stream=codec_type -of csv=p=0 "$1" 2>/dev/null | grep -q audio || { ff_notif "❌ Pas de son dans ce fichier" "$(basename "$1")"; return 1; }; }

# ───────────── audio ─────────────
ta_convertir() {   # ta_convertir FICHIER FORMAT : extrait le son d'une vidéo, ou convertit un fichier audio
  local f=$1 fmt=$2 out suf=converti; a_ok "$f" || return 1; aud_fmt "$fmt" || { ff_notif "❌ Format inconnu" "$fmt"; return 1; }
  est_video "$f" && suf=son; out=$(aud_nom "${f%.*}" "$suf")
  ff_run "Audio → $AUD_EXT" "$(ff_duree "$f")" "$out" -i "$f" -vn -map 0:a:0 "${AUD_ARGS[@]}"
}
ta_filtre() {      # ta_filtre FICHIER SUFFIXE TITRE FILTRE_AUDIO : un son (même format) ou une vidéo (image copiée, son refait)
  local f=$1 suf=$2 titre=$3 af=$4 d out e; a_ok "$f" || return 1; d=$(ff_duree "$f")
  if est_video "$f"; then
    e=${f##*.}; out="${f%.*}-$suf.$e"; [ -e "$out" ] && out="${f%.*}-$suf-$(date +%H%M%S).$e"
    local AC=(-c:a aac -b:a 192k); [ "${e,,}" = webm ] && AC=(-c:a libopus -b:a 128k)
    ff_run "$titre" "$d" "$out" -i "$f" -map 0:v:0 -map 0:a:0 -c:v copy -af "$af" "${AC[@]}"
  else
    aud_fmt "$(aud_fmt_de "$f")"; out=$(aud_nom "${f%.*}" "$suf")
    ff_run "$titre" "$d" "$out" -i "$f" -vn -af "$af" "${AUD_ARGS[@]}"
  fi
}
ta_volume()     { local db; db=$(ff_numdb "$2") || { ff_notif "❌ Volume non valide" "ex. +6 ou -3 (en dB)"; return 1; }; ta_filtre "$1" "volume" "Volume ${db} dB" "volume=${db}dB"; }
ta_normaliser() { ta_filtre "$1" normalise "Normaliser le volume" "loudnorm=I=-16:TP=-1.5:LRA=11"; }
ta_bruit()      { ta_filtre "$1" "sans-bruit" "Réduire le bruit de fond" "afftdn=nr=12:nf=-35"; }
ta_silences()   { ta_filtre "$1" "sans-silences" "Supprimer les silences" "silenceremove=start_periods=1:start_threshold=-45dB:stop_periods=-1:stop_duration=1:stop_threshold=-45dB"; }
ta_egaliseur()  { local f; case "$2" in graves) f="bass=g=8" ;; aigus) f="treble=g=6" ;; voix) f="highpass=f=80,equalizer=f=3000:t=q:w=1:g=4,acompressor=threshold=-18dB:ratio=3" ;;
                    radio) f="highpass=f=400,lowpass=f=3400" ;; moins-graves) f="highpass=f=120" ;; *) return 1 ;; esac
                  ta_filtre "$1" "eq-$2" "Égaliseur ($2)" "$f"; }
ta_vitesse()    { local f=$1 v=${2//,/.}; est_video "$f" && { ff_notif "Pour une vidéo, utilise ⏩ Vitesse" "cet outil est pour les fichiers audio"; return 1; }
                  [[ "$v" =~ ^[0-9]+(\.[0-9]+)?$ ]] && awk -v v="$v" 'BEGIN{exit !(v>=0.1 && v<=100)}' || { ff_notif "❌ Vitesse non valide" "de 0,1 à 100"; return 1; }
                  ta_filtre "$f" "x$v" "Vitesse ×$v (la voix reste naturelle)" "$(ff_atempo "$v")"; }
ta_couper() {      # ta_couper FICHIER DÉBUT FIN
  local f=$1 s e d out dur; a_ok "$f" || return 1; d=$(ff_duree "$f")
  s=$(ff_temps "$2") || { ff_notif "❌ Début non valide" "$2"; return 1; }
  case "${3,,}" in ""|fin|end) e=$d ;; *) e=$(ff_temps "$3") || { ff_notif "❌ Fin non valide" "$3"; return 1; } ;; esac
  awk -v e="$e" -v d="$d" 'BEGIN{exit !(e>d)}' && e=$d
  awk -v s="$s" -v e="$e" 'BEGIN{exit !(s<e)}' || { ff_notif "❌ Le début doit être avant la fin"; return 1; }
  dur=$(awk -v s="$s" -v e="$e" 'BEGIN{printf "%.2f", e-s}'); aud_fmt "$(aud_fmt_de "$f")"; out=$(aud_nom "${f%.*}" coupe)
  ff_run "Couper le son" "$dur" "$out" -ss "$s" -i "$f" -t "$dur" -vn -map 0:a:0 "${AUD_ARGS[@]}"
}
ta_fusionner() {   # ta_fusionner FICHIER1 FICHIER2 … (bout à bout, format du 1er)
  local n=$# i=0 tot=0 fc="" ins="" IN=() f d out; [ $n -ge 2 ] || { ff_notif "❌ Il faut au moins 2 fichiers"; return 1; }
  for f in "$@"; do a_ok "$f" || return 1; IN+=(-i "$f"); d=$(ff_duree "$f"); tot=$(awk -v t="$tot" -v d="$d" 'BEGIN{printf "%.2f", t+d}')
    fc+="[$i:a]aresample=44100,aformat=channel_layouts=stereo[a$i];"; ins+="[a$i]"; i=$((i+1)); done
  fc+="${ins}concat=n=$n:v=0:a=1[a]"; aud_fmt "$(aud_fmt_de "$1")"; out=$(aud_nom "$(dirname "$1")/fusion" "$(date +%d-%m_%Hh%M)")
  ff_run "Fusionner $n sons" "$tot" "$out" "${IN[@]}" -filter_complex "$fc" -map "[a]" "${AUD_ARGS[@]}"
}
ta_sonnerie() {    # ta_sonnerie FICHIER DÉBUT android|iphone  (30 s, fondu de sortie)
  local f=$1 s out; a_ok "$f" || return 1; s=$(ff_temps "${2:-0}") || { ff_notif "❌ Début non valide"; return 1; }
  if [ "$3" = iphone ]; then AUD_EXT=m4r; AUD_ARGS=(-c:a aac -b:a 128k -f ipod); else aud_fmt mp3; fi
  out=$(aud_nom "${f%.*}" sonnerie)
  ff_run "Sonnerie (30 s)" 30 "$out" -ss "$s" -i "$f" -t 30 -vn -map 0:a:0 -af "afade=t=in:d=0.5,afade=t=out:st=27.5:d=2.5" "${AUD_ARGS[@]}"
}
ta_remplacer() {   # ta_remplacer VIDÉO SON remplacer|mixer : met une musique sur une vidéo
  local v=$1 a=$2 mode=${3:-remplacer} out e dv da d; [ -s "$v" ] || { ff_notif "❌ Vidéo introuvable"; return 1; }; a_ok "$a" || return 1
  e=${v##*.}; out="${v%.*}-musique.$e"; [ -e "$out" ] && out="${v%.*}-musique-$(date +%H%M%S).$e"
  dv=$(ff_duree "$v"); da=$(ff_duree "$a"); d=$(awk -v a="$dv" -v b="$da" 'BEGIN{printf "%.2f", (a<b)?a:b}')
  local AC=(-c:a aac -b:a 192k); [ "${e,,}" = webm ] && AC=(-c:a libopus -b:a 128k)
  if [ "$mode" = mixer ] && ff_audio "$v"; then
    ff_run "Mixer la musique" "$d" "$out" -i "$v" -i "$a" -filter_complex "[0:a]volume=1[a0];[1:a]volume=0.3[a1];[a0][a1]amix=inputs=2:duration=shortest:dropout_transition=2[m]" -map 0:v:0 -map "[m]" -c:v copy "${AC[@]}" -shortest
  else
    ff_run "Remplacer le son" "$d" "$out" -i "$v" -i "$a" -map 0:v:0 -map 1:a:0 -c:v copy "${AC[@]}" -shortest
  fi
}
ta_muet() {        # ta_muet VIDÉO : retire le son (l'image n'est pas réencodée)
  local v=$1 e=${1##*.} out; [ -s "$v" ] || { ff_notif "❌ Vidéo introuvable"; return 1; }; out="${v%.*}-muet.$e"; [ -e "$out" ] && out="${v%.*}-muet-$(date +%H%M%S).$e"
  ff_run "Retirer le son" "$(ff_duree "$v")" "$out" -i "$v" -map 0:v:0 -c:v copy -an
}

# ───────────── images ─────────────
IMG_Q=(); img_fmt() {   # img_fmt jpg|png|webp qualité(haute|moyenne|basse) → IMG_EXT IMG_Q
  case "$1:$2" in jpg:haute) IMG_Q=(-q:v 2) ;; jpg:moyenne) IMG_Q=(-q:v 5) ;; jpg:basse) IMG_Q=(-q:v 10) ;;
    webp:haute) IMG_Q=(-quality 92) ;; webp:moyenne) IMG_Q=(-quality 78) ;; webp:basse) IMG_Q=(-quality 55) ;;
    png:*) IMG_Q=(-compression_level 6) ;; *) return 1 ;; esac; IMG_EXT=$1
}
ti_extraire() {    # ti_extraire VIDÉO seconde N | nombre N | instant T [jpg|png|webp]
  local v=$1 mode=$2 arg=$3 fmt=${4:-jpg} d dir base n t vf; [ -s "$v" ] || { ff_notif "❌ Vidéo introuvable"; return 1; }; img_fmt "$fmt" haute || return 1
  d=$(ff_duree "$v"); base=$(basename "${v%.*}"); mkdir -p "$HOME/Pictures/Extraits"
  case "$mode" in
    instant) t=$(ff_temps "$arg") || { ff_notif "❌ Temps non valide" "$arg"; return 1; }
             local o="$HOME/Pictures/Extraits/$base-$(ff_hms "$t" | tr ':' '-').$IMG_EXT"
             ffmpeg -y -v error -nostdin -ss "$t" -i "$v" -frames:v 1 "${IMG_Q[@]}" "$o" && [ -s "$o" ] && ff_notif "🖼️ Image extraite" "$o" || { ff_notif "❌ Extraction ratée"; return 1; }; return 0 ;;
    seconde) arg=$(ff_nombre "${arg:-1}") || { ff_notif "❌ Intervalle non valide"; return 1; }; vf="fps=1/$arg"; n=$(awk -v d="$d" -v a="$arg" 'BEGIN{printf "%d", d/a+1}') ;;
    nombre)  [[ "$arg" =~ ^[0-9]+$ ]] && [ "$arg" -ge 1 ] || { ff_notif "❌ Nombre non valide"; return 1; }; vf="fps=$arg/$d"; n=$arg ;;
    *) return 1 ;;
  esac
  [ "$n" -gt 1500 ] && { ff_notif "❌ Trop d'images ($n)" "Maximum 1500 : choisis un intervalle plus grand"; return 1; }
  dir="$HOME/Pictures/Extraits/$base-$(date +%H%M%S)"; mkdir -p "$dir"; ff_notif "🖼️ Extraction de ~$n images…" "$dir"
  if ffmpeg -y -v error -nostdin -i "$v" -vf "$vf" "${IMG_Q[@]}" "$dir/image-%04d.$IMG_EXT"; then
    ff_notif "✅ $(ls "$dir" | wc -l) images extraites" "$dir"; setsid -f xdg-open "$dir" >/dev/null 2>&1
  else ff_notif "❌ Extraction ratée"; return 1; fi
}
ti_planche() {     # ti_planche VIDÉO COLONNES LIGNES : une image avec plein de vignettes de la vidéo
  local v=$1 c=${2:-5} r=${3:-4} d out step; [ -s "$v" ] || { ff_notif "❌ Vidéo introuvable"; return 1; }
  d=$(ff_duree "$v"); step=$(awk -v d="$d" -v n=$((c*r)) 'BEGIN{printf "%.3f", d/n}'); out="${v%.*}-planche.jpg"; [ -e "$out" ] && out="${v%.*}-planche-$(date +%H%M%S).jpg"
  ffmpeg -y -v error -nostdin -i "$v" -vf "fps=1/$step,scale=320:-1,tile=${c}x${r}:padding=4:margin=4:color=black" -frames:v 1 -q:v 3 "$out" && [ -s "$out" ] \
    && ff_notif "✅ Planche-contact prête" "$(basename "$out")" || { ff_notif "❌ Planche ratée"; return 1; }
}
ti_miniature() {   # ti_miniature VIDÉO : une image au milieu de la vidéo
  local v=$1 d out; [ -s "$v" ] || { ff_notif "❌ Vidéo introuvable"; return 1; }; d=$(ff_duree "$v"); out="${v%.*}-miniature.jpg"; [ -e "$out" ] && out="${v%.*}-miniature-$(date +%H%M%S).jpg"
  ffmpeg -y -v error -nostdin -ss "$(awk -v d="$d" 'BEGIN{printf "%.2f", d/2}')" -i "$v" -frames:v 1 -q:v 2 "$out" && [ -s "$out" ] && ff_notif "✅ Miniature prête" "$(basename "$out")" || { ff_notif "❌ Miniature ratée"; return 1; }
}
ti_convertir() {   # ti_convertir FORMAT LARGEUR_MAX(0=garder) QUALITÉ IMAGE… (dans ~/Pictures/Convertis)
  local fmt=$1 w=$2 q=$3 n=0 ko=0 f out dir="$HOME/Pictures/Convertis" vf=(); shift 3; img_fmt "$fmt" "$q" || { ff_notif "❌ Format / qualité inconnus"; return 1; }
  [ "$w" -gt 0 ] 2>/dev/null && vf=(-vf "scale=w='min($w,iw)':h=-2:flags=lanczos"); mkdir -p "$dir"
  for f in "$@"; do [ -f "$f" ] || { ko=$((ko+1)); continue; }; out="$dir/$(basename "${f%.*}").$IMG_EXT"; [ -e "$out" ] && out="$dir/$(basename "${f%.*}")-$(date +%H%M%S).$IMG_EXT"
    ffmpeg -y -v error -nostdin -i "$f" "${vf[@]}" "${IMG_Q[@]}" "$out" && [ -s "$out" ] && n=$((n+1)) || { rm -f "$out"; ko=$((ko+1)); }; done
  ff_notif "$( [ $ko -eq 0 ] && echo "✅" || echo "⚠️" ) $n image(s) convertie(s)" "$dir$( [ $ko -gt 0 ] && echo " · $ko échec(s)")"; [ $n -gt 0 ]
}
ti_detourer() {   # ti_detourer IMAGE… : fond retiré (PNG transparent) dans ~/Pictures/Convertis, avec la même fenêtre de progression que les outils vidéo
  local PY="$HOME/.local/share/simple-fastfetch-theme-manager/.venv/bin/python" out="$HOME/Pictures/Convertis" log="$HOME/.cache/detourage.log"
  local n=$# ev a b c ok=0 ko=0 P sortie
  dn() { notify-send -a "Détourage" -h string:x-canonical-private-synchronous:detourage "$@"; }
  { [ -x "$PY" ] && "$PY" -c "import rembg" 2>/dev/null; } || { ff_notif "❌ Détourage impossible" "rembg manque : il s'installe depuis l'éditeur Fastfetch (🦊 → ✂️ Détourer)"; return 1; }
  mkdir -p "$out" "$(dirname "$log")"
  # nom du résultat annoncé à la fenêtre : celui de l'image (une seule) ou le dossier (plusieurs)
  if [ "$n" = 1 ]; then local base k=2; base=$(basename "$1"); base="${base%.*}"; sortie="$out/$base-detoure.png"; while [ -e "$sortie" ]; do sortie="$out/$base-detoure-$k.png"; k=$((k+1)); done
  else sortie="$out/"; fi
  P=$(mktemp "${XDG_RUNTIME_DIR:-/tmp}/ffprog.XXXXXX"); rm -f "$P.fin"
  setsid -f python3 "$U/FfProgress.py" --fichier "$P" --duree "$((n * 40))" --titre "✂️ Détourage de $n image(s)" --sortie "$sortie" --statut "$P.fin" --pid "$$" >/dev/null 2>&1
  while IFS=$'\t' read -r ev a b c; do
    case "$ev" in
      MODELE) dn "⬇️ Premier détourage" "Téléchargement du modèle (environ 170 Mo) : la barre avance après, patiente." ;;
      OK)     ok=$((ok+1)) ;;
      ERR)    ko=$((ko+1)); dn "⚠️ Image $a : échec" "$b" ;;
    esac
  done < <(OMP_NUM_THREADS=2 nice -n 10 "$PY" "$U/Detourer.py" --ffmpeg-progress "$P" "$out" "$@" 2>"$log")
  { [ $ok -gt 0 ] && echo ok || echo fail; } > "$P.fin"
  setsid -f bash -c 'sleep 900; rm -f "$1" "$1.fin"' _ "$P" >/dev/null 2>&1
  if [ $ok -gt 0 ]; then dn "✅ $ok image(s) détourée(s)" "$out$( [ $ko -gt 0 ] && echo " · $ko échec(s)")"
  else dn "❌ Rien n'a été détouré" "Détails : $log"; fi
  [ $ok -gt 0 ]
}
ti_fond() {   # ti_fond FOND CADRAGE LUMIERE(0|1) IMAGE… : pose un fond derrière des images détourées → ~/Pictures/Convertis (même fenêtre de progression que le détourage)
  local fond="$1" cad="$2" lum="$3"; shift 3
  local PY="$HOME/.local/share/simple-fastfetch-theme-manager/.venv/bin/python" out="$HOME/Pictures/Convertis" log="$HOME/.cache/fond.log"
  local n=$# ev a b c ok=0 ko=0 P sortie opt=()
  dn() { notify-send -a "Fond" -h string:x-canonical-private-synchronous:fond "$@"; }
  { [ -x "$PY" ] && "$PY" -c "import PIL" 2>/dev/null; } || PY=python3
  "$PY" -c "import PIL" 2>/dev/null || { ff_notif "❌ Fond impossible" "Pillow manque : sudo apt install python3-pil"; return 1; }
  mkdir -p "$out" "$(dirname "$log")"; [ "$lum" = 1 ] && opt+=(--lumiere)
  if [ "$n" = 1 ]; then local base k=2; base=$(basename "$1"); base="${base%.*}"; base="${base%-detoure}"; sortie="$out/$base-fond-…"; else sortie="$out/"; fi
  P=$(mktemp "${XDG_RUNTIME_DIR:-/tmp}/ffprog.XXXXXX"); rm -f "$P.fin"
  setsid -f python3 "$U/FfProgress.py" --fichier "$P" --duree "$((n * 2))" --titre "🎨 Mettre un fond sur $n image(s)" --sortie "$out/" --statut "$P.fin" --pid "$$" >/dev/null 2>&1
  while IFS=$'\t' read -r ev a b c; do
    case "$ev" in
      OK)  ok=$((ok+1)); sortie="$b" ;;
      ERR) ko=$((ko+1)); dn "⚠️ Image $a : échec" "$b" ;;
    esac
  done < <("$PY" "$U/Fond.py" --ffmpeg-progress "$P" --fond "$fond" --cadrage "$cad" "${opt[@]}" "$out" "$@" 2>"$log")
  { [ $ok -gt 0 ] && echo ok || echo fail; } > "$P.fin"
  setsid -f bash -c 'sleep 900; rm -f "$1" "$1.fin"' _ "$P" >/dev/null 2>&1
  if [ $ok -gt 0 ]; then dn "✅ $ok image(s) avec un fond" "$out$( [ $ko -gt 0 ] && echo " · $ko échec(s)")"
  else dn "❌ Aucun fond posé" "$(grep -m1 . "$log" 2>/dev/null || echo "voir $log")"; fi
  [ $ok -gt 0 ]
}
ti_anonymiser() {  # ti_anonymiser FICHIER… : copie SANS métadonnées (GPS, appareil, date…), images et vidéos
  local f out e n=0; for f in "$@"; do [ -f "$f" ] || continue; e=${f##*.}; out="${f%.*}-anonyme.$e"; [ -e "$out" ] && out="${f%.*}-anonyme-$(date +%H%M%S).$e"
    if est_video "$f"; then ffmpeg -y -v error -nostdin -i "$f" -map 0 -map_metadata -1 -map_chapters -1 -c copy "$out"
    elif command -v exiftool >/dev/null; then exiftool -q -all= -o "$out" "$f" >/dev/null 2>&1
    else case "${e,,}" in jpg|jpeg) ffmpeg -y -v error -nostdin -i "$f" -map_metadata -1 -q:v 2 "$out" ;; *) ffmpeg -y -v error -nostdin -i "$f" -map_metadata -1 "$out" ;; esac; fi
    [ -s "$out" ] && n=$((n+1)) || rm -f "$out"; done
  ff_notif "$( [ $n -gt 0 ] && echo "✅" || echo "❌" ) $n fichier(s) sans métadonnées" "copies « -anonyme » à côté des originaux"; [ $n -gt 0 ]
}

# ───────────── menus ─────────────
ff_choisir_media() {   # → MED (audio ou vidéo)
  local L c v d RET=(); [ -n "${MENU_RETOUR:-}${FF_RETOUR_LOCAL:-}" ] && RET=("↩️  Retour au menu")
  mapfile -t L < <(find "$HOME/Music" "$HOME/Musique" "$HOME/Videos" "$HOME/Downloads" "$HOME/Téléchargements" -maxdepth 3 -type f \
      \( -iname '*.mp3' -o -iname '*.m4a' -o -iname '*.flac' -o -iname '*.wav' -o -iname '*.ogg' -o -iname '*.opus' -o -iname '*.aac' -o -iname '*.mp4' -o -iname '*.mkv' -o -iname '*.webm' -o -iname '*.mov' \) \
      ! -path '*/.originaux/*' -printf '%T@\t%p\n' 2>/dev/null | sort -rn | head -40 | cut -f2)
  c=$(printf '%s\n' "${RET[@]}" "🗂️  Parcourir avec yazi…" "📁  Autre fichier (taper le chemin)…" "${L[@]/#$HOME\//}" \
      | ff_menu "🔊 ${1:-Fichier}" "Les plus récents de Musique, Vidéos et Téléchargements") || return 1
  case "$c" in "") return 1 ;; "❓"*) setsid -f python3 "$U/Guide.py" video >/dev/null 2>&1; return 1 ;;
    "↩️  Retour au menu") [ -n "${FF_RETOUR_LOCAL:-}" ] || setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1; return 1 ;;
    "🗂️"*) d="$HOME/Music"; [ -d "$d" ] || d="$HOME"; MED=$(ff_parcourir_yazi "$d") || return 1; [ -n "$MED" ] || return 1 ;;
    "📁"*) v=$(ff_saisie "Chemin" "ex. ~/Music/chanson.mp3") || return 1; MED="${v/#\~/$HOME}" ;; *) MED="$HOME/$c" ;; esac
  [ -f "$MED" ] || { ff_notif "❌ Fichier introuvable" "$MED"; return 1; }
}
choisir_format_audio() {   # → FMT
  local c; c=$(printf '%s\n' "🎵  MP3        le plus compatible" "🎼  M4A (AAC)  téléphones, Apple" "💎  FLAC       sans perte" "🧱  WAV        brut, énorme" "🌐  Opus       très léger, voix" "🐙  OGG Vorbis" | ff_menu "Format audio") || return 1
  case "$c" in *MP3*) FMT=mp3 ;; *M4A*) FMT=aac ;; *FLAC*) FMT=flac ;; *WAV*) FMT=wav ;; *Opus*) FMT=opus ;; *OGG*) FMT=ogg ;; *) return 1 ;; esac
}
ia_audio() { local x="$1"; shift; "$@" && return 0; return 1; }

menu_audio() {
  local c d f e
  while :; do
    c=$(printf '%s\n' "↩️  Retour au menu" \
      "🎵  Extraire le son d'une vidéo / convertir un audio" "🔊  Volume   plus fort ou plus doux (dB)" "📊  Normaliser le volume   même niveau partout" \
      "🧽  Réduire le bruit de fond" "🎛️  Égaliseur   graves, aigus, voix claire, vieille radio" "🔕  Supprimer les silences" "✂️  Couper un son   début → fin" \
      "🔗  Fusionner plusieurs sons" "⏩  Vitesse d'un son   (la voix reste naturelle)" "🔔  Sonnerie (30 s)   Android ou iPhone" \
      "🎬  Mettre une musique sur une vidéo   remplacer ou mixer" "🔇  Retirer le son d'une vidéo" \
      | ff_menu "🔊 Audio" "Une copie est créée à côté · l'original n'est jamais modifié") || return 0
    case "$c" in
      "") return 0 ;; "❓"*) setsid -f python3 "$U/Guide.py" video >/dev/null 2>&1 ;;
      "↩️"*) return 2 ;;     # 2 = « Retour » : on revient au menu 🧰 Outils ffmpeg (menu_principal), pas au menu parent
      *Extraire*) ff_choisir_media "Extraire / convertir" && choisir_format_audio && ta_convertir "$MED" "$FMT" && return 0 ;;
      *"Volume   plus"*) ff_choisir_media "Volume" && { d=$(printf '%s\n' "+3 dB  un peu plus fort" "+6 dB  plus fort" "+10 dB  beaucoup plus fort" "-3 dB  un peu plus doux" "-6 dB  plus doux" "✏️  Autre valeur (taper)…" | ff_menu "Volume") || continue
                case "$d" in "✏️"*) d=$(ff_saisie "Volume en dB" "ex. +4 ou -8") || continue ;; *) d=${d%% *} ;; esac; ta_volume "$MED" "$d" && return 0; } ;;
      *Normaliser*) ff_choisir_media "Normaliser" && ta_normaliser "$MED" && return 0 ;;
      *bruit*) ff_choisir_media "Réduire le bruit" && ta_bruit "$MED" && return 0 ;;
      *Égaliseur*) ff_choisir_media "Égaliseur" && { e=$(printf '%s\n' "🔊  Plus de graves" "✨  Plus d'aigus" "🎤  Voix claire (pour une voix enregistrée)" "📻  Vieille radio" "🔉  Moins de graves" | ff_menu "Égaliseur") || continue
                case "$e" in *"de graves"*) e=graves ;; *aigus*) e=aigus ;; *Voix*) e=voix ;; *radio*) e=radio ;; *) e=moins-graves ;; esac; ta_egaliseur "$MED" "$e" && return 0; } ;;
      *silences*) ff_choisir_media "Supprimer les silences" && ta_silences "$MED" && return 0 ;;
      *"Couper un son"*) ff_choisir_media "Couper" && { d=$(ff_saisie "Début" "ex. 0:30 · 90   (durée : $(ff_hms "$(ff_duree "$MED")"))") || continue; [ -n "$d" ] || d=0
                f=$(ff_saisie "Fin" "ex. 2:10 · fin") || continue; ta_couper "$MED" "$d" "$f" && return 0; } ;;
      *Fusionner*) local L=(); while :; do ff_choisir_media "Fusionner : son n°$(( ${#L[@]} + 1 ))" || { [ ${#L[@]} -ge 2 ] && break; continue 2; }; L+=("$MED")
                  d=$(printf '%s\n' "➕  Ajouter un autre son" "▶  Fusionner ${#L[@]} sons maintenant" | ff_menu "Fusionner") || continue 2; case "$d" in "▶"*) [ ${#L[@]} -ge 2 ] && break ;; esac; done
                ta_fusionner "${L[@]}" && return 0 ;;
      *"Vitesse d'un son"*) ff_choisir_media "Vitesse" && { d=$(printf '%s\n' "×1.25" "×1.5" "×2" "×0.75" "×0.5" "✏️  Autre (taper)…" | ff_menu "Vitesse") || continue
                case "$d" in "✏️"*) d=$(ff_saisie "Vitesse" "2 = deux fois plus vite · 0,5 = deux fois plus lent") || continue ;; *) d=${d#×} ;; esac; ta_vitesse "$MED" "$d" && return 0; } ;;
      *Sonnerie*) ff_choisir_media "Sonnerie" && { d=$(ff_saisie "Début de l'extrait de 30 s" "ex. 0:45 · 90 · vide = au début") || continue; [ -n "$d" ] || d=0
                e=$(printf '%s\n' "🤖  Android (MP3)" "🍎  iPhone (M4R)" | ff_menu "Pour quel téléphone ?") || continue; case "$e" in *iPhone*) e=iphone ;; *) e=android ;; esac; ta_sonnerie "$MED" "$d" "$e" && return 0; } ;;
      *"Mettre une musique"*) ff_choisir_video "🎬 Musique : choisis la VIDÉO" && { f=$VID; ff_choisir_media "Musique à mettre" && { e=$(printf '%s\n' "🔁  Remplacer le son de la vidéo" "🎚️  Mixer : garder le son et ajouter la musique en fond" | ff_menu "Que faire ?") || continue
                case "$e" in *Mixer*) e=mixer ;; *) e=remplacer ;; esac; ta_remplacer "$f" "$MED" "$e" && return 0; }; } ;;
      *"Retirer le son"*) ff_choisir_video "🔇 Retirer le son : choisis la vidéo" && ta_muet "$VID" && return 0 ;;
    esac
  done
}

yazi_images() {   # yazi pour choisir (Espace = cocher plusieurs images ou un dossier, Entrée = valider) → IMGS
  command -v yazi >/dev/null || { ff_notif "❌ yazi n'est pas installé" "sudo apt install yazi"; return 1; }
  local tmp d f g; tmp=$(mktemp); d="$HOME/Pictures"; [ -d "$d" ] || d="$HOME"
  local KB="$HOME/.local/kitty.app/bin/kitty"; [ -x "$KB" ] || KB=kitty
  "$KB" --class yazi-choisir -e yazi --chooser-file="$tmp" "$d" >/dev/null 2>&1
  while IFS= read -r f || [ -n "$f" ]; do      # yazi 26 n'écrit plus de retour à la ligne final : sans « || », le dernier fichier était perdu
    if [ -d "$f" ]; then while IFS= read -r g; do IMGS+=("$g"); done < <(find "$f" -maxdepth 1 -type f \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.webp' -o -iname '*.bmp' -o -iname '*.tiff' \) | sort)
    elif [ -f "$f" ]; then IMGS+=("$f"); fi
  done < "$tmp"; rm -f "$tmp"
  [ ${#IMGS[@]} -gt 0 ] || { ff_notif "❌ Rien choisi dans yazi"; return 1; }
}
choisir_images() {   # → IMGS (une ou plusieurs images, ou un dossier entier)
  local L c f; IMGS=()
  mapfile -t L < <(find "$HOME/Pictures" "$HOME/Images" "$HOME/Downloads" "$HOME/Téléchargements" -maxdepth 3 -type f \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.webp' -o -iname '*.bmp' -o -iname '*.tiff' \) -printf '%T@\t%p\n' 2>/dev/null | sort -rn | head -60 | cut -f2)
  c=$(printf '%s\n' "🗂️  Parcourir avec yazi…   Espace = cocher plusieurs images ou un dossier" "📂  Un dossier entier (taper le chemin)…" "${L[@]/#$HOME\//}" | rofi -dmenu -i -multi-select -no-custom -p "🖼️ Images" "${FFO[@]}" -theme-str 'window { width: 720px; } listview { lines: 12; } element-icon { enabled: false; }' -mesg "Maj+Entrée pour cocher plusieurs images, Entrée pour valider") || return 1
  [ -n "$c" ] || return 1
  if [[ "$c" == "🗂️"* ]]; then yazi_images || return 1; return 0
  elif [[ "$c" == "📂"* ]]; then
    f=$(ff_saisie "Dossier" "ex. ~/Pictures/vacances") || return 1; f="${f/#\~/$HOME}"; [ -d "$f" ] || { ff_notif "❌ Dossier introuvable" "$f"; return 1; }
    mapfile -t IMGS < <(find "$f" -maxdepth 1 -type f \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.webp' -o -iname '*.bmp' -o -iname '*.tiff' \) | sort)
  else while IFS= read -r f; do [ -n "$f" ] && IMGS+=("$HOME/$f"); done <<<"$c"; fi
  [ ${#IMGS[@]} -gt 0 ] || { ff_notif "❌ Aucune image"; return 1; }
}

menu_image() {
  local c a b n
  while :; do
    c=$(printf '%s\n' "↩️  Retour au menu" \
      "🖼️  Extraire des images d'une vidéo   1 par seconde, N images, ou un instant" "🧩  Planche-contact   toutes les vignettes d'une vidéo en une image" "📌  Miniature   une image au milieu de la vidéo" \
      "🔄  Convertir / redimensionner des images   JPG, PNG, WebP" "🧹  Retirer les métadonnées   GPS, appareil, date (images et vidéos)" \
      "✂️  Détourer le fond   retire le fond d'une image (PNG transparent, avec progression)" \
      "🎨  Mettre un fond   pose un fond (gris, beige, bleu…) derrière une image détourée" \
      | ff_menu "🖼️ Image" "Images extraites : ~/Pictures/Extraits · converties et détourées : ~/Pictures/Convertis") || return 0
    case "$c" in
      "") return 0 ;; "❓"*) setsid -f python3 "$U/Guide.py" video >/dev/null 2>&1 ;;
      "↩️"*) return 2 ;;     # 2 = « Retour » : on revient au menu 🧰 Outils ffmpeg (menu_principal)
      *Extraire*) ff_choisir_video "🖼️ Extraire des images : choisis la vidéo" || continue
                  a=$(printf '%s\n' "⏱️  Une image par seconde" "⏱️  Une image toutes les N secondes (taper)…" "🔢  N images réparties sur la vidéo (taper)…" "📍  Une seule image à un instant précis (taper)…" | ff_menu "Combien d'images ?" "$(basename "$VID") · $(ff_fmt "$(ff_duree "$VID")")") || continue
                  b=$(printf '%s\n' "JPG  léger" "PNG  sans perte" "WebP" | ff_menu "Format de l'image") || continue; case "$b" in PNG*) b=png ;; WebP*) b=webp ;; *) b=jpg ;; esac
                  case "$a" in *"par seconde"*) ti_extraire "$VID" seconde 1 "$b" && return 0 ;;
                    *"toutes les N"*) n=$(ff_saisie "Toutes les combien de secondes ?" "ex. 5") || continue; ti_extraire "$VID" seconde "$n" "$b" && return 0 ;;
                    *"N images"*) n=$(ff_saisie "Combien d'images ?" "ex. 20") || continue; ti_extraire "$VID" nombre "$n" "$b" && return 0 ;;
                    *) n=$(ff_saisie "À quel instant ?" "ex. 1:30 · 90") || continue; ti_extraire "$VID" instant "$n" "$b" && return 0 ;; esac ;;
      *Planche*) ff_choisir_video "🧩 Planche-contact : choisis la vidéo" || continue
                 a=$(printf '%s\n' "4 × 3   12 vignettes" "5 × 4   20 vignettes" "6 × 5   30 vignettes" "8 × 6   48 vignettes" | ff_menu "Taille de la planche") || continue
                 ti_planche "$VID" "${a%% ×*}" "$(sed -E 's/^[0-9]+ × ([0-9]+).*/\1/' <<<"$a")" && return 0 ;;
      *Miniature*) ff_choisir_video "📌 Miniature : choisis la vidéo" && ti_miniature "$VID" && return 0 ;;
      *Convertir*) choisir_images || continue
                  a=$(printf '%s\n' "JPG  le plus courant" "PNG  sans perte" "WebP  léger, moderne" | ff_menu "Convertir en" "${#IMGS[@]} image(s)") || continue; case "$a" in PNG*) a=png ;; WebP*) a=webp ;; *) a=jpg ;; esac
                  b=$(printf '%s\n' "Garder la taille d'origine" "3840 px de large max (4K)" "1920 px (Full HD)" "1280 px" "800 px (web, mail)" "✏️  Autre largeur (taper)…" | ff_menu "Taille" "Jamais agrandi : seules les grandes images sont réduites") || continue
                  case "$b" in Garder*) b=0 ;; "✏️"*) b=$(ff_saisie "Largeur maximale en pixels") || continue ;; *) b=${b%% px*} ;; esac
                  n=$(printf '%s\n' "⭐  Haute" "⚖️  Moyenne" "🪶  Basse (très léger)" | ff_menu "Qualité") || continue; case "$n" in *Haute*) n=haute ;; *Moyenne*) n=moyenne ;; *) n=basse ;; esac
                  ti_convertir "$a" "$b" "$n" "${IMGS[@]}" && return 0 ;;
      *Détourer*) choisir_images || continue      # 19/11 : fenêtre « Détourer au clic » (SAM ou automatique) ; ti_detourer reste pour le reste
                  setsid -f python3 "$U/DetourerClic.py" "${IMGS[@]}" >/dev/null 2>&1; return 0 ;;
      *"Mettre un fond"*) choisir_images || continue
                  local LOT=("${IMGS[@]}") FOND CAD LUM=0
                  a=$(printf '%s\n' "⬜  Gris clair   dégradé doux" "🟫  Beige   chaleureux" "🟦  Bleu   LinkedIn, sérieux" "⬛  Anthracite   sobre et sombre" "⚪  Blanc   classique" "🩶  Gris-bleu   discret" \
                      "🎨  Autre couleur (taper #a1b2c3)…" "🖼️  Une image en fond…" "◻️  Fond transparent   juste le cadrage" | ff_menu "🎨 Fond" "${#LOT[@]} image(s) détourée(s)") || continue
                  case "$a" in *"Gris clair"*) FOND=gris ;; *Beige*) FOND=beige ;; *Bleu*) FOND=bleu ;; *Anthracite*) FOND=anthracite ;; *Blanc*) FOND=blanc ;; *"Gris-bleu"*) FOND=vert-gris ;; *transparent*) FOND=transparent ;;
                    *"Autre couleur"*) FOND=$(ff_saisie "Couleur du fond" "ex. #2b3a55") || continue; [[ "$FOND" =~ ^#?[0-9a-fA-F]{6}$ ]] || { ff_notif "❌ Couleur invalide" "écris 6 chiffres/lettres, ex. #2b3a55"; continue; }; FOND="#${FOND#\#}" ;;
                    *"Une image en fond"*) choisir_images || continue; FOND="${IMGS[0]}" ;; esac
                  CAD=$(printf '%s\n' "👤  Portrait 4:5   CV, LinkedIn (conseillé)" "⬛  Carré   photo de profil" "🖼️  Garder le cadrage d'origine" | ff_menu "🎨 Cadrage" "Centré sur ce qui reste après le détourage") || continue
                  case "$CAD" in *Portrait*) CAD=portrait ;; *Carré*) CAD=carre ;; *) CAD=garder ;; esac
                  a=$(printf '%s\n' "☀️  Retoucher légèrement la lumière   contraste et blancs, sans toucher au visage" "🎨  Garder mes couleurs d'origine" | ff_menu "🎨 Lumière") || continue
                  case "$a" in *Retoucher*) LUM=1 ;; esac
                  ti_fond "$FOND" "$CAD" "$LUM" "${LOT[@]}" && return 0 ;;
      *métadonnées*) a=$(printf '%s\n' "🖼️  Des images" "🎬  Une vidéo" | ff_menu "Quoi nettoyer ?") || continue
                  case "$a" in *images*) choisir_images && ti_anonymiser "${IMGS[@]}" && return 0 ;; *) ff_choisir_video "🧹 Retirer les métadonnées : choisis la vidéo" && ti_anonymiser "$VID" && return 0 ;; esac ;;
    esac
  done
}
