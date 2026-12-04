"""Busca textos en español del código sin traducción al inglés (textos_en.EN). Uso: python3 traducciones.py archivo.py…"""
import ast, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from textos_en import EN

def literals(path):
    tree = ast.parse(open(path, encoding="utf-8").read())
    out = {}
    def add(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            out.setdefault(node.value, node.lineno)
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        f = n.func
        name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
        if name in ("_", "tr") and n.args:
            add(n.args[0])
        elif name == "_act" and len(n.args) >= 2:
            add(n.args[1])
        elif name == "_menu" and len(n.args) >= 2:
            add(n.args[1])
    return out

def missing(path):
    return {t: l for t, l in literals(path).items() if t not in EN and any(c.isalpha() for c in t)}

if __name__ == "__main__":
    for p in sys.argv[1:]:
        for t, l in sorted(missing(p).items(), key=lambda x: x[1]):
            print(f"{os.path.basename(p)}:{l}: {t!r}")
