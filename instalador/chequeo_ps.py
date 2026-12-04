import sys
s = open(sys.argv[1], encoding='utf-8-sig').read()
if ('<#' + 'PAYLOAD') in s:          # «Instalar Firu Player.cmd»: sólo la parte PowerShell
    s = s[s.index('#>')+2 : s.rindex('<#' + 'PAYLOAD')]
# (instalar.ps1, 3.3: el archivo entero es PowerShell)
i = 0; n = len(s); line = lambda k: s.count('\n', 0, k) + 1
def code(close):
    global i
    stack = []
    while i < n:
        c = s[i]
        if c == '`': i += 2; continue
        if c == '<' and s.startswith('<#', i):
            j = s.find('#>', i); assert j > 0, line(i); i = j + 2; continue
        if c == '#':
            j = s.find('\n', i); i = n if j < 0 else j; continue
        if s.startswith("@'\n", i) or s.startswith("@'\r\n", i):
            j = s.find("\n'@", i); assert j > 0, ('here', line(i)); i = j + 3; continue
        if s.startswith('@"\n', i) or s.startswith('@"\r\n', i):
            j = s.find('\n"@', i); assert j > 0, ('here', line(i)); i = j + 3; continue
        if c == "'":
            i += 1
            while True:
                assert i < n, 'sq'
                if s[i] == "'" and s[i+1:i+2] == "'": i += 2; continue
                if s[i] == "'": i += 1; break
                i += 1
            continue
        if c == '"':
            start = i; i += 1
            while True:
                assert i < n, ('dq', line(start))
                if s[i] == '`': i += 2; continue
                if s[i] == '"': i += 1; break
                if s.startswith('$(', i): i += 2; code(')'); continue
                i += 1
            continue
        if c in '({[': stack.append((c, i)); i += 1; continue
        if c in ')}]':
            if not stack:
                if close and c == close: i += 1; return
                raise SystemExit(f'cierre sobrante {c} línea {line(i)}')
            o, k = stack.pop()
            if '({['.index(o) != ')}]'.index(c): raise SystemExit(f'{o} de línea {line(k)} cerrado con {c} en línea {line(i)}')
            i += 1; continue
        i += 1
    if stack: raise SystemExit(f'sin cerrar: {stack[-1][0]} línea {line(stack[-1][1])}')
code(None); print('balance OK')
