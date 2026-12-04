# 🩺 Santé, mises à jour, sauvegardes
<!-- ouvrir: 🔬 Lancer SicaCheck | bash ~/.config/hypr/UserScripts/SicaCheck.sh -->
<!-- ouvrir: 🩺 Page Santé | ~/.config/hypr/UserScripts/BilanSante.sh -->
<!-- ouvrir: 🩺 Ouvrir la page Santé | ~/.config/hypr/UserScripts/BilanSante.sh -->

- **😄 dans la barre** = le score de ta config (😄 tout va bien · 🙂 / 😐 / 😟 = des choses à regarder). Clic = page Santé.
- **🔄 Mises à jour** : apt + Flatpak comptées toutes les 3 h · à faire depuis la page Santé, sans taper de commande.
- **⏪ Remonter le temps** (dans cette page, plus de raccourci séparé) : une photo de la config chaque heure si quelque chose change. La liste déroulante montre les 10 dernières ; 📂 les ouvre dans yazi ; « Restaurer / voir ce point… » permet de voir ce qui a changé, restaurer un fichier ou tout remettre.
- **Un seul score** : le même chiffre partout (page, SicaCheck, icône 😄 de la barre) = vérifications réussies ÷ total. « Ce qui fait baisser le score » liste les points en cause.
- **🔧 Journal des réparations** : ce que la page a réparé toute seule (droits des scripts, Waybar…) reste noté avec la date.
- **🛡️ Avant la MAJ Hyprland** : une photo **complète** (+ paquets + version) juste avant de mettre KooL / Hyprland à jour. On garde les 5 dernières.

## ⚠️ Pièges
- Fais toujours 🛡️ **avant** une mise à jour de KooL : c'est elle qui permet de revenir en arrière.

## 🔬 SicaCheck : le diagnostic complet
- **Page Santé (Super+Shift+D ou Super+Z → 🩺 Santé et sauvegardes) → carte 🔬 SicaCheck** (ou le bouton ▶ ci-dessus) ouvre un rapport lisible : ✓ ok · ! à savoir · ✗ problème, avec la ligne « → » qui dit quoi faire.
- Il vérifie : les **programmes** nécessaires (rofi, kitty, jq, python3-gi…) et facultatifs (mpv, grim, ollama…) · les **droits** et la **syntaxe** de tous tes scripts · les **fichiers de réglages** · les **chemins** appelés par tes raccourcis et par Super+Z (un script supprimé = ✗) · les **erreurs de config Hyprland** · les services (waybar, swww, cava, Ollama) · la place sur le disque.
- **Il ne répare rien sans ton « o »** : il liste ce qu'il peut corriger (droits `chmod +x`, dossier manquant) et demande. Pour un programme manquant il **copie** la commande `sudo apt install …` (il ne lance jamais sudo).
- Le dernier résultat s'affiche sur la ligne du menu Santé (✓ ! ✗).
- Exemple : après un envoi de scripts, « ! 12 scripts sans droit d'exécution » → `o` → réparé.
