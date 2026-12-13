import json, sys, re, struct, statistics as st
from collections import Counter, defaultdict
sys.path.insert(0, sys.argv[1] + '/../tools')

out = sys.argv[1]
keys = sys.argv[2:]
vfx = {'ParticleEmitter', 'Beam', 'Trail'}
holders = {'Part', 'MeshPart', 'Model', 'Attachment', 'WedgePart', 'UnionOperation', 'Bone'}
orient = ['Cam', 'CamUp', 'VelPar', 'VelPerp']
shape = ['Box', 'Sphere', 'Cyl', 'Disc']
inout = ['out', 'in', 'inout']
style = ['vol', 'surf']
dirs = ['Right', 'Top', 'Back', 'Left', 'Bottom', 'Front']
fbl = ['', '2x2', '4x4', '8x8', 'custom']
fbm = ['loop', 'oneshot', 'pingpong', 'random']
texmode = ['stretch', 'wrap', 'static']

def texid(t):
    if not isinstance(t, str): return '-'
    m = re.search(r'(\d{5,})', t)
    return m.group(1) if m else (t.replace('rbxasset://textures/', '') or '-')

def attrs(s):
    if not isinstance(s, str): return {}
    try: b = s.encode('latin-1')
    except Exception: b = s.encode('utf-8', 'replace')
    o = {}
    try:
        n = struct.unpack_from('<I', b, 0)[0]; p = 4
        for _ in range(n):
            l = struct.unpack_from('<I', b, p)[0]; p += 4
            nm = b[p:p+l].decode('latin-1'); p += l
            t = b[p]; p += 1
            if t == 6: v = round(struct.unpack_from('<d', b, p)[0], 3); p += 8
            elif t == 5: v = round(struct.unpack_from('<f', b, p)[0], 3); p += 4
            elif t == 3: v = bool(b[p]); p += 1
            elif t == 2:
                l2 = struct.unpack_from('<I', b, p)[0]; p += 4; v = b[p:p+l2].decode('latin-1'); p += l2
            else: break
            o[nm] = v
    except Exception: pass
    return o

def f(x):
    if isinstance(x, float):
        if abs(x) >= 100: return '%d' % round(x)
        return ('%.2f' % x).rstrip('0').rstrip('.')
    return str(x)

def seq(s, maxk=6):
    if not isinstance(s, list) or not s: return '?'
    vals = [k[1] for k in s]
    if len(set(vals)) == 1 and all(len(k) < 3 or k[2] == 0 for k in s): return f(vals[0])
    if len(s) > maxk:
        idx = sorted(set([0, len(s) - 1] + [round(i * (len(s) - 1) / (maxk - 1)) for i in range(maxk)]))
        s = [s[i] for i in idx]
    parts = []
    for k in s:
        e = ('~' + f(k[2])) if len(k) > 2 and k[2] else ''
        parts.append('%s:%s%s' % (f(k[0]), f(k[1]), e))
    return '(' + ' '.join(parts) + ')'

def hexc(c):
    return '%02x%02x%02x' % tuple(max(0, min(255, round(v * 255))) for v in c)

