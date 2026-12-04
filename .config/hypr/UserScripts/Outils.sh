#!/usr/bin/env bash
# 🧰 Boîte à outils ffmpeg (menu « Démos vidéo », Super+Alt+Z) : couper, assembler, convertir, redimensionner, pivoter, couleurs, texte, logo…
#   Outils.sh                 → menu
#   Outils.sh --fonction t_couper VIDEO DÉBUT FIN rapide|precis   → un outil sans menu (tests)
# Chaque outil : tu choisis la vidéo, quelques réglages prêts, et ça crée une COPIE à côté (nom-outil.ext). L'original n'est jamais modifié.
# Une fenêtre montre l'avancement (barre, temps restant, Annuler). Le « 📦 Fichier de sortie » du menu règle le format de tout.
source "$HOME/.config/hypr/UserScripts/FfCommun.sh"
source "$HOME/.config/hypr/UserScripts/OutilsMedia.sh"   # 🔊 audio et 🖼️ image
source "$HOME/.config/hypr/UserScripts/OutilsAnalyse.sh"   # 🔍 analyser (infos, silences, scènes…)
FF_RETOUR_LOCAL=1   # (volontairement NON exporté) « ↩️ Retour au menu » dans le choix d'une vidéo = retour au menu Vidéo d'ici, sans relancer le menu parent

police() { fc-match -f '%{file}' sans 2>/dev/null; }
# Applique un filtre vidéo simple : va_filtre VIDEO SUFFIXE TITRE "filtre" [audio:copie|aucun]
va_filtre() {
  local v=$1 suf=$2 titre=$3 vf=$4 d out
  [ -s "$v" ] || { ff_notif "❌ Vidéo introuvable" "$v"; return 1; }
  ff_cible "$v"; out=$(ff_nom "${v%.*}" "$suf"); d=$(ff_duree "$v")
  local A=(); if ff_audio "$v" && [ "$FF_EXT" != gif ]; then A=(-map 0:a:0 "${FF_AC[@]}"); else A=(-an); fi
  ff_run "$titre" "$d" "$out" -i "$v" -map 0:v:0 -vf "$vf" "${A[@]}" "${FF_VC[@]}" "${FF_XC[@]}"
}

# ───────────── les outils (chacun : une fonction, testable sans menu) ─────────────
t_couper() {      # t_couper VIDEO DÉBUT FIN rapide|precis
  local v=$1 s e mode=${4:-precis} d out ext dur
  s=$(ff_temps "$2") || { ff_notif "❌ Début non valide" "$2"; return 1; }
  d=$(ff_duree "$v"); case "${3,,}" in ""|fin|end) e=$d ;; *) e=$(ff_temps "$3") || { ff_notif "❌ Fin non valide" "$3"; return 1; } ;; esac
  awk -v e="$e" -v d="$d" 'BEGIN{exit !(e>d)}' && e=$d
  awk -v s="$s" -v e="$e" 'BEGIN{exit !(s<e)}' || { ff_notif "❌ Le début doit être avant la fin"; return 1; }
  dur=$(awk -v s="$s" -v e="$e" 'BEGIN{printf "%.2f", e-s}')
  if [ "$mode" = rapide ]; then
    ext=${v##*.}; out="${v%.*}-coupe.$ext"; [ -e "$out" ] && out="${v%.*}-coupe-$(date +%H%M%S).$ext"
    ff_run "Couper (rapide)" "$dur" "$out" -ss "$s" -to "$e" -i "$v" -map 0 -c copy -avoid_negative_ts make_zero
  else
    ff_cible "$v"; out=$(ff_nom "${v%.*}" coupe); local A=(-an); ff_audio "$v" && [ "$FF_EXT" != gif ] && A=(-map 0:a:0 "${FF_AC[@]}")
    ff_run "Couper" "$dur" "$out" -ss "$s" -i "$v" -t "$dur" -map 0:v:0 "${A[@]}" "${FF_VC[@]}" "${FF_XC[@]}"
  fi
}

