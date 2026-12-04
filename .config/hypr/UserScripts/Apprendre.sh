#!/usr/bin/env bash
# 🎓 Lanceurs du menu Apprendre (Super+Z → 🎓 Apprendre · Super+Alt+G)
#   Apprendre.sh arct          → Arc Academy (commande « arct », dossier d'entraînement sans danger ~/ArcAcademy)
#   Apprendre.sh gameshell     → GameShell : reprend ta partie (~/gameshell-save.sh), sinon en commence une
#   Apprendre.sh gameshell-neuf → GameShell : nouvelle partie (~/gameshell.sh)
# Chaque outil s'ouvre dans une fenêtre Kitty flottante (règles dans user_window_rules.lua : classes arct et gameshell).
export PATH="$HOME/.local/bin:$PATH"
KIT="$HOME/.local/kitty.app/bin/kitty"; [ -x "$KIT" ] || KIT=kitty
# term <classe> <titre> <script bash> [arguments…] : ouvre la fenêtre ; si l'outil s'arrête sur une erreur, on garde le message lisible
term() { local cls="$1" titre="$2"; shift 2; setsid -f "$KIT" --class "$cls" -T "$titre" bash -c "$@" >/dev/null 2>&1; }
FIN='r=$?; if [ $r -ne 0 ]; then echo; read -rp "Arrêté (code $r). Entrée pour fermer… "; fi'

case "${1:-}" in
  arct)
    command -v arct >/dev/null || { notify-send -a Apprendre "🐧 Arc Academy introuvable" "La commande arct doit être dans ~/.local/bin"; exit 1; }
    term arct "🐧 Arc Academy" "cd \"\$HOME\"; arct; $FIN" ;;
  gameshell|gameshell-neuf)
    f="$HOME/gameshell-save.sh"; { [ "$1" = gameshell ] && [ -f "$f" ]; } || f="$HOME/gameshell.sh"
    [ -f "$f" ] || { notify-send -a Apprendre "🎮 GameShell introuvable" "Il manque $f"; exit 1; }
    term gameshell "🎮 GameShell" "cd \"\$HOME\"; bash \"\$0\"; $FIN" "$f" ;;
  *) echo "Usage : Apprendre.sh arct | gameshell | gameshell-neuf"; exit 1 ;;
esac
