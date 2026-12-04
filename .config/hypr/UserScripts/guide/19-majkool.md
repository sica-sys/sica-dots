# 🛡️ Mise à jour KooL : photo avant, réparation après
<!-- ouvrir: 🛡️ Ouvrir le menu Mise à jour KooL | bash ~/.config/hypr/UserScripts/MajKool.sh -->
<!-- ouvrir: ⏪ Remonter le temps (page Santé) | bash ~/.config/hypr/UserScripts/BilanSante.sh -->
<!-- ouvrir: 📂 Vieilles copies déplacées (~/vieilles-copies-config) | xdg-open ~/vieilles-copies-config -->
<!-- ouvrir: 📂 Scripts déplacés (UserScripts/_to_delete) | xdg-open ~/.config/hypr/UserScripts/_to_delete -->
<!-- ouvrir: 📂 Photos « avant maj » | xdg-open ~/Sauvegardes-config/avant-maj -->

Quand KooL (JaKooLit) se met à jour (`copy.sh --upgrade`), il **remplace** ses fichiers : tes raccourcis, thèmes rofi, dock, wlogout et thèmes Cava peuvent revenir à zéro. Tout est dans la page **Santé** (cartes « Avant la MAJ Hyprland » et « Mise à jour KooL ») et dans ce menu.

## 📌 L'ordre à suivre
1. **🛟 AVANT** : la photo complète « Avant la MAJ Hyprland » (config + liste des paquets + version de Hyprland). C'est la même que dans « ⏪ Remonter le temps », gardée sans limite de temps (les 5 dernières).
2. Lance la mise à jour KooL (`copy.sh --upgrade`). Elle garde elle-même une copie dans `~/.config/hypr-backup-…` et `*-backup-…`.
3. **🔁 APRÈS** : remet tes scripts perso, tes raccourcis, rofi, dock, wlogout et thèmes Qt/Kvantum depuis la dernière copie de copy.sh, rend les scripts exécutables et recharge Hyprland.

## 📋 Voir ce que la maj a changé
Uniquement la **dernière** sauvegarde, en couleur : 🟢 identique · 🟡 KooL a modifié ton fichier · 🔵 nouveau chez KooL · 🔴 disparu. La liste complète est dans `~/.config/hypr/rapport-maj.txt`.

## 🟡 Comparer
Liste les fichiers que KooL a modifiés. Pour chacun : 👀 voir les différences · ↩️ garder **le mien** (ma sauvegarde) · 🆕 garder celui de KooL (rien à faire).

## 🧹 Nettoyer
Garde la dernière génération de sauvegardes de copy.sh et **déplace** les plus anciennes dans `~/vieilles-copies-config`. Déplace aussi les fichiers de test et anciennes versions de `UserScripts` dans `_to_delete`. Rien n'est supprimé : tu vides ces dossiers toi-même. Chaque étape demande confirmation.

## 📸 Une photo, c'est quoi ?
Une version **complète** de ta config à un instant donné. Les fichiers qui n'ont pas changé ne sont pas recopiés (lien vers la photo précédente), donc elle est légère. Une photo est prise toutes les heures si quelque chose a changé.

## 📍 Où est quoi (pour ne jamais se perdre)
| Quoi | Où | À faire |
|---|---|---|
| Photos de la config (heure par heure) | `~/Sauvegardes-config/` | rien : géré tout seul (⏪ Remonter le temps) |
| Photos « avant maj » (les 5 dernières) | `~/Sauvegardes-config/avant-maj/` | rien |
| Copies automatiques de KooL | `~/.config/hypr-backup-…`, `rofi-backup-…`, etc. | la **dernière** sert à « 🔁 APRÈS » ; les anciennes → 🧹 Nettoyer |
| Anciennes copies **déplacées** par 🧹 | `~/vieilles-copies-config/` | supprime ce dossier quand tout va bien |
| Scripts de test / anciennes versions **déplacés** | `~/.config/hypr/UserScripts/_to_delete/` | supprime ce dossier quand tout va bien |
| Rapport de la dernière maj | `~/.config/hypr/rapport-maj.txt` | lecture seule |

Les trois boutons « 📂 » en haut de cette page ouvrent ces dossiers.

## ⚠️ À savoir
- Tes raccourcis (`system_keybinds.lua`) sont remis tels que tu les avais : les **nouveaux** raccourcis de KooL ne sont pas pris (sa version est gardée en `system_keybinds.lua~`).
- Après la réparation, **déconnecte-toi puis reconnecte-toi** (ou redémarre).