t_assembler() {   # t_assembler VIDEO1 VIDEO2 … (même taille que la 1re ; les clips sans son reçoivent du silence)
  local n=$# i W H wh tot=0 d fc="" ins="" k v dir out want_a=1
  [ $n -ge 2 ] || { ff_notif "❌ Il faut au moins 2 vidéos"; return 1; }
  ff_cible "$1"; [ "$FF_EXT" = gif ] && want_a=0      # sortie GIF : pas de son, donc pas de chaîne audio (ffmpeg refuse une sortie « [a] » non utilisée)
  wh=$(ff_dims "$1"); [ -n "$wh" ] || { ff_notif "❌ Vidéo illisible" "$1"; return 1; }
  W=${wh%x*}; H=${wh#*x}; W=$((W/2*2)); H=$((H/2*2))
  # IN = les vidéos, DANS L'ORDRE (entrées 0…n-1) ; SIL = les « silences » pour les clips sans son (GIF, capture muette…), ajoutés APRÈS toutes les vidéos
  # (avant, ils s'intercalaient entre les vidéos : les numéros d'entrée étaient décalés et ffmpeg échouait dès qu'un clip n'avait pas de son)
  local IN=() SIL=(); i=0; k=$n
  for v in "$@"; do
    [ -s "$v" ] || { ff_notif "❌ Vidéo introuvable" "$v"; return 1; }
    d=$(ff_duree "$v"); [ -n "$d" ] || { ff_notif "❌ Durée illisible" "$v"; return 1; }
    IN+=(-i "$v"); tot=$(awk -v t="$tot" -v d="$d" 'BEGIN{printf "%.2f", t+d}')
    fc+="[$i:v]scale=$W:$H:force_original_aspect_ratio=decrease,pad=$W:$H:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30[v$i];"
    if [ $want_a = 1 ]; then
      if ff_audio "$v"; then fc+="[$i:a]aresample=48000,aformat=channel_layouts=stereo[a$i];"
      else SIL+=(-f lavfi -t "$d" -i "anullsrc=r=48000:cl=stereo"); fc+="[$k:a]aformat=channel_layouts=stereo[a$i];"; k=$((k+1)); fi
      ins+="[v$i][a$i]"
    else ins+="[v$i]"; fi
    i=$((i+1))
  done
  IN+=("${SIL[@]}")
  if [ $want_a = 1 ]; then fc+="${ins}concat=n=$n:v=1:a=1[v][a]"; else fc+="${ins}concat=n=$n:v=1:a=0[v]"; fi
  dir=$(dirname "$1"); out=$(ff_nom "$dir/assemblage" "$(date +%d-%m_%Hh%M)"); local A=(-map "[a]" "${FF_AC[@]}"); [ $want_a = 0 ] && A=(-an)
  ff_run "Assembler $n vidéos" "$tot" "$out" "${IN[@]}" -filter_complex "$fc" -map "[v]" "${A[@]}" "${FF_VC[@]}" "${FF_XC[@]}"
}

t_convertir() {   # t_convertir VIDEO FORMAT(mp4-h264|mp4-h265|webm|mkv|mov|gif)
  local v=$1 out d; FF_FORCE=$2; ff_cible "$v"; out=$(ff_nom "${v%.*}" converti); d=$(ff_duree "$v")
  local A=(-map 0:a:0? "${FF_AC[@]}"); [ "$FF_EXT" = gif ] && A=(-an)
  ff_run "Convertir en $FF_EXT" "$d" "$out" -i "$v" -map 0:v:0 "${A[@]}" "${FF_VC[@]}" "${FF_XC[@]}"; local r=$?; FF_FORCE=; return $r
}

t_redim()    { va_filtre "$1" "${2}p" "Redimensionner en ${2}p" "scale=-2:$2:flags=lanczos"; }                    # t_redim VIDEO HAUTEUR
t_fps()      { va_filtre "$1" "${2}fps" "Images/seconde : $2 ips" "fps=$2"; }                                     # t_fps VIDEO IMAGES_PAR_SECONDE
t_pivoter()  { local f; case "$2" in droite) f="transpose=1" ;; gauche) f="transpose=2" ;; 180) f="hflip,vflip" ;; miroir) f="hflip" ;; renverse) f="vflip" ;; *) return 1 ;; esac
               va_filtre "$1" "pivot-$2" "Pivoter ($2)" "$f"; }                                                      # t_pivoter VIDEO droite|gauche|180|miroir|renverse
t_nettete()  { local f; case "$2" in net) f="unsharp=5:5:1.0:5:5:0.0" ;; bruit) f="hqdn3d=4:3:6:4.5" ;; desentrelacer) f="yadif" ;; *) return 1 ;; esac
               va_filtre "$1" "$2" "Netteté / bruit ($2)" "$f"; }
t_couleurs() { local f; case "$2" in
                 lumineux) f="eq=brightness=0.08" ;; sombre) f="eq=brightness=-0.08" ;; contraste) f="eq=contrast=1.25" ;; couleurs) f="eq=saturation=1.5" ;;
                 nb) f="hue=s=0" ;; sepia) f="colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131" ;;
                 froid) f="colorbalance=rs=-.12:bs=.15" ;; chaud) f="colorbalance=rs=.15:bs=-.12" ;; *) return 1 ;; esac
               va_filtre "$1" "$2" "Couleurs ($2)" "$f"; }                                                           # t_couleurs VIDEO lumineux|sombre|contraste|couleurs|nb|sepia|froid|chaud

