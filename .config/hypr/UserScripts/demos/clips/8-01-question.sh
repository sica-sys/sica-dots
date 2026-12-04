# nom: IA : question rapide
# groupe: 8-IA locale
# duree: 28
# flou: non
clip() {
  ia_prete
  titre "🤖 IA locale" "Ollama · 100 % sur le PC · réponses en français" 2.5; sleep 2
  vu 4 python3 "$U/IA.py"                                   # le menu Super+Alt+I
  lance python3 "$U/IA.py" question; sleep 2.5
  tape "C'est quoi la différence entre Wayland et X11 ? Réponds en 3 lignes."; sleep 0.5; touche Return
  titre "La réponse s'écrit en direct" "rien ne sort du PC" 2.5; sleep 18
  ferme_ia
}
