-- Три стиля подачи juice. Режим общий для всех скриптов благодаря shared_state.
-- Стиль меняет только визуальную насыщенность; физика и начисление очков общие.
local M = {}

M.SAVE_SLOT = "juice_settings"
M.modes = {
  { id = "off",       label = "OFF",       short = "OFF" },
  { id = "punch",     label = "PUNCH",     short = "A" },
  { id = "overdrive", label = "OVERDRIVE", short = "B" },
}

-- B/Overdrive — основной стиль. Сохранённый выбор имеет приоритет.
M.mode_index = 3

local function valid_index(index)
  return type(index) == "number" and index >= 1 and index <= #M.modes
end

function M.load()
  local data = sys.load(sys.get_save_file("arkanoid", M.SAVE_SLOT)) or {}
  if valid_index(data.mode_index) then
    M.mode_index = data.mode_index
  end
  return M.mode_index
end

function M.save()
  sys.save(sys.get_save_file("arkanoid", M.SAVE_SLOT), { mode_index = M.mode_index })
end

function M.set_mode(index, persist)
  if not valid_index(index) then
    return false
  end
  local changed = M.mode_index ~= index
  M.mode_index = index
  if persist then
    M.save()
  end
  return changed
end

function M.current()
  return M.modes[M.mode_index]
end

function M.mode_id()
  return M.current().id
end

function M.mode_label()
  return M.current().label
end

function M.is_off()
  return M.mode_id() == "off"
end

function M.is_punch()
  return M.mode_id() == "punch"
end

function M.is_overdrive()
  return M.mode_id() == "overdrive"
end

-- 0 — без визуальных эффектов, 1 — сдержанный A, 2 — полный B.
function M.intensity()
  return M.mode_index - 1
end

function M.menu_text()
  local lines = { "JUICE STYLE  (M - close)" }
  for i, mode in ipairs(M.modes) do
    table.insert(lines, i .. "  " .. mode.label .. (i == M.mode_index and "  <" or ""))
  end
  return table.concat(lines, "\n")
end

return M