t_marche_arriere() {   # t_marche_arriere VIDEO (garde tout en mémoire : limité à 5 min)
  local v=$1 d out; d=$(ff_duree "$v")
  awk -v d="$d" 'BEGIN{exit !(d>300)}' && { ff_notif "❌ Trop longue pour la marche arrière" "Limite : 5 min (tout est gardé en mémoire). Coupe-la d'abord."; return 1; }
  ff_cible "$v"; out=$(ff_nom "${v%.*}" arriere); local A=(-an); ff_audio "$v" && [ "$FF_EXT" != gif ] && A=(-af areverse "${FF_AC[@]}")
  ff_run "Marche arrière" "$d" "$out" -i "$v" -map 0:v:0 -map 0:a:0? -vf reverse "${A[@]}" "${FF_VC[@]}" "${FF_XC[@]}"
}
t_boucler() {          # t_boucler VIDEO N
  local v=$1 n=$2 d out; [[ "$n" =~ ^[0-9]+$ ]] && [ "$n" -ge 2 ] && [ "$n" -le 100 ] || { ff_notif "❌ Nombre de fois non valide" "de 2 à 100"; return 1; }
  d=$(ff_duree "$v"); ff_cible "$v"; out=$(ff_nom "${v%.*}" "boucle-x$n"); local A=(-an); ff_audio "$v" && [ "$FF_EXT" != gif ] && A=(-map 0:a:0 "${FF_AC[@]}")
  ff_run "Boucler ×$n" "$(awk -v d="$d" -v n="$n" 'BEGIN{printf "%.2f", d*n}')" "$out" -stream_loop $((n-1)) -i "$v" -map 0:v:0 "${A[@]}" "${FF_VC[@]}" "${FF_XC[@]}"
}
t_compresser() {       # t_compresser VIDEO MO   (taille cible, en Mo)
  local v=$1 mo=$2 d b out enc
  mo=$(ff_nombre "$mo") || { ff_notif "❌ Taille non valide" "un nombre de Mo"; return 1; }
  d=$(ff_duree "$v"); ff_cible "$v"; enc=${FF_VC[1]}
  b=$(awk -v mo="$mo" -v d="$d" 'BEGIN{b=int((mo*8*1024*0.95)/d-96); if(b<100)b=100; printf "%d", b}')
  out=$(ff_nom "${v%.*}" "${mo}Mo"); local A=(-an); ff_audio "$v" && [ "$FF_EXT" != gif ] && A=(-map 0:a:0 -c:a "${FF_AC[1]}" -b:a 96k)
  local V=(-c:v "$enc" -b:v "${b}k" -maxrate "${b}k" -bufsize "$((b*2))k" -pix_fmt yuv420p); [ "$enc" = libx265 ] && V+=(-tag:v hvc1 -x265-params log-level=error); [ "$enc" = libx264 ] && V+=(-preset veryfast)
  ff_run "Compresser (~${mo} Mo)" "$d" "$out" -i "$v" -map 0:v:0 "${A[@]}" "${V[@]}" "${FF_XC[@]}"
  local r=$?; [ $r -eq 0 ] && ff_notif "📉 Taille : $(du -h "$out" | cut -f1)" "visé : ${mo} Mo (la taille exacte dépend de la vidéo)"; return $r
}
t_qualite() {          # t_qualite VIDEO haute|moyenne|basse
  local v=$1 q=$2 n; ff_cible "$v"
  case "${FF_VC[1]}:$q" in libx264:haute) n=19 ;; libx264:moyenne) n=24 ;; libx264:basse) n=30 ;; libx265:haute) n=23 ;; libx265:moyenne) n=28 ;; libx265:basse) n=34 ;;
                          libvpx-vp9:haute) n=28 ;; libvpx-vp9:moyenne) n=33 ;; libvpx-vp9:basse) n=40 ;; *) return 1 ;; esac
  ff_vc_crf "$n"; local out d A=(-an); d=$(ff_duree "$v"); out=$(ff_nom "${v%.*}" "qualite-$q"); ff_audio "$v" && [ "$FF_EXT" != gif ] && A=(-map 0:a:0 "${FF_AC[@]}")
  ff_run "Qualité $q" "$d" "$out" -i "$v" -map 0:v:0 "${A[@]}" "${FF_VC[@]}" "${FF_XC[@]}"
}

