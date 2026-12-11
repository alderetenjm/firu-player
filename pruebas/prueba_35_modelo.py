"""3.5 beta: duración de los dibujos (modelo, sin ventana) y sincro que aprende (funciones puras).
Criterios: docs/specs/2026-12-duracion-dibujos/SPEC.md (CA-1..4, CA-7 .srt, CA-8, CA-9).
Correr desde pruebas/videos:  python3 ../prueba_35_modelo.py   → "M35 OK n/n"
"""
import json, os, sys, tempfile
from fractions import Fraction
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import edicion as E
import dibujos as D

checks = []
def check(name, ok, extra=""):
    checks.append((name, bool(ok)))
    print(("OK   " if ok else "FALLA"), name, extra)

lapiz = ("lapiz", "#ff0000", 0.01, ((0.1, 0.1), (0.2, 0.2)))

def nuevo(path="plano2.mp4"):
    doc = E.Doc()
    doc.segments = [E.segment_for_file(path)]                  # plano2: 72 cuadros a 24
    return doc

def t(doc, k):
    g = 0.0
    for sg in doc.segments:
        c = sg.frame_count()
        if k < c:
            return g + (sg.first_frame() + k + 0.01) / sg.fps - sg.start
        k -= c
        g += sg.dur
    return g

def borrar(doc, k0, k1):
    """Borra los cuadros globales k0..k1 (incluidos)."""
    doc.change(doc.without(doc.cut_before(t(doc, k0)), doc.cut_after(t(doc, k1))))

def cubre(doc, key):
    return [k for k in range(doc.total_frames()) if any(kk == key for kk, _d in doc.drawings_at(k))]

E.Doc.long_mode = "imagen"

# --- CA-1: duración
doc = nuevo()
k10 = doc.key_at_frame(10)
doc.change_drawings({k10: D.Dibujo((lapiz,), "nota").con_duracion(5)})
check("CA-1 dibujo de 5 cuadros en el 10 se ve en 10..14", cubre(doc, k10) == [10, 11, 12, 13, 14], str(cubre(doc, k10)))
check("CA-1 drawing_spans dice inicio 10 y fin 15", doc.drawing_spans()[0][:2] == (10, 15))
check("CA-1 un dibujo sin duración dura 1 (como antes)", D.Dibujo((lapiz,)).cuadros == 1)
check("CA-1 la duración tiene tope", D.Dibujo().con_duracion(10 ** 6).cuadros == D.MAX_CUADROS
      and D.Dibujo().con_duracion(0).cuadros == 1)
n_undo = len(doc.undo_stack)
doc.change_drawings({k10: doc.drawings[k10].con_duracion(8)})
check("CA-1 cambiar la duración es un paso de deshacer", len(doc.undo_stack) == n_undo + 1)
doc.undo()
check("CA-1 deshacer vuelve a 5", doc.drawings[k10].cuadros == 5)

# --- CA-2: todo el clip
doc = nuevo()
k20 = doc.key_at_frame(20)
doc.change_drawings({k20: D.Dibujo((lapiz,)).con_duracion(1, True)})
check("CA-2 todo el clip: del 20 al último (71)", cubre(doc, k20) == list(range(20, 72)))
otro = E.segment_for_file("plano2.mp4")
doc.change(doc.segments + [otro])
check("CA-2 pegar otro clip después: no lo cubre", cubre(doc, k20) == list(range(20, 72)), str(len(cubre(doc, k20))))
borrar(doc, 60, 71)
check("CA-2 acortar el clip: llega hasta su nuevo final", cubre(doc, k20) == list(range(20, 60)))

# --- CA-3: cruces
doc = nuevo()
kA, kB = doc.key_at_frame(10), doc.key_at_frame(15)
doc.change_drawings({kA: D.Dibujo((lapiz,), "A").con_duracion(10)})
check("CA-3 edit_key en un cuadro cubierto da el dibujo largo", doc.edit_key(14) == kA)
check("CA-3 edit_key en un cuadro libre da la clave del cuadro", doc.edit_key(30) == doc.key_at_frame(30))
doc.change_drawings({**doc.drawings, kB: D.Dibujo((lapiz,), "B").con_duracion(3)})
at = doc.drawings_at(16)
check("CA-3 dos dibujos que se pisan: se ven los dos", [k for k, _d in at] == [kA, kB])
check("CA-3 el que empieza después queda arriba y es el que se edita", doc.edit_key(16) == kB)
check("CA-3 después del cruce vuelve al largo", doc.edit_key(19) == kA)
d = doc.drawings[doc.edit_key(12)]
doc.change_drawings({**doc.drawings, doc.edit_key(12): d.con_trazo(lapiz)})
check("CA-3 dibujar sobre un cuadro cubierto no crea un dibujo nuevo", len(doc.drawings) == 2
      and len(doc.drawings[kA].ops) == 2)

