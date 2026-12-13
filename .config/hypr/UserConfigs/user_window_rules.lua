-- ==================================================
--  KoolDots (2026)
--  Project URL: https://github.com/LinuxBeginnings
--  License: GNU GPLv3
--  SPDX-License-Identifier: GPL-3.0-or-later
-- ==================================================
-- User window-rule overrides template.
-- Add, override, or customize personal window rules here.
--
-- =============================================================================
-- WINDOW RULE SYNTAX & PROPERTIES (KoolDots Lua)
-- =============================================================================
-- • apply_window_rule({
--     name = "unique-rule-identifier",
--     match = {
--       class = "regex_pattern",          -- Matches window class (WM_CLASS)
--       title = "regex_pattern",          -- Matches window title
--       initial_class = "regex_pattern",  -- Matches class when first opened
--       initial_title = "regex_pattern",  -- Matches title when first opened
--       tag = "tag_name",                 -- Matches assigned tag
--       fullscreen = true | 0 | 1,        -- Matches fullscreen status
--     },
--     -- Action properties:
--     float = true | false,               -- Float the window
--     center = true | false,              -- Center floating window on screen
--     size = "width height",              -- e.g. "800 600" or "(monitor_w*0.6) (monitor_h*0.6)"
--     move = "x y",                       -- e.g. "100 100" or "72% 7%"
--     workspace = "1" | "special:name",   -- Target workspace
--     opacity = 0.95 | "0.95 0.85",       -- Active & inactive opacity
--     pin = true | false,                 -- Pin window across all workspaces
--     tag = "+tagname",                   -- Assign custom tag
--     idle_inhibit = "fullscreen" | "always" | "focus",
--     no_blur = true | false,             -- Disable background blur for this window
--     no_initial_focus = true | false,    -- Prevent stealing focus on spawn
--     keep_aspect_ratio = true | false,   -- Maintain aspect ratio when resized
--   })
--
-- TIP: Run `hyprctl activewindow` or `hyprctl clients` in a terminal to find
--      the exact `class` and `title` of any open window!
--
-- =============================================================================
-- EXAMPLES OF COMMON USER WINDOW RULES
-- =============================================================================
--
-- 1. FLOATING & CENTERING TOOLS & UTILITIES:
--    apply_window_rule({
--      name = "user-float-pavucontrol",
--      match = { class = "^(pavucontrol|org.pulseaudio.pavucontrol)$" },
--      float = true,
--      center = true,
--      size = "(monitor_w*0.5) (monitor_h*0.55)",
--    })
--
--    apply_window_rule({
--      name = "user-float-bluetooth-manager",
--      match = { class = "^(blueman-manager)$" },
--      float = true,
--      center = true,
--      size = "600 500",
--    })
--
-- 2. ASSIGNING APPS TO SPECIFIC WORKSPACES:
--    apply_window_rule({
--      name = "user-spotify-workspace",
--      match = { class = "^([Ss]potify)$" },
--      workspace = "9",
--    })
--
--    apply_window_rule({
--      name = "user-discord-workspace",
--      match = { class = "^([Dd]iscord|[Ww]ebCord|[Vv]esktop)$" },
--      workspace = "10",
--    })
--
-- 3. CUSTOM OPACITY RULES (TRANSPARENCY):
--    apply_window_rule({
--      name = "user-transparent-terminal",
--      match = { class = "^(kitty|ghostty|Alacritty)$" },
--      opacity = "0.90 0.80", -- active=0.90, inactive=0.80
--    })
--
-- 4. PICTURE-IN-PICTURE (FLOAT, MOVE & PIN):
--    apply_window_rule({
--      name = "user-pip-video",
--      match = { title = "^[Pp]icture-in-[Pp]icture$" },
--      float = true,
--      pin = true,
--      move = "72% 7%",
--      size = "(monitor_w*0.25) (monitor_h*0.25)",
--      keep_aspect_ratio = true,
--    })
--
-- 5. PREVENTING FOCUS STEALING ON STARTUP:
--    apply_window_rule({
--      name = "user-no-focus-slack",
--      match = { class = "^(Slack|slack)$" },
--      no_initial_focus = true,
--    })
--
-- =============================================================================
do
  local source = (debug.getinfo(1, "S") or {}).source or ""
  local source_path = source:match("^@(.+)$")
  local source_dir = source_path and source_path:match("^(.*)/[^/]+$") or nil
  local home = os.getenv("HOME") or ""
  local candidate_paths = {
    source_dir and (source_dir .. "/../lua/user_window_rules_helper.lua") or nil,
    home ~= "" and (home .. "/.config/hypr/lua/user_window_rules_helper.lua") or nil,
    home ~= "" and (home .. "/.config/hypr/user_window_rules_helper.lua") or nil,
  }

  local tried_paths = {}
  for _, helper_path in ipairs(candidate_paths) do
    if helper_path then
      table.insert(tried_paths, helper_path)
      local f = io.open(helper_path, "r")
      if f then
        f:close()
        local loaded_ok, loaded_helpers = pcall(dofile, helper_path)
        if loaded_ok and type(loaded_helpers) == "table" and loaded_helpers.apply_window_rule then
          user_window_rules_helper = loaded_helpers
          break
        end
      end
    end
  end

  if not user_window_rules_helper then
    error("Failed to load user_window_rules_helper.lua from: " .. table.concat(tried_paths, ", "))
  end
