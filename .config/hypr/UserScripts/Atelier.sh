#!/usr/bin/env bash
# 🧑‍💻 Atelier de code : apprendre Python / JavaScript / Bash / Rust avec des recettes qu'on lance pour de vrai
#   Atelier.sh [menu|ouvrir|reprendre|defi|historique|favoris|aide]      (sans argument = menu)
# La fenêtre est Atelier.py (GTK3, aucun navigateur, aucun serveur). Les recettes : AtelierData/recettes.json
# Ta mémoire (historique, favoris, « compris », défis réussis) : ~/.local/share/atelier-code/memoire.json
U="$HOME/.config/hypr/UserScripts"; PY="$U/Atelier.py"; DATA="$U/AtelierData/recettes.json"

# chmod +x : Atelier.sh se rend exécutable tout seul ; la réparation de TOUS les scripts est ailleurs, à un seul endroit :
# Super+Z → ❓ AIDE → 🔧 Réparer les droits des scripts (et DroitsAuto.sh le fait aussi toutes les 15 s)
chmod +x "$U/Atelier.sh" "$PY" 2>/dev/null

ouvrir() {   # ouvrir [argument de Atelier.py]
  [ -f "$PY" ]   || { notify-send -a Atelier "🧑‍💻 Atelier introuvable" "Il manque $PY"; exit 1; }
  [ -f "$DATA" ] || { notify-send -a Atelier "🧑‍💻 Recettes introuvables" "Il manque $DATA (dossier AtelierData)"; exit 1; }
  command -v python3 >/dev/null || { notify-send -a Atelier "python3 introuvable"; exit 1; }
  setsid -f python3 "$PY" "$@" >/dev/null 2>&1
}

case "${1:-menu}" in
  ouvrir|reprendre|defi|historique|favoris|aide) ouvrir "$1" ;;
  menu)
    TH=$(bash "$U/RofiMenus.sh")
    L=$(printf '%s\n' "❓  Comment ça marche ?" ${MENU_RETOUR:+"↩️  Retour"} \
      "🧑‍💻  Ouvrir l'atelier" "▶️  Reprendre ma dernière recette" "🏆  Défi du jour" "🕘  Historique et favoris")
    r=$(printf '%s\n' "$L" | rofi -dmenu -i -p "🧑‍💻 Atelier de code" -theme "$TH" -theme-str 'window { width: 820px; } listview { lines: 6; columns: 1; } element-icon { enabled: false; }')
    case "$r" in
      "❓"*) rofi -e "🧑‍💻 Atelier de code : 14 thèmes, 112 recettes écrites en Python, JavaScript, Bash et Rust.
Tu choisis une recette ou tu décris ton idée en français, le code s'affiche dans une case MODIFIABLE : change-le puis ▶ Lancer, le vrai résultat apparaît à droite.
🏆 Défis : un code à compléter, l'atelier te dit si la sortie est juste. 🤖 Si aucune recette ne convient, ton IA locale (Ollama) écrit le code.
Tout reste sur ton PC. Mémoire : ★ favoris, ✓ compris, 🕘 historique. Dans la fenêtre, le bouton ❓ explique tout en détail." -theme "$TH"; exec "$0" menu ;;
      "↩️"*) setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1 ;;
      "🧑‍💻"*) ouvrir ouvrir ;;
      "▶️"*)  ouvrir reprendre ;;
      "🏆"*)  ouvrir defi ;;
      "🕘"*)  ouvrir historique ;;
    esac ;;
  *) echo "Usage : Atelier.sh [menu|ouvrir|reprendre|defi|historique|favoris|aide]"; exit 1 ;;
esac
