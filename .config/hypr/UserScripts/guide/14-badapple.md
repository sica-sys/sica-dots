# 🍎 Vidéo en caractères (Bad Apple)
<!-- ouvrir: 🍎 Choisir une vidéo | python3 ~/.config/hypr/UserScripts/BadApple.py -->
<!-- ouvrir: 🌐 La vidéo Bad Apple!! | xdg-open https://www.youtube.com/watch?v=oUGzGzcXNb0 -->

« Bad Apple!! » est un clip de 2009 tout en ombres noires et blanches (la sorcière, la pomme, le balai). Comme il n'y a que du noir et du blanc, les gens le font tourner « sur tout » : ici, **dans le terminal, en caractères, avec le son**.

## Comment l'ouvrir
- **Super+Alt+Z → 🍎 Bad Apple** ou **Super+Z → 🎬 Vidéo → 🍎 Bad Apple**
- Choisis une vidéo (les fichiers avec « apple » dans le nom sont en premier), puis un style : **le dernier choisi revient en premier**, tu peux en changer à chaque lecture.
- Dans un terminal : `python3 ~/.config/hypr/UserScripts/BadApple.py jouer VIDÉO pixels` (ou braille, lettres, points, blocs)
- **q** ou **Échap** = arrêter.

## Les styles
- **🟫 Gros pixels** (proposé en premier au début) : de gros carrés gris, exactement comme la vidéo de badapplePy.
- **⣿ Braille** : un caractère = 8 petits points (2 × 4) → le plus fin, comme sur Reddit.
- **@ Lettres** : l'ASCII classique `. : - = + * # % @` (du plus clair au plus rempli).
- **• Points** : `· ∙ • ●` · **█ Blocs** : `░ ▒ ▓ █`

## 🔎 Comment ça marche
- **ffmpeg** découpe la vidéo en 30 images par seconde, réduites à la taille du terminal et passées en gris.
- Chaque pixel devient un caractère plus ou moins « rempli » (en braille : un point allumé si le pixel est clair).
- Le son est joué à part par **mpv** ; si une image prend du retard, elle est sautée pour rester calée sur le son.
- Kitty s'ouvre avec une **toute petite police** (5) : plus de caractères = plus de détails.

## 💡 Astuces
- La vidéo n'est pas fournie : télécharge-la (bouton 🌐) et range-la dans `~/Vidéos` (ou Téléchargements).
- N'importe quelle vidéo marche, mais le noir et blanc bien contrasté rend le mieux.
- Super beau en démo : lance l'enregistrement (Super+Favoris) avant.

## ⚠️ Pièges
- Rien ne s'affiche ? Vérifie que ffmpeg et mpv sont installés (`which ffmpeg mpv`).
- Pas de son : sans mpv, l'image tourne quand même.
