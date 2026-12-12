# Arkanoid (Defold)

Копия классической игры Arkanoid: один уровень, вся графика сделана средствами Defold
(спрайты-заливки в атласе `/assets/atlas/arkanoid.atlas`, шрифт `/assets/fonts/arkanoid.font`).
Движок — Defold 1.9.8, окно 640×960 (портрет), физика Defold в пикселях.

## Быстрый старт

Двойной клик по **`PLAY.cmd`** — скрипт сам проверит Java 21, скачает движок при первом запуске
и соберёт проект. То же самое из терминала: `pwsh -File play.ps1` (флаги: `-Force` — пересобрать
с нуля, `-NoRun` — только собрать). Краткая инструкция для игрока — в `MANUAL.md`.

## Как играть

| Действие | Управление |
|---|---|
| Двигать ракетку | мышь (достаточно вести курсор по горизонтали, кнопку держать не нужно) или клавиши ← / → |
| Старт игры | SPACE или клик левой кнопкой |
| Запуск мяча с ракетки | SPACE или клик (мяч прилеплен к ракетке до первого нажатия) |
| Рестарт после победы/поражения | SPACE или клик |
| Стиль juice | 1 — Off, 2 — A/Punch, 3 — B/Overdrive; M — меню; верхняя кнопка HUD — меню для мыши/касания |

Правила: мяч отбивается ракеткой, разрушает кирпичи. У верхних двух рядов кирпичей
прочность 2 удара (после первого кирпич заметно темнеет, в A/B коротко сжимается), у остальных — 1.
Очки: 50 за однослойный кирпич, 100 за двухслойный. Разрушения подряд в пределах 1.5 с
увеличивают множитель цепочки: x1 → x2 (2–3) → x3 (4–7) → x4 (8+). Popup и HUD показывают
фактически начисленные очки; формула одинакова во всех стилях. Базовый максимум — 4 000,
теоретический максимум с идеальной серией — 15 450. Жизней — 3: потеря мяча (упал ниже
нижней границы) отнимает жизнь и возвращает мяч на ракетку. Уровень пройден, когда
разрушены все 60 кирпичей; при 0 жизней — поражение. HUD показывает счёт, жизни, комбо,
текущий стиль и центральные экраны старта/победы/поражения.

## Структура проекта

```
game.project              настройки проекта (640×960, bootstrap → /main/main.collectionc)
input/game.input_binding  привязки ввода: touch (SPACE + ЛКМ), left/right (← / →)
main/
  main.collection         стартовая коллекция: main, paddle, две стены, потолок, hud
  main.go                 GO "main": main.script + фабрики мяча, кирпича, осколков и следа
  main.script             состояние (start → playing → level_clear → win/lose), комбо, эффекты
game_objects/             ball.go, paddle.go, brick.go, particle.go, trail.go, стены
                          (+ отдельные .collisionobject и .sprite для каждого)
scripts/                  ball.script, paddle.script, brick.script, particle.script,
                          trail.script, screen_shake.script
settings/juice.lua        три стиля и сохранение выбора Off/A/B
gui/                      hud.go, hud.gui, hud.gui_script (счёт, комбо, меню, экраны)
level/level1.lua          раскладка уровня: 6 рядов × 10 колонок, hp и цвет по рядам
assets/atlas/             arkanoid.atlas + img/*.png (solid-заливки)
assets/fonts/             arial.ttf, arkanoid.font
tools/                    bob.jar (сборщик), dmengine.exe (движок, скачивается play.ps1),
                          README с командами окружения; оба exe в .gitignore
play.ps1, PLAY.cmd        запуск в один шаг: проверка Java, сборка при необходимости, старт
MANUAL.md                 краткая инструкция для игрока (запуск, управление, правила)
CONTRACTS.md              соглашения: интерфейсы скриптов, сообщения, формат уровня, стиль
```

Коллизии: `ball` (dynamic) ↔ `paddle` / `wall` / `brick`; ракетка — kinematic, кирпичи и стены — static.

## Сборка

Нужны JDK 21 и `tools/bob.jar` (уже скачан; bob 1.9.8 требует Java 21). Из корня проекта:

```powershell
& "C:\Program Files\Eclipse Adoptium\jdk-21.0.13.10002-hotspot\bin\java.exe" -jar tools/bob.jar build
```

Успех — код возврата 0 (артефакты в `build/default/`). Если `java` есть в PATH, достаточно
`java -jar tools/bob.jar build`. Подробнее — `tools/README.md`.