# --- CA-4: cortes
doc = nuevo()
k10 = doc.key_at_frame(10)
doc.change_drawings({k10: D.Dibujo((lapiz,)).con_duracion(10)})
borrar(doc, 13, 14)
check("CA-4 imagen: 10 cuadros menos 2 borrados se ven 8", len(cubre(doc, k10)) == 8, str(cubre(doc, k10)))
E.Doc.long_mode = "cuadros"
check("CA-4 cuadros: mantiene 10", len(cubre(doc, k10)) == 10 and cubre(doc, k10)[0] == 10)
E.Doc.long_mode = "imagen"
borrar(doc, 10, 10)
check("CA-4 borrar el primer cuadro: arranca en el que sigue (sigue en el cuadro 10 de la película)",
      doc.drawing_spans()[0][0] == 10 and len(cubre(doc, k10)) == 7)
check("CA-4 la clave no cambia (sigue pegado a la imagen)", list(doc.drawings) == [k10])
borrar(doc, 0, 30)
check("CA-4 borrar todos sus cuadros: no se ve", doc.drawing_spans() == [] and k10 in doc.drawings)

# --- CA-7: subtítulo del largo del dibujo
fps = Fraction(24)
srt = E.srt_text({10: "a", 40: "b"}, fps, total=72, frames=1, lens={10: 10})
check("CA-7 nota de un dibujo de 10 cuadros dura 10", "00:00:00,417 --> 00:00:00,833" in srt, srt.split("\n")[1])
srt = E.srt_text({10: "a", 40: "b"}, fps, total=72, frames=15, lens={10: 10})
check("CA-7 con mínimo 15 dura 15", "00:00:00,417 --> 00:00:01,042" in srt, srt.split("\n")[1])
srt = E.srt_text({10: "a", 15: "b"}, fps, total=72, frames=1, lens={10: 10})
check("CA-7 sin pisar la nota siguiente", "00:00:00,417 --> 00:00:00,625" in srt, srt.split("\n")[1])
check("CA-7 note_end con largo y final", E.note_end(70, [70], 1, 72, 10) == 72)

# --- CA-8: archivos
tmp = tempfile.mkdtemp()
f2 = os.path.join(tmp, "d.firudibujos")
D.exportar(f2, [(5, D.Dibujo((lapiz,), "x").con_duracion(12)), (30, D.Dibujo((lapiz,)).con_duracion(1, True))],
           {"ancho": 1280, "alto": 720})
data = json.load(open(f2, encoding="utf-8"))
check("CA-8 .firudibujos formato 2", data["version"] == 2)
_m, items = D.importar(f2)
check("CA-8 ida y vuelta de la duración", items[0][1].cuadros == 12 and items[1][1].hasta_fin_clip)
data["version"] = 1
for j in data["dibujos"]:
    j.pop("cuadros", None); j.pop("hasta_fin_clip", None)
f1 = os.path.join(tmp, "v1.firudibujos")
json.dump(data, open(f1, "w", encoding="utf-8"))
_m, items = D.importar(f1)
check("CA-8 el formato 1 se lee con 1 cuadro", all(d.cuadros == 1 and not d.hasta_fin_clip for _k, d in items))
data["version"] = 3
json.dump(data, open(f1, "w", encoding="utf-8"))
try:
    D.importar(f1); ok = False
except D.FormatoError:
    ok = True
check("CA-8 un formato más nuevo se rechaza", ok)

