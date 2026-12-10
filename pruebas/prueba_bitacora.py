"""3.4: la bitácora guarda las últimas 20 sesiones sin crecer de más, y errores.log marca cada inicio y no crece sin fin.
Sin Qt. Correr: python3 pruebas/prueba_bitacora.py"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import diagnostico as d  # noqa: E402

ok = fail = 0


def check(name, cond):
    global ok, fail
    if cond:
        ok += 1
        print("OK  ", name)
    else:
        fail += 1
        print("FALLA", name)


def run_session(folder, n, clean=True, extra=""):
    t = d.Trace(folder, f"prueba {n}")
    t(f"marca sesion {n}", extra)
    if clean:
        t.close_clean()
    else:
        t.f.close()
        t.f = None
    return t


with tempfile.TemporaryDirectory() as tmp:
    f = Path(tmp)
    (f / "actividad.anterior.log").write_text("vieja\n", "utf-8")
    for i in range(25):
        run_session(f, i)
    hist = (f / "actividad.anteriores.log").read_text("utf-8")
    ses = d.split_sessions(hist)
    check("guarda 20 sesiones anteriores", len(ses) == 20)
    check("la más vieja guardada es la 4", "marca sesion 4 " in ses[0] and "marca sesion 3 " not in hist)
    check("la más nueva guardada es la 23", "marca sesion 23 " in ses[-1])
    check("la actual (24) está en actividad.log", "marca sesion 24" in (f / "actividad.log").read_text("utf-8"))
    check("cada sesión tiene su cabecera con fecha y versión", all(s.startswith(d.SESSION_MARK) and "INICIO prueba" in s.splitlines()[0] for s in ses))
    check("se borró el actividad.anterior.log viejo", not (f / "actividad.anterior.log").exists())

    t = run_session(f, 99, clean=False)
    t2 = d.Trace(f, "prueba 100")
    check("un cierre de golpe sigue dando cierre-anormal.log", t2.abnormal is not None and "marca sesion 99" in (f / "cierre-anormal.log").read_text("utf-8"))
    check("la sesión cortada también queda en el historial", "marca sesion 99" in d.split_sessions((f / "actividad.anteriores.log").read_text("utf-8"))[-1])
    t2.close_clean()

with tempfile.TemporaryDirectory() as tmp:
    f = Path(tmp)
    big = "x" * 1_000_000
    old = d.MAX_HISTORY_BYTES
    d.MAX_HISTORY_BYTES = 3_500_000
    for i in range(8):
        run_session(f, i, extra=big)
    size = (f / "actividad.anteriores.log").stat().st_size
    ses = d.split_sessions((f / "actividad.anteriores.log").read_text("utf-8"))
    check("el historial no pasa del tope", size <= d.MAX_HISTORY_BYTES)
    check("se tiran sesiones enteras, las más viejas", len(ses) == 3 and "marca sesion 6 " in ses[-1])
    d.MAX_HISTORY_BYTES = old

with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "errores.log"
    p.write_text(("línea de error vieja\n" * 300_000), "utf-8")
    d.trim_errors_log(p)
    data = p.read_bytes()
    check("errores.log grande se recorta", len(data) <= d.ERRORS_KEEP_BYTES + 100)
    check("el recorte empieza en una línea entera", data.decode("utf-8").splitlines()[1] == "línea de error vieja")
    p.write_text("chico\n", "utf-8")
    d.trim_errors_log(p)
    check("errores.log chico no se toca", p.read_text("utf-8") == "chico\n")

src = (Path(__file__).resolve().parent.parent / "firuplayer.py").read_text("utf-8")
check("errores.log escribe una cabecera INICIO con versión", "===== INICIO {time.strftime" in src and "trim_errors_log" in src)

print(f"\n{ok}/{ok + fail}")
sys.exit(1 if fail else 0)
