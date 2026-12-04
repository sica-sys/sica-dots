-- ✏️ Formes (aucun plugin) : cadres, bulles, flèches et lignes dessinés avec des caractères, comme les formes de Word.
--   Espace d c → cadre autour de la ligne (ou de la sélection v / V) : simple, arrondi, double ou gras
--   Espace d m → bulle de dialogue (parole ou pensée) autour du texte
--   Espace d f → flèche à l'endroit du curseur : → ← ↔ (courtes ou longues) et ↑ ↓ (verticales)
--   Espace d l → ligne de séparation        Espace d t → titre dans un grand cadre double
--   Dans les fichiers texte et Markdown : tape -> et ça devient →   => ⇒   <- ←   <-> ↔   (Ctrl+V puis > pour garder « -> » tel quel)
local M = {}

local CADRES = {
  { nom = "simple    ┌─┐", c = { "┌", "─", "┐", "│", "└", "┘" } },
  { nom = "arrondi   ╭─╮", c = { "╭", "─", "╮", "│", "╰", "╯" } },
  { nom = "double    ╔═╗", c = { "╔", "═", "╗", "║", "╚", "╝" } },
  { nom = "gras      ┏━┓", c = { "┏", "━", "┓", "┃", "┗", "┛" } },
}
local W = vim.fn.strdisplaywidth

-- lignes visées : sélection visuelle (lignes entières) ou ligne du curseur
local function plage()
  local m = vim.fn.mode()
  local a, b
  if m == "v" or m == "V" or m == "\22" then a, b = vim.fn.line("v"), vim.fn.line(".")
  else a = vim.fn.line("."); b = a end
  if a > b then a, b = b, a end
  if m == "v" or m == "V" or m == "\22" then vim.api.nvim_feedkeys(vim.api.nvim_replace_termcodes("<Esc>", true, false, true), "nx", false) end
  return a, b
end

