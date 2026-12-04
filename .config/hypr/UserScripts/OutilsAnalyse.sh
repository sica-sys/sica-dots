#!/usr/bin/env bash
# 🔍 Analyser une vidéo : infos, silences, passages noirs, changements de scène, volume, comparaison de qualité (se « source » depuis Outils.sh).
# Rien n'est modifié : on regarde, on repère (clic sur un passage = ouvre mpv à cet endroit). Seule exception : « supprimer ces passages » crée une COPIE.

# Chaque détecteur écrit des lignes « début|fin » (secondes) ; code 1 si le fichier n'a pas ce qu'il faut.
tv_silences() {   # tv_silences FICHIER [dB=-40] [durée_min=1]
  local f=$1 db=${2:--40} dm=${3:-1} D; ff_audio "$f" || return 1; D=$(ff_duree "$f")
  ffmpeg -nostdin -hide_banner -v info -i "$f" -vn -af "silencedetect=n=${db}dB:d=$dm" -f null - 2>&1 | awk -v D="$D" '
    /silence_start:/ { for(i=1;i<=NF;i++) if($i=="silence_start:") s=$(i+1); open=1 }
    /silence_end:/   { for(i=1;i<=NF;i++) if($i=="silence_end:") e=$(i+1); if(open){ printf "%.2f|%.2f\n", (s<0?0:s), e; open=0 } }
    END { if(open) printf "%.2f|%.2f\n", (s<0?0:s), D }'
}
tv_noirs() {      # tv_noirs FICHIER [durée_min=0.5]
  local f=$1 dm=${2:-0.5}
  ffmpeg -nostdin -hide_banner -v info -i "$f" -an -vf "blackdetect=d=$dm:pix_th=0.10" -f null - 2>&1 | awk '/black_start:/ {
    s=""; e=""; for(i=1;i<=NF;i++){ if($i ~ /^black_start:/){ split($i,a,":"); s=a[2] } if($i ~ /^black_end:/){ split($i,b,":"); e=b[2] } }
    if (s!="" && e!="") printf "%.2f|%.2f\n", s, e }'
}
tv_scenes() {     # tv_scenes FICHIER [sensibilité 0.1-0.9, défaut 0.4] : un instant par ligne « t|t »
  local f=$1 seuil=${2:-0.4}
  ffmpeg -nostdin -hide_banner -v info -i "$f" -an -vf "select='gt(scene,$seuil)',showinfo" -f null - 2>&1 | grep -o 'pts_time:[0-9.]*' | cut -d: -f2 | awk '{printf "%.2f|%.2f\n", $1, $1}'
}
tv_volume() {     # tv_volume FICHIER → « moyen|max » en dB
  local f=$1; ff_audio "$f" || return 1
  ffmpeg -nostdin -hide_banner -v info -i "$f" -vn -af volumedetect -f null - 2>&1 | awk '/mean_volume:/ {m=$5} /max_volume:/ {x=$5} END { if (m!="") print m "|" x }'
}
tv_comparer() {   # tv_comparer ORIGINALE COPIE → « ssim|psnr » (la copie est ramenée à la taille de l'originale)
  local a=$1 b=$2 wh w h out
  wh=$(ff_dims "$a"); w=${wh%x*}; h=${wh#*x}; [ -n "$w" ] || return 1
  out=$(ffmpeg -nostdin -hide_banner -v info -i "$a" -i "$b" -filter_complex "[1:v]scale=$w:$h:flags=bicubic,split[b1][b2];[0:v]split[a1][a2];[a1][b1]ssim;[a2][b2]psnr" -f null - 2>&1)
  local s p; s=$(grep -o 'SSIM.*All:[0-9.]*' <<<"$out" | tail -1 | grep -o 'All:[0-9.]*' | cut -d: -f2); p=$(grep -o 'PSNR.*average:[0-9.a-z]*' <<<"$out" | tail -1 | grep -o 'average:[0-9.a-z]*' | cut -d: -f2)
  [ -n "$s" ] && echo "$s|${p:-?}"
}
tv_verdict() {    # tv_verdict SSIM → phrase simple
  awk -v s="$1" 'BEGIN{ if(s>=0.99) print "Identiques à l œil nu"; else if(s>=0.97) print "Excellente qualité : différence invisible en pratique"; else if(s>=0.94) print "Très bonne qualité : différences très légères"; else if(s>=0.88) print "Bonne qualité : on voit une perte en regardant de près"; else print "Qualité dégradée : perte nette" }' | sed "s/ l œil/ l'œil/"
}
tv_ligne() {      # « 12.5|15 » → « 0:12 → 0:15  (2 s) »
  local s=${1%|*} e=${1#*|}
  if awk -v s="$s" -v e="$e" 'BEGIN{exit !(e-s<0.05)}'; then printf '%s' "$(ff_hms "$s")  (à $s s)"
  else printf '%s' "$(ff_hms "$s") → $(ff_hms "$e")  ($(awk -v s="$s" -v e="$e" 'BEGIN{d=e-s; if(d<10) printf "%.1f", d; else printf "%d", d}' | tr . ,) s)"; fi
}

# ───────────── menus ─────────────
liste_passages() {   # liste_passages VIDEO TITRE SPEC_CONSEIL « début|fin »… : liste cliquable (mpv à cet endroit) ; propose de supprimer les passages
  local v=$1 titre=$2 supprimer=$3; shift 3; local P=("$@") c i L j spec
  [ ${#P[@]} -gt 0 ] || { ff_notif "$titre" "Rien de trouvé avec ces réglages"; return 0; }
  while :; do
    L=(); for i in "${!P[@]}"; do L+=("$(tv_ligne "${P[$i]}")"); done
    c=$(printf '%s\n' "↩️  Retour" ${supprimer:+"🗑️  Supprimer tous ces passages de la vidéo (crée une copie)"} "${L[@]}" \
        | ff_menu "$titre" "${#P[@]} résultat(s) · clique sur une ligne pour ouvrir la vidéo à cet endroit") || return 0
    case "$c" in ""|"↩️"*) return 0 ;;
      "🗑️"*) spec=""; for i in "${!P[@]}"; do spec+="${P[$i]}|cut;"; done; "$U/Montage.sh" --fonction montage_run "$v" "${spec%;}" son; return $? ;;
      *) for j in "${!L[@]}"; do [ "${L[$j]}" = "$c" ] && { setsid -f mpv --pause --start="${P[$j]%|*}" "$v" >/dev/null 2>&1; break; }; done ;;
    esac
  done
}

menu_analyse() {
  local c v out s
  while :; do
    c=$(printf '%s\n' "↩️  Retour au menu" \
      "ℹ️  Infos d'une vidéo   codec, taille, débit, GPS, appareil…" "🔇  Trouver les silences" "⬛  Trouver les passages noirs" "🎬  Trouver les changements de scène" \
      "📊  Mesurer le volume   trop bas ? trop fort ?" "🔬  Comparer deux vidéos   la copie a-t-elle perdu en qualité ?" \
      | ff_menu "🔍 Analyser" "On regarde seulement : rien n'est modifié") || return 0
    case "$c" in
      "") return 0 ;; "❓"*) setsid -f python3 "$U/Guide.py" video >/dev/null 2>&1 ;;
      "↩️"*) return 2 ;;     # 2 = « Retour » : on revient au menu 🧰 Outils ffmpeg (menu_principal)
      "ℹ️"*) ff_choisir_media "Infos" && { setsid -f python3 "$U/Infos.py" "$MED" >/dev/null 2>&1; return 0; } ;;
      *silences*) ff_choisir_media "Silences" || continue
                  s=$(printf '%s\n' "🔈  Normal : pauses d'au moins 1 s" "🎙️  Court : dès 0,5 s" "🔊  Seulement les longs silences (3 s)" | ff_menu "Quels silences ?") || continue
                  case "$s" in *Court*) s=0.5 ;; *longs*) s=3 ;; *) s=1 ;; esac
                  mapfile -t out < <(tv_silences "$MED" -40 "$s") || { ff_notif "❌ Pas de son dans ce fichier"; continue; }
                  liste_passages "$MED" "🔇 Silences" "$(est_video "$MED" && echo 1)" "${out[@]}"; return 0 ;;
      *noirs*) ff_choisir_video "⬛ Passages noirs : choisis la vidéo" || continue
               mapfile -t out < <(tv_noirs "$VID"); liste_passages "$VID" "⬛ Passages noirs" 1 "${out[@]}"; return 0 ;;
      *scène*) ff_choisir_video "🎬 Changements de scène : choisis la vidéo" || continue
               s=$(printf '%s\n' "⚖️  Normal" "👁️  Sensible : plus de changements" "🎯  Seulement les gros changements" | ff_menu "Sensibilité") || continue
               case "$s" in *Sensible*) s=0.25 ;; *gros*) s=0.6 ;; *) s=0.4 ;; esac
               ff_notif "🎬 Recherche des changements de scène…" "$(basename "$VID")"
               mapfile -t out < <(tv_scenes "$VID" "$s"); liste_passages "$VID" "🎬 Changements de scène" "" "${out[@]}"; return 0 ;;
      *volume*) ff_choisir_media "Mesurer le volume" || continue; s=$(tv_volume "$MED") || { ff_notif "❌ Pas de son dans ce fichier"; continue; }
               [ -n "$s" ] || { ff_notif "❌ Mesure impossible"; continue; }
               local moy=${s%|*} max=${s#*|} conseil
               conseil=$(awk -v m="$moy" -v x="$max" 'BEGIN{ if(x>-0.1) print "⚠️ Le son sature (écrêtage possible) : baisse le volume ou normalise."; else if(m<-26) print "🔉 Son faible : 🔊 Audio → Normaliser le volume (ou +6 dB) arrangera ça."; else if(m>-12) print "🔊 Son très fort : peut fatiguer, baisse de quelques dB."; else print "✅ Volume correct." }')
               ff_notif "📊 Volume de $(basename "$MED")" "Moyen : ${moy} dB · Pic : ${max} dB
$conseil"; return 0 ;;
      *Comparer*) ff_choisir_video "🔬 Comparer : choisis l'ORIGINALE" || continue; v=$VID
               ff_choisir_video "🔬 Comparer : choisis la COPIE (convertie, compressée…)" || continue
               ff_notif "🔬 Comparaison en cours…" "$(basename "$v") ↔ $(basename "$VID")"
               s=$(tv_comparer "$v" "$VID") || { ff_notif "❌ Comparaison impossible" "les deux fichiers doivent être des vidéos de même durée"; continue; }
               ff_notif "🔬 Qualité de la copie" "Similarité : ${s%|*} sur 1  ·  PSNR ${s#*|} dB
$(tv_verdict "${s%|*}")"; return 0 ;;
    esac
  done
}
