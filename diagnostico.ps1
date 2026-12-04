# Clic derecho > Ejecutar con PowerShell
Set-Location $PSScriptRoot
.\.venv\Scripts\python.exe -m pip install -q pefile
.\.venv\Scripts\python.exe diagnostico.py