end

local apply_window_rule = user_window_rules_helper.apply_window_rule

-- Example:
-- apply_window_rule({
--   name = "user-float-pavucontrol",
--   match = { class = "pavucontrol" },
--   float = true,
--   center = true,
-- })

-- agenda-meteo (Waybar : heure / date / météo)
for _, r in ipairs({ {"agenda-semaine","700 450"}, {"agenda-khal","1000 650"},
                     {"agenda-nouveau","750 200"}, {"meteo-wttr","1150 650"} }) do
  apply_window_rule({ name = "agenda-meteo-" .. r[1], match = { class = "^(" .. r[1] .. ")$" },
                      float = true, center = true, size = r[2] })
end
apply_window_rule({ name = "agenda-meteo-gsimplecal", match = { class = "^([Gg]simplecal)$" },
                    float = true, move = "43% 5%" })

-- agenda-gui (fenêtres GTK agenda / météo)
apply_window_rule({ name = "agenda-gui-mini", match = { class = "^(agenda-mini)$" }, float = true, size = "320 340", move = "43% 5%" })
apply_window_rule({ name = "agenda-gui-grand", match = { class = "^(agenda-grand)$", title = "^(Agenda)$" }, float = true, center = true, size = "1100 720" })
apply_window_rule({ name = "agenda-gui-ajout", match = { class = "^(agenda-ajout)$" }, float = true, center = true, size = "540 400" })
apply_window_rule({ name = "candidatures", match = { class = "^(candidatures)$" }, float = true, center = true, size = "1000 700" })
apply_window_rule({ name = "pitch", match = { class = "^(pitch)$" }, float = true, center = true, size = "900 640" })
apply_window_rule({ name = "intros-sica", match = { class = "^(intros-sica)$" }, float = true, center = true, size = "1280 860" })
apply_window_rule({ name = "intros-progression", match = { class = "^(intros-progression)$" }, float = true, center = true, size = "560 220" })
apply_window_rule({ name = "batteries", match = { class = "^(batteries)$" }, float = true, center = true, size = "900 560" })
apply_window_rule({ name = "certificats", match = { class = "^(certificats)$" }, float = true, center = true, size = "980 760" })
apply_window_rule({ name = "lettre", match = { class = "^(lettre)$" }, float = true, center = true, size = "980 760" })
apply_window_rule({ name = "resume-jour", match = { class = "^(resume-jour)$" }, float = true, center = true, size = "920 820" })
-- 🫧 fenêtres de la bulle deb (Bubbles) : bordure orange « zone de test » + tag bulle
-- (pcall : si cette version de Hyprland refuse une option, le reste de la config se charge quand même)
pcall(apply_window_rule, { name = "bulle-deb", match = { class = "^(org\\.chromium\\.guest_os\\..*)$" },
  border_color = "rgb(ff9f1c) rgb(8a5a1a)", border_size = 3, tag = "+bulle" })
