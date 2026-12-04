#!/usr/bin/env bash
# ⏩ Vitesse : accélérer ou ralentir une vidéo EN LOCAL (menu « Démos vidéo », Super+Alt+Z).
#   Vitesse.sh                          → menu : choisir la vidéo, puis la vitesse (prête ou tapée), puis le son
#   Vitesse.sh VIDEO VITESSE [son|muet] → direct, sans menu (ex. Vitesse.sh ~/Videos/a.mp4 2 muet)
# La vidéo d'origine n'est JAMAIS touchée : la nouvelle est créée à côté (nom-x2.mp4, nom-x0.5.mp4…), dans le « Fichier de sortie » choisi.
# Vitesse : 0,1 à 100 (2 = deux fois plus vite · 0,5 = deux fois plus lent). Le son est accéléré sans devenir aigu.
# Une fenêtre montre l'avancement en direct (barre, temps restant, Annuler).
source "$HOME/.config/hypr/UserScripts/FfCommun.sh"

vitesse_ok() {   # nettoie dans $VIT (« x2 », « 2,5 » → 2 / 2.5) ; code 1 si hors de 0,1 – 100
  local v=${1//,/.}; v=${v#[xX×]}; v=${v//[[:space:]]/}
  [[ "$v" =~ ^[0-9]+(\.[0-9]+)?$ ]] || return 1
  awk -v v="$v" 'BEGIN{exit !(v>=0.1 && v<=100)}' || return 1
  VIT=$(awk -v v="$v" 'BEGIN{printf "%g", v}')
}

convertir() {    # convertir VIDEO VITESSE son|muet
  local v=$1 vit=$2 son=${3:-son} out d0 a dsortie
  [ -s "$v" ] || { ff_notif "❌ Vidéo introuvable" "$v"; return 1; }
  vitesse_ok "$vit" || { ff_notif "❌ Vitesse non valide" "« $vit » : un nombre entre 0,1 et 100"; return 1; }
  ff_audio "$v" || son=muet
  ff_cible "$v"; [ "$FF_EXT" = gif ] && son=muet
  out=$(ff_nom "${v%.*}" "x$VIT")
  if [ "$son" = muet ]; then a=(-an); else a=(-af "$(ff_atempo "$VIT")" "${FF_AC[@]}"); fi
  d0=$(ff_duree "$v"); dsortie=$(awk -v d="${d0:-0}" -v f="$VIT" 'BEGIN{printf "%.2f", d/f}')
  ff_run "Vitesse ×$VIT" "$dsortie" "$out" -i "$v" -map 0:v:0 -map 0:a:0? -filter:v "setpts=PTS/$VIT" "${a[@]}" "${FF_VC[@]}" "${FF_XC[@]}"
}

choisir_vitesse() {
  local c
  c=$(printf '%s\n' "⏩  ×1.25   un peu plus vite" "⏩  ×1.5    confortable" "⏩  ×2      deux fois plus vite" "⏩  ×3" \
      "⏩  ×4      résumé" "⏩  ×8      timelapse" "⏩  ×16     très rapide" "⏩  ×32     défilement" \
      "🐢  ×0.75   un peu plus lent" "🐢  ×0.5    ralenti" "🐢  ×0.25   super ralenti" "✏️  Autre vitesse (taper)…" \
      | ff_menu "⏩ Vitesse" "$(basename "$VID") · $(ff_fmt "$(ff_duree "$VID")") · sortie : $(ff_sortie_nom)") || return 1
  case "$c" in
    "") return 1 ;;
    "✏️"*) c=$(ff_saisie "Vitesse" "un nombre : 2 = deux fois plus vite · 0,5 = deux fois plus lent (de 0,1 à 100)") || return 1 ;;
    *) c=$(sed -E 's/^[^×]*×([0-9.]+).*/\1/' <<<"$c") ;;
  esac
  vitesse_ok "$c" || { ff_notif "❌ Vitesse non valide" "« $c » : un nombre entre 0,1 et 100"; return 1; }
}

if [ $# -ge 2 ]; then convertir "$1" "$2" "${3:-son}"; exit $?; fi
if [ $# -eq 1 ]; then VID=$1; else pkill -x rofi; ff_choisir_video || exit 0; fi
choisir_vitesse || exit 0
if ff_audio "$VID" && [ "$(ff_sortie)" != gif ]; then
  if awk -v v="$VIT" 'BEGIN{exit !(v>4)}'; then P=("🔇  Sans le son" "🔊  Garder le son (accéléré)"); else P=("🔊  Garder le son (accéléré)" "🔇  Sans le son"); fi
  s=$(printf '%s\n' "${P[@]}" | ff_menu "Son" "×$VIT · au-delà de ×4 le son est rarement compréhensible") || exit 0
  case "$s" in *Sans*) SON=muet ;; *) SON=son ;; esac
else SON=muet; fi
convertir "$VID" "$VIT" "$SON"
