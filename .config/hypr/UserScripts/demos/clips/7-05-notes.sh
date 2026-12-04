# nom: Bloc-notes Markdown (priorités, menu /, tags)
# groupe: 7-Mes outils
# duree: 32
# flou: non
clip() {
  local N="$HOME/Notes" m="$RUN/notes-avant"; touch "$m"; garde "$N/.tags"      # une note de démo, effacée à la fin
  titre "📝 Bloc-notes" "Markdown mis en forme pendant qu'on tape" 2.5; sleep 2
  lance python3 "$U/Notes.py"; sleep 2.5
  tape "/"; sleep 1.5; touche Return; tape "Préparer la room THM"; touche Return; sleep 0.8
  titre "« / » en début de ligne" "le menu de mise en forme, au clavier" 2; sleep 1
  tape "- [ ] scanner les ports avec nmap 1!"; touche Return; sleep 0.5
  tape "relire le writeup 3!"; touche Return; sleep 0.3; touche Return
  tape "acheter un câble réseau 5!"; touche Return; sleep 0.5
  titre "Priorités 1! à 5!" "🟥 urgent … 🟦 quand j'ai le temps" 2.5; sleep 2.5
  tape "#cyber #tryhackme "; sleep 2
  titre "#tags" "proposés tout seuls · une tâche Super Productivity par case ☐" 2.5; sleep 3.5
  ferme_py Notes.py; sleep 0.5
  find "$N" -maxdepth 1 -name '*.md' -newer "$m" -exec grep -l 'Préparer la room THM' {} + 2>/dev/null | xargs -r rm -f
  rend; rm -f "$m"
}
