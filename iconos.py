"""Íconos de la barra de herramientas (dibujados en SVG, trazo simple)."""
from __future__ import annotations
from PySide6.QtCore import QByteArray
from PySide6.QtGui import QIcon, QPixmap

_P = {
    "abrir": '<path d="M3 6.5h6l2 2h10v10.5H3z"/>',
    "nuevo": '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/><path d="M12 11v6M9 14h6"/>',
    "guardar": '<path d="M4 4h13l3 3v13H4z"/><path d="M8 4v5h8V4"/><rect x="8" y="13" width="8" height="7"/>',
    "enviar": '<path d="M21 3 10 14"/><path d="M21 3l-7 18-4-7-7-4z"/>',
    "exportar": '<path d="M12 3v12"/><path d="M7 10l5 5 5-5"/><path d="M4 17v3h16v-3"/>',
    "deshacer": '<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
    "rehacer": '<path d="M15 14l5-5-5-5"/><path d="M20 9H9.5a5.5 5.5 0 0 0 0 11H13"/>',
    "entrada": '<path d="M10 4H6v16h4"/><path d="M12 12h8"/><path d="M17 9l3 3-3 3"/>',
    "salida": '<path d="M14 4h4v16h-4"/><path d="M4 12h8"/><path d="M9 9l3 3-3 3"/>',
    "borrar": '<path d="M4 7h16"/><path d="M9 7V4h6v3"/><path d="M6 7l1 13h10l1-13"/><path d="M10 11v6M14 11v6"/>',
    "recortar": '<path d="M7 2v15h15"/><path d="M2 7h15v15"/>',
    "cortar": '<circle cx="6" cy="17" r="3"/><circle cx="18" cy="17" r="3"/><path d="M8 15 19 3M16 15 5 3"/>',
    "copiar": '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15H4V4h11v1"/>',
    "pegar": '<rect x="5" y="4" width="14" height="17" rx="2"/><rect x="9" y="2" width="6" height="4" rx="1"/>'
             '<path d="M9 12h6M9 16h4"/>',
    "loop": '<path d="M17 2l3 3-3 3"/><path d="M4 11V9a4 4 0 0 1 4-4h12"/><path d="M7 22l-3-3 3-3"/>'
            '<path d="M20 13v2a4 4 0 0 1-4 4H4"/>',
    "todas": '<path d="M4 5v14l9-7z"/><path d="M12 5v14l9-7z"/>',
    "zoom_mas": '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/><path d="M10.5 7.5v6M7.5 10.5h6"/>',
    "zoom_menos": '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/><path d="M7.5 10.5h6"/>',
    "sin_zoom": '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
    "pantalla": '<rect x="3" y="5" width="18" height="13" rx="1"/><path d="M8 21h8"/>',
    "play": '<path d="M7 4.5v15l12.5-7.5z" fill="FILL"/>',
    "pausa": '<rect x="6" y="4.5" width="4" height="15" rx="1" fill="FILL"/><rect x="14" y="4.5" width="4" height="15" rx="1" fill="FILL"/>',
    "anterior": '<path d="M5 5v14"/><path d="M19 5v14l-10-7z" fill="FILL"/>',
    "siguiente": '<path d="M19 5v14"/><path d="M5 5v14l10-7z" fill="FILL"/>',
    "opciones": '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1"/>',
    "chat": '<path d="M4 4.5h16v11.5H10l-5 4v-4H4z"/><path d="M8.5 10.3h.01M12 10.3h.01M15.5 10.3h.01" stroke-width="2.6"/>',
    "camara": '<path d="M3 8h4l2-3h6l2 3h4v11H3z"/><circle cx="12" cy="13" r="3.6"/>',
    "pelicula": '<rect x="3" y="4" width="18" height="16" rx="1.5"/><path d="M7 4v16M17 4v16M3 8h4M3 12h4M3 16h4M17 8h4M17 12h4M17 16h4"/>',
    "claqueta": '<path d="M3 10h18v10H3z"/><path d="M3 10 4.5 5.5 20 4l1 4.5"/><path d="M8.5 5 7.5 9.7M13.5 4.6l-1 4.9M18.5 4.2l-1 5.3"/>',
    "atajos": '<rect x="2" y="6" width="20" height="12" rx="2"/>'
              '<path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 14h10"/>',
    "volumen": '<path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z" fill="FILL"/><path d="M15.5 8.5a5 5 0 0 1 0 7"/>'
               '<path d="M18.3 6a8.5 8.5 0 0 1 0 12"/>',
    "silencio": '<path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z" fill="FILL"/><path d="M16 9.5l5 5M21 9.5l-5 5"/>',
    "chinche": '<path d="M9 3h6l-1 6 3 3H7l3-3z"/><path d="M12 12v9"/>',
    "abajo": '<path d="M6 9l6 6 6-6"/>',
    "arriba": '<path d="M6 15l6-6 6 6"/>',
    "minimizar": '<path d="M5 12h14"/>',
    "maximizar": '<rect x="5" y="5" width="14" height="14"/>',
    "restaurar": '<rect x="5" y="8" width="11" height="11"/><path d="M8 8V5h11v11h-3"/>',
    "cerrar": '<path d="M5 5l14 14M19 5 5 19"/>',
    "girar": '<path d="M20 12a8 8 0 1 1-2.6-5.9"/><path d="M20 4v5h-5"/>',
    "dibujar": '<path d="M4 20l4-1 11-11-3-3L5 16z"/><path d="M14 7l3 3"/>',
    "notas": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 8h8M8 12h8M8 16h5"/>',
}


def icon(name: str, color: str | None = None) -> QIcon:
    if color is None:
        import tema
        color = tema.T["icon"]
    body = _P.get(name, "").replace("FILL", color)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="48" height="48" fill="none" '
           f'stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{body}</svg>')
    pm = QPixmap()
    pm.loadFromData(QByteArray(svg.encode()), "SVG")
    ic = QIcon(pm)
    # versión clara para el estado "activado" (Loop prendido)
    svg_on = svg.replace(color, "#141416")
    pm_on = QPixmap()
    pm_on.loadFromData(QByteArray(svg_on.encode()), "SVG")
    ic.addPixmap(pm_on, QIcon.Normal, QIcon.On)
    return ic
