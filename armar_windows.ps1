# Arma FiruPlayer.exe en Windows.
# Uso: clic derecho > "Ejecutar con PowerShell"  (o: powershell -ExecutionPolicy Bypass -File armar_windows.ps1)
# Necesita Python 3.10+ instalado (python.org, marcando "Add python.exe to PATH").
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force bin | Out-Null

# 1) Entorno de Python
if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt pyinstaller

# 2) libmpv (motor de video)
if (-not (Test-Path bin\libmpv-2.dll)) {
    Write-Host "Bajando libmpv..."
    $rel = Invoke-RestMethod "https://api.github.com/repos/shinchiro/mpv-winbuild-cmake/releases/latest"
    $asset = $rel.assets | Where-Object { $_.name -match '^mpv-dev-x86_64-\d.*\.7z$' } | Select-Object -First 1
    Invoke-WebRequest $asset.browser_download_url -OutFile bin\mpv-dev.7z
    $7z = @("$env:ProgramFiles\7-Zip\7z.exe", "${env:ProgramFiles(x86)}\7-Zip\7z.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($7z) { & $7z e bin\mpv-dev.7z -obin libmpv-2.dll -y | Out-Null }
    else     { tar -xf bin\mpv-dev.7z -C bin libmpv-2.dll }
    Remove-Item bin\mpv-dev.7z
    if (-not (Test-Path bin\libmpv-2.dll)) {
        throw "No pude descomprimir libmpv. Instalá 7-Zip (7-zip.org) y volvé a correr este script."
    }
}

# 3) FFmpeg y ffprobe (para exportar y para leer los videos)
if (-not (Test-Path bin\ffmpeg.exe) -or -not (Test-Path bin\ffprobe.exe)) {
    Write-Host "Bajando FFmpeg..."
    Invoke-WebRequest "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip" -OutFile bin\ffmpeg.zip
    Expand-Archive bin\ffmpeg.zip -DestinationPath bin\ffmpeg_tmp -Force
    Get-ChildItem bin\ffmpeg_tmp -Recurse -Filter ffmpeg.exe | Select-Object -First 1 | Copy-Item -Destination bin\ffmpeg.exe
    Get-ChildItem bin\ffmpeg_tmp -Recurse -Filter ffprobe.exe | Select-Object -First 1 | Copy-Item -Destination bin\ffprobe.exe
    Remove-Item bin\ffmpeg.zip; Remove-Item bin\ffmpeg_tmp -Recurse
}

function Vulkan-Urls {
    # 3.5: el link «latest» de LunarG dejó de andar: se pregunta la última versión y se prueban sus nombres
    $base = "https://sdk.lunarg.com/sdk/download"
    $urls = @()
    try {
        $v = (Invoke-WebRequest "https://vulkan.lunarg.com/sdk/latest/windows.txt" -UseBasicParsing -TimeoutSec 15).Content.Trim()
        if ($v -match '^[0-9]+(\.[0-9]+){2,3}$') {
            $urls += "$base/$v/windows/VulkanRT-X64-$v-Components.zip"
            $urls += "$base/$v/windows/vulkan-runtime-components.zip"
        }
    } catch { Write-Host "  No pude preguntar la versión de Vulkan: $($_.Exception.Message)" }
    $urls += "$base/latest/windows/vulkan-runtime-components.zip"
    try {
        $j = (Invoke-WebRequest "https://vulkan.lunarg.com/sdk/versions/windows.json" -UseBasicParsing -TimeoutSec 15).Content
        $vers = @([regex]::Matches($j, '[0-9]+\.[0-9]+\.[0-9]+(\.[0-9]+)?') | ForEach-Object { $_.Value } | Select-Object -Unique -First 6)
        foreach ($w in $vers) {
            $urls += "$base/$w/windows/vulkan-runtime-components.zip"
            $urls += "$base/$w/windows/VulkanRT-X64-$w-Components.zip"
        }
    } catch { Write-Host "  No pude pedir la lista de versiones de Vulkan: $($_.Exception.Message)" }
    return @($urls | Select-Object -Unique)
}

function Vulkan-Dll([string]$dir) {
    $root = (Get-Item $dir).FullName
    $all = @(Get-ChildItem $dir -Recurse -Filter vulkan-1.dll -ErrorAction SilentlyContinue)
    $d = $all | Where-Object { $_.FullName.Substring($root.Length) -match 'x64|amd64' } | Select-Object -First 1
    if (-not $d) { $d = $all | Where-Object { $_.FullName.Substring($root.Length) -notmatch 'x86|32|arm' } | Select-Object -First 1 }
    return $d
}

# 4) vulkan-1.dll (libmpv la necesita; viene con los drivers de video, pero no siempre está)
$extra = @()
if (-not (Test-Path "$env:WINDIR\System32\vulkan-1.dll") -and -not (Test-Path bin\vulkan-1.dll)) {
    Write-Host "Esta PC no tiene vulkan-1.dll: lo bajo."
    try {
        foreach ($u in (Vulkan-Urls)) {
            try {
                Invoke-WebRequest $u -OutFile bin\vkrt.zip -UseBasicParsing
                Expand-Archive bin\vkrt.zip -DestinationPath bin\vkrt -Force
                $dll = Vulkan-Dll bin\vkrt
                if ($dll) { Copy-Item $dll.FullName -Destination bin\vulkan-1.dll }
            } catch { Write-Host "  $u no anduvo: $($_.Exception.Message)" }
            Remove-Item bin\vkrt.zip -ErrorAction SilentlyContinue; Remove-Item bin\vkrt -Recurse -ErrorAction SilentlyContinue
            if (Test-Path bin\vulkan-1.dll) { break }
        }
        if (-not (Test-Path bin\vulkan-1.dll)) { throw "ninguna dirección anduvo" }
    } catch { Write-Host "No pude bajar vulkan-1.dll; corré arreglar_vulkan.ps1 después." -ForegroundColor Yellow }
}
if (Test-Path bin\vulkan-1.dll) { $extra = @("--add-binary", "bin\vulkan-1.dll;.") }

# 4b) Fecha y hora de compilación (Ayuda → Acerca de)
$build = [System.TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([DateTime]::UtcNow, 'Argentina Standard Time').ToString('yyyy-MM-dd HH:mm')
Set-Content -Encoding UTF8 -Path version_build.py -Value "VERSION = `"3.6 beta`"`nBUILD = `"$build`"`nBUILD_TZ = `"America/Argentina/Buenos_Aires`""

# 5) Empaquetar
.\.venv\Scripts\pyinstaller.exe --noconfirm --windowed --name FiruPlayer --icon icono.ico `
    --add-data "icono.png;." --add-data "icono.ico;." --add-data "perro.png;." --hidden-import textos_en --hidden-import bienvenida --hidden-import diagnostico `
    --add-binary "bin\libmpv-2.dll;." --add-binary "bin\ffmpeg.exe;." --add-binary "bin\ffprobe.exe;." `
    @extra firuplayer.py

# 6) Limpiar: la carpeta "build" es un borrador de PyInstaller (su .exe NO funciona); se borra para no confundir
if (Test-Path dist\FiruPlayer\FiruPlayer.exe) {
    Remove-Item build -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item FiruPlayer.spec -ErrorAction SilentlyContinue
    Write-Host ""
    Write-Host "Listo: dist\FiruPlayer\FiruPlayer.exe" -ForegroundColor Green
    Write-Host "Para llevarlo a otra PC, copiá la carpeta dist\FiruPlayer entera."
    Start-Process explorer.exe (Resolve-Path dist\FiruPlayer)
} else {
    Write-Host "Algo falló al armar el programa; mirá los mensajes de arriba." -ForegroundColor Red
}
Read-Host "Enter para cerrar"