# texte : t_texte VIDEO "Mon texte" POSITION TAILLE COULEUR   (position : hg h hd c bg b bd · taille : petit moyen grand · couleur : blanc jaune noir rouge)
t_texte() {
  local v=$1 txt=$2 pos=${3:-b} tail=${4:-moyen} col=${5:-blanc} xy fs c tf f
  [ -n "$txt" ] || { ff_notif "❌ Texte vide"; return 1; }
  case "$pos" in hg) xy="x=w*0.03:y=h*0.05" ;; h) xy="x=(w-text_w)/2:y=h*0.05" ;; hd) xy="x=w-text_w-w*0.03:y=h*0.05" ;; c) xy="x=(w-text_w)/2:y=(h-text_h)/2" ;;
              bg) xy="x=w*0.03:y=h-text_h-h*0.05" ;; bd) xy="x=w-text_w-w*0.03:y=h-text_h-h*0.05" ;; *) xy="x=(w-text_w)/2:y=h-text_h-h*0.05" ;; esac
  case "$tail" in petit) fs="h*0.04" ;; grand) fs="h*0.09" ;; *) fs="h*0.06" ;; esac
  case "$col" in jaune) c="yellow" ;; noir) c="black" ;; rouge) c="red" ;; *) c="white" ;; esac
  tf=$(mktemp "${XDG_RUNTIME_DIR:-/tmp}/fftexte.XXXXXX"); printf '%s' "$txt" > "$tf"; f=$(police)
  va_filtre "$v" texte "Ajouter du texte" "drawtext=fontfile='$f':textfile='$tf':expansion=none:fontsize=$fs:fontcolor=$c:box=1:boxcolor=black@0.45:boxborderw=12:$xy"; local r=$?; rm -f "$tf"; return $r
}
t_logo() {             # t_logo VIDEO IMAGE POSITION(hg hd bg bd c) LARGEUR_PX
  local v=$1 img=$2 pos=${3:-bd} w=${4:-200} xy out d
  [ -f "$img" ] || { ff_notif "❌ Image introuvable" "$img"; return 1; }; [[ "$w" =~ ^[0-9]+$ ]] || w=200
  case "$pos" in hg) xy="20:20" ;; hd) xy="main_w-overlay_w-20:20" ;; bg) xy="20:main_h-overlay_h-20" ;; c) xy="(main_w-overlay_w)/2:(main_h-overlay_h)/2" ;; *) xy="main_w-overlay_w-20:main_h-overlay_h-20" ;; esac
  ff_cible "$v"; out=$(ff_nom "${v%.*}" logo); d=$(ff_duree "$v"); local A=(-an); ff_audio "$v" && [ "$FF_EXT" != gif ] && A=(-map 0:a:0 "${FF_AC[@]}")
  ff_run "Ajouter un logo" "$d" "$out" -i "$v" -i "$img" -filter_complex "[1:v]scale=$w:-1[lg];[0:v][lg]overlay=$xy[v]" -map "[v]" "${A[@]}" "${FF_VC[@]}" "${FF_XC[@]}"
}
t_soustitres() {       # t_soustitres VIDEO FICHIER.srt (sous-titres incrustés dans l'image)
  local v=$1 sub=$2 tmp r; [ -f "$sub" ] || { ff_notif "❌ Fichier de sous-titres introuvable" "$sub"; return 1; }
  tmp=$(mktemp "${XDG_RUNTIME_DIR:-/tmp}/ffsub.XXXXXX.${sub##*.}"); cp "$sub" "$tmp"
  va_filtre "$v" soustitres "Incruster les sous-titres" "subtitles=$tmp"; r=$?; rm -f "$tmp"; return $r
}
t_cote_a_cote() {      # t_cote_a_cote VIDEO1 VIDEO2 (même hauteur, son de la 1re)
  local a=$1 b=$2 H d1 d2 d out; H=$(ff_dims "$a"); H=${H#*x}; H=$((H/2*2)); d1=$(ff_duree "$a"); d2=$(ff_duree "$b")
  d=$(awk -v a="$d1" -v b="$d2" 'BEGIN{printf "%.2f", (a<b)?a:b}'); ff_cible "$a"; out=$(ff_nom "${a%.*}" cote-a-cote); local A=(-an); ff_audio "$a" && [ "$FF_EXT" != gif ] && A=(-map 0:a:0 "${FF_AC[@]}")
  ff_run "Côte à côte" "$d" "$out" -i "$a" -i "$b" -filter_complex "[0:v]scale=-2:$H[l];[1:v]scale=-2:$H[r];[l][r]hstack=inputs=2:shortest=1[v]" -map "[v]" "${A[@]}" -t "$d" "${FF_VC[@]}" "${FF_XC[@]}"
}
t_pip() {              # t_pip VIDEO_PRINCIPALE VIDEO_PETITE POSITION(hg hd bg bd)
  local a=$1 b=$2 pos=${3:-bd} W xy d out; W=$(ff_dims "$a"); W=${W%x*}; W=$((W/4/2*2))
  case "$pos" in hg) xy="20:20" ;; hd) xy="main_w-overlay_w-20:20" ;; bg) xy="20:main_h-overlay_h-20" ;; *) xy="main_w-overlay_w-20:main_h-overlay_h-20" ;; esac
  d=$(awk -v a="$(ff_duree "$a")" -v b="$(ff_duree "$b")" 'BEGIN{printf "%.2f", (a<b)?a:b}'); ff_cible "$a"; out=$(ff_nom "${a%.*}" pip); local A=(-an); ff_audio "$a" && [ "$FF_EXT" != gif ] && A=(-map 0:a:0 "${FF_AC[@]}")
  ff_run "Image dans l'image" "$d" "$out" -i "$a" -i "$b" -filter_complex "[1:v]scale=$W:-2[p];[0:v][p]overlay=$xy:shortest=1[v]" -map "[v]" "${A[@]}" -t "$d" "${FF_VC[@]}" "${FF_XC[@]}"
}
t_stabiliser() {       # t_stabiliser VIDEO (2 passes : analyse du mouvement, puis correction)
  local v=$1 trf r
  ffmpeg -hide_banner -filters 2>/dev/null | grep -q vidstabdetect || { ff_notif "❌ Stabilisation indisponible" "Ton ffmpeg n'a pas le filtre vidstab"; return 1; }
  trf=$(mktemp "${XDG_RUNTIME_DIR:-/tmp}/ffstab.XXXXXX"); ff_notif "📳 Analyse du mouvement…" "$(basename "$v") · étape 1/2"
  nice -n 10 ffmpeg -y -v error -nostdin -i "$v" -vf "vidstabdetect=shakiness=5:result=$trf" -f null - || { rm -f "$trf"; ff_notif "❌ Analyse ratée"; return 1; }
  va_filtre "$v" stabilise "Stabiliser (étape 2/2)" "vidstabtransform=smoothing=20:input=$trf,unsharp=5:5:0.8:3:3:0.4"; r=$?; rm -f "$trf"; return $r
}

