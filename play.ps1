# Запуск игры Arkanoid в один шаг: собирает проект при необходимости и запускает движок.
# Двойной клик по PLAY.cmd делает то же самое (или: pwsh -File play.ps1).
#
# Что делает:
#   1. Проверяет Java (нужна 21 для bob 1.9.8).
#   2. Скачивает движок tools/dmengine.exe, если его нет (один раз, 8 МБ).
#   3. Собирает build/default, если его нет или он старше исходников.
#   4. Запускает игру.
#
# Параметры:
#   -Force      пересобрать, даже если build/default свежий
#   -NoRun      только собрать и не запускать

param(
  [switch]$Force,
  [switch]$NoRun
)

$ErrorActionPreference = "Stop"
Set-Location -Path (Split-Path -Parent $MyInvocation.MyCommand.Path)
# Русский текст в консоли: без этого при перенаправлении вывода получаются кракозябры.
try { [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false) } catch { }
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$EngineVersion = "67542769598a1b794877c96f740f3f527f63f491"   # Defold 1.9.8
$EngineUrl = "https://d.defold.com/archive/stable/$EngineVersion/engine/x86_64-win32/dmengine.exe"
$EnginePath = "tools/dmengine.exe"
$BobPath = "tools/bob.jar"
$ProjectData = "build/default/game.projectc"

function Write-Step($text) { Write-Host "==> $text" -ForegroundColor Cyan }
function Write-Fail($text) { Write-Host "ОШИБКА: $text" -ForegroundColor Red; exit 1 }

# --- 1. Java -----------------------------------------------------------------
Write-Step "Проверяю Java"
$java = $null
$candidates = @()
$jdk21 = "C:\Program Files\Eclipse Adoptium\jdk-21.0.13.10002-hotspot\bin\java.exe"
if (Test-Path $jdk21) { $candidates += $jdk21 }
$inPath = Get-Command java -ErrorAction SilentlyContinue
if ($inPath) { $candidates += $inPath.Source }

foreach ($c in $candidates) {
  try {
    # java -version пишет в stderr; в PowerShell 5.1 это ErrorRecord, а при
    # $ErrorActionPreference = "Stop" превращается в исключение. Поэтому читаем через cmd.
    $ver = (& cmd /c "`"$c`" -version 2>&1" | Out-String)
    if ($ver -match 'version "(\d+)\.(\d+)') {
      $major = [int]$Matches[1]
      # старый формат "1.8.0_301": значимая часть — вторая
      if ($major -eq 1) { $major = [int]$Matches[2] }
      if ($major -ge 21) { $java = $c; break }
    }
  } catch { }
}
if (-not $java) {
  Write-Fail "нужна Java 21+. Установи JDK 21 (https://adoptium.net) или проверь PATH."
}
Write-Host "    java: $java"

if (-not (Test-Path $BobPath)) {
  Write-Fail "нет $BobPath — сборщик Defold. Скачай bob.jar 1.9.8, см. tools/README.md."
}

# --- 2. Движок ---------------------------------------------------------------
if (-not (Test-Path $EnginePath)) {
  Write-Step "Скачиваю движок Defold 1.9.8 (один раз, 8 МБ)"
  try {
    Invoke-WebRequest -Uri $EngineUrl -OutFile $EnginePath -UseBasicParsing
  } catch {
    Write-Fail "не удалось скачать движок: $($_.Exception.Message). Скачай вручную:`n  $EngineUrl`n  и положи в $EnginePath"
  }
  Write-Host "    сохранён: $EnginePath"
} else {
  Write-Host "    движок на месте: $EnginePath"
}

# --- 3. Сборка ---------------------------------------------------------------
# Пересобираем, если данных нет или что-то из исходников новее сборки.
$needBuild = $Force -or -not (Test-Path $ProjectData)
if (-not $needBuild) {
  $built = (Get-Item $ProjectData).LastWriteTime
  $sources = Get-ChildItem -Recurse -File -Include *.script,*.lua,*.go,*.collection,*.gui,*.atlas,*.png,*.font,*.ttf,*.project,*.collisionobject,*.sprite,*.gui_script,*.input_binding -Path assets,game_objects,gui,input,level,main,scripts,game.project -ErrorAction SilentlyContinue
  $newer = $sources | Where-Object { $_.LastWriteTime -gt $built } | Select-Object -First 1
  if ($newer) {
    Write-Host "    исходник новее сборки: $($newer.FullName)"
    $needBuild = $true
  }
}

if ($needBuild) {
  Write-Step "Собираю проект (bob build)"
  # build/ удаляем целиком: bob переиспользует старые .collectionc и правка .go/.collection не видна.
  Remove-Item -Recurse -Force build -ErrorAction SilentlyContinue
  & $java -jar $BobPath build 2>&1 | Out-Null
  if ($LASTEXITCODE -ne 0) { Write-Fail "сборка не удалась (код $LASTEXITCODE). Запусти вручную: java -jar tools/bob.jar build" }
  if (-not (Test-Path $ProjectData)) { Write-Fail "сборка прошла, но нет $ProjectData" }
  Write-Host "    собрано: $ProjectData"
} else {
  Write-Host "    сборка свежая: $ProjectData"
}

if ($NoRun) { Write-Step "Готово (запуск пропущен: -NoRun)"; exit 0 }

# --- 4. Запуск ---------------------------------------------------------------
Write-Step "Запускаю игру"
if (-not $IsWindows -and $PSVersionTable.PSEdition -eq "Core") {
  # на не-Windows управлять процессом так не получится
  Write-Fail "этот скрипт рассчитан на Windows"
}
& $EnginePath $ProjectData
