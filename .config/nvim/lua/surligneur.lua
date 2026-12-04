-- 🖍️ Surligneur : marquer des passages importants (couleur du texte, fond, ou les deux) avec une petite palette à toi.
--   Espace h h  → choisir le style (menu)        Espace h 1…8 → style direct (voir ta palette)
--   Espace h x  → retirer la marque sous le curseur      Espace h c → tout effacer dans ce fichier
--   Espace h l  → liste des passages marqués (pour réviser)   Espace h p → modifier la palette
-- Marche sur un mot (mode normal) ou sur une sélection (v / V). Les marques sont gardées quand tu fermes le fichier.
local M = {}
local ns = vim.api.nvim_create_namespace("surligneur")
local cfg = vim.fn.stdpath("config") .. "/surligneur-palette.json"
local dossier = vim.fn.stdpath("data") .. "/surligneur"

local DEFAUT = {
  { nom = "important", bg = "#f38ba8", fg = "#1e1e2e", bold = true },
  { nom = "définition", fg = "#89b4fa", bold = true },
  { nom = "exemple", fg = "#a6e3a1", underline = true },
  { nom = "attention", bg = "#3b2a1a", fg = "#fab387" },
  { nom = "à retenir", bg = "#f9e2af", fg = "#1e1e2e" },
  { nom = "question", bg = "#89dceb", fg = "#1e1e2e" },
  { nom = "idée", bg = "#cba6f7", fg = "#1e1e2e" },
  { nom = "erreur", fg = "#f38ba8", bold = true, underline = true },
}
local palette = DEFAUT

local function lire(p)
  local f = io.open(p, "r"); if not f then return nil end
  local s = f:read("*a"); f:close()
  local ok, t = pcall(vim.json.decode, s); return ok and t or nil
end
local function ecrire(p, t)
  vim.fn.mkdir(vim.fn.fnamemodify(p, ":h"), "p")
  local f = io.open(p, "w"); if not f then return end
  f:write(vim.json.encode(t)); f:close()
end
-- nom de groupe de couleur sûr (sans accents ni espaces) ; nom_de retrouve le nom du style depuis le groupe
local nom_de = {}
local function groupe(nom)
  local g = "Surligneur_" .. nom:gsub("[^%w]", function(c) return string.format("x%02X", c:byte()) end)
  nom_de[g] = nom; return g
end

local function appliquer_palette()
  nom_de = {}
  for _, s in ipairs(palette) do
    vim.api.nvim_set_hl(0, groupe(s.nom), { fg = s.fg, bg = s.bg, bold = s.bold, italic = s.italic, underline = s.underline })
  end