apply_window_rule({ name = "ia-locale", match = { class = "^(ia-locale)$" }, float = true, center = true, size = "680 620" })
apply_window_rule({ name = "atelier-code", match = { class = "^(atelier-code)$" }, float = true, center = true, size = "1200 820" })
apply_window_rule({ name = "arc-academy", match = { class = "^(arct)$" }, float = true, center = true, size = "1000 640" })
apply_window_rule({ name = "gameshell", match = { class = "^(gameshell)$" }, float = true, center = true, size = "1000 640" })
apply_window_rule({ name = "atelier-reseau", match = { class = "^(atelier-reseau)$" }, float = true, center = true, size = "1040 740" })
apply_window_rule({ name = "telecharger-sica", match = { class = "^(telecharger-sica)$" }, float = true, center = true, size = "880 780" })   -- ⬇️ Télécharger
apply_window_rule({ name = "ia-sica", match = { class = "^(ia-sica)$" }, float = true, center = true, size = "1040 700" })   -- 🤖 IA locale (Super+Alt+I)
apply_window_rule({ name = "traduire-sica", match = { class = "^(traduire-sica)$" }, float = true, center = true, size = "1000 720" })   -- 🌐 Traduire (Super+Ctrl+T)
apply_window_rule({ name = "recherche-sica", match = { class = "^(recherche-sica)$" }, float = true, center = true, size = "940 640" })   -- 🔎 Recherche (Super+S)
apply_window_rule({ name = "espaces-sica", match = { class = "^(espaces-sica)$" }, float = true, center = true, size = "980 660" })   -- 🗂️ Espaces spéciaux (Super+Shift+Z)
apply_window_rule({ name = "notes-sica", match = { class = "^(notes-sica)$" }, float = true, center = true, size = "1000 680" })   -- 📝 Notes (Super+O)
apply_window_rule({ name = "aide-sica", match = { class = "^(aide-sica)$" }, float = true, center = true, size = "1040 720" })   -- ❓ Aide-mémoire (Super+H)
apply_window_rule({ name = "epingle-sica", match = { class = "^(epingle-sica)$" }, float = true, center = true, size = "980 660" })   -- 📌 Tâche épinglée (Super+Alt+P)
apply_window_rule({ name = "apprendre-sica", match = { class = "^(apprendre-sica)$" }, float = true, center = true, size = "1100 720" })   -- 🎓 Apprendre (Super+Alt+G, 13/12)
apply_window_rule({ name = "detourer-sica", match = { class = "^(detourer-sica)$" }, float = true, center = true, size = "1080 720" })   -- ✂️ Détourer au clic
apply_window_rule({ name = "bureau-sica", match = { class = "^(bureau-sica)$" }, float = true, center = true, size = "1040 640" })   -- 🏠 Bureau (Super+Z)
apply_window_rule({ name = "atelier-revisions", match = { class = "^(atelier-revisions)$" }, float = true, center = true, size = "1100 760" })
apply_window_rule({ name = "atelier-progres", match = { class = "^(atelier-progres)$" }, float = true, center = true, size = "980 820" })
apply_window_rule({ name = "atelier-crypto", match = { class = "^(atelier-crypto)$" }, float = true, center = true, size = "1100 760" })
apply_window_rule({ name = "atelier-web", match = { class = "^(atelier-web)$" }, float = true, center = true, size = "1120 780" })
apply_window_rule({ name = "atelier-logs", match = { class = "^(atelier-logs)$" }, float = true, center = true, size = "1160 780" })
apply_window_rule({ name = "atelier-ctf", match = { class = "^(atelier-ctf)$" }, float = true, center = true, size = "1100 780" })
apply_window_rule({ name = "atelier-defi", match = { class = "^(atelier-defi)$" }, float = true, center = true, size = "840 900" })
apply_window_rule({ name = "atelier-entretien", match = { class = "^(atelier-entretien)$" }, float = true, center = true, size = "1120 800" })
apply_window_rule({ name = "modeles-ia", match = { class = "^(modeles-ia)$" }, float = true, center = true, size = "900 420" })
-- 🌫️ zones floues en direct (Flou.sh) : flottantes, épinglées, sans bordure ni ombre
pcall(apply_window_rule, { name = "flou-zone", match = { class = "^(flou-zone)$" }, float = true, pin = true, no_initial_focus = true,
  border_size = 0, no_shadow = true, no_anim = true })
apply_window_rule({ name = "carnet-calcul", match = { class = "^(carnet-calcul)$" }, float = true, center = true, size = "900 620" })
apply_window_rule({ name = "note-rapide", match = { class = "^(note-rapide)$" }, float = true, center = true, size = "640 230" })
apply_window_rule({ name = "guide", match = { class = "^(guide)$" }, float = true, center = true, size = "1000 680" })
apply_window_rule({ name = "bloc-notes", match = { class = "^(bloc-notes)$" }, float = true, center = true, size = "920 600" })
apply_window_rule({ name = "page-sante", match = { class = "^(sante)$" }, float = true, center = true, size = "1040 720" })
pcall(apply_window_rule, { name = "ffprogress", match = { class = "^(ffprogress)$" }, float = true, center = true, size = "480 340" })   -- fenêtre de progression ffmpeg
pcall(apply_window_rule, { name = "ffinfos", match = { class = "^(ffinfos)$" }, float = true, center = true, size = "680 720" })   -- page « Infos d'une vidéo »
apply_window_rule({ name = "agenda-gui-meteo", match = { class = "^(meteo-carte)$" }, float = true, center = true, size = "720 340" })

