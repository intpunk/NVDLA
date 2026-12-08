#!/usr/bin/env python3
"""Minimal pure-python PDF text extractor: font-aware (ToUnicode per font),
FlateDecode, no object streams. Enough to read course handouts."""
import re, sys, zlib

def load(data):
    objs = {}
    for m in re.finditer(rb'(\d+) 0 obj(.*?)endobj', data, re.S):
        objs[int(m.group(1))] = m.group(2)
    return objs

def stream_of(body):
    s = re.search(rb'stream\r?\n(.*?)\r?\nendstream', body, re.S)
    if not s: return None
    raw = s.group(1)
    if b'FlateDecode' in body[:s.start()]:
        try: raw = zlib.decompress(raw)
        except Exception: return None
    return raw

def parse_cmap(raw):
    mp = {}
    for blk in re.findall(rb'beginbfchar(.*?)endbfchar', raw, re.S):
        for a, b in re.findall(rb'<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>', blk):
            try: mp[int(a,16)] = bytes.fromhex(b.decode()).decode('utf-16-be')
            except Exception: pass
    for blk in re.findall(rb'beginbfrange(.*?)endbfrange', raw, re.S):
        for a, b, c in re.findall(rb'<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>', blk):
            try:
                s = int(c,16)
                for i in range(int(a,16), int(b,16)+1): mp[i] = chr(s+i-int(a,16))
            except Exception: pass
    return mp

def refs(b): return [int(x) for x in re.findall(rb'(\d+) 0 R', b)]

def fontmap(objs, res_body):
    fonts = {}
    m = re.search(rb'/Font\s*(<<.*?>>|(\d+) 0 R)', res_body, re.S)
    if not m: return fonts
    fd = m.group(1)
    if m.group(2): fd = objs.get(int(m.group(2)), b'')
    for name, num in re.findall(rb'/(\w+)\s+(\d+) 0 R', fd):
        fb = objs.get(int(num), b'')
        t = re.search(rb'/ToUnicode (\d+) 0 R', fb)
        if t:
            raw = stream_of(objs.get(int(t.group(1)), b''))
            fonts[name.decode()] = parse_cmap(raw) if raw else {}
        else: fonts[name.decode()] = {}
    return fonts

def unesc(lit):
    out = bytearray(); i = 0
    while i < len(lit):
        c = lit[i]
        if c == 0x5c and i + 1 < len(lit):
            n = lit[i+1]
            if 0x30 <= n <= 0x37:
                j = i + 1; v = 0; k = 0
                while j < len(lit) and k < 3 and 0x30 <= lit[j] <= 0x37:
                    v = v*8 + lit[j]-0x30; j += 1; k += 1
                out.append(v & 255); i = j; continue
            out.append({110:10,114:13,116:9,98:8,102:12}.get(n, n)); i += 2; continue
        out.append(c); i += 1
    return bytes(out)

def dec(hx, cm, lit=None):
    b = unesc(lit) if lit is not None else bytes.fromhex(hx.decode() if len(hx) % 2 == 0 else hx.decode() + '0')
    if cm:
        w = 2 if max(cm) > 255 else 1
        return ''.join(cm.get(int.from_bytes(b[i:i+w],'big'), '') for i in range(0, len(b), w) if b[i:i+w] != bytes(w))
    return b.decode('latin-1')

def page_text(objs, body):
    res = re.search(rb'/Resources\s*(<<.*?>>\s*(?=/|>>)|(\d+) 0 R)', body, re.S)
    rb_ = body
    if res and res.group(2): rb_ = objs.get(int(res.group(2)), b'')
    fonts = fontmap(objs, rb_)
    cont = re.search(rb'/Contents\s*(\[.*?\]|(\d+) 0 R)', body, re.S)
    cids = refs(cont.group(1)) if cont else []
    txt = []
    for cid in cids:
        r = stream_of(objs.get(cid, b'')) or b''
        cm = {}
        for tok in re.finditer(rb'/(\w+)\s+[\d.]+\s+Tf|\[(.*?)\]\s*TJ|<([0-9A-Fa-f]*)>\s*Tj|\(((?:\\.|[^\\)])*)\)\s*Tj|(T\*|Td|TD|\bTm\b|\bET\b)', r, re.S):
            if tok.group(1): cm = fonts.get(tok.group(1).decode(), {})
            elif tok.group(2) is not None:
                for hx, lit, num in re.findall(rb'<([0-9A-Fa-f]*)>|\(((?:\\.|[^\\)])*)\)|(-?\d+\.?\d*)', tok.group(2)):
                    if hx: txt.append(dec(hx, cm))
                    elif lit: txt.append(dec(None, cm, lit))
                    elif num and float(num) < -200: txt.append(' ')
            elif tok.group(3) is not None: txt.append(dec(tok.group(3), cm))
            elif tok.group(4) is not None: txt.append(dec(None, cm, tok.group(4)))
            else: txt.append('\n')
    return ''.join(txt)

def main(path):
    data = open(path,'rb').read()
    objs = load(data)
    n = 0
    for k in sorted(objs):
        b = objs[k]
        if re.search(rb'/Type\s*/Page\b', b):
            n += 1
            print(f'\n===== page {n} =====')
            print(page_text(objs, b))
main(sys.argv[1])
