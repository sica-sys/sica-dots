#!/usr/bin/env bash
# 👁️ JSON de l'espace que tu as sous les yeux : l'espace spécial ouvert sur l'écran actif
#    (Super+U = « special », Super+Shift+Z = « special:notes »…), sinon le bureau normal (comme hyprctl -j activeworkspace).
#    Utilisé par les scripts KooL de disposition : ChangeLayout.sh, PersistWorkspaceLayout.sh, LayoutKeybindDispatch.sh, HyprLayoutModule.sh
sp=$(hyprctl -j monitors 2>/dev/null | jq -r '.[] | select(.focused) | .specialWorkspace.name // empty' 2>/dev/null)
if [ -n "$sp" ]; then
  j=$(hyprctl -j workspaces 2>/dev/null | jq -c --arg n "$sp" '.[] | select(.name == $n)' 2>/dev/null)
  [ -n "$j" ] && { printf '%s\n' "$j"; exit 0; }
fi
hyprctl -j activeworkspace 2>/dev/null || printf '{}'
