# Agrega vulkan-1.dll (el "cargador" de Vulkan, gratuito, de Khronos/LunarG) al lado de Firu Player.
# Clic derecho > Ejecutar con PowerShell
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force bin | Out-Null

function Get-VulkanDll {
    if (Test-Path bin\vulkan-1.dll) { return $true }
    $urls = @("https://sdk.lunarg.com/sdk/download/latest/windows/vulkan-runtime-components.zip",
              "https://sdk.lunarg.com/sdk/download/latest/windows/vulkan-runtime-components.zip?u=")
    foreach ($u in $urls) {
        try {
            Write-Host "Bajando el runtime de Vulkan..."
            Invoke-WebRequest $u -OutFile bin\vkrt.zip -UseBasicParsing
            Expand-Archive bin\vkrt.zip -DestinationPath bin\vkrt -Force
            $dll = Get-ChildItem bin\vkrt -Recurse -Filter vulkan-1.dll | Where-Object { $_.FullName -match 'x64' } | Select-Object -First 1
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
    Write-Host " 2. Abrí Firu Player de nuevo."
    Start-Process "https://vulkan.lunarg.com/sdk/home#windows"
}
Read-Host "Enter para cerrar"
