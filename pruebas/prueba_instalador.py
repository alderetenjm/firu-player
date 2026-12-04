"""3.3 beta (REQ-D1-07): el .exe lleva un script PowerShell común y un zip, sin lo que los antivirus confunden con un
programa malicioso. Correr desde la carpeta firuplayer DESPUÉS de `sh instalador/armar_exe.sh`:
    python3 pruebas/prueba_instalador.py        → "INSTALADOR OK n/n"
"""
import glob, os, re, subprocess, sys, tempfile, zipfile

checks = []
def check(name, ok, extra=""):
    checks.append(bool(ok))
    print(("OK   " if ok else "FALLA"), name, extra)

dist = "dist"
exe = glob.glob(os.path.join(dist, "Instalar Firu Player *.exe"))
check("se armó el .exe", len(exe) == 1, str(exe))
tmp = tempfile.mkdtemp(prefix="exe_")
subprocess.run(["7z", "x", "-y", f"-o{tmp}", exe[0]], capture_output=True)
files = sorted(os.path.relpath(p, tmp) for p in glob.glob(os.path.join(tmp, "**", "*"), recursive=True)
               if os.path.isfile(p))
names = sorted(os.path.basename(f) for f in files)
check("CA-9 el .exe lleva sólo instalar.ps1 y app.zip (ya no el .cmd)", names == ["app.zip", "instalar.ps1"], str(files))
ps1 = open(next(os.path.join(tmp, f) for f in files if f.endswith(".ps1")), "rb").read()
txt = ps1.decode("utf-8-sig")
check("CA-9 instalar.ps1 con BOM UTF-8 y fin de línea CRLF (Windows PowerShell 5.1 lo lee bien)",
      ps1.startswith(b"\xef\xbb\xbf") and b"\r\n" in ps1 and b"\n" not in ps1.replace(b"\r\n", b""))
bad = [b for b in ("Invoke-Expression", "FromBase64String", "EncodedCommand", "ExecutionPolicy Bypass", "PAYLOAD",
                   "<solo-", "</solo-", "@@") if b in txt]
check("CA-9 instalar.ps1 sin Invoke-Expression, base64, -EncodedCommand, Bypass ni marcas sin procesar", not bad, str(bad))
check("CA-9 el script toma sus argumentos (desinstalar, carpeta, opciones) y se reconoce a sí mismo",
      "$PSCommandPath" in txt and "$__a = @($args)" in txt and "$env:GP_ARGS" in txt)
check("CA-9 el desinstalador registrado es el .ps1 con su zip", "instalador.ps1`\" /desinstalar" in txt
      and "instalador-app.zip" in txt and "cmd.exe /c" not in txt.split("UninstallString", 1)[1][:200])
nsi = open("instalador/firuplayer.nsi", encoding="utf-8").read()
check("revisión: al volver con permisos de administrador ningún argumento va vacío (usa «-») y el script lo entiende",
      "else { '-' }" in txt and "-ne '-'" in txt and "$env:GP_SELF = $PSCommandPath" in txt)
i_reg = txt.find("Set-ItemProperty -LiteralPath $k -Name $p")
i_del = txt.find("Remove-Item -LiteralPath (Join-Path $Dir 'instalador.cmd')")
check("revisión: el instalador.cmd viejo se borra recién después de registrar el desinstalador nuevo",
      0 < i_reg < i_del, f"{i_reg} {i_del}")
check("revisión: desinstalar no deja una consola abierta", "-WindowStyle Hidden -File `\"$Dir\\instalador.ps1`\" /desinstalar" in txt)
check("revisión: si PowerShell no puede correr el script, el .exe avisa", "ExecWait" in nsi and "MessageBox" in nsi)
z = zipfile.ZipFile(os.path.join(tmp, next(f for f in files if f.endswith("app.zip"))))
inside = set(z.namelist())
check("CA-9 app.zip tiene el programa", {"firuplayer.py", "edicion.py", "iniciar.pyw", "version_build.py"} <= inside,
      str(sorted(inside))[:200])
check("CA-9 el .exe abre PowerShell con -File y RemoteSigned (sin cmd.exe ni nsExec)",
      "-File" in nsi and "RemoteSigned" in nsi and "cmd.exe" not in nsi and "nsExec" not in nsi)
for f in ("Instalar Firu Player.cmd", "instalar.ps1"):
    r = subprocess.run([sys.executable, "instalador/chequeo_ps.py", os.path.join(dist, f)], capture_output=True, text=True)
    check(f"chequeo de sintaxis (llaves, paréntesis, comillas) de {f}", "balance OK" in r.stdout, r.stdout + r.stderr)
cmd = open(os.path.join(dist, "Instalar Firu Player.cmd"), encoding="utf-8").read()
check("el .cmd de siempre sigue completo (por si alguien lo usa) y sin marcas", "<#PAYLOAD" in cmd and "solo-" not in cmd)
n = sum(checks)
print(f"INSTALADOR {'OK' if n == len(checks) else 'FALLA'} {n}/{len(checks)}")
sys.exit(0 if n == len(checks) else 1)