end
local function charger_palette()
  local t = lire(cfg)
  if type(t) == "table" and #t > 0 then palette = t
  else
    palette = DEFAUT
    -- on écrit la palette lisible (une ligne par style) pour qu'elle soit facile à modifier
    local lignes = {}
    for _, s in ipairs(DEFAUT) do lignes[#lignes + 1] = "  " .. vim.json.encode(s) end
    vim.fn.mkdir(vim.fn.fnamemodify(cfg, ":h"), "p")
    local f = io.open(cfg, "w"); if f then f:write("[\n" .. table.concat(lignes, ",\n") .. "\n]\n"); f:close() end
  end
  appliquer_palette()
end

local function style_existe(nom) for _, s in ipairs(palette) do if s.nom == nom then return true end end end

-- ── positions ──
local function plage_visuelle()
  local mode = vim.fn.mode()
  local a, b = vim.fn.getpos("v"), vim.fn.getpos(".")
  if a[2] > b[2] or (a[2] == b[2] and a[3] > b[3]) then a, b = b, a end
  local sr, sc, er = a[2] - 1, a[3] - 1, b[2] - 1
  local ligne = vim.api.nvim_buf_get_lines(0, er, er + 1, false)[1] or ""
  local ec = b[3] - 1 + #vim.fn.strcharpart(ligne:sub(b[3]), 0, 1)
  if mode == "V" then sc = 0; ec = #ligne end
  vim.api.nvim_feedkeys(vim.api.nvim_replace_termcodes("<Esc>", true, false, true), "nx", false)
  return sr, sc, er, ec
end
local function plage_mot()
  local r, c = unpack(vim.api.nvim_win_get_cursor(0)); local ligne = vim.api.nvim_get_current_line()
  local _, s, e = unpack(vim.fn.matchstrpos(ligne, [[\k*\%]] .. (c + 1) .. [[c\k\+]]))
  if not s or s < 0 then return nil end
  return r - 1, s, r - 1, e
end

local function poser(buf, sr, sc, er, ec, nom)
  return vim.api.nvim_buf_set_extmark(buf, ns, sr, sc, { end_row = er, end_col = ec, hl_group = groupe(nom), priority = 200, strict = false,
    right_gravity = false, end_right_gravity = true })
end

-- ── sauvegarde / restauration ──
local function fichier_marques(buf)
  local nom = vim.api.nvim_buf_get_name(buf)
  if nom == "" or vim.bo[buf].buftype ~= "" then return nil end
  nom = (vim.uv or vim.loop).fs_realpath(nom) or nom      -- même fichier ouvert par un lien ou un chemin différent = mêmes marques
  return dossier .. "/" .. vim.fn.sha256(nom):sub(1, 16) .. ".json"
end
local function marques(buf)
  local out = {}
  for _, m in ipairs(vim.api.nvim_buf_get_extmarks(buf, ns, 0, -1, { details = true })) do
    local d = m[4]
    if d and d.end_row and nom_de[d.hl_group] then
      local ok, txt = pcall(vim.api.nvim_buf_get_text, buf, m[2], m[3], d.end_row, d.end_col, {})
      if ok then out[#out + 1] = { id = m[1], sr = m[2], sc = m[3], er = d.end_row, ec = d.end_col, style = nom_de[d.hl_group] or "", texte = table.concat(txt, "\n") } end
    end
  end
  return out
end
local function sauver(buf)
  local p = fichier_marques(buf); if not p or not vim.api.nvim_buf_is_loaded(buf) then return end
  local l = marques(buf)
  -- une marque non vide dont le texte se lit vide = tampon en train de se fermer : on garde la bonne sauvegarde
  for _, m in ipairs(l) do if m.texte == "" and (m.sr ~= m.er or m.sc ~= m.ec) then return end end
  if #l == 0 then os.remove(p); return end
  local sortie = {}
  for _, m in ipairs(l) do sortie[#sortie + 1] = { sr = m.sr, sc = m.sc, er = m.er, ec = m.ec, style = m.style, texte = m.texte } end
  ecrire(p, sortie)
end
local function restaurer(buf)
  if vim.b[buf].surligneur_ok then return end
  local p = fichier_marques(buf); if not p then return end
  vim.b[buf].surligneur_ok = true
  local l = lire(p); if type(l) ~= "table" then return end
  local n = vim.api.nvim_buf_line_count(buf)
  for _, m in ipairs(l) do
    local ok, txt = false, nil
    if m.er < n then ok, txt = pcall(vim.api.nvim_buf_get_text, buf, m.sr, m.sc, m.er, m.ec, {}) end
    if ok and table.concat(txt, "\n") == m.texte then poser(buf, m.sr, m.sc, m.er, m.ec, m.style)
    elseif m.texte == "" and ok then                      -- ancienne sauvegarde sans texte : on remet la marque à sa place
      poser(buf, m.sr, m.sc, m.er, m.ec, m.style)
    elseif m.sr == m.er and m.texte ~= "" then             -- le texte a bougé : on le retrouve sur la ligne la plus proche
      local best
      for i, ligne in ipairs(vim.api.nvim_buf_get_lines(buf, 0, -1, false)) do
        local s = ligne:find(m.texte, 1, true)
        if s and (not best or math.abs(i - 1 - m.sr) < math.abs(best[1] - m.sr)) then best = { i - 1, s - 1 } end
      end
      if best then poser(buf, best[1], best[2], best[1], best[2] + #m.texte, m.style) end
    end
  end
end

-- ── actions ──
local function marquer(nom, visuel)
  local sr, sc, er, ec
  if visuel then sr, sc, er, ec = plage_visuelle() else sr, sc, er, ec = plage_mot() end
  if not sr then vim.notify("Mets le curseur sur un mot, ou sélectionne du texte.", vim.log.levels.WARN); return end
  if not style_existe(nom) then vim.notify("Style inconnu : " .. nom, vim.log.levels.WARN); return end
  poser(0, sr, sc, er, ec, nom); sauver(0)
end
local function choisir(visuel)
  local sr, sc, er, ec
  if visuel then sr, sc, er, ec = plage_visuelle() else sr, sc, er, ec = plage_mot() end
  if not sr then vim.notify("Mets le curseur sur un mot, ou sélectionne du texte.", vim.log.levels.WARN); return end
  local noms = {}; for _, s in ipairs(palette) do noms[#noms + 1] = s.nom end
  vim.ui.select(noms, { prompt = "🖍️ Surligner en…", format_item = function(n)
    for i, s in ipairs(palette) do if s.nom == n then return i .. "  " .. n end end return n end },
    function(nom) if nom then poser(0, sr, sc, er, ec, nom); sauver(0) end end)
end
local function retirer()
  local r, c = unpack(vim.api.nvim_win_get_cursor(0)); r = r - 1
  local trouve
  for _, m in ipairs(marques(0)) do
    local apres = (r > m.sr or (r == m.sr and c >= m.sc)); local avant = (r < m.er or (r == m.er and c < m.ec))
    if apres and avant then trouve = m end
  end
  if trouve then vim.api.nvim_buf_del_extmark(0, ns, trouve.id); sauver(0) else vim.notify("Aucune marque ici.") end
end
local function tout_effacer()
  vim.api.nvim_buf_clear_namespace(0, ns, 0, -1); sauver(0); vim.notify("Marques effacées dans ce fichier.")
end
local function lister()
  local items = {}
  for _, m in ipairs(marques(0)) do
    items[#items + 1] = { bufnr = vim.api.nvim_get_current_buf(), lnum = m.sr + 1, col = m.sc + 1, text = "[" .. m.style .. "] " .. m.texte:gsub("\n", " ") }
  end
  table.sort(items, function(a, b) return a.lnum < b.lnum end)
  if #items == 0 then vim.notify("Rien de marqué dans ce fichier."); return end
  vim.fn.setqflist({}, " ", { title = "🖍️ Passages marqués", items = items }); vim.cmd("copen")
end
local function modifier_palette() vim.cmd("edit " .. vim.fn.fnameescape(cfg)) end

function M.setup()
  charger_palette()
  local ag = vim.api.nvim_create_augroup("surligneur", { clear = true })
  vim.api.nvim_create_autocmd("ColorScheme", { group = ag, callback = appliquer_palette })
  vim.api.nvim_create_autocmd({ "BufReadPost", "BufWinEnter" }, { group = ag, callback = function(a) restaurer(a.buf) end })
  vim.api.nvim_create_autocmd({ "BufWritePost", "BufUnload", "BufWinLeave" }, { group = ag, callback = function(a) if vim.b[a.buf].surligneur_ok then sauver(a.buf) end end })
  vim.api.nvim_create_autocmd("VimLeavePre", { group = ag, callback = function()
    for _, b in ipairs(vim.api.nvim_list_bufs()) do if vim.api.nvim_buf_is_loaded(b) and vim.b[b].surligneur_ok then sauver(b) end end
  end })
  vim.api.nvim_create_autocmd("BufWritePost", { group = ag, pattern = cfg, callback = function() charger_palette(); vim.notify("🖍️ Palette rechargée") end })
  local k = vim.keymap.set
  k("n", "<leader>hh", function() choisir(false) end, { desc = "Surligner le mot (choisir le style)" })
  k("x", "<leader>hh", function() choisir(true) end, { desc = "Surligner la sélection (choisir le style)" })
  local function touches()    -- Espace h 1…9 : l'aide affiche le NOM du style (important, définition…), pas juste le numéro
    for i = 1, 9 do
      local nom = palette[i] and palette[i].nom
      local d = nom and ("🖍️ " .. nom) or "(style libre)"
      k("n", "<leader>h" .. i, function() if palette[i] then marquer(palette[i].nom, false) end end, { desc = i .. " · " .. d })
      k("x", "<leader>h" .. i, function() if palette[i] then marquer(palette[i].nom, true) end end, { desc = i .. " · " .. d })
    end
  end
  touches()
  vim.api.nvim_create_autocmd("BufWritePost", { group = ag, pattern = cfg, callback = touches })
  k("n", "<leader>hx", retirer, { desc = "Retirer la marque sous le curseur" })
  k("n", "<leader>hc", tout_effacer, { desc = "Effacer toutes les marques du fichier" })
  k("n", "<leader>hl", lister, { desc = "Liste des passages marqués" })
  k("n", "<leader>hp", modifier_palette, { desc = "Modifier la palette (couleurs, noms)" })
  pcall(function() require("which-key").add({ { "<leader>h", group = "🖍️ surligneur" } }) end)
end

return M
