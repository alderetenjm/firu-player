# Agrega vulkan-1.dll (el "cargador" de Vulkan, gratuito, de Khronos/LunarG) al lado de FiruPlayer.
# Clic derecho > Ejecutar con PowerShell
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force bin | Out-Null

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

function Get-VulkanDll {
    if (Test-Path bin\vulkan-1.dll) { return $true }
    foreach ($u in (Vulkan-Urls)) {
        try {
            Write-Host "Bajando el runtime de Vulkan..."
            Invoke-WebRequest $u -OutFile bin\vkrt.zip -UseBasicParsing
            Expand-Archive bin\vkrt.zip -DestinationPath bin\vkrt -Force
            $dll = Vulkan-Dll bin\vkrt
            if ($dll) { Copy-Item $dll.FullName bin\vulkan-1.dll }
        } catch { Write-Host "  No funcionó: $($_.Exception.Message)" }
        finally {
            Remove-Item bin\vkrt.zip -ErrorAction SilentlyContinue
            Remove-Item bin\vkrt -Recurse -ErrorAction SilentlyContinue
        }
        if (Test-Path bin\vulkan-1.dll) { return $true }
    }
    return $false
}

if (Get-VulkanDll) {
    if (Test-Path dist\FiruPlayer\_internal) { Copy-Item bin\vulkan-1.dll dist\FiruPlayer\_internal\ -Force }
    Write-Host ""
    Write-Host "Listo. Abrí dist\FiruPlayer\FiruPlayer.exe de nuevo." -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "No pude bajarlo automáticamente. Plan B (2 minutos):" -ForegroundColor Yellow
    Write-Host " 1. Se abre la página de LunarG. Buscá 'Windows' > 'Runtime' (Latest Runtime/Zip) e instalalo."
    Write-Host " 2. Abrí FiruPlayer de nuevo."
    Start-Process "https://vulkan.lunarg.com/sdk/home#windows"
}
Read-Host "Enter para cerrar"
