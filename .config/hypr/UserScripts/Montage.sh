#!/usr/bin/env bash
# ✂️ Montage par passages : dans UNE vidéo, accélérer / ralentir / supprimer des passages précis (début → fin), le reste reste normal.
#   Montage.sh [VIDEO]      → menu : choisir la vidéo, ajouter des passages, reperer les temps dans mpv, créer
# Temps acceptés : 90 · 1:30 · 1:02:03 · 90,5 · « fin ». Une seule passe ffmpeg, avec la fenêtre de progression.
# La vidéo d'origine n'est JAMAIS touchée : résultat = nom-montage.ext à côté, dans le « Fichier de sortie » choisi.
source "$HOME/.config/hypr/UserScripts/FfCommun.sh"

plan() {   # plan DURÉE_VIDÉO "début|fin|action;…" → une ligne « début fin facteur » par morceau gardé (les trous restent à ×1, « cut » est retiré)
  awk -v D="$1" -v spec="$2" 'BEGIN{ n=split(spec,L,";"); m=0
    for(i=1;i<=n;i++){ if(L[i]=="")continue; split(L[i],p,"|"); m++; S[m]=p[1]+0; E[m]=p[2]+0; A[m]=p[3] }
    for(i=2;i<=m;i++){ s=S[i];e=E[i];a=A[i]; j=i-1; while(j>=1 && S[j]>s){S[j+1]=S[j];E[j+1]=E[j];A[j+1]=A[j];j--} S[j+1]=s;E[j+1]=e;A[j+1]=a }
    cur=0
    for(i=1;i<=m;i++){ if(S[i]>cur+0.001) printf "%.3f %.3f 1\n", cur, S[i]
      if(A[i]!="cut"){ f=substr(A[i],2)+0; if(f<=0)f=1; printf "%.3f %.3f %g\n", S[i], E[i], f }
      cur=E[i] }
    if(D>cur+0.001) printf "%.3f %.3f 1\n", cur, D }'
}
duree_finale() { awk '{d+=($2-$1)/$3} END{printf "%.2f", d}'; }

montage_run() {   # montage_run VIDEO "début|fin|action;…" son|muet
  local v=$1 spec=$2 son=${3:-son} D P n=0 fc="" ins="" out dfin a=1 s e f
  [ -s "$v" ] || { ff_notif "❌ Vidéo introuvable" "$v"; return 1; }
  D=$(ff_duree "$v"); P=$(plan "$D" "$spec")
  [ -n "$P" ] || { ff_notif "❌ Rien à garder" "Tous les passages sont supprimés"; return 1; }
  ff_audio "$v" || son=muet
  ff_cible "$v"; [ "$FF_EXT" = gif ] && son=muet
  [ "$son" = muet ] && a=0
  while read -r s e f; do
    fc+="[0:v]trim=start=$s:end=$e,setpts=(PTS-STARTPTS)/$f[v$n];"
    [ $a = 1 ] && fc+="[0:a]atrim=start=$s:end=$e,asetpts=PTS-STARTPTS,$(ff_atempo "$f")[a$n];"
    ins+="[v$n]"; [ $a = 1 ] && ins+="[a$n]"
    n=$((n+1))
  done <<<"$P"
  if [ $a = 1 ]; then fc+="${ins}concat=n=$n:v=1:a=1[v][a]"; else fc+="${ins}concat=n=$n:v=1:a=0[v]"; fi
  out=$(ff_nom "${v%.*}" montage); dfin=$(duree_finale <<<"$P")
  local MAPS=(-map "[v]") AC=(); [ $a = 1 ] && { MAPS+=(-map "[a]"); AC=("${FF_AC[@]}"); }
  ff_run "Montage" "$dfin" "$out" -i "$v" -filter_complex "$fc" "${MAPS[@]}" "${FF_VC[@]}" "${AC[@]}" "${FF_XC[@]}"
}

