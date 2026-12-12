-- Раскладка кирпичей уровня 1. main.script создаёт brick.go через factory.
local M = {}
M.rows = 6          -- число рядов
M.cols = 10         -- число колонок
M.start_pos = {x = 22, y = 572}   -- левый-верхний угол сетки кирпичей (мировые координаты; центры кирпичей: x = 22 + 28 + (c-1)*60, y = 572 - 12 - (r-1)*28)
M.brick_w = 56
M.brick_h = 24
M.gap = 4
-- hp по рядам (сверху вниз): [1]=hp ряда 1 и т.д.
M.row_hp = {2, 2, 1, 1, 1, 1}
-- цвет по рядам (имя анимации в атласе)
M.row_sprite = {"brick_red", "brick_orange", "brick_yellow", "brick_green", "brick_cyan", "brick_blue"}
return M
