#!/usr/bin/env bash
# 🔎 Recherche web (Super+S, tuile du Bureau) → la fenêtre RecherchePoste.py (style HUD, 18/11).
#   DuckDuckGo par défaut · un mot court devant = un autre site (w Wikipédia, yt YouTube, gh GitHub, map carte, tr traduction, g Google)
#   · les !bangs de DuckDuckGo marchent · sites perso dans UserScripts/recherche-sites.conf (emoji|nom|mot|adresse, {} = la recherche).
exec python3 "$HOME/.config/hypr/UserScripts/RecherchePoste.py" "$@"
