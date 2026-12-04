"""Idioma de Firu Player: español (como está escrito el código) o inglés.

Los textos se escriben en español dentro de _("..."). Con el idioma en inglés, _() busca la traducción en EN
(textos_en.py); si no la encuentra, deja el español. El idioma se elige al arrancar (Preferencias → General) y vale
hasta que se vuelve a abrir el programa.
"""
from __future__ import annotations

LANG = "es"


def system_language() -> str:
    """'es' si Windows está en español; 'en' para cualquier otro idioma."""
    try:
        from PySide6.QtCore import QLocale
        name = QLocale.system().name().lower()
    except Exception:
        name = ""
    return "es" if name.startswith("es") else "en"


def resolve(choice: str | None) -> str:
    """De la preferencia ('sistema', 'es', 'en') al idioma que se usa."""
    if choice in ("es", "en"):
        return choice
    return system_language()


def set_language(lang: str):
    global LANG
    LANG = "en" if lang == "en" else "es"


def _(text: str) -> str:
    if LANG == "en":
        from textos_en import EN
        return EN.get(text, text)
    return text


def tr(text: str, **kw) -> str:
    """_() con datos: tr("Listo: {name}", name=...)."""
    return _(text).format(**kw)
