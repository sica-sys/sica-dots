# nom: Pomodoro
# groupe: 7-Mes outils
# duree: 16
# flou: non
clip() {
  python3 "$U/Pomodoro.py" etat 2>/dev/null | grep -q pomodoro && return 0     # un vrai Pomodoro tourne : on n'y touche pas
  titre "🍅 Pomodoro" "compte à rebours dans la barre" 2.5; sleep 2
  vu 4 python3 "$U/Pomodoro.py" menu
  python3 "$U/Pomodoro.py" start 25 5 15 >/dev/null 2>&1; sleep 5
  titre "Clic = pause · clic droit = menu" "Ne pas déranger pendant le travail" 2.5; sleep 3
  python3 "$U/Pomodoro.py" stop >/dev/null 2>&1
}
