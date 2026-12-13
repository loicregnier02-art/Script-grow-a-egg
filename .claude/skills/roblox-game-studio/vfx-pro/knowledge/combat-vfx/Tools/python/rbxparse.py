import struct, sys, json, site
sys.path.append(site.getusersitepackages())
import zstandard

def lz4_block(src, outlen):
    dst = bytearray()
    i = 0
    n = len(src)
    while i < n:
        token = src[i]; i += 1
        lit = token >> 4
        if lit == 15:
            while True:
                b = src[i]; i += 1
                lit += b
                if b != 255: break
        dst += src[i:i+lit]; i += lit
        if i >= n: break
        off = src[i] | (src[i+1] << 8); i += 2
        ml = token & 15
        if ml == 15:
            while True:
                b = src[i]; i += 1
                ml += b
                if b != 255: break
        ml += 4
        start = len(dst) - off
        for k in range(ml):
            dst.append(dst[start + k])
    return bytes(dst)

class <your path>def __init__(s, b): s.b = b; s.p = 0
    def u8(s): v = s.b[s.p]; s.p += 1; return v
    def u16(s): v = struct.unpack_from('<H', s.b, s.p)[0]; s.p += 2; return v
    def u32(s): v = struct.unpack_from('<I', s.b, s.p)[0]; s.p += 4; return v
    def i32(s): v = struct.unpack_from('<i', s.b, s.p)[0]; s.p += 4; return v
    def f32(s): v = struct.unpack_from('<f', s.b, s.p)[0]; s.p += 4; return v
    def f64(s): v = struct.unpack_from('<d', s.b, s.p)[0]; s.p += 8; return v
    def raw(s, n): v = s.b[s.p:s.p+n]; s.p += n; return v
    def string(s): n = s.u32(); return s.raw(n)
    def interleaved(s, count, size):
        data = s.raw(count * size)
        out = []
        for i in range(count):
            out.append(bytes(data[j * count + i] for j in range(size)))
        return out
    def ints(s, count):
        out = []
        for b in s.interleaved(count, 4):
            u = int.from_bytes(b, 'big')
            out.append((u >> 1) ^ -(u & 1))
        return out
    def uints(s, count):
        return [int.from_bytes(b, 'big') for b in s.interleaved(count, 4)]
    def floats(s, count):
        out = []
        for b in s.interleaved(count, 4):
            u = int.from_bytes(b, 'big')
            u = (u >> 1) | ((u & 1) << 31)
            out.append(struct.unpack('<f', struct.pack('<I', u))[0])
        return out
    def refs(s, count):
        v = s.ints(count); acc = 0; out = []
        for x in v: acc += x; out.append(acc)
        return out

def rnd(x):
    return round(x, 4) if isinstance(x, float) else x

def dec(b):
    try: return b.decode('utf-8')
    except: return b.decode('latin-1')

def parse(path):
    data = open(path, 'rb').read()
    assert data[:8] == b'<roblox!'
    p = 32
    classes = {}
    insts = {}
    sstr = []
    parents = {}
    while p < len(data):
        name = data[p:p+4]; clen, ulen = struct.unpack_from('<II', data, p+4); p += 16
        if clen == 0:
            chunk = data[p:p+ulen]; p += ulen
        else:
            comp = data[p:p+clen]; p += clen
            if comp[:4] == b'\x28\xb5\x2f\xfd':
                chunk = zstandard.ZstdDecompressor().decompress(comp, max_output_size=ulen)
            else:
                chunk = lz4_block(comp, ulen)
        r = R(chunk)
        if name == b'END\x00': break
        if name == b'SSTR':
            r.u32(); n = r.u32()
            for _ in range(n):
                r.raw(16); sstr.append(r.string())
        elif name == b'INST':
            cid = r.u32(); cname = dec(r.string()); svc = r.u8(); cnt = r.u32()
            ids = r.refs(cnt)
            classes[cid] = (cname, ids)
            for i in ids: insts[i] = {'id': i, 'class': cname, 'props': {}}
        elif name == b'PROP':
            cid = r.u32(); pname = dec(r.string()); t = r.u8()
            cname, ids = classes[cid]; n = len(ids)
            try:
                vals = read_vals(r, t, n, sstr)
            except Exception as e:
                vals = None
            if vals is not None:
                for i, v in zip(ids, vals):
                    insts[i]['props'][pname] = v
                    insts[i].setdefault('types', {})[pname] = t
        elif name == b'PRNT':
            r.u8(); n = r.u32(); ch = r.refs(n); pa = r.refs(n)
            for c, pp in zip(ch, pa): parents[c] = pp
    for i, ins in insts.items():
        ins['parent'] = parents.get(i, -1)
        nm = ins['props'].pop('Name', '')
        ins['name'] = nm
    return insts