# ───────────── menus ─────────────

q() { ff_menu "$@"; }   # menu court
choisir_img() {  # → IMG
  local L c; mapfile -t L < <(find "$HOME/Pictures" "$HOME/Images" -maxdepth 3 -type f \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.webp' \) -printf '%T@\t%p\n' 2>/dev/null | sort -rn | head -30 | cut -f2)
  c=$(printf '%s\n' "📁  Autre image (taper le chemin)…" "${L[@]/#$HOME\//}" | ff_menu "🖼️ Image" "Les plus récentes de ~/Pictures") || return 1
  case "$c" in "") return 1 ;; "📁"*) c=$(ff_saisie "Chemin de l'image" "ex. ~/Pictures/logo.png") || return 1; IMG="${c/#\~/$HOME}" ;; *) IMG="$HOME/$c" ;; esac
  [ -f "$IMG" ]
}
choisir_pos() { local c; c=$(printf '%s\n' "↘️  Bas droite" "↙️  Bas gauche" "↗️  Haut droite" "↖️  Haut gauche" "⏺️  Centre" | q "Position") || return 1
  case "$c" in *"Bas droite"*) POS=bd ;; *"Bas gauche"*) POS=bg ;; *"Haut droite"*) POS=hd ;; *"Haut gauche"*) POS=hg ;; *) POS=c ;; esac; }

