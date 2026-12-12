# Сборка Arkanoid (Defold)

## Как собрать
Из корня workspace:
```powershell
& "C:\Program Files\Eclipse Adoptium\jdk-21.0.13.10002-hotspot\bin\java.exe" -jar tools/bob.jar build
```
Exit code `0` = успех. Проверка Lua:
```powershell
Get-ChildItem -Recurse -Include *.lua,*.script,*.gui_script | ForEach-Object { python -m luaparser $_.FullName > $null; if ($LASTEXITCODE -ne 0) { echo "FAIL: $($_.FullName)" } }
```

## Окружение
- JDK 21 (Temurin) — обязательна: bob.jar 1.9.8 собран под Java 21.
- bob.jar 1.9.8 лежит в `tools/bob.jar` (в .gitignore, не коммитится).
- `luaparser` 4.2.0 (`pip install luaparser`) — парсер Lua.

## Заметки по сборке (грабли bob 1.9.8)
- `main_collection` в game.project указывается с суффиксом `c`: `/main/main.collectionc`.
- Компоненты .go, встроенные через `embedded_components` с полем `data`, bob 1.9.8 парсит с ошибкой — поэтому collisionobject и sprite вынесены в отдельные файлы.
- При ошибке «Resource ... shbundlec is not created» помогает повторный запуск сборки (транзиентная проблема распаковки движка).