def read_vals(r, t, n, sstr):
    if t == 1 or t == 29:
        out = []
        for _ in range(n):
            b = r.string()
            out.append(dec(b))
        return out
    if t == 2: return [bool(r.u8()) for _ in range(n)]
    if t == 3: return r.ints(n)
    if t == 4: return [rnd(x) for x in r.floats(n)]
    if t == 5: return [rnd(r.f64()) for _ in range(n)]
    if t == 6:
        sc = r.floats(n); of = r.ints(n); return [[rnd(a), b] for a, b in zip(sc, of)]
    if t == 7:
        a = r.floats(n); b = r.floats(n); c = r.ints(n); d = r.ints(n)
        return [[rnd(w), y, rnd(x), z] for w, x, y, z in zip(a, b, c, d)]
    if t == 9 or t == 10: return [r.u8() for _ in range(n)]
    if t == 11: return r.uints(n)
    if t == 12:
        a = r.floats(n); b = r.floats(n); c = r.floats(n)
        return [[rnd(x), rnd(y), rnd(z)] for x, y, z in zip(a, b, c)]
    if t == 13:
        a = r.floats(n); b = r.floats(n); return [[rnd(x), rnd(y)] for x, y in zip(a, b)]
    if t == 14:
        a = r.floats(n); b = r.floats(n); c = r.floats(n)
        return [[rnd(x), rnd(y), rnd(z)] for x, y, z in zip(a, b, c)]
    if t == 16 or t == 30:
        rots = []
        for _ in range(n):
            idn = r.u8()
            if idn == 0: rots.append([rnd(r.f32()) for _ in range(9)])
            else: rots.append(idn)
        a = r.floats(n); b = r.floats(n); c = r.floats(n)
        if t == 30:
            r.u8(); flags = [r.u8() for _ in range(n)]
        return [{'pos': [rnd(x), rnd(y), rnd(z)], 'rot': ro} for ro, x, y, z in zip(rots, a, b, c)]
    if t == 18: return r.uints(n)
    if t == 19: return r.refs(n)
    if t == 20: return [list(struct.unpack('<hhh', r.raw(6))) for _ in range(n)]
    if t == 21:
        out = []
        for _ in range(n):
            c = r.u32(); out.append([[rnd(r.f32()), rnd(r.f32()), rnd(r.f32())] for _ in range(c)])
        return out
    if t == 22:
        out = []
        for _ in range(n):
            c = r.u32(); kp = []
            for _ in range(c):
                tt = r.f32(); a = r.f32(); b = r.f32(); cc = r.f32(); r.f32()
                kp.append([rnd(tt), rnd(a), rnd(b), rnd(cc)])
            out.append(kp)
        return out
    if t == 23: return [[rnd(r.f32()), rnd(r.f32())] for _ in range(n)]
    if t == 24:
        a = r.floats(n); b = r.floats(n); c = r.floats(n); d = r.floats(n)
        return [[rnd(w), rnd(x), rnd(y), rnd(z)] for w, x, y, z in zip(a, b, c, d)]
    if t == 26:
        a = r.raw(n); b = r.raw(n); c = r.raw(n); return [[x, y, z] for x, y, z in zip(a, b, c)]
    if t == 27:
        out = []
        for b in r.interleaved(n, 8):
            u = int.from_bytes(b, 'big'); out.append((u >> 1) ^ -(u & 1))
        return out
    if t == 28:
        idx = r.uints(n)
        return ['<sstr %d bytes>' % len(sstr[i]) if i < len(sstr) else None for i in idx]
    if t == 34:
        types = r.ints(n)
        nu = r.u32(); uris = [dec(r.string()) for _ in range(nu)]
        no = r.u32(); objs = r.refs(no) if no else []
        out = []; ui = 0
        for ty in types:
            if ty == 1 and ui < len(uris): out.append(uris[ui]); ui += 1
            else: out.append('' if ty == 0 else '<content %d>' % ty)
        return out
    return None

if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    insts = parse(src)
    with open(dst, 'w', encoding='utf-8') as f:
        json.dump(list(insts.values()), f)
    from collections import Counter
    c = Counter(i['class'] for i in insts.values())
    print(len(insts), 'instances')
    print(c.most_common(40))
