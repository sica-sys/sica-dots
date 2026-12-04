-- ==================================================
--  KoolDots (2026)
--  Project URL: https://github.com/LinuxBeginnings
--  License: GNU GPLv3
--  SPDX-License-Identifier: GPL-3.0-or-later
-- ==================================================
-- User environment overrides template.
-- Keep this file for personal env additions that should survive updates.

-- Examples:
-- hl.env("QT_QPA_PLATFORMTHEME", "qt6ct")
-- hl.env("GDK_SCALE", "1")
-- hl.env("QT_SCALE_FACTOR", "1")
-- hl.env("WEATHER_UNITS", "metric")

-- 🚀 Aiguillage Rofi (01/12) : avec le thème « Sica-Accordeon » (Super+Ctrl+R), les menus Rofi s'ouvrent en accordéon.
-- Sans ce thème, ~/.local/lib/sica-rofi/rofi lance le vrai Rofi tel quel. Pour annuler : supprimer ces lignes.
do
  local dir = (os.getenv("HOME") or "") .. "/.local/lib/sica-rofi"
  local path = os.getenv("PATH") or ""
  if not path:find(dir, 1, true) then hl.env("PATH", dir .. ":" .. path) end
end
