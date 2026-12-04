#!/usr/bin/env bash
# ⚡ Hub des modèles d'IA locale : choisir un modèle plus rapide, en télécharger un, mesurer la vitesse
#   ModelesIA.sh            → ouvre le menu (Super+Z → 🎓 Apprendre → 🤖 IA LOCALE, ou Super+Alt+I → ⚡ Hub des modèles)
# Le modèle choisi est le même pour tout : menu IA, Atelier de code, Atelier réseau, Atelier logs, Révisions.
# Réglages : ~/.config/ia-locale/modele (modèle actif) et ~/.config/ia-locale/modeles_extra (modèles ajoutés ici).
export PATH="$HOME/.local/bin:$PATH"
API="http://127.0.0.1:11434"; CONF="$HOME/.config/ia-locale"; U="$HOME/.config/hypr/UserScripts"; mkdir -p "$CONF"
KIT="$HOME/.local/kitty.app/bin/kitty"; [ -x "$KIT" ] || KIT=kitty
TH=$(bash "$U/RofiMenus.sh")

# nom | taille | description (modèles légers : plus rapides que gemma3:4b sur ton processeur)
CATALOGUE=(
  "gemma3:1b|≈ 0,8 Go|ultra rapide, français correct, réponses courtes"
  "qwen2.5:1.5b|≈ 1 Go|très rapide, bon en français et en commandes"
  "qwen2.5-coder:1.5b|≈ 1 Go|très rapide, pour le code et les commandes"
  "llama3.2:1b|≈ 1,3 Go|le plus léger, pour des questions simples"
  "llama3.2:3b|≈ 2 Go|bon compromis vitesse / qualité"
  "qwen2.5:3b|≈ 1,9 Go|bon français, un peu plus lent"
)

actif() { local m; m=$(cat "$CONF/modele" 2>/dev/null); echo "${m:-gemma3:4b}"; }

demarrer_ollama() {   # vrai si Ollama répond (le lance si besoin, 8 s max)
  curl -s --max-time 2 "$API/api/tags" >/dev/null && return 0
  command -v ollama >/dev/null || return 1
  setsid -f ollama serve >/dev/null 2>&1
  for _ in 1 2 3 4 5 6 7 8; do sleep 1; curl -s --max-time 2 "$API/api/tags" >/dev/null && return 0; done
  return 1
}

installes() {   # « nom<TAB>taille en Go » pour chaque modèle présent (sans les modèles d'indexation)
  curl -s --max-time 3 "$API/api/tags" | python3 -c '
import sys, json
try:
    for m in json.load(sys.stdin)["models"]:
        if "embed" not in m["name"]: print(m["name"] + "\t" + ("%.1f" % (m["size"] / 1e9)).replace(".", ","))
except Exception:
    pass'
}

choisir() {   # choisir <modèle> : devient le modèle de toutes tes applis d'IA
  local nv="$1" old; old=$(actif)
  case "$nv" in gemma3:4b|qwen2.5-coder:7b) ;; *) grep -qxF "$nv" "$CONF/modeles_extra" 2>/dev/null || echo "$nv" >> "$CONF/modeles_extra" ;; esac
  printf '%s' "$nv" > "$CONF/modele"
  if [ "$(cat "$CONF/instantane" 2>/dev/null)" = oui ]; then   # « démarrage instantané » : on libère l'ancien et on charge le nouveau
    [ "$old" != "$nv" ] && ollama stop "$old" >/dev/null 2>&1
    setsid -f python3 "$U/IA.py" prechauffer >/dev/null 2>&1
  fi
  notify-send -a "IA locale" "⚡ Modèle actif : $nv" "Menu IA, Atelier de code, ateliers et Révisions l'utilisent maintenant"
}

telecharger() {   # telecharger <modèle> : fenêtre Kitty avec la barre de progression d'Ollama
  setsid -f "$KIT" --class modeles-ia -T "⬇️ Téléchargement de $1" bash -c '
    m="$1"; conf="$2"
    echo "⬇️  Téléchargement de $m (une seule fois ; ensuite tout reste sur ton PC)…"; echo
    if ollama pull "$m"; then
      grep -qxF "$m" "$conf/modeles_extra" 2>/dev/null || echo "$m" >> "$conf/modeles_extra"
      printf "%s" "$m" > "$conf/modele"
      notify-send -a "IA locale" "✅ $m est prêt" "C est maintenant ton modèle actif"
      echo; echo "✅ Terminé : $m est ton modèle actif. Tu peux fermer cette fenêtre."
    else
      echo; echo "❌ Échec du téléchargement (connexion ? place sur le disque ?)."
    fi
    echo; read -rp "Entrée pour fermer… "' _ "$1" "$CONF" >/dev/null 2>&1
}