# ───────────── menu ─────────────
SEGS=(); SON=son
trier() { [ ${#SEGS[@]} -gt 0 ] && mapfile -t SEGS < <(printf '%s\n' "${SEGS[@]}" | sort -t'|' -k1,1n); true; }
spec() { local IFS=';'; echo "${SEGS[*]}"; }
chevauche() {  # chevauche DÉBUT FIN [INDICE_À_IGNORER]
  local i s2 e2; for i in "${!SEGS[@]}"; do [ "$i" = "${3:--1}" ] && continue; IFS='|' read -r s2 e2 _ <<<"${SEGS[$i]}"
    awk -v s="$1" -v e="$2" -v s2="$s2" -v e2="$e2" 'BEGIN{exit !(s<e2 && e>s2)}' && return 0; done; return 1; }
libelle() {    # action → texte
  case "$1" in cut) echo "✂️  supprimé" ;; x1) echo "⏸️  normal" ;; *) local f=${1#x}; awk -v f="$f" 'BEGIN{exit !(f>1)}' && echo "⏩  ×$f" || echo "🐢  ×$f" ;; esac; }
choisir_action() {   # → ACT (x8, x0.5, cut, x1)
  local c; c=$(printf '%s\n' "⏩  ×2" "⏩  ×4" "⏩  ×8" "⏩  ×16" "⏩  ×32" "🐢  ×0.5" "🐢  ×0.25" "⏸️  Vitesse normale (×1)" "✂️  Supprimer ce passage" "✏️  Autre vitesse (taper)…" \
        | ff_menu "Que faire de ce passage ?") || return 1
  case "$c" in
    "") return 1 ;; *Supprimer*) ACT=cut ;; *normale*) ACT=x1 ;;
    "✏️"*) c=$(ff_saisie "Vitesse" "2 = deux fois plus vite · 0,5 = deux fois plus lent (0,1 à 100)") || return 1
           c=$(ff_nombre "${c#[xX×]}") || { ff_notif "❌ Vitesse non valide"; return 1; }
           awk -v v="$c" 'BEGIN{exit !(v>=0.1 && v<=100)}' || { ff_notif "❌ Vitesse hors limites" "de 0,1 à 100"; return 1; }; ACT="x$(awk -v v="$c" 'BEGIN{printf "%g", v}')" ;;
    *) ACT="x$(sed -E 's/^[^×]*×([0-9.]+).*/\1/' <<<"$c")" ;;
  esac
}
ajouter() {    # ajouter [INDICE_À_REMPLACER]
  local idx=${1:--1} d f def=0 last
  [ ${#SEGS[@]} -gt 0 ] && IFS='|' read -r _ def _ <<<"${SEGS[-1]}"
  d=$(ff_saisie "Début du passage" "ex. 0:30 · 90 · 1:02:03   (vide = à la suite du dernier passage : $(ff_hms "$def")) · durée de la vidéo : $(ff_hms "$DUR")") || return 1
  if [ -z "$d" ]; then d=$def; else d=$(ff_temps "$d") || { ff_notif "❌ Temps non valide" "ex. 1:30"; return 1; }; fi
  f=$(ff_saisie "Fin du passage" "ex. 2:10 · 130 · fin   (« fin » = jusqu'à la fin de la vidéo)") || return 1
  case "${f,,}" in ""|fin|end) f=$DUR ;; *) f=$(ff_temps "$f") || { ff_notif "❌ Temps non valide" "ex. 2:10 ou fin"; return 1; } ;; esac
  awk -v f="$f" -v D="$DUR" 'BEGIN{exit !(f>D)}' && f=$DUR
  awk -v s="$d" -v e="$f" 'BEGIN{exit !(s<e)}' || { ff_notif "❌ Le début doit être avant la fin"; return 1; }
  chevauche "$d" "$f" "$idx" && { ff_notif "❌ Ce passage chevauche un autre" "Modifie ou supprime l'autre d'abord"; return 1; }
  choisir_action || return 1
  [ "$idx" -ge 0 ] && unset 'SEGS[idx]' && SEGS=("${SEGS[@]}")
  SEGS+=("$d|$f|$ACT"); trier
}
reperer() { setsid -f mpv --pause --osd-level=3 --osd-status-msg='${time-pos} / ${duration}' --title="Repérer les temps : ${VID##*/}" "$VID" >/dev/null 2>&1; }

menu_principal() {
  local L c i s e a n est
  while :; do
    L=("❓  Comment ça marche ?"); [ -n "$MENU_RETOUR" ] && L+=("↩️  Retour au menu")
    L+=("➕  Ajouter un passage…")
    for i in "${!SEGS[@]}"; do IFS='|' read -r s e a <<<"${SEGS[$i]}"; L+=("$((i+1))   $(ff_hms "$s") → $(ff_hms "$e")   $(libelle "$a")"); done
    L+=("👁️  Repérer les temps dans mpv")
    [ "$FF_SON_OK" = 1 ] && L+=("🔊  Son : $([ "$SON" = son ] && echo "gardé (accéléré)" || echo "coupé")")
    [ ${#SEGS[@]} -gt 0 ] && L+=("🗑️  Tout effacer")
    est=""; [ ${#SEGS[@]} -gt 0 ] && est=" (environ $(ff_fmt "$(duree_finale <<<"$(plan "$DUR" "$(spec)")")"))"
    L+=("▶  Créer la vidéo$est")
    c=$(printf '%s\n' "${L[@]}" | ff_menu "✂️ Montage" "$(basename "$VID") · $(ff_fmt "$DUR") · sortie : $(ff_sortie_nom) · le reste de la vidéo reste normal") || return 0
    case "$c" in
      "") return 0 ;;
      "❓"*) setsid -f python3 "$U/Guide.py" video >/dev/null 2>&1 ;;
      "↩️"*) setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1; return 0 ;;
      "➕"*) ajouter ;;
      "👁️"*) reperer ;;
      "🔊"*) [ "$SON" = son ] && SON=muet || SON=son ;;
      "🗑️"*) SEGS=() ;;
      "▶"*) [ ${#SEGS[@]} -gt 0 ] || { ff_notif "Ajoute d'abord un passage" "➕ Ajouter un passage…"; continue; }
            montage_run "$VID" "$(spec)" "$SON"; return $? ;;
      [0-9]*) n=$(( ${c%% *} - 1 ))
            a=$(printf '%s\n' "✏️  Modifier ce passage" "🗑️  Supprimer ce passage" "↩️  Retour" | ff_menu "Passage $((n+1))") || continue
            case "$a" in *Modifier*) ajouter "$n" ;; *Supprimer*) unset 'SEGS[n]'; SEGS=("${SEGS[@]}") ;; esac ;;
    esac
  done
}

if [ "${1:-}" = --fonction ]; then shift; "$@"; exit $?; fi    # pour les tests : Montage.sh --fonction montage_run VIDEO "2|4|x4;5|6|cut" son
if [ $# -ge 1 ] && [ -f "$1" ]; then VID=$1; else pkill -x rofi; ff_choisir_video || exit 0; fi
DUR=$(ff_duree "$VID"); [ -n "$DUR" ] || { ff_notif "❌ Vidéo illisible" "$VID"; exit 1; }
ff_audio "$VID" && FF_SON_OK=1 || FF_SON_OK=0
menu_principal
