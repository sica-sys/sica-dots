#!/usr/bin/env bash
# Quickshell Overview (LinuxBeginnings/quickshell-overview) : grille de workspaces avec glisser-déposer
if ! pgrep -u "${UID}" -f "quickshell .*-c overview($| )" >/dev/null 2>&1; then
  setsid nixGL qs --log-rules "qt.qpa.wayland.textinput.warning=false" -c overview >/dev/null 2>&1 &
  disown
  sleep 2.5
fi
qs -c overview ipc call overview toggle >/dev/null 2>&1 || { sleep 1; qs -c overview ipc call overview toggle >/dev/null 2>&1; }
