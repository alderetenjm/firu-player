<# : -- parte de CMD: abre el instalador (PowerShell + ventanas de Windows) con este mismo archivo --
@echo off
set "GP_SELF=%~f0"
set "GP_ARGS=%*"
start "" powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -Command "$s=[IO.File]::ReadAllText($env:GP_SELF,[Text.Encoding]::UTF8); Invoke-Expression $s"
exit /b
#>

# =====================================================================================
#  Instalador de FiruPlayer  (Windows 10 / 11, 64 bits)
#  - Asistente con ventanas: elegir carpeta, acceso directo en el escritorio, "Abrir con".
#  - Si FiruPlayer ya está instalado, lo actualiza en la misma carpeta (o lo repara).
#  - Si está GabyPlayer 1.0 (el nombre anterior), lo reemplaza: aprovecha lo que ya estaba bajado
#    (Python, libmpv, FFmpeg), lo desinstala y FiruPlayer trae solo sus preferencias, loops y recientes.
#  - Baja de internet: Python 3.12 privado, PySide6, python-mpv, libmpv, FFmpeg y,
#    si faltan, vulkan-1.dll y el runtime de Visual C++.
#  - Con /desinstalar: desinstala (lo usa Configuración > Aplicaciones).
# =====================================================================================

$ErrorActionPreference = 'Stop'
$ProgressPreference    = 'SilentlyContinue'

$Version     = '@@VERSION@@'
$Build       = '@@BUILD@@'
$Componentes = '1'      # subir este número si una versión nueva necesita otro FFmpeg / libmpv / librerías
$PyVersion   = '3.12.10'
$UninstKey   = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\FiruPlayer'
$OldKey      = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\GabyPlayer'   # GabyPlayer 1.0
$EditExts    = @('.firuedit', '.gabyedit')
$VideoExts   = @('.mp4','.mov','.m4v','.mkv','.avi','.webm','.mxf','.mpg','.mpeg','.wmv','.flv','.gif','.ogv',
                 '.3gp','.ts','.mts','.m2ts')