local function lire(a, b)
  local l = vim.api.nvim_buf_get_lines(0, a - 1, b, false)
  local ind = math.huge
  for _, x in ipairs(l) do if x:match("%S") then ind = math.min(ind, #x:match("^%s*")) end end
  if ind == math.huge then ind = 0 end
  local txt, w = {}, 0
  for i, x in ipairs(l) do txt[i] = x:sub(ind + 1):gsub("%s+$", ""); w = math.max(w, W(txt[i])) end
  return txt, w, string.rep(" ", ind)
end

local function ecrire(a, b, lignes, ind)
  for i, x in ipairs(lignes) do lignes[i] = ind .. x end
  vim.api.nvim_buf_set_lines(0, a - 1, b, false, lignes)
end

local function cadre(style, a, b)
  local c = style.c
  local txt, w, ind = lire(a, b)
  local out = { c[1] .. string.rep(c[2], w + 2) .. c[3] }
  for _, x in ipairs(txt) do out[#out + 1] = c[4] .. " " .. x .. string.rep(" ", w - W(x)) .. " " .. c[4] end
  out[#out + 1] = c[5] .. string.rep(c[2], w + 2) .. c[6]
  ecrire(a, b, out, ind)
end

local function bulle(parole, a, b)
  local txt, w, ind = lire(a, b)
  local out = { "╭" .. string.rep("─", w + 2) .. "╮" }
  for _, x in ipairs(txt) do out[#out + 1] = "│ " .. x .. string.rep(" ", w - W(x)) .. " │" end
  if parole then
    out[#out + 1] = "╰─┬" .. string.rep("─", w) .. "╯"; out[#out + 1] = "  ╰─▸"
  else
    out[#out + 1] = "╰─" .. string.rep("─", w) .. "─╯"; out[#out + 1] = "  ○"; out[#out + 1] = "   ○"
  end
  ecrire(a, b, out, ind)
end

local function choisir(titre, noms, f)
  vim.ui.select(noms, { prompt = titre }, function(_, i) if i then f(i) end end)
end

function M.cadre()
  local a, b = plage()
  choisir("✏️ Cadre", vim.tbl_map(function(s) return s.nom end, CADRES), function(i) cadre(CADRES[i], a, b) end)
end
function M.bulle()
  local a, b = plage()
  choisir("💬 Bulle", { "parole  (avec une queue)", "pensée  (avec des ronds)" }, function(i) bulle(i == 1, a, b) end)
end
function M.titre()
  local a, b = plage(); cadre(CADRES[3], a, b)
end
function M.ligne()
  vim.api.nvim_buf_set_lines(0, vim.fn.line("."), vim.fn.line("."), false, { string.rep("─", 40) })
end

-- écrit s à la colonne col (largeur d'affichage) de la ligne r (0-indexée), en complétant avec des espaces
local function poser_a(r, col, s)
  local l = vim.api.nvim_buf_get_lines(0, r, r + 1, false)[1]
  if l == nil then vim.api.nvim_buf_set_lines(0, r, r, false, { "" }); l = "" end
  local n = W(l)
  if n < col then l = l .. string.rep(" ", col - n) end
  -- on remplace le caractère à cette colonne
  local chars = vim.fn.split(l, "\\zs")
  local acc, idx = 0, #chars + 1
  for i, ch in ipairs(chars) do if acc >= col then idx = i; break end; acc = acc + W(ch) end
  if idx <= #chars and chars[idx]:match("%S") then return false end     -- il y a déjà du texte ici : on ne l'écrase jamais
  if idx > #chars then chars[#chars + 1] = s else chars[idx] = s end
  vim.api.nvim_buf_set_lines(0, r, r + 1, false, { table.concat(chars) })
  return true
end

function M.fleche()
  local items = {
    { "→  droite  ──▶", "──", "▶", "h" }, { "←  gauche  ◀──", "──", "◀", "hg" }, { "↔  double  ◀──▶", "──", "▶", "hd" },
    { "⇒  droite  ══▶", "══", "▶", "h" }, { "↓  bas  (verticale)", "│", "▼", "v" }, { "↑  haut  (verticale)", "│", "▲", "vh" },
  }
  choisir("➡️ Flèche", vim.tbl_map(function(x) return x[1] end, items), function(i)
    local it = items[i]
    vim.ui.input({ prompt = "Longueur (8) : ", default = "8" }, function(v)
      local n = tonumber(v) or 8
      local r, c = unpack(vim.api.nvim_win_get_cursor(0)); r = r - 1
      local col = W(vim.api.nvim_get_current_line():sub(1, c))
      local motif = it[2]
      if it[4] == "v" or it[4] == "vh" then
        for k = 0, n - 1 do
          local ch = (it[4] == "v" and k == n - 1) and it[3] or ((it[4] == "vh" and k == 0) and it[3] or motif)
          if not poser_a(r + 1 + k, col, ch) then break end
        end
      else
        local corps = string.rep(motif, math.max(1, math.floor(n / W(motif))))
        local s = it[4] == "hg" and (it[3] .. corps) or (it[4] == "hd" and ("◀" .. corps .. "▶") or (corps .. it[3]))
        vim.api.nvim_put({ s }, "c", true, true)
      end
    end)
  end)
end

-- -> devient → dans les fichiers texte
local function fleches_auto(buf)
  local function avant() local c = vim.api.nvim_win_get_cursor(0)[2]; return vim.api.nvim_get_current_line():sub(math.max(1, c - 2), c) end
  local function mapi(lhs, f) vim.keymap.set("i", lhs, f, { buffer = buf, expr = true, desc = "flèches automatiques" }) end
  mapi(">", function()
    local a = avant()
    if a:sub(-3) == "←" then return "<BS><BS><BS>↔" end
    if a:sub(-1) == "-" then return "<BS>→" end
    if a:sub(-1) == "=" then return "<BS>⇒" end
    return ">"
  end)
  mapi("-", function() if avant():sub(-1) == "<" then return "<BS>←" end return "-" end)
end

function M.setup()
  vim.api.nvim_create_autocmd("FileType", { pattern = { "markdown", "text", "gitcommit" }, callback = function(a) fleches_auto(a.buf) end })
  local k = vim.keymap.set
  k({ "n", "x" }, "<leader>dc", M.cadre, { desc = "Cadre (simple, arrondi, double, gras)" })
  k({ "n", "x" }, "<leader>dm", M.bulle, { desc = "Bulle de dialogue" })
  k({ "n", "x" }, "<leader>dt", M.titre, { desc = "Titre dans un cadre double" })
  k("n", "<leader>df", M.fleche, { desc = "Flèche (→ ← ↔ ⇒ ↑ ↓)" })
  k("n", "<leader>dl", M.ligne, { desc = "Ligne de séparation" })
  pcall(function() require("which-key").add({ { "<leader>d", group = "✏️ dessiner (formes)" } }) end)
end

return M
