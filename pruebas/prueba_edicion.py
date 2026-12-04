import os, sys
import sys, os, locale
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import firuplayer as g
_o=g.mpv.MPV.__init__
def _i(self,*a,**k):
    k["ao"]="null"; _o(self,*a,**k)
g.mpv.MPV.__init__=_i
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QTimer
QMessageBox.information = staticmethod(lambda *a, **k: print("INFO:", a[2] if len(a)>2 else a))
QMessageBox.warning = staticmethod(lambda *a, **k: print("WARN:", a[2] if len(a)>2 else a))
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
app = QApplication(sys.argv); app.setStyleSheet(g.STYLE)
locale.setlocale(locale.LC_NUMERIC, "C"); g.STORE = g.Store()
w = g.new_window()
seq = []; T = [0]
def at(f, dt=500): T[0] += dt; QTimer.singleShot(T[0], f)
def shot(n): w.grab().save(f"v2_{n}.png"); print("shot", n)
def st(tag): print(tag, "| frame", w.doc.global_frame(w.position()), "/", w.doc.total_frames(), "| segs",
                  [(os.path.basename(s.path), round(s.start*s.fps,1), round(s.end*s.fps,1)) for s in w.doc.segments], "| sel", w.sel and [round(x*24,2) for x in w.sel])
at(lambda: shot("1_inicio"), 1200)
at(lambda: w.load_path("work.mov"), 300)
at(lambda: (w.__setattr__("_x",0), w.player.__setattr__("pause", True)), 1200)
at(lambda: w.go_to_frame(10), 400)
at(lambda: (w.mark_in(), w.go_to_frame(19)), 600)
at(lambda: (w.mark_out(), st("I/O")), 600)
at(lambda: shot("2_seleccion"), 300)
at(lambda: (w.cut(), st("cortado")), 400)
at(lambda: (w.go_to_frame(0)), 800)
at(lambda: (w.paste(), st("pegado al principio")), 600)
at(lambda: (w.go_to_frame(5), ), 900)
at(lambda: (w.clear_selection(), w.delete(), st("borrado cuadro 5")), 600)
at(lambda: (w.undo(), st("deshacer")), 900)
at(lambda: (w.append_paths(["plano2.mp4"]), st("sumado plano2")), 900)
def scrub():
    n=[0]; orig=w._after_seek
    def cnt(): n[0]+=1; orig()
    w._restart.disconnect(); w._restart.connect(cnt)
    w._scrub_start()
    for i in range(20): QTimer.singleShot(i*50, lambda i=i: w._scrub_to(0.2*i))
    QTimer.singleShot(1100, lambda: (w.timeline.__setattr__('position',4.2), w._scrub_end(), print("imagenes mostradas durante el arrastre:", n[0])))
at(scrub, 1200)
at(lambda: (w.go_to_frame(84), shot("3_union")), 1800)
at(lambda: st("en la union"), 700)
at(lambda: (w._save_edit_to("prueba.gabyedit"), print("guardado", w.windowTitle())), 300)
at(lambda: w._run_export("whatsapp", "v2_whatsapp.mp4"), 300)
# nueva ventana: pegar en vacía
def newpaste():
    global w2
    w.select_all(); w.copy()
    w2 = g.new_window(); QTimer.singleShot(800, lambda: (w2.paste(), print("w2 frames", w2.doc.total_frames())))
at(newpaste, 6000)
at(lambda: w2.grab().save("v2_4_nueva.png"), 1800)
# sobrescribir (work.mov) desde otra ventana con un recorte
def over():
    global w3
    w3 = g.new_window(); w3.load_path("work.mov")
    QTimer.singleShot(1000, lambda: (w3.player.__setattr__("pause", True), w3.go_to_frame(0)))
    QTimer.singleShot(1600, w3.mark_in)
    QTimer.singleShot(1700, lambda: w3.go_to_frame(23))
    QTimer.singleShot(2300, lambda: (w3.mark_out(), w3.trim_to_selection(), w3.overwrite()))
at(over, 500)
at(lambda: None, 2000)
at(lambda: print("work.mov ahora:", os.popen("ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames,codec_name -of csv=p=0 work.mov").read().strip(), "| ventana:", w3.doc.total_frames(), w3.doc.modified), 6000)
at(lambda: (w.doc.__setattr__('modified', False), w2.doc.__setattr__('modified', False), app.quit()), 500)
app.exec()
