import base64, io, sys, time, zipfile
from pathlib import Path
src = Path(sys.argv[1]); out = Path(sys.argv[2])
VERSION = "3.5 beta"
# fecha y hora de compilación (la muestra Ayuda → Acerca de). Siempre hora de Argentina; si no se puede, la hora local
# y BUILD_TZ lo dice, para que Acerca de no afirme una zona que no es.
BUILD_TZ = "America/Argentina/Buenos_Aires"
try:
    from datetime import datetime
    from zoneinfo import ZoneInfo
    BUILD = datetime.now(ZoneInfo(BUILD_TZ)).strftime("%Y-%m-%d %H:%M")
except Exception:
    BUILD = time.strftime("%Y-%m-%d %H:%M")
    BUILD_TZ = "local"
(src / "version_build.py").write_text(f'VERSION = "{VERSION}"\nBUILD = "{BUILD}"\nBUILD_TZ = "{BUILD_TZ}"\n', encoding="utf-8")
files = ["firuplayer.py","edicion.py","formatos.py","miniaturas.py","whatsapp.py","tema.py","iconos.py",
         "idioma.py","textos_en.py","dibujos.py","dibujo_vista.py","bienvenida.py","diagnostico.py","version_build.py",
         "exportar.py","sonido.py","recorte.py","icono.ico","icono.png","perro.png","LEEME.md","requirements.txt","LICENSE","THIRD-PARTY-LICENSES.md"]
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for f in files: z.write(src / f, f)
    z.write(Path(__file__).parent / "iniciar.pyw", "iniciar.pyw")
b64 = base64.b64encode(buf.getvalue()).decode()
b64 = "\n".join(b64[i:i+100] for i in range(0, len(b64), 100))
import re
tpl = (Path(__file__).parent / "instalador_plantilla.cmd").read_text(encoding="utf-8")
tpl = tpl.replace("@@VERSION@@", VERSION).replace("@@BUILD@@", BUILD)


def variante(t: str, quitar: str) -> str:
    """Saca los bloques «# <solo-X>» … «# </solo-X>» de la otra variante y deja sólo las marcas de la propia."""
    t = re.sub(rf"(?ms)^[ \t]*# <solo-{quitar}>\n.*?^[ \t]*# </solo-{quitar}>\n", "", t)
    t = re.sub(r"(?m)^[ \t]*# </?solo-(cmd|ps1)>\n", "", t)
    assert "solo-" not in t, "quedó una marca solo-"
    return t


# 1) «Instalar.FiruPlayer.cmd»: un solo archivo (CMD + PowerShell con los archivos adentro en base64), como siempre
t = variante(tpl, "ps1").replace("@@PAYLOAD@@", b64)
assert "@@" not in t
head = t.split("#>", 1)[0]; head.encode("ascii")          # la parte CMD tiene que ser ASCII
t = t.replace("\r\n", "\n").replace("\n", "\r\n")         # CMD necesita CRLF
out.write_bytes(t.encode("utf-8"))                        # sin BOM (rompería la 1ª línea de CMD)
print(out, out.stat().st_size, "bytes")

# 2) 3.3: para el .exe, un script PowerShell común (instalar.ps1) y un zip común al lado (app.zip): sin la parte CMD,
#    sin base64, sin Invoke-Expression ni -EncodedCommand (los antivirus confunden eso con programas maliciosos)
ps = variante(tpl, "cmd")
body = ps.split("#>", 1)[1]
body = body[:body.rindex("<#PAYLOAD")]
shim = """# Instalador de FiruPlayer (lo abre «Instalar.FiruPlayer.X.Y.beta.exe»: instalar.ps1 + app.zip en la misma carpeta)
# Argumentos: [/desinstalar] [carpeta] [opciones]  (los usa también la vuelta con permisos de administrador)
# (siempre se pisan: FiruPlayer abierto por el instalador hereda este entorno y otro instalador no debe usarlo)
$env:GP_SELF = $PSCommandPath
$__a = @($args) + @('-', '-', '-')
$env:GP_ARGS    = if ($__a[0] -and $__a[0] -ne '-') { [string]$__a[0] } else { $null }
$env:GP_CARPETA = if ($__a[1] -and $__a[1] -ne '-') { [string]$__a[1] } else { $null }
$env:GP_OPC     = if ($__a[2] -and $__a[2] -ne '-') { [string]$__a[2] } else { $null }
"""
ps1 = shim + body
assert "@@" not in ps1
for bad in ("Invoke-Expression", "FromBase64String", "EncodedCommand", "ExecutionPolicy Bypass", "PAYLOAD"):
    assert bad not in ps1, bad
ps1 = ps1.replace("\r\n", "\n").replace("\n", "\r\n")
ps1_out = out.with_name("instalar.ps1")
ps1_out.write_bytes(b"\xef\xbb\xbf" + ps1.encode("utf-8"))   # con BOM: Windows PowerShell 5.1 lee sin BOM como ANSI
zip_out = out.with_name("app.zip")
zip_out.write_bytes(buf.getvalue())
print(ps1_out, ps1_out.stat().st_size, "bytes;", zip_out, zip_out.stat().st_size, "bytes")
