# 🎬 Vidéo : enregistrer, flouter, présenter
<!-- ouvrir: 🌫️ Menu Flou | ~/.config/hypr/UserScripts/Flou.sh -->
<!-- ouvrir: 🎬 Vidéo | python3 ~/.config/hypr/UserScripts/Bureau.py video -->

- **Super+Favoris** : enregistrer l'écran avec le format choisi dans Super+Z → 🎬 Studio vidéo → « Format de la vidéo » (vertical flouté, carré, léger, GIF…).
- **🎥 Mode présentation** (Super+Z → 🎬) : cache titres, musique, fiche, IP / VPN, notifications · 🎥 dans la barre, 🔴 REC pendant l'enregistrement.
- **🌫️ Flou** (Super+Alt+F) :
  - EN DIRECT : une zone ou une fenêtre floue à l'écran et dans la vidéo (clics qui passent à travers) · 🧹 retirer.
  - DANS UNE VIDÉO : pendant l'enregistrement, Super+Alt+F = début / fin d'un passage · ou flouter une vidéo déjà faite.
- **🎬 Démos** (Super+Alt+Z) : des clips qui montrent chaque fonction, enregistrés tout seuls.
- **⏩ Accélérer / ralentir** (Super+Alt+Z) : choisis une vidéo, puis une vitesse prête (×1.25 → ×32, ralenti ×0.75 → ×0.25) ou **tapée** (de 0,1 à 100) · le son suit sans devenir aigu, ou coupé · une copie `nom-x2.mp4` est créée à côté, l'original n'est jamais touché.
- **✂️ Montage par passages** : dans une vidéo, tu marques des passages (début → fin) à accélérer, ralentir ou supprimer ; le reste reste normal. Temps : `90`, `1:30`, `1:02:03` ou `fin` · 👁️ ouvre la vidéo dans mpv pour repérer les temps.
- **🧰 Boîte à outils vidéo** : couper (rapide ou précis) · assembler · convertir (MP4, H.265, WebM, MKV, MOV, GIF) · redimensionner · pivoter · marche arrière · boucler · compresser (taille visée ou qualité) · couleurs · netteté / bruit · texte · logo · sous-titres · côte à côte · image dans l'image · stabiliser.
- **🔊 Audio** (dans la boîte à outils) : extraire le son / convertir (MP3, M4A, FLAC, WAV, Opus, OGG) · volume · normaliser · réduire le bruit · égaliseur (graves, aigus, voix claire, vieille radio) · supprimer les silences · couper · fusionner · vitesse sans changer la voix · sonnerie 30 s (Android / iPhone) · mettre une musique sur une vidéo (remplacer ou mixer) · retirer le son.
- **🖼️ Image** (dans la boîte à outils) : extraire des images d'une vidéo (1/seconde, N images, un instant) dans `~/Pictures/Extraits` · planche-contact · miniature · convertir / redimensionner JPG, PNG, WebP (plusieurs d'un coup, dans `~/Pictures/Convertis`) · retirer les métadonnées (GPS, appareil, date).
- **📦 Fichier de sortie** (dans la boîte à outils) : le format créé par tous les outils vidéo (MP4 H.264 par défaut). Une **copie** est toujours créée à côté, l'original n'est jamais modifié.
- **⏳ Fenêtre de progression** : pendant qu'un outil travaille (vitesse, montage, convertir, flou…) tu vois la barre, le temps restant et un petit graphique · **⏹️ Annuler** arrête le travail et supprime le fichier incomplet.
- **🖼️ Diaporama** : des photos → une vidéo (fondu, zoom, musique).

## ⚠️ Pièges
- La zone floue reste à sa place : elle ne suit pas la fenêtre si tu la déplaces.
- Si le flou de Hyprland est coupé (Super+Alt+O), la zone devient un cache opaque.
