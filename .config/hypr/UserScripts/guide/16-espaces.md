# 🗂️ Espaces spéciaux (tiroirs)
<!-- ouvrir: 🗂️ Ouvrir le menu des espaces | bash ~/.config/hypr/UserScripts/Especes.sh -->

Un **espace spécial** est un bureau caché que tu fais apparaître **par-dessus** ce que tu fais, puis tu le refermes : les fenêtres qui sont dedans y restent. Ça s'appelle aussi un *scratchpad*. Tu peux en avoir plusieurs, chacun avec un nom (Hyprland en accepte jusqu'à 97 en même temps).

**Super+Shift+Z** = le menu (aussi : Super+Z → 🗂️ Espaces spéciaux).

## Dans le menu
- **Clic sur un espace** : l'ouvre ou le ferme. Le menu affiche le nombre de fenêtres dedans et s'il est ouvert.
- **📤 Envoyer la fenêtre active dans un espace…** : prends la fenêtre à ranger, ouvre le menu, choisis l'espace. Elle disparaît dans le tiroir.
- **➕ Ajouter un espace** : tu tapes un nom (notes, musique, cyber…). Ton espace « notes » existe déjà.
- **➖ Retirer un espace** : ses fenêtres reviennent sur ton bureau actuel, rien n'est perdu.

## Exemple
1. Tu as Notes ouvert. `Super+Shift+Z` → 📤 → « notes » : la fenêtre part dans le tiroir.
2. N'importe quand, `Super+Shift+Z` → « notes » : elle réapparaît par-dessus. Un second clic la referme.

## 🎯 Espaces cyber et demo
- Le menu **🎯 Cyber** (clic sur 🎯 THM, ou Super+O → 🎯 Cyber) ajoute deux tiroirs : **cyber** et **demo**, ouvrables d'un clic.
- Son entrée **📤 Envoyer la fenêtre active dans un espace…** te laisse **choisir l'espace** (comme Super+Shift+Z), pas seulement « cyber ».

## 🪟 Style des fenêtres dans un espace
Le bouton de disposition de la Waybar (🄳 ⓜ 🅂 🄼) règle **l'espace que tu as sous les yeux** :
- un espace spécial est ouvert (Super+U, un espace de Super+Shift+Z, ou un espace où tu as glissé des fenêtres avec Super+L) → c'est **lui** qui change. La pastille affiche **✦** devant l'icône, l'infobulle et le menu donnent son nom ;
- aucun espace spécial ouvert → c'est le bureau normal, comme avant.

Clic gauche = le menu des 4 styles · clic droit = style suivant · Super+Alt+1 à 4 marchent pareil. Chaque espace garde son style, même après redémarrage (enregistré dans `UserConfigs/workspaces.lua`).

Ta liste est dans `~/.config/hypr/UserScripts/especes.txt` (un nom par ligne, tu peux aussi l'éditer à la main).