Проверка скриптов на синтаксис:

```powershell
python -m luaparser main/main.script scripts/ball.script scripts/paddle.script scripts/brick.script scripts/particle.script scripts/trail.script scripts/screen_shake.script gui/hud.gui_script level/level1.lua settings/juice.lua
```

## Запуск

- **В один шаг (проще всего)**: `PLAY.cmd` (двойной клик) или `pwsh -File play.ps1`.
  Скрипт проверяет Java 21, скачивает `tools/dmengine.exe` при первом запуске, собирает
  `build/default` (если данных нет или исходники новее) и запускает игру. Флаги: `-Force`
  пересобрать с нуля, `-NoRun` только собрать. Настройки путей — в начале `play.ps1`.
- **В редакторе Defold**: File → Open Project → `game.project`, затем Build & Run.
- **Без редактора вручную**: скачать движок той же версии (1.9.8, sha1 `6754276`).
  ```powershell
  # один раз: dmengine для Windows (можно headless-вариант для проверки логов)
  curl.exe -sL -o tools/dmengine.exe https://d.defold.com/archive/stable/67542769598a1b794877c96f740f3f527f63f491/engine/x86_64-win32/dmengine.exe
  & "C:\Program Files\Eclipse Adoptium\jdk-21.0.13.10002-hotspot\bin\java.exe" -jar tools/bob.jar build
  tools\dmengine.exe --config=build/default/game.projectc
  ```
  `--config=build/default/game.projectc` не обязателен (движок сам грузит `build/default`, а этот флаг
  он не разбирает и печатает `WARNING:DLIB: Invalid config option`), так что достаточно `tools\dmengine.exe`.
  Ошибки скриптов печатаются в stderr как `ERROR:SCRIPT: файл:строка: ...`.
  Строки `WARNING:DLIB: Invalid config option` и `SSDP:` — нормальный шум.

> Важно: после правок `.go`/`.collection`/`.collisionobject` удаляй `build/` целиком — bob иначе
> переиспользует старый `*.collectionc`, и правка не попадёт в игру (`play.ps1` делает это сам).

- **Готовый exe-бандл**: `java -jar tools/bob.jar --archive --platform x86_64-win32 --bundle-output build/bundle build bundle`
  → `build/bundle/Arkanoid/Arkanoid.exe`. Внимание: бандл, собранный bob без установленного Defold SDK,
  при запуске завершается с кодом 1 (в него не попадает движок) — для проверки игры используйте
  `dmengine.exe` с `build/default`, как выше.

## Проверено

- `bob build` → exit 0; `python -m luaparser` на всех игровых Lua-файлах → без ошибок.
- Запуск `dmengine 1.9.8` из `build/default`: сцена загружается, в логе нет `ERROR:SCRIPT`.
- В окне проверены старт, Off/A/B, живое переключение, M-меню, сенсорные строки меню,
  сохранение выбора между запусками, след B и его отсутствие в Off.
- Комбо проверено отдельным message-level тестом: 10 кирпичей HP 1 дали 1 450 очков и
  `CHAIN 10 x4`; временный тестовый код удалён.
- Финал проверен на временной раскладке из одного кирпича: `LEVEL CLEAR`, конфетти,
  игнорирование нажатия раньше 0.35 с, ранний переход после 0.35 с и естественная пауза.
  Исходный уровень восстановлен.
- Полный проход 60 кирпичей, multiball и мобильный HTML5 не проверялись.
- Известное ограничение окружения: в бандле bob без Defold SDK нет движка, `Arkanoid.exe` не стартует.

## Сборка уровня

Раскладка задаётся только в `/level/level1.lua`: `rows`, `cols`, `start_pos` (левый-верхний угол
сетки), `brick_w`, `brick_h`, `gap`, `row_hp` (прочность по рядам сверху вниз) и `row_sprite`
(имя анимации из атласа). `main.script` создаёт кирпичи через фабрику и передаёт им свойства
`hp` и `anim`. Новые цвета добавляются в атлас, затем в `row_sprite`.

## Документы

- `CONTRACTS.md` — контракты между модулями: сообщения (`launch`, `hit`, `brick_destroyed`,
  `ball_lost`, `update_combo`, `level_clear`, `juice_state`, `game_start`, `game_win`,
  `game_over`, `update_score`, `update_lives`),
  структура, группы коллизий, константы, стиль кода.
- `tools/README.md` — окружение сборки и проверки.
