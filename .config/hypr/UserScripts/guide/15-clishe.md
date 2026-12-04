# 🖥️ Clishe : parler à ton terminal
<!-- ouvrir: 🖥️ Menu Clishe | ~/.config/hypr/UserScripts/Clishe.sh -->
<!-- ouvrir: 🌐 Le projet sur GitHub | xdg-open https://github.com/Sym-jay/clishe -->

**Clishe** est un compagnon pour la ligne de commande (projet libre MIT, GitHub Sym-jay/clishe). Tu écris une phrase, il propose la vraie commande, **te montre ce qu'elle va faire AVANT** de la lancer, et t'apprend le shell au passage. Il marche hors ligne.

## Où le trouver
- **Super+Z → 🎨 Personnalisation → 🖥️ TERMINAL → 🖥️ Clishe** (le menu est en français, ❓ en première ligne).
- Dans un terminal : `clishe` (session : dictionnaire → IA → apprentissage). ⚠️ `clishe "une phrase"` ne fait que **chercher dans le dictionnaire** (jamais l'IA) : « Not in the knowledge base yet » veut dire « lance la session ».

## 📦 Installer (une seule fois)
- Menu Clishe → **📦 Installer** : la commande est copiée, colle-la dans un terminal (elle demande ton mot de passe seulement pour installer `pipx`).
- Ensuite lance **🗣️ Session clishe** une fois pour qu'il crée ses réglages.

## 🇫🇷 Parler en français
- Clishe est écrit **en anglais** : ses messages, ses explications et son dictionnaire sont en anglais. Il n'a pas de réglage de langue.
- Solution : **🤖 IA locale pour clishe** (dans le menu) le branche sur ton Ollama. Le modèle comprend le français : tu écris « trouve les gros fichiers » et il propose la commande. Rien ne sort du PC, l'IA distante est coupée.
- Sans IA : écris en anglais court (`show disk usage`) ou apprends-lui tes phrases en français avec `teach` : « voir l'espace disque » → `df -h`. Elles sont gardées pour la prochaine fois.

## 🔌 IA activée / coupée
- Menu → **🔌 IA de clishe** : un clic la coupe (clishe ne connaît alors que son dictionnaire + ce que tu lui apprends avec `teach`), un clic la remet. Réglages sauvegardés dans `~/.local/state/clishe`.
- **💬 Demander une commande** ouvre la session avec ta phrase déjà copiée (Ctrl+Shift+V).

## 🔤 Les mots de clishe, en français
Depuis le terminal :
- `clishe explain <commande>` = expliquer une commande · `clishe check '<commande>'` = dire si elle est sûre, **sans la lancer**
- `clishe --list` = voir les phrases apprises · `clishe progress` = les commandes que tu sais taper seul
- `clishe practice` = s'entraîner (dossier jetable ; `--list` montre les leçons) · `clishe tour` = visite de ton système · `clishe setup` = trouver/régler un modèle IA local
- `clishe --version` / `clishe --help` = version / aide complète

Dans une session (`clishe`) : `help`, `learned`, `teach` (lui apprendre une phrase), `forget <phrase>`, `practice`, `progress`, `setup`, `tour`, `exit`.
- Il n'y a **pas** de commande `doctor` : pour vérifier l'installation, lance `clishe --version`.
- `YES` (en majuscules) = la confirmation demandée avant une commande qui détruit quelque chose.

## 💬 À essayer
- 💬 « voir l'espace disque » · « trouver les fichiers de plus de 100 Mo » · « décompresser archive.tar.gz »
- 🧠 Expliquer : `tar -xzvf` · `chmod +x` · `grep -rn`
- 🛡️ Vérifier : `rm -rf ~/test` (voir ce que ça ferait, sans le faire)
- 🏋️ S'entraîner : exercices dans un dossier jetable, sans risque

## ⌨️ Ctrl+G sur ton prompt zsh
- Menu → **⌨️ Ctrl+G** : ajoute une ligne à ton `.zshrc` (après confirmation, ancienne version gardée dans `~/.local/state/clishe`).
- Ensuite, dans un NOUVEAU terminal : tape ta phrase puis **Ctrl+G** → elle devient une commande, **pas lancée**. Tu relis, tu corriges, tu fais Entrée.
- Retirable depuis le même menu.

## ⚠️ Pièges
- Projet en **alpha** : relis toujours la commande proposée avant Entrée.
- Ne jamais le lancer en root (`sudo clishe` : non).
- La 1re question à l'IA locale est lente (le modèle se charge, CPU seul) : le 💬 peut prendre quelques secondes.
- Ctrl+G ne marche que dans un terminal ouvert APRÈS l'activation.