i_couper() {
  ff_choisir_video "✂️ Couper : choisis la vidéo" || return 1; local d f m
  d=$(ff_saisie "Début" "ex. 0:30 · 90 · 1:02:03   (durée : $(ff_hms "$(ff_duree "$VID")"))") || return 1; [ -n "$d" ] || d=0
  f=$(ff_saisie "Fin" "ex. 2:10 · 130 · fin") || return 1
  m=$(printf '%s\n' "⚡  Rapide : sans réencoder (instantané, coupe à l'image-clé la plus proche)" "🎯  Précis : réencode (plus long, coupe exactement)" | q "Mode") || return 1
  case "$m" in "⚡"*) t_couper "$VID" "$d" "$f" rapide ;; *) t_couper "$VID" "$d" "$f" precis ;; esac
}
i_assembler() {
  local L=() c; while :; do
    ff_choisir_video "🔗 Assembler : clip n°$(( ${#L[@]} + 1 )) (ordre = ordre de choix)" || { [ ${#L[@]} -ge 2 ] && break; return 1; }; L+=("$VID")
    c=$(printf '%s\n' "➕  Ajouter une autre vidéo" "▶  Assembler ${#L[@]} vidéos maintenant" | q "Assembler" "$(printf '%s\n' "${L[@]##*/}" | paste -sd' ' | cut -c1-100)") || return 1
    case "$c" in "▶"*) [ ${#L[@]} -ge 2 ] && break || ff_notif "Il en faut au moins 2" ;; esac
  done; t_assembler "${L[@]}"
}
i_convertir() {
  ff_choisir_video "🔄 Convertir : choisis la vidéo" || return 1; local c
  c=$(printf '%s\n' "🎬  MP4 · H.264        le plus compatible" "🪶  MP4 · H.265        plus léger" "🌐  WebM · VP9" "📦  MKV" "🍎  MOV" "🎞️  GIF               sans le son" | q "Convertir en" "$(basename "$VID")") || return 1
  case "$c" in *H.264*) c=mp4-h264 ;; *H.265*) c=mp4-h265 ;; *WebM*) c=webm ;; *MKV*) c=mkv ;; *MOV*) c=mov ;; *GIF*) c=gif ;; *) return 1 ;; esac; t_convertir "$VID" "$c"
}
i_redim() {
  ff_choisir_video "📐 Redimensionner : choisis la vidéo" || return 1; local c h
  c=$(printf '%s\n' "2160p (4K)" "1440p" "1080p (Full HD)" "720p (HD)" "480p" "360p" "✏️  Autre hauteur (taper)…" | q "Hauteur" "Actuel : $(ff_dims "$VID") · le rapport largeur/hauteur est gardé") || return 1
  case "$c" in "✏️"*) h=$(ff_saisie "Hauteur en pixels" "ex. 540") || return 1 ;; *) h=${c%%p*} ;; esac
  [[ "$h" =~ ^[0-9]+$ ]] && [ "$h" -ge 64 ] && [ "$h" -le 4320 ] || { ff_notif "❌ Hauteur non valide"; return 1; }; t_redim "$VID" "$h"
}
i_fps() {
  ff_choisir_video "🎞️ Images/seconde : choisis la vidéo" || return 1; local c f
  c=$(printf '%s\n' "24 ips   cinéma" "25 ips   PAL / télé" "30 ips   standard, le plus courant" "60 ips   fluide" "✏️  Autre valeur (taper)…" \
      | q "Images par seconde" "Actuel : $(ff_fps "$VID") ips") || return 1
  case "$c" in "✏️"*) f=$(ff_saisie "Images par seconde" "ex. 24") || return 1 ;; *) f=${c%% *} ;; esac
  [[ "$f" =~ ^[0-9]+$ ]] && [ "$f" -ge 1 ] && [ "$f" -le 240 ] || { ff_notif "❌ Valeur non valide" "entre 1 et 240"; return 1; }
  t_fps "$VID" "$f"
}
i_pivoter() {
  ff_choisir_video "🔃 Pivoter : choisis la vidéo" || return 1; local c
  c=$(printf '%s\n' "↻  Tourner à droite (90°)" "↺  Tourner à gauche (90°)" "🔄  Retourner (180°)" "↔️  Miroir gauche-droite" "↕️  Miroir haut-bas" | q "Pivoter") || return 1
  case "$c" in *"Miroir gauche"*) t_pivoter "$VID" miroir ;; *"Miroir haut"*) t_pivoter "$VID" renverse ;; *180*) t_pivoter "$VID" 180 ;; *"à droite"*) t_pivoter "$VID" droite ;; *"à gauche"*) t_pivoter "$VID" gauche ;; esac
}
i_boucler() {
  ff_choisir_video "🔁 Boucler : choisis la vidéo" || return 1; local n
  n=$(printf '%s\n' 2 3 5 10 "✏️  Autre nombre (taper)…" | q "Combien de fois en tout ?") || return 1
  case "$n" in "✏️"*) n=$(ff_saisie "Nombre de fois" "de 2 à 100") || return 1 ;; esac; t_boucler "$VID" "$n"
}
i_compresser() {
  ff_choisir_video "📉 Compresser : choisis la vidéo" || return 1; local c mo
  c=$(printf '%s\n' "🎯  Viser une taille (en Mo)" "🎚️  Choisir la qualité : haute · moyenne · basse" | q "Compresser" "$(basename "$VID") · $(du -h "$VID" | cut -f1) · $(ff_fmt "$(ff_duree "$VID")")") || return 1
  case "$c" in
    "🎯"*) mo=$(ff_saisie "Taille visée en Mo" "ex. 25 (la taille exacte dépend de la vidéo)") || return 1; t_compresser "$VID" "$mo" ;;
    *) c=$(printf '%s\n' "⭐  Haute (beau, plus lourd)" "⚖️  Moyenne" "🪶  Basse (léger, moins beau)" | q "Qualité") || return 1
       case "$c" in *Haute*) t_qualite "$VID" haute ;; *Moyenne*) t_qualite "$VID" moyenne ;; *) t_qualite "$VID" basse ;; esac ;;
  esac
}
i_couleurs() {
  ff_choisir_video "🎨 Couleurs : choisis la vidéo" || return 1; local c
  c=$(printf '%s\n' "☀️  Plus lumineux" "🌑  Plus sombre" "🔆  Plus de contraste" "🌈  Plus de couleurs" "⚫  Noir et blanc" "🟤  Sépia (vieille photo)" "🔵  Ambiance froide" "🟠  Ambiance chaude" | q "Couleurs") || return 1
  case "$c" in *lumineux*) c=lumineux ;; *sombre*) c=sombre ;; *contraste*) c=contraste ;; *couleurs*) c=couleurs ;; *blanc*) c=nb ;; *Sépia*) c=sepia ;; *froide*) c=froid ;; *chaude*) c=chaud ;; *) return 1 ;; esac; t_couleurs "$VID" "$c"
}
i_nettete() {
  ff_choisir_video "🧼 Netteté / bruit : choisis la vidéo" || return 1; local c
  c=$(printf '%s\n' "🔍  Plus net" "🧽  Réduire le bruit (grain, vidéo sombre)" "📺  Désentrelacer (vieille vidéo, capture TV)" | q "Netteté") || return 1
  case "$c" in *"Plus net"*) t_nettete "$VID" net ;; *bruit*) t_nettete "$VID" bruit ;; *) t_nettete "$VID" desentrelacer ;; esac
}
i_texte() {
  ff_choisir_video "🔤 Texte : choisis la vidéo" || return 1; local t p s c
  t=$(ff_saisie "Texte à afficher" "tout caractère accepté (accents, :, ', %…)") || return 1; [ -n "$t" ] || return 1
  p=$(printf '%s\n' "⬇️  Bas centre" "⬆️  Haut centre" "⏺️  Centre" "↖️  Haut gauche" "↗️  Haut droite" "↙️  Bas gauche" "↘️  Bas droite" | q "Position") || return 1
  case "$p" in *"Bas centre"*) p=b ;; *"Haut centre"*) p=h ;; *Centre*) p=c ;; *"Haut gauche"*) p=hg ;; *"Haut droite"*) p=hd ;; *"Bas gauche"*) p=bg ;; *) p=bd ;; esac
  s=$(printf '%s\n' "Moyen" "Petit" "Grand" | q "Taille") || return 1; s=${s,,}
  c=$(printf '%s\n' "Blanc" "Jaune" "Rouge" "Noir" | q "Couleur") || return 1; c=${c,,}
  t_texte "$VID" "$t" "$p" "$s" "$c"
}
i_logo() {
  ff_choisir_video "🖼️ Logo : choisis la vidéo" || return 1; local w; choisir_img || return 1; choisir_pos || return 1
  w=$(printf '%s\n' 120 200 300 400 "✏️  Autre largeur (taper)…" | q "Largeur du logo (pixels)") || return 1; case "$w" in "✏️"*) w=$(ff_saisie "Largeur en pixels") || return 1 ;; esac
  t_logo "$VID" "$IMG" "$POS" "$w"
}
i_soustitres() {
  ff_choisir_video "📝 Sous-titres : choisis la vidéo" || return 1; local s; s=$(ff_saisie "Fichier de sous-titres" "ex. ~/Videos/film.srt (.srt, .ass ou .vtt)") || return 1; t_soustitres "$VID" "${s/#\~/$HOME}"
}
i_cote() {
  ff_choisir_video "🪞 Côte à côte : 1re vidéo (à gauche, son gardé)" || return 1; local a=$VID; ff_choisir_video "🪞 Côte à côte : 2e vidéo (à droite)" || return 1; t_cote_a_cote "$a" "$VID"
}
i_pip() {
  ff_choisir_video "🪟 Image dans l'image : vidéo PRINCIPALE" || return 1; local a=$VID; ff_choisir_video "🪟 Image dans l'image : la PETITE vidéo" || return 1; choisir_pos || return 1; t_pip "$a" "$VID" "$POS"
}

