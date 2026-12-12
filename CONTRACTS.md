# CONTRACTS — Arkanoid (Defold)

## 1. Цель
Копия Arkanoid в Defold, **один уровень**. Вся графика рисуется средствами редактора Defold
(примитивы в .atlas/.tilesource или чистые цвета через спрайт-шейдер — внешние PNG не используются).

## 2. Платформа и параметры
- Окно (game.project `[display]`): **width=640, height=960** (портрет), high_dpi=0.
- Масштаб `[render]`/bootstrap: default render script, stretch/fit — по умолчанию (fixed-fit не настраиваем).
- Ввод: game.input_binding — мышь `MOUSE_BUTTON_LEFT` → действие `touch`; клавиши `KEY_LEFT`/`KEY_RIGHT` → `left`/`right`; `KEY_SPACE` → `touch`; `KEY_M` → меню; `KEY_1`/`KEY_2`/`KEY_3` → Off/A/B.
  Привязки `MOUSE_MOVE` в Defold 1.9.8 нет (enum `dmInputDDF.Mouse` её не содержит, `bob build` падает), поэтому чистое движение курсора приходит в `on_input` с `action_id = nil` и заполненными `action.x`/`action.y`. Ракетка обязана обрабатывать этот случай, иначе она двигается только при зажатой кнопке мыши.
- Физика: коллизии — движок Defold physics (`[physics] scale = 0.02`, мир в пикселях; при scale = 1 Box2D ограничивает перемещение 2 px/шаг → не более ~150 px/s, скорость из §7 недостижима). Группы коллизий:
  - `ball` — мяч (динамический, kinematic НЕ использовать)
  - `paddle` — ракетка (kinematic)
  - `wall` — стены и потолок (static)
  - `brick` — кирпичи (static)
  - Маски: ball ↔ paddle|wall|brick; paddle ↔ wall (ограничение по X делается кодом, столкновение ракетка-стена не обязательно).
- Скорость мяча — **константный вектор, который поддерживает код** (мяч динамический, но каждый кадр нормализуем скорость до `BALL_SPEED`), чтобы физика не «съедала» энергию.

## 3. Структура проекта (корень workspace = корень Defold-проекта)
```
/game.project            (контрольная точка проекта: bootstrap collection = /main/main.collection)
/input/game.input_binding
/render/                 (custom render script НЕ нужен — default)
/main/
  main.collection       (bootstrap; содержит GO "main" с main.script)
  main.script           (весь менеджмент состояния игры)
/assets/
  atlas/arkanoid.atlas  (все спрайты, нарисованные в редакторе Defold: заливки/примитивы)
  fonts/                (встроенный шрифт system_font допустим; лучше создать font на его основе)
/game_objects/
  ball.go, paddle.go, brick.go, particle.go, trail.go
/scripts/
  ball.script, paddle.script, brick.script, particle.script, trail.script, screen_shake.script
/settings/
  juice.lua
/level/
  level1.lua            (модуль с описанием раскладки кирпичей уровня 1, см. §5)
/gui/
  hud.gui, hud.gui_script   (счёт, жизни, экраны start/win/lose)
```
Допускается упрощение структуры (всё в /main/), но имена GO, сообщения и API (§4, §5) — обязательны.

## 4. Игровые объекты и сообщения
- `paddle.go`: sprite + collisionobject (kinematic, box). Скрипт `paddle.script` двигает по X за курсором/клавишами, клампит X в [PADDLE_MIN_X, PADDLE_MAX_X].
- `ball.go`: sprite + collisionobject (dynamic, sphere, bullet=true). `ball.script`:
  - до запуска прилеплен к ракетке; запуск выполняет `main.script` через сообщение `launch`;
  - каждый кадр нормализует `go.get("#collisionobject", "linear_velocity")` до скорости `BALL_SPEED`;
  - обрабатывает `collision_response` (wall/paddle/brick), сообщает точке удара в main; в B добавляет след и локальный hitstop 24 мс на paddle/brick;
  - если y < `LOST_Y` — отправляет `ball_lost {ball_id, pos}` и удаляет себя.