-- superprod-verre (Super Productivity transparent + flou)
apply_window_rule({ name = "superprod-verre", match = { class = "^(.*[Ss]uper.?[Pp]roductivity.*)$" }, opacity = "0.90 0.82" })

-- thunderbird-verre (Thunderbird : transparent + flou)
apply_window_rule({ name = "thunderbird-verre", match = { class = "^(.*[Tt]hunderbird.*)$" }, opacity = "0.92 0.85" })

-- 🍎 Bad Apple : la vidéo en caractères (BadApple.py) dans une grande fenêtre Kitty, l'écran ne se met pas en veille
pcall(apply_window_rule, { name = "badapple", match = { class = "^(badapple)$" }, float = true, center = true,
  size = "(monitor_w*0.92) (monitor_h*0.9)", idle_inhibit = "focus" })

-- 🖥️ Clishe : fenêtre Kitty flottante pour parler à ton terminal en langage normal (Clishe.sh)
pcall(apply_window_rule, { name = "clishe", match = { class = "^(clishe)$" }, float = true, center = true, size = "1000 640" })

pcall(apply_window_rule, { name = "btop-centre", match = { class = "^(btop-centre)$" }, float = true, center = true, size = "1000 640" })

-- 📊 Cava en petite fenêtre (CavaMini.sh) : flottante, épinglée, en bas à droite, comme la mini fenêtre YouTube
pcall(apply_window_rule, { name = "cava-mini", match = { class = "^(cava-mini)$" }, float = true, pin = true, no_initial_focus = true,
  size = "640 200", move = "(monitor_w-window_w-20) (monitor_h-window_h-20)" })

-- 🎬 Mes séries (Series.py) : fenêtre flottante au centre
pcall(apply_window_rule, { name = "series", match = { class = "^(series)$" }, float = true, center = true, size = "1140 640", no_anim = true })

-- 🔤 Texte stylé (TexteStyle.py) : fenêtre flottante au centre
pcall(apply_window_rule, { name = "texte-style", match = { class = "^(texte-style)$" }, float = true, center = true, size = "880 700" })

-- 🍩 Filee (menu donut au curseur, geste Ctrl+glisser Wayland) : flottant, collé au curseur, sans bordure/ombre/flou
pcall(apply_window_rule, { name = "filee-donut", match = { title = "^(Filee Donut)$" },
  float = true, move = "cursor -50% -50%", border_size = 0, no_shadow = true, no_blur = true })





-- 12/12 : TOUTES mes fenêtres perso (UserScripts : pages HUD, ateliers, Santé, Notes, terminaux --class…) restent
-- transparentes comme quand elles n'ont pas le focus (même opacité active et inactive), demande de Sica
apply_window_rule({ name = "perso-verre", match = { class = "^(demo-.*|aide-bulle|apprendre-sica|aide-sica|atelier-code|atelier-crypto|atelier-ctf|atelier-defi|atelier-entretien|atelier-logs|atelier-progres|atelier-reseau|atelier-revisions|atelier-web|badapple|batteries|bilan-sante|bureau-sica|candidatures|carnet-calcul|cava-mini|certificats|claude-usage|clishe|cmatrix-win|couleur-applis|detourer-sica|diagnostic|dns-ecole|ecran-temps|epingle|epingle-liste|epingle-sica|equipe|espaces-sica|ffinfos|ffprogress|flou-zone|genpass|guide|horloge|ia-locale|ia-sica|intros-progression|intros-sica|journal-sante|lab-ssh|lettre|maj-kool|meteo-sica|mises-a-jour|modeles-ia|notes-sica|panneau|pitch|raccourci-edit|raccourcis|radio|recherche-sica|remonter-temps|resume-jour|sante|sauvegardes|series|signal|telecharger-sica|texte-style|tiroir|traduire-sica|visite-kitty|yazi-choisir)$" }, opacity = "0.88 0.88" })
