#!/usr/bin/env bash
# 🔎 Appelé par Hyprview (Super+A) : Entrée alors qu'aucune fenêtre ne correspond au texte tapé.
#   calcul (commence par un chiffre ou « ( », « en » pour convertir)  →  résultat copié + notification
#   sinon                                                              →  recherche web DuckDuckGo
q="$*"; [ -n "$q" ] || exit 0
if [[ "$q" =~ ^[0-9\(] ]] && command -v qalc >/dev/null; then
  t=${q//,/.}; t=${t// en / to }; t=${t// vers / to }; t=${t//€/EUR}; t=${t//\$/USD}
  r=$(qalc -t "$t" 2>/dev/null | tail -1)
  if [ -n "$r" ]; then printf '%s' "$r" | wl-copy 2>/dev/null; notify-send -a Hyprview "🧮 $q" "$r (copié)"; exit 0; fi
fi
enc=$(python3 -c 'import sys,urllib.parse; print(urllib.parse.quote_plus(sys.argv[1]))' "$q")
setsid -f xdg-open "https://duckduckgo.com/?q=$enc" >/dev/null 2>&1
