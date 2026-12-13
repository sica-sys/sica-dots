#!/usr/bin/env bash
# 🎞️ Menu des intros vidéo SICA (Super+Z → 🎬 Vidéo → 🎞️ Intros vidéo SICA)
U="$HOME/.config/hypr/UserScripts"; D="$U/intros"; M="$D/moteur.py"
T="$(bash "$U/RofiMenus.sh" 2>/dev/null)"; TO=(); [ -f "$T" ] && TO=(-theme "$T")
pkill -x rofi && exit 0
etat() { python3 "$M" etat "$1" 2>/dev/null; }
while true; do
  mapfile -t MOD < <(python3 "$M" modeles 2>/dev/null)
  SD="$HOME/.config/intros-sica/scenes"; mapfile -t SC < <(ls -1t "$SD"/*.json 2>/dev/null | grep -v '/avant-modele.json$')
  L=("❓  Comment ça marche ?" "↩️  Retour" "🎛️  Ouvrir le Studio (tout régler dans une fenêtre)")
  for m in "${MOD[@]}"; do IFS=$'\t' read -r _ nom desc <<<"$m"; L+=("$nom  ·  $desc"); done
  for f in "${SC[@]}"; do L+=("💾  $(basename "$f" .json)  ·  ma scène enregistrée (Studio)"); done
  N=$((${#MOD[@]}+${#SC[@]}))
  L+=("📐  Où tu le postes : $(etat formats)" "🎨  Suivre la couleur Cava : $(etat cava)" "🔊  Son : $(etat son)" "✏️  Mon texte : $(etat titre)" "📂  Ouvrir le dossier des intros" "🎬  Titres des démos vidéo (textes, effets, intro avant la démo)")
  r=$(printf '%s\n' "${L[@]}" | rofi -dmenu -i -format i -no-custom -p "🎞️ Intros" "${TO[@]}" \
      -mesg "Choisis un modèle : il se génère avec tes réglages (PC + mobile selon 📐). Pour tout changer : le Studio." \
      -theme-str 'window { width: 860px; } listview { lines: 18; columns: 1; } element-icon { enabled: false; }')
  [ -z "$r" ] && exit 0
  case "$r" in
    0) rofi -e "$(python3 "$M")" "${TO[@]}" -theme-str 'window { width: 860px; }' ;;
    1) exec "$U/BureauMenu.sh" video ;;
    2) setsid -f python3 "$D/Studio.py" >/dev/null 2>&1; exit 0 ;;
    $((N+3))) python3 "$M" cycle formats >/dev/null ;;
    $((N+4))) python3 "$M" cycle cava >/dev/null ;;
    $((N+5))) python3 "$M" cycle son >/dev/null ;;
    $((N+6))) t=$(rofi -dmenu -p "✏️ Titre" "${TO[@]}" -mesg "Le texte principal des intros (actuel : $(etat titre))" -theme-str 'listview { lines: 0; }' </dev/null)
        [ -n "$t" ] && python3 "$M" textes "$t" >/dev/null ;;
    $((N+7))) xdg-open "$(python3 -c "import sys;sys.path.insert(0,'$D');import moteur;print(moteur.dossier_sortie())")" >/dev/null 2>&1; exit 0 ;;
    $((N+8))) setsid -f python3 "$D/Studio.py" titres >/dev/null 2>&1; exit 0 ;;
    *) n=$((r-3))
       if [ "$n" -ge "${#MOD[@]}" ]; then setsid -f python3 "$D/Studio.py" generer --scene "${SC[$((n-${#MOD[@]}))]}" >/dev/null 2>&1; exit 0; fi
       IFS=$'\t' read -r id _ <<<"${MOD[$n]}"
       setsid -f python3 "$D/Studio.py" generer "$id" >/dev/null 2>&1; exit 0 ;;
  esac
done
