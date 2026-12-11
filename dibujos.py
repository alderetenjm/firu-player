"""Dibujos de FiruPlayer 2.0: el modelo (sin Qt).

Un Dibujo es de UN cuadro y es inmutable (cada cambio arma uno nuevo: así el deshacer copia sólo referencias).
Se guarda en Doc.drawings con la clave (uid del tramo, cuadro en el original): queda pegado a la imagen aunque
se corte o se pegue (ver edicion.Doc.key_at_frame / frame_of_key).

Coordenadas: x e y divididas por el ANCHO de la película (y va de 0 a alto/ancho). Así un dibujo se escala al
ancho de cualquier otro video sin cuentas extra. Los grosores y tamaños de letra también van divididos por el ancho.

Trazos (ops):
    ("lapiz", color "#rrggbb", grosor, ((x, y), ...))
    ("goma", grosor, ((x, y), ...))
    ("flecha", color, grosor, (x1, y1, x2, y2))
    ("texto", color, tamaño, reborde: bool, x, y, "texto")
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, replace

FORMAT = "firudibujos"
FORMAT_VERSION = 2                                     # 3.5: cada dibujo con su duración (el 1 se sigue leyendo)
MAX_CUADROS = 9999
EXT = ".firudibujos"
TEXT_SIZES = (0.025, 0.035, 0.05, 0.07, 0.1)          # 5 tamaños de letra (fracción del ancho)


@dataclass(frozen=True)
class Dibujo:
    ops: tuple = ()
    nota: str = ""
    opacidad: float = 1.0
    cuadros: int = 1                 # 3.5: cuántos cuadros dura (del original; ver edicion.Doc.drawing_intervals)
    hasta_fin_clip: bool = False     # 3.5: dura hasta el final de su tramo, aunque el tramo cambie de largo

    @property
    def vacio(self) -> bool:
        """Sin trazos que se vean (sólo goma no cuenta) y sin nota."""
        return not self.nota.strip() and all(op[0] == "goma" for op in self.ops)

    def con_trazo(self, op) -> "Dibujo":
        return replace(self, ops=self.ops + (op,))

    def con_nota(self, nota: str) -> "Dibujo":
        return replace(self, nota=nota)

    def con_duracion(self, cuadros: int, hasta_fin_clip: bool | None = None) -> "Dibujo":
        fin = self.hasta_fin_clip if hasta_fin_clip is None else bool(hasta_fin_clip)
        return replace(self, cuadros=max(1, min(MAX_CUADROS, int(cuadros))), hasta_fin_clip=fin)

    def con_opacidad(self, o: float) -> "Dibujo":
        return replace(self, opacidad=max(0.05, min(1.0, float(o))))

    def junto_con(self, otro: "Dibujo") -> "Dibujo":
        nota = "\n".join(n for n in (self.nota.strip(), otro.nota.strip()) if n)
        return replace(self, ops=self.ops + otro.ops, nota=nota)

    def corrido(self, dy: float) -> "Dibujo":
        """El mismo dibujo corrido dy para abajo (al importar en un video de otra proporción: queda centrado)."""
        if not dy:
            return self
        ops = []
        for op in self.ops:
            k = op[0]
            if k in ("lapiz", "goma"):
                pts = tuple((x, y + dy) for x, y in op[-1])
                ops.append(op[:-1] + (pts,))
            elif k == "flecha":
                x1, y1, x2, y2 = op[3]
                ops.append(op[:3] + ((x1, y1 + dy, x2, y2 + dy),))
            elif k == "texto":
                ops.append(op[:5] + (op[5] + dy, op[6]))
            else:
                ops.append(op)
        return replace(self, ops=tuple(ops))

    def mapeado(self, f, k: float = 1.0) -> "Dibujo":
        """El mismo dibujo con cada punto llevado por f(x, y) -> (x, y) (3.0: girar, espejar, otro tamaño de película).
        k escala grosores y tamaños de letra. El texto cambia de lugar pero NO se gira ni se invierte: sigue derecho."""
        ops = []
        for op in self.ops:
            kind = op[0]
            if kind == "lapiz":
                ops.append(("lapiz", op[1], op[2] * k, tuple(f(x, y) for x, y in op[3])))
            elif kind == "goma":
                ops.append(("goma", op[1] * k, tuple(f(x, y) for x, y in op[2])))
            elif kind == "flecha":
                x1, y1, x2, y2 = op[3]
                ops.append(("flecha", op[1], op[2] * k, (*f(x1, y1), *f(x2, y2))))
            elif kind == "texto":
                ops.append(("texto", op[1], op[2] * k, op[3], *f(op[4], op[5]), op[6]))
            else:
                ops.append(op)
        return replace(self, ops=tuple(ops))

    def puntos(self) -> int:
        """Cantidad aproximada de datos (para calcular cuánta memoria ocupa el historial)."""
        n = 0
        for op in self.ops:
            n += len(op[-1]) if op[0] in ("lapiz", "goma") else 4
        return n + len(self.nota) // 8


# --------------------------------------------------------------------------- JSON
def _op_to_json(op) -> list:
    k = op[0]
    if k in ("lapiz", "goma"):
        return list(op[:-1]) + [[[round(x, 5), round(y, 5)] for x, y in op[-1]]]
    if k == "flecha":
        return list(op[:3]) + [[round(v, 5) for v in op[3]]]
    return list(op)


def _op_from_json(d) -> tuple:
    k = d[0]
    if k == "lapiz":
        return ("lapiz", str(d[1]), float(d[2]), tuple((float(x), float(y)) for x, y in d[3]))
    if k == "goma":
        return ("goma", float(d[1]), tuple((float(x), float(y)) for x, y in d[2]))
    if k == "flecha":
        return ("flecha", str(d[1]), float(d[2]), tuple(float(v) for v in d[3]))
    if k == "texto":
        return ("texto", str(d[1]), float(d[2]), bool(d[3]), float(d[4]), float(d[5]), str(d[6]))
    raise ValueError(f"trazo desconocido: {k}")


def dibujo_to_json(d: Dibujo) -> dict:
    j = {"nota": d.nota, "opacidad": d.opacidad, "trazos": [_op_to_json(o) for o in d.ops]}
    if d.cuadros != 1:
        j["cuadros"] = int(d.cuadros)
    if d.hasta_fin_clip:
        j["hasta_fin_clip"] = True
    return j


def dibujo_from_json(j: dict) -> Dibujo:
    ops = []
    for o in j.get("trazos", []):
        try:
            ops.append(_op_from_json(o))
        except (ValueError, IndexError, TypeError):
            continue                     # un trazo de una versión más nueva: se saltea
    try:
        n = max(1, min(MAX_CUADROS, int(j.get("cuadros", 1) or 1)))
    except (TypeError, ValueError):
        n = 1
    return Dibujo(tuple(ops), str(j.get("nota", "")), float(j.get("opacidad", 1.0)), n,
                  bool(j.get("hasta_fin_clip", False)))


class FormatoError(Exception):
    pass


def exportar(path: str, items: list[tuple[int, Dibujo]], origen: dict):
    """Guardar «sólo los dibujos»: [(cuadro global desde 0, Dibujo)] + datos del video de origen."""
    data = {"app": "Firu Player", "formato": FORMAT, "version": FORMAT_VERSION, "origen": origen,
            "dibujos": [dict(cuadro=k, **dibujo_to_json(d)) for k, d in items if not d.vacio]}
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def importar(path: str) -> tuple[dict, list[tuple[int, Dibujo]]]:
    try:
        data = json.loads(open(path, encoding="utf-8").read())
    except (OSError, ValueError) as e:
        raise FormatoError(str(e))
    if not isinstance(data, dict) or data.get("formato") != FORMAT:
        raise FormatoError("no es un archivo de dibujos de FiruPlayer")
    if int(data.get("version", 0)) > FORMAT_VERSION:
        raise FormatoError("es de una versión más nueva de FiruPlayer")
    items = []
    for j in data.get("dibujos", []):
        try:
            items.append((int(j["cuadro"]), dibujo_from_json(j)))
        except (KeyError, ValueError, TypeError):
            continue
    return dict(data.get("origen") or {}), items


# --------------------------------------------------------------------------- recuperación
def guardar_recuperacion(path: str, segments: list, drawings: dict, extra: dict):
    """Lo necesario para rearmar la ventana si el programa se cuelga: tramos (con su uid) y dibujos."""
    from dataclasses import asdict
    data = {"app": "Firu Player", "formato": "recuperacion", "version": 1, **extra,
            "tramos": [asdict(s) for s in segments],
            "dibujos": [dict(uid=k[0], n=k[1], **dibujo_to_json(d)) for k, d in drawings.items() if not d.vacio]}
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, path)


def leer_recuperacion(path: str) -> dict:
    data = json.loads(open(path, encoding="utf-8").read())
    if data.get("formato") != "recuperacion":
        raise FormatoError("no es un archivo de recuperación")
    data["dibujos"] = {(int(j["uid"]), int(j["n"])): dibujo_from_json(j) for j in data.get("dibujos", [])}
    return data