doc = nuevo()
k10 = doc.key_at_frame(10)
doc.change_drawings({k10: D.Dibujo((lapiz,), "n").con_duracion(7), doc.key_at_frame(40): D.Dibujo((lapiz,)).con_duracion(1, True)})
fe = os.path.join(tmp, "e.firuedit")
doc.save_edit(fe)
check("CA-8 .firuedit versión 5 con dibujos largos", json.load(open(fe, encoding="utf-8"))["version"] == 5)
doc2, _miss = E.Doc.load_edit(os.path.abspath(fe))
ds = sorted(doc2.drawings.values(), key=lambda d: d.cuadros)
check("CA-8 .firuedit ida y vuelta", [d.cuadros for d in ds] == [1, 7] and ds[0].hasta_fin_clip)
doc3 = nuevo()
doc3.change_drawings({doc3.key_at_frame(3): D.Dibujo((lapiz,))})
doc3.save_edit(fe)
check("CA-8 sin dibujos largos sigue siendo versión 4", json.load(open(fe, encoding="utf-8"))["version"] == 4)
fr = os.path.join(tmp, "r.json")
D.guardar_recuperacion(fr, doc.segments, doc.drawings, {})
rec = D.leer_recuperacion(fr)
check("CA-8 recuperación ida y vuelta", rec["dibujos"][k10].cuadros == 7)

# --- CA-9: sincro que aprende (funciones puras de firuplayer)
try:
    import firuplayer as g
    check("CA-9 aprende: 12 cuadros atrás a 30 cps -> 0,5 s", abs(g.sync_learn_lead(0.1, -12, 30) - 0.5) < 1e-9)
    check("CA-9 tope 1 s y piso 0,1 s", g.sync_learn_lead(0.9, -30, 30) == 1.0 and g.sync_learn_lead(0.2, 30, 30) == 0.1)
    check("CA-9 quedó adelantada: apunta menos", abs(g.sync_learn_lead(0.5, 3, 30) - 0.4) < 1e-9)
    check("CA-9 salto que no ayudó", not g.sync_jump_helped(-12, -12) and g.sync_jump_helped(-12, -2))
    check("CA-9 sin salto: corrige con la velocidad aunque haya 12 cuadros",
          g.sync_action(-12, 8, True) == "velocidad" and g.sync_action(-12, 8, False) == "salto")
    check("CA-9 con 12 cuadros la velocidad va al tope", abs(g.sync_speed_factor(-12, False) - 1.08) < 1e-9)
    # --- revisión: exportar con otros cps (dos dibujos en el mismo cuadro exportado; el último cuadro de uno largo)
    A = D.Dibujo((lapiz,), "a")
    B = D.Dibujo((lapiz,), "b")
    spans = [(1, 2, (1, 1), A, [(1, 2)]), (2, 3, (1, 2), B, [(2, 3)])]
    kmap = {0: 0, 1: 1, 2: 1, 3: 2}                     # 60 cps en una película de 30: los cuadros 1 y 2 van al 1
    pieces, notes, _l, _s = g.overlay_pieces(g.out_spans(spans, kmap, 3))
    check("revisión: dos dibujos en el mismo cuadro exportado se componen y las notas se juntan",
          len(pieces) == 1 and len(pieces[0][2]) == 2 and notes == {1: "a\nb"}, f"{pieces} {notes}")
    kmap = {0: 0, 1: 1, 2: 2, 3: 4, 4: 5}               # 24 cps en una de 30: el cuadro 2 ocupa los exportados 2 y 3
    os_ = g.out_spans([(0, 3, (1, 0), A.con_duracion(3), [(0, 3)])], kmap, 6)
    check("revisión: un dibujo largo no pierde su último cuadro exportado al subir los cps", os_[0][4] == [(0, 4)],
          str(os_[0][4]))
    it = g.saved_items([(0, 3, (1, 0), A, [(0, 3), (5, 7)])], 7)
    check("revisión: un dibujo partido se guarda en dos pedazos; «todo el clip» sólo si llega al final",
          [(k, d.cuadros) for k, d in it] == [(0, 3), (5, 2)])
except ImportError as e:
    check("CA-9 importar firuplayer", False, repr(e))

ok = sum(1 for _n, v in checks if v)
print(("M35 OK" if ok == len(checks) else "M35 FALLARON"), f"{ok}/{len(checks)}")
sys.exit(0 if ok == len(checks) else 1)