# =====================================================================================
#  MOTOR: hace el trabajo. Corre en segundo plano (para que la ventana no se congele)
#  y se comunica con la ventana por $Sync.
# =====================================================================================
$Motor = {

function Iniciar-Variables {
    $script:Dir     = $Sync.Dir
    $script:PyDir   = Join-Path $Sync.Dir 'python'
    $script:BinDir  = Join-Path $Sync.Dir 'bin'
    $script:Tmp     = $Sync.Tmp
    $script:Exe     = Join-Path $script:PyDir 'FiruPlayer.exe'
    $script:Starter = Join-Path $Sync.Dir 'iniciar.pyw'
    $script:Icon    = Join-Path $Sync.Dir 'icono.ico'
    $script:Classes = 'HKCU:\Software\Classes'
    $script:ErrorActionPreference = 'Stop'
    $script:ProgressPreference = 'SilentlyContinue'
    try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch {}
    Add-Type -AssemblyName System.IO.Compression.FileSystem
}

function Log([string]$t)    { $Sync.Log.Enqueue($t) }
function Detalle([string]$t) { $Sync.Detalle = $t }
function Avance([int]$n, [double]$frac) { $Sync.Pct = [int](100 * ($n - 1 + $frac) / $Sync.Total) }
function Paso([int]$n, [string]$t) {
    $Sync.PasoN = $n; $Sync.Paso = $t; $Sync.Detalle = ''
    Avance $n 0
    Log ''; Log "== $t"
}

# Corre un programa externo mandando lo que escribe al registro de detalles.
# (Baja ErrorActionPreference: en Windows PowerShell 5.1, stderr cortaría el script.)
function Nativo([scriptblock]$sb, [switch]$Callado) {
    $viejo = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    try { & $sb 2>&1 | ForEach-Object { if (-not $Callado) { Log ([string]$_) } } }
    finally { $ErrorActionPreference = $viejo }
}

function Bajar-Una([string]$url, [string]$out, [string]$que) {
    Log "Bajando $url"
    $req = [Net.HttpWebRequest]::Create($url)
    $req.UserAgent = 'FiruPlayer-instalador'
    $req.Timeout = 30000
    $req.ReadWriteTimeout = 60000
    $resp = $req.GetResponse()
    $total = $resp.ContentLength
    $hecho = [long]0
    try {
        $in = $resp.GetResponseStream()
        $fs = [IO.File]::Create($out)
        try {
            $buf = New-Object byte[] 262144
            $sw = [Diagnostics.Stopwatch]::StartNew()
            while (($n = $in.Read($buf, 0, $buf.Length)) -gt 0) {
                $fs.Write($buf, 0, $n)
                $hecho += $n
                if ($sw.ElapsedMilliseconds -ge 300) {
                    $sw.Restart()
                    if ($total -gt 0) {
                        Detalle ('Bajando {0}: {1:N0} de {2:N0} MB' -f $que, ($hecho / 1MB), ($total / 1MB))
                        Avance $Sync.PasoN ($hecho / $total)
                    } else {
                        Detalle ('Bajando {0}: {1:N0} MB' -f $que, ($hecho / 1MB))
                    }
                }
            }
        } finally { $fs.Close(); $in.Close() }
    } finally { $resp.Close() }
    if ($total -gt 0 -and $hecho -ne $total) { throw 'La descarga quedó incompleta.' }
    Detalle ''
}

function Vulkan-Urls {
    # 3.5: direcciones del runtime de Vulkan, de la más probable a la menos (la última es el «latest» viejo)
    $base = 'https://sdk.lunarg.com/sdk/download'
    $urls = @()
    try {
        $req = [Net.HttpWebRequest]::Create('https://vulkan.lunarg.com/sdk/latest/windows.txt')
        $req.UserAgent = 'FiruPlayer-instalador'
        $req.Timeout = 15000
        $resp = $req.GetResponse()
        try { $v = (New-Object IO.StreamReader($resp.GetResponseStream())).ReadToEnd().Trim() } finally { $resp.Close() }
        if ($v -match '^[0-9]+(\.[0-9]+){2,3}$') {
            $urls += "$base/$v/windows/VulkanRT-X64-$v-Components.zip"
            $urls += "$base/$v/windows/vulkan-runtime-components.zip"
        } else { Log "Versión de Vulkan rara: $v" }
    } catch { Log "No pude preguntar la versión de Vulkan: $($_.Exception.Message)" }
    $urls += "$base/latest/windows/vulkan-runtime-components.zip"
    try {
        # si la última no trae el zip, las anteriores (así lo resolvía ya la prueba de Windows en GitHub)
        $req = [Net.HttpWebRequest]::Create('https://vulkan.lunarg.com/sdk/versions/windows.json')
        $req.UserAgent = 'FiruPlayer-instalador'
        $req.Timeout = 15000
        $resp = $req.GetResponse()
        try { $j = (New-Object IO.StreamReader($resp.GetResponseStream())).ReadToEnd() } finally { $resp.Close() }
        $vers = @([regex]::Matches($j, '[0-9]+\.[0-9]+\.[0-9]+(\.[0-9]+)?') | ForEach-Object { $_.Value } |
                  Select-Object -Unique -First 6)
        foreach ($w in $vers) {
            $urls += "$base/$w/windows/vulkan-runtime-components.zip"
            $urls += "$base/$w/windows/VulkanRT-X64-$w-Components.zip"
        }
    } catch { Log "No pude pedir la lista de versiones de Vulkan: $($_.Exception.Message)" }
    return @($urls | Select-Object -Unique)
}

function Vulkan-Dll([string]$dir) {
    # el vulkan-1.dll de 64 bits: el de una carpeta x64 o, si no hay, uno que no esté en una de 32 bits
    # (se mira la ruta adentro del zip, no la carpeta temporal: «C:\Users\Carmen» tiene «arm»)
    $root = (Get-Item -LiteralPath $dir).FullName
    $all = @(Get-ChildItem -LiteralPath $dir -Recurse -Filter 'vulkan-1.dll' -ErrorAction SilentlyContinue)
    $d = $all | Where-Object { $_.FullName.Substring($root.Length) -match 'x64|amd64' } | Select-Object -First 1
    if (-not $d) { $d = $all | Where-Object { $_.FullName.Substring($root.Length) -notmatch 'x86|32|arm' } | Select-Object -First 1 }
    return $d
}

function Bajar([string]$url, [string]$out, [string]$que) {
    for ($i = 1; $i -le 3; $i++) {
        try { Bajar-Una $url $out $que; return }
        catch {
            Log "  Intento $i falló: $($_.Exception.Message)"
            if ($i -eq 3) { throw "No pude bajar $que. Revisá la conexión a internet. ($($_.Exception.Message))" }
            Start-Sleep -Seconds (3 * $i)
        }
    }
}

function Descomprimir-Zip([string]$zip, [string]$dest) {
    $z = [IO.Compression.ZipFile]::OpenRead($zip)
    try {
        foreach ($e in $z.Entries) {
            $p = Join-Path $dest $e.FullName
            if ($e.FullName.EndsWith('/')) { New-Item -ItemType Directory -Force $p | Out-Null; continue }
            $d = Split-Path $p -Parent
            if (-not (Test-Path -LiteralPath $d)) { New-Item -ItemType Directory -Force $d | Out-Null }
            [IO.Compression.ZipFileExtensions]::ExtractToFile($e, $p, $true)
        }
    } finally { $z.Dispose() }
}

function Get-7z {
    foreach ($p in @("$env:ProgramFiles\7-Zip\7z.exe", "${env:ProgramFiles(x86)}\7-Zip\7z.exe", (Join-Path $Tmp '7zr.exe'))) {
        if ($p -and (Test-Path -LiteralPath $p)) { return $p }
    }
    Bajar 'https://www.7-zip.org/a/7zr.exe' (Join-Path $Tmp '7zr.exe') '7-Zip'
    return (Join-Path $Tmp '7zr.exe')
}

# Crear una clave sólo si no existe (New-Item -Force pisaría una clave existente con todo lo que tiene)
function Clave([string]$key) {
    if (-not (Test-Path -LiteralPath $key)) { New-Item -Path $key -Force | Out-Null }
}
function Set-RegDefault([string]$key, [string]$value) {
    Clave $key
    Set-ItemProperty -LiteralPath $key -Name '(default)' -Value $value
}

function Notificar-Explorador {
    try {
        if (-not ('GPShell' -as [type])) {
            Add-Type -TypeDefinition 'public static class GPShell { [System.Runtime.InteropServices.DllImport("shell32.dll")] public static extern void SHChangeNotify(int e, int f, System.IntPtr a, System.IntPtr b); }'
        }
        [GPShell]::SHChangeNotify(0x08000000, 0, [IntPtr]::Zero, [IntPtr]::Zero)
    } catch {}
}

function Accesos {
    $sh = New-Object -ComObject WScript.Shell
    $inicio     = Join-Path ([Environment]::GetFolderPath('Programs')) 'FiruPlayer.lnk'
    $escritorio = Join-Path ([Environment]::GetFolderPath('Desktop'))  'FiruPlayer.lnk'
    # 3.4 (10/12): el nombre pasó a «FiruPlayer»; se borran los accesos viejos «Firu Player.lnk» para que no queden dos
    foreach ($viejo in @((Join-Path ([Environment]::GetFolderPath('Programs')) 'Firu Player.lnk'),
                         (Join-Path ([Environment]::GetFolderPath('Desktop'))  'Firu Player.lnk'))) {
        Remove-Item -LiteralPath $viejo -Force -ErrorAction SilentlyContinue
    }
    $lista = @($inicio)
    if ($Sync.Escritorio) { $lista += $escritorio } else { Remove-Item -LiteralPath $escritorio -Force -ErrorAction SilentlyContinue }
    foreach ($lnk in $lista) {
        $s = $sh.CreateShortcut($lnk)
        $s.TargetPath = $Exe
        $s.Arguments = "`"$Starter`""
        $s.WorkingDirectory = $Dir
        $s.IconLocation = "$Icon,0"
        $s.Description = 'FiruPlayer - reproductor y editor de video'
        $s.Save()
    }
}

function Asociaciones {
    $open = "`"$Exe`" `"$Starter`" `"%1`""
    Set-RegDefault "$Classes\FiruPlayer.Video" 'Video (FiruPlayer)'
    Set-RegDefault "$Classes\FiruPlayer.Video\DefaultIcon" "`"$Icon`",0"
    Set-RegDefault "$Classes\FiruPlayer.Video\shell\open\command" $open
    Set-RegDefault "$Classes\FiruPlayer.Edicion" 'Edición de FiruPlayer'
    Set-RegDefault "$Classes\FiruPlayer.Edicion\DefaultIcon" "`"$Icon`",0"
    Set-RegDefault "$Classes\FiruPlayer.Edicion\shell\open\command" $open
    foreach ($x in $Sync.EditExts) { Set-RegDefault "$Classes\$x" 'FiruPlayer.Edicion' }

    $appKey = "$Classes\Applications\FiruPlayer.exe"
    Clave $appKey
    Set-ItemProperty -LiteralPath $appKey -Name 'FriendlyAppName' -Value 'FiruPlayer'
    Set-RegDefault "$appKey\DefaultIcon" "`"$Icon`",0"
    Set-RegDefault "$appKey\shell\open\command" $open
    Clave "$appKey\SupportedTypes"

    $cap = 'HKCU:\Software\FiruPlayer\Capabilities'
    Clave "$cap\FileAssociations"
    Set-ItemProperty -LiteralPath $cap -Name 'ApplicationName' -Value 'FiruPlayer'
    Set-ItemProperty -LiteralPath $cap -Name 'ApplicationDescription' -Value 'Reproductor y editor de video'
    foreach ($x in $Sync.EditExts) { Set-ItemProperty -LiteralPath "$cap\FileAssociations" -Name $x -Value 'FiruPlayer.Edicion' }
    foreach ($e in $Sync.VideoExts) {
        if ($Sync.AbrirCon) {
            Clave "$Classes\$e\OpenWithProgids"
            New-ItemProperty -LiteralPath "$Classes\$e\OpenWithProgids" -Name 'FiruPlayer.Video' -Value '' -PropertyType String -Force | Out-Null
            New-ItemProperty -LiteralPath "$appKey\SupportedTypes" -Name $e -Value '' -PropertyType String -Force | Out-Null
            Set-ItemProperty -LiteralPath "$cap\FileAssociations" -Name $e -Value 'FiruPlayer.Video'
        } else {
            Remove-ItemProperty -LiteralPath "$Classes\$e\OpenWithProgids" -Name 'FiruPlayer.Video' -ErrorAction SilentlyContinue
            Remove-ItemProperty -LiteralPath "$appKey\SupportedTypes" -Name $e -ErrorAction SilentlyContinue
            Remove-ItemProperty -LiteralPath "$cap\FileAssociations" -Name $e -ErrorAction SilentlyContinue
        }
    }
    Clave 'HKCU:\Software\RegisteredApplications'
    Set-ItemProperty -LiteralPath 'HKCU:\Software\RegisteredApplications' -Name 'FiruPlayer' -Value 'Software\FiruPlayer\Capabilities'
}

function Registrar-Desinstalador {
    Clave $Sync.UninstKey
    $k = $Sync.UninstKey
    $size = [int]((Get-ChildItem -LiteralPath $Dir -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum / 1KB)
    $props = @{
        DisplayName = 'FiruPlayer'; DisplayVersion = $Sync.Version; Publisher = 'FiruPlayer'; Compilacion = $Sync.Build
        DisplayIcon = "`"$Icon`""; InstallLocation = $Dir
        # <solo-cmd>
        UninstallString = "cmd.exe /c `"`"$Dir\instalador.cmd`" /desinstalar`""
        # </solo-cmd>
        # <solo-ps1>
        UninstallString = "powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -WindowStyle Hidden -File `"$Dir\instalador.ps1`" /desinstalar"
        # </solo-ps1>
        Escritorio = [string][int][bool]$Sync.Escritorio; AbrirCon = [string][int][bool]$Sync.AbrirCon
    }
    foreach ($p in $props.Keys) { Set-ItemProperty -LiteralPath $k -Name $p -Value $props[$p] }
    # <solo-ps1>
    # recién ahora (ya registrado el desinstalador nuevo) se borra el instalador.cmd de versiones viejas: si la
    # instalación fallaba antes, Configuración > Aplicaciones quedaba apuntando a un archivo que no existe
    Remove-Item -LiteralPath (Join-Path $Dir 'instalador.cmd') -Force -ErrorAction SilentlyContinue
    # </solo-ps1>
    foreach ($p in 'NoModify', 'NoRepair') { New-ItemProperty -LiteralPath $k -Name $p -Value 1 -PropertyType DWord -Force | Out-Null }
    New-ItemProperty -LiteralPath $k -Name 'EstimatedSize' -Value $size -PropertyType DWord -Force | Out-Null
}

# Reemplazar GabyPlayer 1.0 (el nombre anterior): se reusa lo ya bajado y se quita lo viejo de Windows.
# Las preferencias quedan donde estaban: FiruPlayer las copia solo la primera vez que abre.
function Quitar-GabyPlayer {
    $old = $Sync.OldDir
    if (-not $old -or -not (Test-Path -LiteralPath $old)) { return }
    Log "Reemplazando GabyPlayer 1.0 ($old)"
    foreach ($n in 'python', 'bin') {
        $src = Join-Path $old $n; $dst = Join-Path $Dir $n
        if ((Test-Path -LiteralPath $src) -and -not (Test-Path -Path (Join-Path $dst '*'))) {
            Detalle "Aprovechando lo que ya estaba bajado ($n)"
            Remove-Item -LiteralPath $dst -Recurse -Force -ErrorAction SilentlyContinue
            if ([IO.Path]::GetPathRoot($src) -eq [IO.Path]::GetPathRoot($dst)) { Move-Item -LiteralPath $src -Destination $dst -Force }
            else { Copy-Item -LiteralPath $src -Destination $dst -Recurse -Force }
            Log "  $($n): reusado"
        }
    }
    Remove-Item -LiteralPath (Join-Path $PyDir 'GabyPlayer.exe') -Force -ErrorAction SilentlyContinue
    foreach ($lnk in @((Join-Path ([Environment]::GetFolderPath('Programs')) 'GabyPlayer.lnk'),
                       (Join-Path ([Environment]::GetFolderPath('Desktop'))  'GabyPlayer.lnk'))) {
        Remove-Item -LiteralPath $lnk -Force -ErrorAction SilentlyContinue
    }
    foreach ($e in $Sync.VideoExts) {
        Remove-ItemProperty -LiteralPath "$Classes\$e\OpenWithProgids" -Name 'GabyPlayer.Video' -ErrorAction SilentlyContinue
    }
    foreach ($k in @("$Classes\GabyPlayer.Video", "$Classes\GabyPlayer.Edicion", "$Classes\Applications\GabyPlayer.exe",
                     'HKCU:\Software\GabyPlayer', $Sync.OldKey)) {
        Remove-Item -LiteralPath $k -Recurse -Force -ErrorAction SilentlyContinue
    }
    Remove-ItemProperty -LiteralPath 'HKCU:\Software\RegisteredApplications' -Name 'GabyPlayer' -ErrorAction SilentlyContinue
    # Sólo lo que había puesto el instalador de GabyPlayer (nunca la carpeta entera a ciegas)
    foreach ($n in @('python', 'bin', '__pycache__', 'componentes.txt', 'instalador.cmd', 'instalador.ps1',
                     'instalador-app.zip', 'iniciar.pyw', 'gabyplayer.py',
                     'edicion.py', 'formatos.py', 'miniaturas.py', 'whatsapp.py', 'tema.py', 'iconos.py', 'icono.ico',
                     'icono.png', 'LEEME.md', 'requirements.txt')) {
        Remove-Item -LiteralPath (Join-Path $old $n) -Recurse -Force -ErrorAction SilentlyContinue
    }
    if (@(Get-ChildItem -LiteralPath $old -Force -ErrorAction SilentlyContinue).Count -eq 0) {
        Remove-Item -LiteralPath $old -Force -ErrorAction SilentlyContinue
    }
    Log 'GabyPlayer 1.0 quitado (tus preferencias pasan a FiruPlayer la primera vez que lo abras).'
    $Sync.OldDir = $null
}

function Instalar-Pasos {
    New-Item -ItemType Directory -Force $Dir, $BinDir | Out-Null
    $forzar = $false
    $compFile = Join-Path $Dir 'componentes.txt'
    if ((Test-Path -LiteralPath $compFile) -and ([IO.File]::ReadAllText($compFile).Trim() -ne $Sync.Componentes)) {
        Log 'Esta versión necesita componentes nuevos: se bajan de nuevo.'
        Remove-Item -Path (Join-Path $BinDir '*') -Force -ErrorAction SilentlyContinue
        $forzar = $true
    }

    # 1) Archivos del programa (venían adentro del instalador)
    Paso 1 'Copiando los archivos de FiruPlayer'
    Quitar-GabyPlayer
    Copy-Item -Path (Join-Path $Sync.AppSrc '*') -Destination $Dir -Recurse -Force
    # <solo-cmd>
    $copia = Join-Path $Dir 'instalador.cmd'
    if ([IO.Path]::GetFullPath($Sync.Self) -ne [IO.Path]::GetFullPath($copia)) {
        Copy-Item -LiteralPath $Sync.Self -Destination $copia -Force
    }
    # </solo-cmd>
    # <solo-ps1>
    # el desinstalador es este mismo script con su zip, guardados en la carpeta del programa
    $copia = Join-Path $Dir 'instalador.ps1'
    if ([IO.Path]::GetFullPath($Sync.Self) -ne [IO.Path]::GetFullPath($copia)) {
        Copy-Item -LiteralPath $Sync.Self -Destination $copia -Force
    }
    $copiaZip = Join-Path $Dir 'instalador-app.zip'
    if ([IO.Path]::GetFullPath($Sync.SelfZip) -ne [IO.Path]::GetFullPath($copiaZip)) {
        Copy-Item -LiteralPath $Sync.SelfZip -Destination $copiaZip -Force
    }
    # </solo-ps1>
    Remove-Item -LiteralPath (Join-Path $Dir '__pycache__') -Recurse -Force -ErrorAction SilentlyContinue

    # 2) Python privado (versión "embeddable": una carpeta, no se registra en Windows ni toca otro Python)
    Paso 2 "Preparando Python $($Sync.PyVersion)"
    if (-not (Test-Path -LiteralPath (Join-Path $PyDir 'python.exe'))) {
        $pz = Join-Path $Tmp 'python.zip'
        Bajar "https://www.python.org/ftp/python/$($Sync.PyVersion)/python-$($Sync.PyVersion)-embed-amd64.zip" $pz 'Python'
        Descomprimir-Zip $pz $PyDir
    } else { Log 'Ya estaba.' }
    # El ._pth define qué carpetas ve Python: la librería estándar, la carpeta del programa y site-packages
    $pth = Get-ChildItem -LiteralPath $PyDir -Filter 'python3*._pth' | Select-Object -First 1
    $stdzip = (Get-ChildItem -LiteralPath $PyDir -Filter 'python3*.zip' | Select-Object -First 1).Name
    [IO.File]::WriteAllText($pth.FullName, "$stdzip`r`n.`r`n..`r`nimport site`r`n")
    $py = Join-Path $PyDir 'python.exe'
    # Ejecutable con nombre propio (pythonw.exe renombrado: así aparece "FiruPlayer" en Windows)
    Copy-Item -LiteralPath (Join-Path $PyDir 'pythonw.exe') -Destination $Exe -Force

    # 3) Librerías de Python
    Paso 3 'Instalando las librerías (PySide6, python-mpv)'
    Nativo -Callado { & $py -c "import PySide6.QtOpenGLWidgets, PySide6.QtSvg, importlib.util as u; assert u.find_spec('mpv')" }
    if ($forzar -or $LASTEXITCODE -ne 0) {
        Nativo -Callado { & $py -m pip --version }
        if ($LASTEXITCODE -ne 0) {
            $gp = Join-Path $Tmp 'get-pip.py'
            Bajar 'https://bootstrap.pypa.io/get-pip.py' $gp 'pip'
            Detalle 'Instalando pip…'
            Nativo { & $py $gp --no-warn-script-location --progress-bar off }
            if ($LASTEXITCODE -ne 0) { throw 'No pude instalar pip.' }
        }
        Detalle 'Bajando e instalando PySide6 (unos 80 MB, puede tardar unos minutos)…'
        Avance 3 0.3
        Nativo { & $py -m pip install --upgrade --no-warn-script-location --disable-pip-version-check --progress-bar off `
                     'PySide6-Essentials>=6.6' 'python-mpv>=1.0.6' }
        if ($LASTEXITCODE -ne 0) { throw 'No pude instalar PySide6 / python-mpv. Revisá la conexión a internet.' }
    } else { Log 'Ya estaban.' }

    # 4) libmpv (motor de video)
    Paso 4 'Motor de video (libmpv)'
    if (-not (Test-Path -LiteralPath (Join-Path $BinDir 'libmpv-2.dll'))) {
        $rel = Invoke-RestMethod 'https://api.github.com/repos/shinchiro/mpv-winbuild-cmake/releases/latest' `
                                 -UseBasicParsing -Headers @{ 'User-Agent' = 'FiruPlayer-instalador' }
        $asset = $rel.assets | Where-Object { $_.name -match '^mpv-dev-x86_64-\d.*\.7z$' } | Select-Object -First 1
        if (-not $asset) { throw 'No encontré libmpv en GitHub (shinchiro/mpv-winbuild-cmake).' }
        $f = Join-Path $Tmp 'mpv-dev.7z'
        Bajar $asset.browser_download_url $f 'el motor de video'
        $7z = Get-7z
        Detalle 'Descomprimiendo…'
        Nativo -Callado { & $7z e $f "-o$BinDir" 'libmpv-2.dll' -y }
        if (-not (Test-Path -LiteralPath (Join-Path $BinDir 'libmpv-2.dll'))) { throw 'No pude descomprimir libmpv.' }
    } else { Log 'Ya estaba.' }

    # 5) FFmpeg + ffprobe (exportar, miniaturas, leer los videos)
    Paso 5 'FFmpeg (exportar y leer videos)'
    $ff = Join-Path $BinDir 'ffmpeg.exe'; $fp = Join-Path $BinDir 'ffprobe.exe'
    if (-not (Test-Path -LiteralPath $ff) -or -not (Test-Path -LiteralPath $fp)) {
        $hecho = $false
        try {   # versión "full" de gyan.dev: trae casi todos los códecs de "Más formatos…"
            $f = Join-Path $Tmp 'ffmpeg.7z'
            Bajar 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-full.7z' $f 'FFmpeg'
            $7z = Get-7z
            Detalle 'Descomprimiendo…'
            Nativo -Callado { & $7z e $f "-o$BinDir" 'ffmpeg.exe' 'ffprobe.exe' -r -y }
            $hecho = (Test-Path -LiteralPath $ff) -and (Test-Path -LiteralPath $fp)
        } catch { Log "gyan.dev no funcionó: $($_.Exception.Message)" }
        if (-not $hecho) {   # plan B: compilación de BtbN en GitHub
            $f = Join-Path $Tmp 'ffmpeg.zip'
            Bajar 'https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip' $f 'FFmpeg'
            $x = Join-Path $Tmp 'ffmpeg'
            Detalle 'Descomprimiendo…'
            Descomprimir-Zip $f $x
            foreach ($n in 'ffmpeg.exe', 'ffprobe.exe') {
                Get-ChildItem -LiteralPath $x -Recurse -Filter $n | Select-Object -First 1 |
                    Copy-Item -Destination (Join-Path $BinDir $n) -Force
            }
        }
        if (-not (Test-Path -LiteralPath $ff) -or -not (Test-Path -LiteralPath $fp)) { throw 'No pude instalar FFmpeg.' }
    } else { Log 'Ya estaba.' }

    # 6) vulkan-1.dll (viene con los drivers de video, pero no siempre está) y runtime de Visual C++
    Paso 6 'Revisando Vulkan y Visual C++'
    if (-not (Test-Path "$env:WINDIR\System32\vulkan-1.dll") -and -not (Test-Path -LiteralPath (Join-Path $BinDir 'vulkan-1.dll'))) {
        # 3.5: el link «latest» de LunarG dejó de andar: se pregunta la última versión y se prueban sus nombres
        foreach ($u in (Vulkan-Urls)) {
            try {
                $f = Join-Path $Tmp 'vkrt.zip'
                Bajar-Una $u $f 'Vulkan'
                $x = Join-Path $Tmp 'vkrt'
                if (Test-Path -LiteralPath $x) { Remove-Item -LiteralPath $x -Recurse -Force }
                Descomprimir-Zip $f $x
                $dll = Vulkan-Dll $x
                if ($dll) {
                    Copy-Item -LiteralPath $dll.FullName -Destination (Join-Path $BinDir 'vulkan-1.dll') -Force
                    Log 'vulkan-1.dll agregado (esta PC no lo tenía).'
                    break
                }
                Log "  $u no trae vulkan-1.dll de 64 bits"
            } catch { Log "  No pude bajar Vulkan de ${u}: $($_.Exception.Message)" }
        }
        if (-not (Test-Path -LiteralPath (Join-Path $BinDir 'vulkan-1.dll'))) { Log 'No pude bajar vulkan-1.dll.' }
    }
    if (-not (Test-Path "$env:WINDIR\System32\msvcp140.dll") -or -not (Test-Path "$env:WINDIR\System32\vcruntime140_1.dll")) {
        try {
            $f = Join-Path $Tmp 'vc_redist.x64.exe'
            Bajar 'https://aka.ms/vs/17/release/vc_redist.x64.exe' $f 'Visual C++'
            Detalle 'Windows va a pedir permiso para instalar Visual C++ (de Microsoft): tocá «Sí».'
            Start-Process -FilePath $f -ArgumentList '/install', '/quiet', '/norestart' -Verb RunAs -Wait
        } catch { Log "No se instaló el runtime de Visual C++: $($_.Exception.Message)" }
    }

    # 7) Prueba: ¿carga todo?
    Paso 7 'Probando que todo funcione'
    $prueba = @"
import os, subprocess
d = r'''$BinDir'''
os.environ['PATH'] = d + os.pathsep + os.environ['PATH']
os.add_dll_directory(d)
import PySide6.QtWidgets, PySide6.QtOpenGLWidgets, PySide6.QtSvg
import mpv
subprocess.run([os.path.join(d, 'ffmpeg.exe'), '-version'], check=True, capture_output=True, creationflags=0x08000000)
subprocess.run([os.path.join(d, 'ffprobe.exe'), '-version'], check=True, capture_output=True, creationflags=0x08000000)
print('Todo carga bien.')
"@
    $pf = Join-Path $Tmp 'prueba.py'
    [IO.File]::WriteAllText($pf, $prueba)
    Nativo { & $py -I $pf }
    if ($LASTEXITCODE -ne 0) {
        throw 'La prueba final falló (mirá «Detalles»). Si menciona mpv o vulkan, actualizá el driver de la placa de video y volvé a abrir este instalador.'
    }

    # 8) Accesos directos y asociaciones (sólo para este usuario)
    Paso 8 'Creando accesos directos y «Abrir con»'
    Accesos
    Asociaciones

    # 9) Configuración > Aplicaciones, con su botón Desinstalar
    Paso 9 'Registrando FiruPlayer en Windows'
    [IO.File]::WriteAllText($compFile, $Sync.Componentes)
    Registrar-Desinstalador
    Notificar-Explorador
    $Sync.Pct = 100
}

function Instalar-Motor {
    try { Instalar-Pasos; $Sync.Fin = 'ok' }
    catch {
        $Sync.Error = $_.Exception.Message
        Log ''; Log "ERROR: $($_.Exception.Message)"; Log $_.ScriptStackTrace
        $Sync.Fin = 'error'
    }
}

function Desinstalar-Motor {
    foreach ($lnk in @((Join-Path ([Environment]::GetFolderPath('Programs')) 'FiruPlayer.lnk'),
                       (Join-Path ([Environment]::GetFolderPath('Desktop'))  'FiruPlayer.lnk'),
                       (Join-Path ([Environment]::GetFolderPath('Programs')) 'Firu Player.lnk'),
                       (Join-Path ([Environment]::GetFolderPath('Desktop'))  'Firu Player.lnk'))) {
        Remove-Item -LiteralPath $lnk -Force -ErrorAction SilentlyContinue
    }
    foreach ($e in $Sync.VideoExts) {
        Remove-ItemProperty -LiteralPath "$Classes\$e\OpenWithProgids" -Name 'FiruPlayer.Video' -ErrorAction SilentlyContinue
    }
    foreach ($x in $Sync.EditExts) {
        if ((Get-ItemProperty -LiteralPath "$Classes\$x" -ErrorAction SilentlyContinue).'(default)' -eq 'FiruPlayer.Edicion') {
            Remove-Item -LiteralPath "$Classes\$x" -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
    foreach ($k in @("$Classes\FiruPlayer.Video", "$Classes\FiruPlayer.Edicion", "$Classes\Applications\FiruPlayer.exe",
                     'HKCU:\Software\FiruPlayer', $Sync.UninstKey)) {
        Remove-Item -LiteralPath $k -Recurse -Force -ErrorAction SilentlyContinue
    }
    Remove-ItemProperty -LiteralPath 'HKCU:\Software\RegisteredApplications' -Name 'FiruPlayer' -ErrorAction SilentlyContinue
    Notificar-Explorador
    # Sólo se borra lo que puso el instalador (nunca la carpeta entera a ciegas)
    $borrar = @('python', 'bin', '__pycache__', 'componentes.txt', 'instalador-app.zip') + $Sync.AppFiles
    foreach ($n in $borrar) {
        Remove-Item -LiteralPath (Join-Path $Dir $n) -Recurse -Force -ErrorAction SilentlyContinue
    }
    # instalador.cmd / instalador.ps1 y la carpeta (si quedó vacía) se borran cuando este instalador termina
    $cmd = "ping 127.0.0.1 -n 4 >nul & del /f /q `"$Dir\instalador.cmd`" `"$Dir\instalador.ps1`" & rmdir `"$Dir`""
    Start-Process -FilePath cmd.exe -ArgumentList '/c', $cmd -WorkingDirectory $env:TEMP -WindowStyle Hidden
}

}   # fin del motor

# =====================================================================================
#  VENTANA
# =====================================================================================
Add-Type -AssemblyName System.Windows.Forms, System.Drawing, System.IO.Compression.FileSystem
[Windows.Forms.Application]::EnableVisualStyles()

function Mensaje([string]$texto, [string]$botones = 'OK', [string]$icono = 'Information') {
    return [Windows.Forms.MessageBox]::Show($texto, 'FiruPlayer', [Windows.Forms.MessageBoxButtons]$botones,
                                            [Windows.Forms.MessageBoxIcon]$icono)
}

function Carpeta-Escribible([string]$d) {
    try {
        New-Item -ItemType Directory -Force $d -ErrorAction Stop | Out-Null
        $f = Join-Path $d ('.prueba-' + [guid]::NewGuid().ToString('N'))
        [IO.File]::WriteAllText($f, 'x'); Remove-Item -LiteralPath $f -Force
        return $true
    } catch { return $false }
}

function Es-Admin {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    return (New-Object Security.Principal.WindowsPrincipal($id)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

# Vuelve a abrir el instalador con permisos de administrador (para Archivos de programa, por ejemplo)
function Relanzar-Admin([string]$argumentos, [string]$carpeta, [string]$opciones) {
    # <solo-ps1>
    # ningún argumento vacío: Windows puede descartar un "" y correr los demás (la carpeta pasaría a ser /desinstalar…)
    $v = { param($t) if ($t) { "`"$t`"" } else { '-' } }
    $lista = @('-NoProfile', '-ExecutionPolicy', 'RemoteSigned', '-WindowStyle', 'Hidden', '-File', "`"$env:GP_SELF`"",
               (& $v $argumentos), (& $v $carpeta), (& $v $opciones))
    try {
        Start-Process powershell.exe -Verb RunAs -ArgumentList $lista
        return $true
    } catch { return $false }   # tocó «No» en el aviso de Windows
    # </solo-ps1>
    # <solo-cmd>
    $q = { param($t) "'" + ($t -replace "'", "''") + "'" }
    $cmd = "`$env:GP_SELF=" + (& $q $env:GP_SELF) + "; `$env:GP_ARGS=" + (& $q $argumentos) +
           "; `$env:GP_CARPETA=" + (& $q $carpeta) + "; `$env:GP_OPC=" + (& $q $opciones) +
           "; `$s=[IO.File]::ReadAllText(`$env:GP_SELF,[Text.Encoding]::UTF8); Invoke-Expression `$s"
    $enc = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($cmd))
    try {
        Start-Process powershell.exe -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -EncodedCommand $enc"
        return $true
    } catch { return $false }   # tocó «No» en el aviso de Windows
    # </solo-cmd>
}

function Cerrar-FiruPlayer([string]$d) {
    while ($true) {
        $abiertos = @(Get-Process -Name FiruPlayer -ErrorAction SilentlyContinue | Where-Object { $_.Path -and $_.Path -like "$d*" })
        if ($abiertos.Count -eq 0) { return $true }
        $r = Mensaje "FiruPlayer está abierto.`n`nGuardá lo que tengas, cerralo y tocá «Reintentar».`n«Ignorar» lo cierra sin guardar." 'AbortRetryIgnore' 'Warning'
        if ($r -eq 'Abort') { return $false }
        if ($r -eq 'Ignore') { $abiertos | Stop-Process -Force -ErrorAction SilentlyContinue; Start-Sleep -Milliseconds 800 }
    }
}

function Cerrar-GabyPlayer([string]$d) {
    while ($true) {
        $abiertos = @(Get-Process -Name GabyPlayer -ErrorAction SilentlyContinue | Where-Object { $_.Path -and $_.Path -like "$d*" })
        if ($abiertos.Count -eq 0) { return $true }
        $r = Mensaje "GabyPlayer está abierto.`n`nGuardá lo que tengas, cerralo y tocá «Reintentar».`n«Ignorar» lo cierra sin guardar." 'AbortRetryIgnore' 'Warning'
        if ($r -eq 'Abort') { return $false }
        if ($r -eq 'Ignore') { $abiertos | Stop-Process -Force -ErrorAction SilentlyContinue; Start-Sleep -Milliseconds 800 }
    }
}

# --- Datos del instalador y de lo que ya hay instalado -------------------------------
$Tmp = Join-Path $env:TEMP ('FiruPlayer-instalar-' + [guid]::NewGuid().ToString('N').Substring(0, 8))
$AppSrc = Join-Path $Tmp 'app'
New-Item -ItemType Directory -Force $AppSrc | Out-Null

$SelfZip = $null
# <solo-ps1>
# los archivos del programa vienen en un zip común al lado de este script (el .exe los deja juntos)
$SelfZip = @('app.zip', 'instalador-app.zip') | ForEach-Object { Join-Path (Split-Path -Parent $env:GP_SELF) $_ } |
           Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $SelfZip) {
    Mensaje 'Al instalador le faltan archivos. Bajalo de nuevo.' 'OK' 'Error' | Out-Null
    exit 3
}
$zipPath = Join-Path $Tmp 'app.zip'
Copy-Item -LiteralPath $SelfZip -Destination $zipPath -Force
# </solo-ps1>
# <solo-cmd>
$selfText = [IO.File]::ReadAllText($env:GP_SELF, [Text.Encoding]::UTF8)
$ini = '<#' + 'PAYLOAD'; $fin = 'PAYLOAD' + '#>'
$a = $selfText.LastIndexOf($ini); $b = $selfText.LastIndexOf($fin)
if ($a -lt 0 -or $b -le $a) {
    Mensaje 'El instalador está incompleto (se cortó al bajarlo). Bajalo de nuevo.' 'OK' 'Error' | Out-Null
    exit 1
}
$zipPath = Join-Path $Tmp 'app.zip'
[IO.File]::WriteAllBytes($zipPath, [Convert]::FromBase64String($selfText.Substring($a + $ini.Length, $b - $a - $ini.Length)))
# </solo-cmd>
$AppFiles = @()
$z = [IO.Compression.ZipFile]::OpenRead($zipPath)
try {
    foreach ($e in $z.Entries) {
        [IO.Compression.ZipFileExtensions]::ExtractToFile($e, (Join-Path $AppSrc $e.FullName), $true)
        $AppFiles += $e.FullName
    }
} finally { $z.Dispose() }

$prev = Get-ItemProperty -LiteralPath $UninstKey -ErrorAction SilentlyContinue
$prevDir = $null; $prevVer = $null; $prevBuild = $null
if ($prev -and $prev.InstallLocation -and (Test-Path -LiteralPath (Join-Path $prev.InstallLocation 'iniciar.pyw'))) {
    $prevDir = $prev.InstallLocation; $prevVer = $prev.DisplayVersion; $prevBuild = $prev.Compilacion
}

# GabyPlayer 1.0 instalado (el nombre anterior): se reemplaza
$old = Get-ItemProperty -LiteralPath $OldKey -ErrorAction SilentlyContinue
$oldDir = $null; $oldVer = $null
if (-not $prevDir -and $old -and $old.InstallLocation -and (Test-Path -LiteralPath (Join-Path $old.InstallLocation 'iniciar.pyw'))) {
    $oldDir = $old.InstallLocation; $oldVer = $old.DisplayVersion
}

$global:Sync = [hashtable]::Synchronized(@{
    Version = $Version; Build = $Build; Componentes = $Componentes; PyVersion = $PyVersion; UninstKey = $UninstKey
    OldKey = $OldKey; OldDir = $oldDir; EditExts = $EditExts
    VideoExts = $VideoExts; Tmp = $Tmp; AppSrc = $AppSrc; AppFiles = $AppFiles; Self = $env:GP_SELF; SelfZip = $SelfZip
    Total = 9; Log = (New-Object 'System.Collections.Concurrent.ConcurrentQueue[string]')
})

function Limpiar { Remove-Item -LiteralPath $Tmp -Recurse -Force -ErrorAction SilentlyContinue }

# =====================================================================================
#  Desinstalar (Configuración > Aplicaciones > FiruPlayer > Desinstalar)
# =====================================================================================
if ($env:GP_ARGS -match '/desinstalar') {
    $d = if ($prevDir) { $prevDir } else { Split-Path -Parent $env:GP_SELF }
    if ((Mensaje "¿Desinstalar FiruPlayer?`n`nCarpeta: $d`n`nTus preferencias y tus videos no se tocan." 'YesNo' 'Question') -ne 'Yes') { Limpiar; exit 0 }
    if (-not (Carpeta-Escribible $d) -and -not (Es-Admin)) {
        if (-not (Relanzar-Admin '/desinstalar' '' '')) { Mensaje 'Hace falta permiso de administrador para desinstalar de esa carpeta.' 'OK' 'Warning' | Out-Null }
        Limpiar; exit 0
    }
    if (-not (Cerrar-FiruPlayer $d)) { Limpiar; exit 0 }
    $Sync.Dir = $d
    . $Motor
    Iniciar-Variables
    try {
        Desinstalar-Motor
        Mensaje 'FiruPlayer se desinstaló.' | Out-Null
    } catch { Mensaje "No se pudo desinstalar del todo:`n$($_.Exception.Message)" 'OK' 'Error' | Out-Null }
    Limpiar; exit 0
}

# =====================================================================================
#  Asistente de instalación / actualización
# =====================================================================================
$modo = if ($oldDir) { 'reemplazar' } elseif (-not $prevDir) { 'instalar' } elseif ($prevVer -eq $Version -and (-not $prevBuild -or $prevBuild -eq $Build)) { 'reparar' } else { 'actualizar' }
$fuente = New-Object Drawing.Font('Segoe UI', 9)
$fuenteTitulo = New-Object Drawing.Font('Segoe UI Semibold', 14)
$fuenteNegrita = New-Object Drawing.Font('Segoe UI Semibold', 9.5)

function Nuevo([string]$tipo, [hashtable]$p) {
    $c = New-Object $tipo
    foreach ($k in $p.Keys) { $c.$k = $p[$k] }
    return $c
}
function Pt($x, $y) { New-Object Drawing.Point($x, $y) }
function Tam($w, $h) { New-Object Drawing.Size($w, $h) }

$form = Nuevo Windows.Forms.Form @{
    Text = 'Instalar FiruPlayer'; ClientSize = (Tam 560 420); FormBorderStyle = 'FixedDialog'; MaximizeBox = $false
    StartPosition = 'CenterScreen'; Font = $fuente
}
try { $form.Icon = New-Object Drawing.Icon((Join-Path $AppSrc 'icono.ico')) } catch {}

# Encabezado
$cab = Nuevo Windows.Forms.Panel @{ Location = (Pt 0 0); Size = (Tam 560 76); BackColor = [Drawing.Color]::White }
$logo = Nuevo Windows.Forms.PictureBox @{ Location = (Pt 20 14); Size = (Tam 48 48); SizeMode = 'Zoom' }
try { $logo.Image = [Drawing.Image]::FromStream((New-Object IO.MemoryStream(,[IO.File]::ReadAllBytes((Join-Path $AppSrc 'icono.png'))))) } catch {}
$titulo = Nuevo Windows.Forms.Label @{ Location = (Pt 82 12); Size = (Tam 460 30); Font = $fuenteTitulo }
$subtitulo = Nuevo Windows.Forms.Label @{ Location = (Pt 84 44); Size = (Tam 460 20); ForeColor = [Drawing.Color]::DimGray }
$cab.Controls.AddRange(@($logo, $titulo, $subtitulo))
$linea = Nuevo Windows.Forms.Label @{ Location = (Pt 0 76); Size = (Tam 560 1); BorderStyle = 'Fixed3D' }

# Botones de abajo
$linea2 = Nuevo Windows.Forms.Label @{ Location = (Pt 0 366); Size = (Tam 560 1); BorderStyle = 'Fixed3D' }
$btnOk = Nuevo Windows.Forms.Button @{ Location = (Pt 344 378); Size = (Tam 100 30) }
$btnCancel = Nuevo Windows.Forms.Button @{ Location = (Pt 452 378); Size = (Tam 92 30); Text = 'Cancelar' }
$lnkDetalles = Nuevo Windows.Forms.LinkLabel @{ Location = (Pt 20 385); Size = (Tam 200 20); Text = 'Ver detalles'; Visible = $false }

# --- Página 1: opciones ---
$p1 = Nuevo Windows.Forms.Panel @{ Location = (Pt 0 78); Size = (Tam 560 286) }
$lblIntro = Nuevo Windows.Forms.Label @{ Location = (Pt 24 16); Size = (Tam 512 44) }
$lblCarpeta = Nuevo Windows.Forms.Label @{ Location = (Pt 24 66); Size = (Tam 300 20); Text = 'Carpeta de instalación:'; Font = $fuenteNegrita }
$txtDir = Nuevo Windows.Forms.TextBox @{ Location = (Pt 24 90); Size = (Tam 412 24) }
$btnCambiar = Nuevo Windows.Forms.Button @{ Location = (Pt 444 88); Size = (Tam 92 28); Text = 'Cambiar…' }
$lblEspacio = Nuevo Windows.Forms.Label @{ Location = (Pt 24 120); Size = (Tam 512 36); ForeColor = [Drawing.Color]::DimGray }
$chkEsc = Nuevo Windows.Forms.CheckBox @{ Location = (Pt 24 162); Size = (Tam 512 24); Text = 'Crear un acceso directo en el escritorio'; Checked = $true }
$chkAbrir = Nuevo Windows.Forms.CheckBox @{ Location = (Pt 24 188); Size = (Tam 512 24); Text = 'Ofrecer FiruPlayer en «Abrir con» de los videos (.mp4, .mov, .mkv…)'; Checked = $true }
$lblNet = Nuevo Windows.Forms.Label @{ Location = (Pt 24 226); Size = (Tam 512 50); ForeColor = [Drawing.Color]::DimGray
    Text = 'Hace falta internet: se bajan Python, el motor de video y FFmpeg (la primera vez, unos 300 MB; en las actualizaciones, sólo lo nuevo). Las ediciones (.firuedit y las .gabyedit de antes) se abren siempre con FiruPlayer.' }
$p1.Controls.AddRange(@($lblIntro, $lblCarpeta, $txtDir, $btnCambiar, $lblEspacio, $chkEsc, $chkAbrir, $lblNet))

# --- Página 2: progreso ---
$p2 = Nuevo Windows.Forms.Panel @{ Location = (Pt 0 78); Size = (Tam 560 286); Visible = $false }
$lblPaso = Nuevo Windows.Forms.Label @{ Location = (Pt 24 18); Size = (Tam 512 22); Font = $fuenteNegrita; Text = 'Preparando…' }
$lblDet = Nuevo Windows.Forms.Label @{ Location = (Pt 24 42); Size = (Tam 512 36); ForeColor = [Drawing.Color]::DimGray }
$bar = Nuevo Windows.Forms.ProgressBar @{ Location = (Pt 24 82); Size = (Tam 512 22); Minimum = 0; Maximum = 100 }
$txtLog = Nuevo Windows.Forms.TextBox @{ Location = (Pt 24 116); Size = (Tam 512 160); Multiline = $true; ReadOnly = $true
    ScrollBars = 'Vertical'; Visible = $false; Font = (New-Object Drawing.Font('Consolas', 8.5)); BackColor = [Drawing.Color]::White }
$p2.Controls.AddRange(@($lblPaso, $lblDet, $bar, $txtLog))

# --- Página 3: final ---
$p3 = Nuevo Windows.Forms.Panel @{ Location = (Pt 0 78); Size = (Tam 560 286); Visible = $false }
$lblFin = Nuevo Windows.Forms.Label @{ Location = (Pt 24 18); Size = (Tam 512 150) }
$chkAbrirYa = Nuevo Windows.Forms.CheckBox @{ Location = (Pt 24 176); Size = (Tam 512 24); Text = 'Abrir FiruPlayer ahora'; Checked = $true }
$p3.Controls.AddRange(@($lblFin, $chkAbrirYa))

$form.Controls.AddRange(@($cab, $linea, $p1, $p2, $p3, $linea2, $lnkDetalles, $btnOk, $btnCancel))
$form.AcceptButton = $btnOk

# --- Textos según el modo ---
switch ($modo) {
    'instalar'   { $titulo.Text = "Instalar FiruPlayer"; $btnOk.Text = 'Instalar'
                   $lblIntro.Text = "Este asistente instala FiruPlayer $Version, el reproductor y editor de video.`nElegí dónde instalarlo y tocá «Instalar»." }
    'actualizar' { $titulo.Text = "Actualizar FiruPlayer"; $btnOk.Text = 'Actualizar'
                   $lblIntro.Text = $(if ($prevVer -eq $Version) { "Ya tenés FiruPlayer $Version, compilado el $prevBuild. Esto lo actualiza a la compilación del $Build.`nTus preferencias, loops y recientes se conservan." } else { "Ya tenés FiruPlayer $prevVer. Esto lo actualiza a la versión $Version.`nTus preferencias, loops y recientes se conservan." }) }
    'reemplazar' { $titulo.Text = "Instalar FiruPlayer"; $btnOk.Text = 'Instalar'
                   $lblIntro.Text = "Ya tenés GabyPlayer $($oldVer). FiruPlayer $Version es la versión nueva, con otro nombre.`nLo reemplaza, aprovecha lo que ya estaba bajado y se lleva tus preferencias, loops y recientes." }
    'reparar'    { $titulo.Text = "Reparar FiruPlayer"; $btnOk.Text = 'Reparar'
                   $lblIntro.Text = "FiruPlayer $Version ya está instalado. Podés repararlo (vuelve a copiar los archivos y baja lo que falte) o cambiar las opciones." }
}
$subtitulo.Text = "Versión $Version (compilada el $Build)"
$form.Text = $titulo.Text

if ($prevDir) {
    $txtDir.Text = $prevDir
    $txtDir.ReadOnly = $true; $btnCambiar.Enabled = $false
    $chkEsc.Checked = ($prev.Escritorio -ne '0'); $chkAbrir.Checked = ($prev.AbrirCon -ne '0')
} elseif ($oldDir) {
    $txtDir.Text = Join-Path (Split-Path -Parent $oldDir) 'FiruPlayer'      # al lado de donde estaba GabyPlayer
    $chkEsc.Checked = ($old.Escritorio -ne '0'); $chkAbrir.Checked = ($old.AbrirCon -ne '0')
} else {
    $txtDir.Text = Join-Path $env:LOCALAPPDATA 'Programs\FiruPlayer'
}
if ($env:GP_CARPETA) {      # vuelve de pedir permisos de administrador
    $txtDir.Text = $env:GP_CARPETA
    if ($env:GP_OPC -and $env:GP_OPC.Length -eq 2) { $chkEsc.Checked = ($env:GP_OPC[0] -eq '1'); $chkAbrir.Checked = ($env:GP_OPC[1] -eq '1') }
}

function Normalizar([string]$d) {
    $d = [Environment]::ExpandEnvironmentVariables($d.Trim().Trim('"'))
    if (-not $d) { return $null }
    try { $d = [IO.Path]::GetFullPath($d) } catch { return $null }
    $d = $d.TrimEnd('\')
    if ((Split-Path -Leaf $d) -ne 'FiruPlayer') { $d = Join-Path $d 'FiruPlayer' }   # siempre en su propia carpeta
    return $d
}

function Actualizar-Espacio {
    $d = Normalizar $txtDir.Text
    if (-not $d) { $lblEspacio.Text = 'Esa carpeta no es válida.'; return }
    if ($prevDir) { $texto = 'Para instalarlo en otra carpeta, primero desinstalalo desde Configuración > Aplicaciones.' }
    else { $texto = "Se instala en: $d" }
    try {
        $drive = New-Object IO.DriveInfo([IO.Path]::GetPathRoot($d))
        $texto += "`nNecesita unos 700 MB. Libres en $($drive.Name): {0:N1} GB." -f ($drive.AvailableFreeSpace / 1GB)
    } catch {}
    $lblEspacio.Text = $texto
}
$txtDir.Add_TextChanged({ Actualizar-Espacio })
Actualizar-Espacio

$btnCambiar.Add_Click({
    $dlg = New-Object Windows.Forms.FolderBrowserDialog
    $dlg.Description = 'Elegí dónde instalar FiruPlayer (se crea una carpeta «FiruPlayer» adentro):'
    $dlg.ShowNewFolderButton = $true
    $actual = Normalizar $txtDir.Text
    $padre = if ($actual) { Split-Path -Parent $actual } else { $null }
    if ($padre -and (Test-Path -LiteralPath $padre)) { $dlg.SelectedPath = $padre }
    if ($dlg.ShowDialog($form) -eq 'OK') { $txtDir.Text = Normalizar $dlg.SelectedPath }
})

$lnkDetalles.Add_LinkClicked({ $txtLog.Visible = -not $txtLog.Visible; $lnkDetalles.Text = if ($txtLog.Visible) { 'Ocultar detalles' } else { 'Ver detalles' } })

# --- Correr el motor en segundo plano ---
$global:Estado = 'opciones'      # opciones | trabajando | listo | error
$global:PS = $null
$timer = New-Object Windows.Forms.Timer
$timer.Interval = 150

function Vaciar-Log {
    $m = $null; $sb = New-Object Text.StringBuilder
    while ($Sync.Log.TryDequeue([ref]$m)) { [void]$sb.AppendLine($m) }
    if ($sb.Length -gt 0) { $txtLog.AppendText($sb.ToString()) }
}

function Iniciar-Trabajo {
    $Sync.Fin = $null; $Sync.Error = $null; $Sync.Pct = 0; $Sync.Paso = 'Preparando…'; $Sync.Detalle = ''
    $p1.Visible = $false; $p3.Visible = $false; $p2.Visible = $true
    $lnkDetalles.Visible = $true; $btnOk.Visible = $false; $btnCancel.Text = 'Cancelar'; $btnCancel.Enabled = $true
    $titulo.Text = switch ($modo) { 'instalar' { 'Instalando FiruPlayer…' } 'reemplazar' { 'Instalando FiruPlayer…' } 'actualizar' { 'Actualizando FiruPlayer…' } default { 'Reparando FiruPlayer…' } }
    $global:Estado = 'trabajando'
    $rs = [runspacefactory]::CreateRunspace()
    $rs.ApartmentState = 'STA'
    $rs.Open()
    $rs.SessionStateProxy.SetVariable('Sync', $Sync)
    $global:PS = [powershell]::Create()
    $global:PS.Runspace = $rs
    [void]$global:PS.AddScript("`$ErrorActionPreference = 'Stop'`n" + $Motor.ToString() + "`nIniciar-Variables`nInstalar-Motor")
    [void]$global:PS.BeginInvoke()
    $timer.Start()
}

$timer.Add_Tick({
    Vaciar-Log
    $lblPaso.Text = [string]$Sync.Paso
    $lblDet.Text = [string]$Sync.Detalle
    $bar.Value = [Math]::Max(0, [Math]::Min(100, [int]$Sync.Pct))
    if ($Sync.Fin) {
        $timer.Stop(); Vaciar-Log
        $p2.Visible = $false; $p3.Visible = $true
        $btnOk.Visible = $true
        if ($Sync.Fin -eq 'ok') {
            $global:Estado = 'listo'
            $titulo.Text = '¡Listo!'
            $hecho = switch ($modo) { 'instalar' { 'quedó instalado' } 'reemplazar' { 'quedó instalado en lugar de GabyPlayer' } 'actualizar' { "se actualizó a la versión $Version" } default { 'quedó reparado' } }
            $lblFin.Text = "FiruPlayer $hecho.`n`n" +
                "• Está en el menú Inicio$(if ($chkEsc.Checked) { ' y en el escritorio' }).`n" +
                $(if ($chkAbrir.Checked) { "• Para abrir un video: clic derecho > Abrir con > FiruPlayer.`n   Para que los abra siempre: Abrir con > Elegir otra aplicación > FiruPlayer > «Siempre».`n" } else { '' }) +
                "• Para actualizar más adelante: abrir el instalador nuevo.`n• Para desinstalar: Configuración > Aplicaciones > FiruPlayer."
            $lblFin.ForeColor = [Drawing.SystemColors]::ControlText
            $chkAbrirYa.Visible = $true
            $btnOk.Text = 'Finalizar'; $btnCancel.Visible = $false; $lnkDetalles.Visible = $true
        } else {
            $global:Estado = 'error'
            $titulo.Text = 'No se pudo terminar'
            $lblFin.Text = "$($Sync.Error)`n`nPodés tocar «Reintentar»: retoma donde quedó y sólo baja lo que falta.`nSi vuelve a fallar, mandá una captura de «Ver detalles»."
            $lblFin.ForeColor = [Drawing.Color]::Firebrick
            $chkAbrirYa.Visible = $false
            $btnOk.Text = 'Reintentar'; $btnCancel.Text = 'Cerrar'; $btnCancel.Visible = $true
            $p3.Controls.Add($txtLog); $txtLog.Location = (Pt 24 130); $txtLog.Size = (Tam 512 150); $txtLog.Visible = $true
            $lnkDetalles.Visible = $false
        }
    }
})

$btnOk.Add_Click({
    switch ($global:Estado) {
        'opciones' {
            $d = Normalizar $txtDir.Text
            if (-not $d) { Mensaje 'Elegí una carpeta válida.' 'OK' 'Warning' | Out-Null; return }
            if (-not [Environment]::Is64BitOperatingSystem -or [Environment]::OSVersion.Version.Major -lt 10) {
                Mensaje 'FiruPlayer necesita Windows 10 u 11 de 64 bits.' 'OK' 'Error' | Out-Null; return
            }
            if (-not $prevDir -and (Test-Path -LiteralPath $d) -and -not (Test-Path -LiteralPath (Join-Path $d 'iniciar.pyw')) -and
                @(Get-ChildItem -LiteralPath $d -Force -ErrorAction SilentlyContinue).Count -gt 0) {
                if ((Mensaje "La carpeta $d ya tiene otros archivos.`n¿Instalar igual ahí?" 'YesNo' 'Warning') -ne 'Yes') { return }
            }
            try {
                $libre = (New-Object IO.DriveInfo([IO.Path]::GetPathRoot($d))).AvailableFreeSpace
                if ($libre -lt 800MB -and (Mensaje ("Queda poco espacio en ese disco ({0:N0} MB). ¿Seguir igual?" -f ($libre / 1MB)) 'YesNo' 'Warning') -ne 'Yes') { return }
            } catch {}
            if (-not (Carpeta-Escribible $d)) {
                if (Es-Admin) { Mensaje "No puedo escribir en $d." 'OK' 'Error' | Out-Null; return }
                $r = Mensaje "Para instalar en $d hacen falta permisos de administrador.`n`n¿Abrir el instalador como administrador?`n(«No» para elegir otra carpeta)" 'YesNo' 'Question'
                if ($r -eq 'Yes') {
                    $opc = "$([int]$chkEsc.Checked)$([int]$chkAbrir.Checked)"
                    if (Relanzar-Admin '' $d $opc) { $global:Estado = 'cerrar'; $form.Close() }
                }
                return
            }
            if (-not (Cerrar-FiruPlayer $d)) { return }
            if ($oldDir -and -not (Cerrar-GabyPlayer $oldDir)) { return }
            $Sync.Dir = $d; $Sync.Escritorio = $chkEsc.Checked; $Sync.AbrirCon = $chkAbrir.Checked
            Iniciar-Trabajo
        }
        'error' { $txtLog.Clear(); $p2.Controls.Add($txtLog); $txtLog.Location = (Pt 24 116); $txtLog.Size = (Tam 512 160); $txtLog.Visible = $false
                  $lnkDetalles.Text = 'Ver detalles'; Iniciar-Trabajo }
        'listo' {
            if ($chkAbrirYa.Checked) {
                $exe = Join-Path $Sync.Dir 'python\FiruPlayer.exe'
                Start-Process -FilePath $exe -ArgumentList "`"$(Join-Path $Sync.Dir 'iniciar.pyw')`"" -WorkingDirectory $Sync.Dir
            }
            $form.Close()
        }
    }
})

$btnCancel.Add_Click({ $form.Close() })

$form.Add_FormClosing({
    param($s, $e)
    if ($global:Estado -eq 'trabajando') {
        if ((Mensaje "¿Cancelar la instalación?`nLo que ya se bajó queda guardado; la próxima vez sigue desde ahí." 'YesNo' 'Question') -ne 'Yes') {
            $e.Cancel = $true; return
        }
        $timer.Stop()
        try { $global:PS.Stop() } catch {}
    }
})

$form.Add_Shown({
    $form.Activate()
    if ($env:GP_CARPETA) { $btnOk.PerformClick() }   # volvió con permisos de administrador: sigue solo
})

try {
    [void]$form.ShowDialog()
} catch {
    Mensaje "Error en el instalador:`n$($_.Exception.Message)" 'OK' 'Error' | Out-Null
} finally {
    Limpiar
}
exit 0

<#PAYLOAD
@@PAYLOAD@@
PAYLOAD#>