vitesse() {   # mesure combien de « morceaux de mots » par seconde le modèle actif produit
  local m res; m=$(actif)
  demarrer_ollama || { rofi -e "Ollama ne répond pas. Lance-le avec :  ollama serve" -theme "$TH"; return; }
  notify-send -a "IA locale" "⏱️ Test de vitesse" "Modèle $m : quelques secondes (le 1er test charge le modèle)…"
  res=$(curl -s --max-time 180 "$API/api/generate" -d "{\"model\":\"$m\",\"prompt\":\"Écris deux phrases sur Linux.\",\"stream\":false,\"options\":{\"num_predict\":48}}" | python3 -c '
import sys, json
try:
    d = json.load(sys.stdin); v = d["eval_count"] / (d["eval_duration"] / 1e9); c = d.get("load_duration", 0) / 1e9
    juge = "très fluide" if v >= 15 else "confortable" if v >= 6 else "lent : essaie un modèle plus léger"
    print("%.1f morceaux de mots par seconde  (%s)\nChargement du modèle : %.1f s" % (v, juge, c))
except Exception:
    print("Mesure impossible : le modèle répond-il ? (ollama list)")')
  rofi -e "⏱️ $m
$res
Repère : plus de 15 = très fluide · 6 à 15 = confortable · moins de 6 = lent." -theme "$TH"
}

aide() {
  rofi -e "⚡ Hub des modèles : choisis le cerveau de ton IA locale.
✅ Les modèles déjà sur ton PC : un clic pour en faire le modèle actif (⭐). Il sert partout : menu IA, Atelier de code, Atelier réseau, Atelier logs, Révisions.
⬇️ Les modèles légers à télécharger : plus petits donc plus rapides sur ton processeur. Le téléchargement se fait une seule fois, dans une fenêtre qui montre la progression.
⏱️ Mesurer la vitesse : combien de morceaux de mots par seconde. Plus de 15 = très fluide.
Astuce : gemma3:4b reste le plus à l'aise en français ; les petits modèles sont parfaits pour les questions courtes et les corrections rapides." -theme "$TH"
}

demarrer_ollama || notify-send -a "IA locale" "⚠️ Ollama ne répond pas" "Seuls les modèles à télécharger seront proposés après son démarrage"
while true; do
  act=$(actif); inst=$(installes); L=""
  add() { L+="$1"$'\n'; }
  [ -n "${MENU_RETOUR:-}" ] && add "↩️  Retour"
  add "── TES MODÈLES (déjà sur le PC) ──"
  while IFS=$'\t' read -r n t; do
    [ -z "$n" ] && continue
    if [ "$n" = "$act" ]; then add "⭐  $n  ·  $t Go  ·  ACTIF"; else add "✅  $n  ·  $t Go"; fi
  done <<< "$inst"
  add "── À TÉLÉCHARGER (légers et rapides) ──"
  for e in "${CATALOGUE[@]}"; do
    IFS='|' read -r n t d <<< "$e"
    grep -qE "^${n}([[:space:]]|$)" <<< "$inst" || add "⬇️  $n  ·  $t  ·  $d"
  done
  add "── OUTILS ──"
  add "⏱️  Mesurer la vitesse du modèle actif ($act)"
  r=$(printf '%s' "$L" | rofi -dmenu -i -p "⚡ Modèles d'IA" -theme "$TH" -theme-str 'window { width: 900px; } listview { lines: 15; columns: 1; } element-icon { enabled: false; }')
  [ -z "$r" ] && exit 0
  case "$r" in
    "❓"*) aide ;;
    "↩️"*) setsid -f bash -c "$MENU_RETOUR" >/dev/null 2>&1; exit 0 ;;
    "──"*) ;;
    "⏱️"*) vitesse ;;
    "⭐"*|"✅"*) n=$(grep -oE '[A-Za-z0-9._-]+:[A-Za-z0-9._-]+' <<< "$r" | head -1); [ -n "$n" ] && choisir "$n" ;;
    "⬇️"*) n=$(grep -oE '[A-Za-z0-9._-]+:[A-Za-z0-9._-]+' <<< "$r" | head -1); [ -n "$n" ] && { telecharger "$n"; exit 0; } ;;
  esac
done