menu_video() {
  local c
  while :; do
    c=$(printf '%s\n' "↩️  Retour au menu" \
      "✂️  Montage par passages   vitesse / suppression de passages précis" "⏩  Vitesse   toute la vidéo plus vite ou plus lente" \
      "✂️  Couper   début → fin" "🔗  Assembler   plusieurs vidéos bout à bout" "🔄  Convertir de format   MP4, H.265, WebM, MKV, MOV, GIF" \
      "📐  Redimensionner   4K → 1080p, 720p…" "🎞️  Images/seconde (fps)   60→30, etc." "🔃  Pivoter / retourner" "⏪  Marche arrière" "🔁  Boucler" \
      "📉  Compresser   taille visée ou qualité" "🎨  Couleurs   lumière, noir et blanc, sépia…" "🧼  Netteté · bruit · désentrelacer" \
      "🔤  Ajouter du texte" "🖼️  Ajouter un logo / filigrane" "📝  Incruster des sous-titres" "🪞  Côte à côte" "🪟  Image dans l'image" "📳  Stabiliser (vidéo qui tremble)" \
      "📱  Format réseaux   vertical, carré, léger < 10 Mo, GIF (pour partager)" "🍎  Bad Apple   une vidéo en caractères dans le terminal" "🖼️  Diaporama   photos → vidéo" \
      | ff_menu "🎬 Vidéo" "Une copie est créée à côté · sortie : $(ff_sortie_nom)") || return 0
    case "$c" in
      "") return 0 ;; "❓"*) setsid -f python3 "$U/Guide.py" video >/dev/null 2>&1 ;;
      "↩️"*) return 2 ;;     # 2 = « Retour » : on revient au menu 🧰 Outils ffmpeg (menu_principal), pas au menu parent
      # (les outils lancés par « exec » ci-dessous ont leur propre « Retour » : il rouvre CE menu Vidéo)
      *Montage*) MENU_RETOUR="$0 --menu video" exec "$U/Montage.sh" ;; *Vitesse*) MENU_RETOUR="$0 --menu video" exec "$U/Vitesse.sh" ;;
      *Couper*) i_couper && return 0 ;; *Assembler*) i_assembler && return 0 ;; *Convertir*) i_convertir && return 0 ;; *Redimensionner*) i_redim && return 0 ;;
      *"Images/seconde"*) i_fps && return 0 ;;
      *Pivoter*) i_pivoter && return 0 ;; *"Marche arrière"*) ff_choisir_video "⏪ Marche arrière : choisis la vidéo" && t_marche_arriere "$VID" && return 0 ;;
      *Boucler*) i_boucler && return 0 ;; *Compresser*) i_compresser && return 0 ;; *Couleurs*) i_couleurs && return 0 ;; *Netteté*) i_nettete && return 0 ;;
      *texte*) i_texte && return 0 ;; *logo*) i_logo && return 0 ;; *sous-titres*) i_soustitres && return 0 ;; *"Côte à côte"*) i_cote && return 0 ;;
      *"Image dans"*) i_pip && return 0 ;; *Stabiliser*) ff_choisir_video "📳 Stabiliser : choisis la vidéo" && t_stabiliser "$VID" && return 0 ;;
      *"Format réseaux"*) MENU_RETOUR="$0 --menu video" exec "$U/FormatVideo.sh" existante ;;
      *"Bad Apple"*) MENU_RETOUR="$0 --menu video" exec python3 "$U/BadApple.py" ;; *Diaporama*) MENU_RETOUR="$0 --menu video" exec "$U/Diaporama.sh" ;;
    esac
  done
}

