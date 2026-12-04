# 🆘 Dépannage
Les problèmes courants, et la solution.

## Un menu ou un bouton ne s'ouvre plus (Super+Z, 🫧, Super+H…)
Le script a perdu son droit d'exécution (ça arrive après une mise à jour d'un script). Dans un terminal :
`chmod +x ~/.config/hypr/UserScripts/*.sh ~/.config/hypr/UserScripts/*.py ~/.config/hypr/UserScripts/demos/*.sh`

## La barre a disparu ou ne réagit plus
**Super+Alt+R** (recharge la barre, les notifications et Rofi).

## L'IA ne répond pas
Ollama ne tourne pas : `ollama serve` dans un terminal, puis réessaie.

## Super Productivity ne reçoit rien (notes, agenda, Pomodoro)
Ouvre Super Productivity : l'API locale ne marche que quand l'appli est lancée.

## La couleur Cava n'apparaît pas dans une appli
Ferme et rouvre l'appli · regarde dans Réglages Cava → 🔍 si elle est concernée (pas Electron, pas Zen).

## Une config cassée après une modification
**Page Santé (Super+Shift+D) → ⏪ Remonter le temps** → choisis une photo d'avant → ↩️ restaurer le fichier, ou ⏪ tout remettre.

## Le résumé du jour ne s'ouvre pas le matin
Il s'ouvre une seule fois par jour (après 5 h) : rouvre-le avec **Super+O → ☀️**.