- `brick.go`: sprite + collisionobject (static, box). `brick.script` хранит `hp`; по `hit` уменьшает hp. При повреждении HP 2 ставит постоянный серый tint, в A/B добавляет короткий scale-ответ. При 0 — отправляет `brick_destroyed {start_hp, pos, anim, impact, velocity}`, один раз, и удаляет GO.
- Адрес скрипта менеджера игры — **`/main#script`** (id компонента в `main/main.go` — `script`; `#main` не существует). Адрес резолвить в `init`, а не на верхнем уровне модуля: там нет socket, и `msg.url()` даёт пустой путь.
- Стены: 3 GO (лево/право/верх) со static collisionobject в main.collection.
- `main.script` — state machine: `start` → `playing` → `level_clear` → (`win` | `lose`); счёт, комбо, жизни, массив `ball_ids`, подсчёт кирпичей и эффект-директор.
- Комбо: окно 1.5 с; множители x1 / x2 (2–3) / x3 (4–7) / x4 (8+); база 50/100; потеря мяча закрывает цепочку, стена/ракетка — нет. В multiball все мячи пишут в одну цепочку; потеря одного мяча не отнимает жизнь, пока массив не пуст.
- Сообщения: `launch`, `hit`, `brick_destroyed`, `ball_lost`, `paddle_hit`, `wall_hit`, `trail_emit`, `clear_fx`, `game_start`, `level_clear`, `game_win`, `game_over`, `juice_state`, `update_score`, `update_lives`, `update_combo`, `score_popup`, `game_ready`.
- HUD (`hud.gui_script`): счёт, жизни, комбо `CHAIN N xM`, текущий стиль, popup, меню и экраны. Стиль меняется клавишами `1/2/3`, через `M` и сенсорные зоны; выбор сохраняется в `sys.save`.
- `level_clear` длится 0.30 / 0.65 / 0.95 с для Off/A/B; нажатие после 0.35 с завершает паузу досрочно. Последний кирпич не должен дополнительно запускать обычную тряску `destroy`.

## 5. Модуль уровня `level/level1.lua`
```lua
-- возвращает таблицу раскладки; main.script создаёт brick.go через factory или collectionfactory
local M = {}
M.rows = 6          -- число рядов
M.cols = 10         -- число колонок
M.start_pos = {x = 40, y = 560}   -- левый-верхний угол сетки кирпичей (мировые координаты)
M.brick_w = 56
M.brick_h = 24
M.gap = 4
-- hp по рядам (сверху вниз): [1]=hp ряда 1 и т.д.
M.row_hp = {2, 2, 1, 1, 1, 1}
-- цвет по рядам (имя анимации/плейбука в атласе)
M.row_sprite = {"brick_red", "brick_orange", "brick_yellow", "brick_green", "brick_cyan", "brick_blue"}
return M
```
API: `require("level.level1")`.

## 6. Атлас и спрайты (`assets/atlas/arkanoid.atlas`)
Графика создаётся средствами Defold: в редакторе атласа используются встроенные изображения-заливки
(solid color images) / примитивы. Обязательные анимации (однокадровые):
`ball` (16×16), `paddle` (96×16), `brick_red`, `brick_orange`, `brick_yellow`, `brick_green`,
`brick_cyan`, `brick_blue` (каждый 56×24, один solid-цвет). Если редактор не даёт рисовать —
допустимо сгенерировать 1-цветные PNG скриптом (см. задачу про графику) и положить рядом, но
приоритет — нарисовать в Defold.

## 7. Константы (значения по умолчанию, баланс допустимо подправить)
`BALL_SPEED = 420`, `PADDLE_SPEED = 600`, стартовая жизнь = 3, очки: hp1=50, hp2=100.
`COMBO_WINDOW = 1.5`, `CLEAR_TAP_DELAY = 0.35`, `MAX_SHARDS = 56`, `MAX_TRAILS = 28`, `MAX_POPUPS = 3`.
Теоретический максимум с идеальной серией — 15 450; базовый максимум без комбо — 4 000.

## 8. Сборка и запуск
- Движок: **bob.jar** (Defold build tool), версия стабильная 1.9.x; кладётся в `/tools/bob.jar` (не коммитим, см. .gitignore).
- Команда сборки: `java -jar tools/bob.jar --email <x> --password <x> resolve` (если нет зависимостей — не нужно) и
  `java -jar tools/bob.jar build`.
- Запуск headless-теста: `java -jar tools/bob.jar --variant headless build` + запуск бандла dmengine, либо просто `bob build` как проверка компиляции.
- Проверка результата в задачах: `bob build` завершается с кодом 0; скриптовая проверка — запуск парсера Lua (см. задачу окружения) над всеми .script/.lua.

## 9. Стиль кода
- Lua 5.1 (Defold API), отступы — 4 пробела... нет: **2 пробела** (стандарт Defold).
- Имена файлов и id — snake_case; сообщения — строки через `hash("...")` при отправке.
- Все константы модуля — вверху файла, UPPER_SNAKE.
- Никаких внешних библиотек/зависимостей в game.project (сборка должна работать офлайн после resolve).