menu_principal() {   # menu_principal [video|audio|image|analyse] : ouvre directement cette catégorie (c'est ce que fait le « Retour » d'un outil lancé par exec)
  local c auto=${1:-}
  while :; do
    if [ -n "$auto" ]; then
      case "$auto" in video) c="Vidéo" ;; audio) c="Audio" ;; image) c="Image   extraire" ;; analyse) c="Analyser" ;; *) c="" ;; esac; auto=""
    else
      c=$(printf '%s\n' ${MENU_RETOUR:+"↩️  Retour au menu"} "🎬  Vidéo   couper, assembler, convertir, couleurs, texte…" \
        "🔊  Audio   extraire, volume, bruit, égaliseur, sonnerie…" "🖼️  Image   extraire d'une vidéo, convertir, planche-contact…" \
        "🔍  Analyser   infos, silences, scènes, volume, comparer…" "⚡  Moteur : $(ff_moteur_nom)" \
        "📦  Fichier de sortie : $(ff_sortie_nom)" | ff_menu "🧰 Outils ffmpeg" "Les outils créent toujours une copie à côté de l'original") || return 0
    fi
    case "$c" in
      "") return 0 ;; "❓"*) setsid -f python3 "$U/Guide.py" video >/dev/null 2>&1 ;;
      "↩️"*) setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1; return 0 ;;     # (ce menu-ci : Retour = le menu parent, Super+Alt+Z)
      *"Fichier de sortie"*) ff_sortie_choisir ;;
      *Moteur*) ff_moteur_choisir ;;
      # une catégorie qui rend 2 = on a appuyé sur « Retour » : on réaffiche CE menu ; tout autre code = fini
      *Analyser*) menu_analyse; [ $? = 2 ] && continue; return 0 ;;
      *Audio*) menu_audio; [ $? = 2 ] && continue; return 0 ;;
      *"Image   extraire"*) menu_image; [ $? = 2 ] && continue; return 0 ;;
      *Vidéo*) menu_video; [ $? = 2 ] && continue; return 0 ;;
    esac
  done
}

if [ "${1:-}" = --fonction ]; then shift; "$@"; exit $?; fi
AUTO=""; [ "${1:-}" = --menu ] && AUTO=${2:-}      # Outils.sh --menu video : ouvre directement la catégorie Vidéo
pkill -x rofi 2>/dev/null; menu_principal "$AUTO"