def cseq(s):
    if not isinstance(s, list) or not s: return '?'
    cols = [hexc(k[1:4]) for k in s]
    if len(set(cols)) == 1: return cols[0]
    if len(cols) > 4: cols = [cols[0], cols[len(cols) // 2], cols[-1]]
    return '>'.join(cols)

def rng(r):
    if not isinstance(r, list): return '?'
    return f(r[0]) if r[0] == r[1] else f(r[0]) + '-' + f(r[1])

def vec(v):
    if not isinstance(v, list): return ''
    return ','.join(f(x) for x in v)

def emitter_line(i, a):
    p = i['props']
    bits = [i['name'] or '?', '[%s]' % texid(p.get('Texture') or p.get('TextureContent'))]
    bits.append('L=' + rng(p.get('Lifetime')))
    bits.append('Sz=' + seq(p.get('Size')))
    bits.append('T=' + seq(p.get('Transparency')))
    bits.append('C=' + cseq(p.get('Color')))
    sp = p.get('Speed')
    if isinstance(sp, list) and (sp[0] or sp[1]): bits.append('Spd=' + rng(sp))
    sa = p.get('SpreadAngle')
    if isinstance(sa, list) and (sa[0] or sa[1]): bits.append('Spread=' + vec(sa))
    o = p.get('Orientation', 0)
    if o: bits.append('Or=' + orient[o] if o < 4 else str(o))
    s = p.get('Shape', 0)
    sh = shape[s] if s < 4 else str(s)
    sh += '/' + inout[p.get('ShapeInOut', 0) % 3] + '/' + style[p.get('ShapeStyle', 0) % 2]
    bits.append('Sh=' + sh)
    ed = p.get('EmissionDirection', 1)
    if ed != 1: bits.append('Dir=' + dirs[ed % 6])
    rt = p.get('Rotation');
    if isinstance(rt, list) and (rt[0] or rt[1]): bits.append('Rot=' + rng(rt))
    rs = p.get('RotSpeed')
    if isinstance(rs, list) and (rs[0] or rs[1]): bits.append('RotSpd=' + rng(rs))
    if p.get('Drag'): bits.append('Drag=' + f(p['Drag']))
    ac = p.get('Acceleration')
    if isinstance(ac, list) and any(ac): bits.append('Acc=' + vec(ac))
    sq = p.get('Squash')
    if isinstance(sq, list) and any(k[1] for k in sq): bits.append('Sq=' + seq(sq))
    bits.append('LE=' + f(p.get('LightEmission', 0)))
    if p.get('Brightness', 1) != 1: bits.append('Br=' + f(p.get('Brightness')))
    if p.get('LightInfluence', 1) != 0: bits.append('LI=' + f(p.get('LightInfluence', 1)))
    if p.get('ZOffset'): bits.append('Z=' + f(p['ZOffset']))
    if p.get('LockedToPart'): bits.append('Locked')
    if p.get('VelocityInheritance'): bits.append('VInh=' + f(p['VelocityInheritance']))
    if p.get('TimeScale', 1) != 1: bits.append('TS=' + f(p['TimeScale']))
    fl = p.get('FlipbookLayout', 0)
    if fl:
        bits.append('FB=%s/%s/%sfps' % (fbl[fl % 5], fbm[p.get('FlipbookMode', 0) % 4], rng(p.get('FlipbookFramerate'))))
    if p.get('Rate') and p.get('Enabled', True): bits.append('Rate=' + f(p['Rate']))
    if not p.get('Enabled', True): bits.append('off')
    if p.get('WindAffectsDrag'): bits.append('Wind')
    if p.get('Orientation') is None: pass
    em = []
    for k in ('EmitCount', 'Amount', 'EmitDelay', 'EmitDuration', 'TimeScale_Start', 'TimeScale_End', 'TimeScale_Duration'):
        if k in a: em.append('%s=%s' % (k.replace('Emit', '').replace('TimeScale_', 'ts'), f(a[k])))
    if em: bits.append('{' + ' '.join(em) + '}')
    return ' '.join(bits)

def beam_line(i, a, by):
    p = i['props']
    bits = [('BEAM ' if i['class'] == 'Beam' else 'TRAIL ') + (i['name'] or '?'), '[%s]' % texid(p.get('Texture') or p.get('TextureContent'))]
    if i['class'] == 'Beam':
        bits.append('W=%s>%s' % (f(p.get('Width0', 0)), f(p.get('Width1', 0))))
        if p.get('CurveSize0') or p.get('CurveSize1'): bits.append('Curve=%s/%s' % (f(p.get('CurveSize0', 0)), f(p.get('CurveSize1', 0))))
        a0 = by.get(p.get('Attachment0')); a1 = by.get(p.get('Attachment1'))
        if a0 and a1:
            c0 = a0['props'].get('CFrame', {}); c1 = a1['props'].get('CFrame', {})
            if isinstance(c0, dict) and isinstance(c1, dict):
                bits.append('A0=(%s) A1=(%s)' % (vec(c0.get('pos')), vec(c1.get('pos'))))
        bits.append('Seg=' + f(p.get('Segments', 10)))
        bits.append('FaceCam=' + ('y' if p.get('FaceCamera') else 'n'))
    else:
        bits.append('Life=' + f(p.get('Lifetime', 2)))
        if p.get('WidthScale'): bits.append('WS=' + seq(p['WidthScale']))
        if p.get('MinLength') is not None: bits.append('MinLen=' + f(p['MinLength']))
        if p.get('FaceCamera'): bits.append('FaceCam')
    bits.append('T=' + seq(p.get('Transparency')))
    bits.append('C=' + cseq(p.get('Color')))
    bits.append('Tex=%s/L%s/Spd%s' % (texmode[p.get('TextureMode', 0) % 3], f(p.get('TextureLength', 1)), f(p.get('TextureSpeed', 1))))
    bits.append('LE=' + f(p.get('LightEmission', 0)))
    if p.get('Brightness', 1) != 1: bits.append('Br=' + f(p.get('Brightness')))
    if p.get('ZOffset'): bits.append('Z=' + f(p['ZOffset']))
    em = ['%s=%s' % (k, f(v)) for k, v in a.items() if k in ('EmitDelay', 'EmitDuration', 'Duration', 'Width0', 'Width1')]
    if em: bits.append('{' + ' '.join(em) + '}')
    return ' '.join(bits)

containers = {'Folder', 'Workspace', 'ReplicatedStorage', 'ServerStorage', 'Lighting', 'StarterPack', 'ServerScriptService', 'DataModel', 'StarterGui', 'Configuration'}

for k in keys:
    data = json.load(open(f'{out}/{k}.json', encoding='utf-8'))
    by = {i['id']: i for i in data}
    kids = defaultdict(list)
    for i in data: kids[i['parent']].append(i)
    def path(i):
        parts = []; cur = i
        while cur: parts.append(cur['name']); cur = by.get(cur['parent'])
        return '/'.join(reversed(parts))
    def root(i):
        cur = i; last = i
        while cur is not None:
            par = by.get(cur['parent'])
            if par is None or par['class'] in containers: return cur
            if par['class'] not in holders and par['class'] not in vfx: return cur
            cur = par
        return last
    groups = defaultdict(list)
    for i in data:
        if i['class'] in vfx:
            r = root(i)
            groups[r['id']].append(i)
    lines = []
    for rid, items in sorted(groups.items(), key=lambda x: path(by[x[0]])):
        r = by[rid]
        lines.append('\n## %s  (%s, %d fx)' % (path(r), r['class'], len(items)))
        for i in sorted(items, key=lambda x: path(x)):
            a = attrs(i['props'].get('AttributesSerialize'))
            par = by.get(i['parent'])
            pre = ''
            if par and par['class'] == 'Attachment':
                cf = par['props'].get('CFrame')
                if isinstance(cf, dict) and any(cf.get('pos', [0])): pre = '@(%s) ' % vec(cf['pos'])
            elif par and par['class'] in ('Part', 'MeshPart'):
                pre = '@part(%s) ' % vec(par['props'].get('size', par['props'].get('Size')))
            if i['class'] == 'ParticleEmitter': lines.append('- ' + pre + emitter_line(i, a))
            else: lines.append('- ' + beam_line(i, a, by))
    open(f'{out}/{k}.recipes.md', 'w', encoding='utf-8').write('\n'.join(lines))
    print(k, len(groups), 'effects', len(lines), 'lines')
