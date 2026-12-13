import json, sys, re
from collections import Counter, defaultdict

out = sys.argv[1]
keys = sys.argv[2:]
vfx = {'ParticleEmitter', 'Beam', 'Trail'}

def texid(t):
    if not isinstance(t, str): return None
    m = re.search(r'(\d{5,})', t)
    return m.group(1) if m else (t or None)

import struct
def attrs(s):
    b = s.encode('latin-1', 'replace') if isinstance(s, str) else b''
    try:
        b = s.encode('utf-8').decode('utf-8').encode('latin-1')
    except Exception:
        pass
    out = {}
    try:
        n = struct.unpack_from('<I', b, 0)[0]; p = 4
        for _ in range(n):
            l = struct.unpack_from('<I', b, p)[0]; p += 4
            name = b[p:p+l].decode('latin-1'); p += l
            t = b[p]; p += 1
            if t == 6: v = round(struct.unpack_from('<d', b, p)[0], 4); p += 8
            elif t == 5: v = round(struct.unpack_from('<f', b, p)[0], 4); p += 4
            elif t == 3: v = bool(b[p]); p += 1
            elif t == 2:
                l2 = struct.unpack_from('<I', b, p)[0]; p += 4; v = b[p:p+l2].decode('latin-1'); p += l2
            else:
                out[name] = '<type %d>' % t; break
            out[name] = v
    except Exception:
        pass
    return out

alltex = defaultdict(lambda: {'count': 0, 'classes': Counter(), 'files': Counter(), 'names': Counter(), 'samples': []})
summary = {}
for k in keys:
    data = json.load(open(f'{out}/{k}.json', encoding='utf-8'))
    by = {i['id']: i for i in data}
    def path(i):
        parts = []; cur = i; n = 0
        while cur is not None and n < 40:
            parts.append(cur['name']); cur = by.get(cur['parent']); n += 1
        return '/'.join(reversed(parts))
    def effect_root(i):
        cur = i; chain = []
        while cur is not None:
            chain.append(cur); cur = by.get(cur['parent'])
        for c in chain:
            if c['class'] in ('Model', 'Folder') or c['class'].endswith('Service') or c['class'] in ('Workspace', 'ReplicatedStorage', 'ServerStorage'):
                pass
        top = [c for c in chain if c['class'] in ('Model', 'Folder', 'Part', 'MeshPart', 'Attachment')]
        for c in reversed(chain):
            if c['class'] in ('Model', 'Folder') and c['parent'] in by and by[c['parent']]['class'] in ('Folder', 'Workspace', 'ReplicatedStorage', 'ServerStorage', 'Model'):
                pass
        return chain
    rows = []
    for i in data:
        if i['class'] not in vfx: continue
        p = i['props']
        t = texid(p.get('Texture') or p.get('TextureContent'))
        if 'AttributesSerialize' in p: p['attrs'] = attrs(p.pop('AttributesSerialize'))
        rec = {'file': k, 'class': i['class'], 'name': i['name'], 'path': path(i), 'tex': t, 'props': p}
        rows.append(rec)
        a = alltex[t]
        a['count'] += 1; a['classes'][i['class']] += 1; a['files'][k] += 1; a['names'][i['name']] += 1
        if len(a['samples']) < 4: a['samples'].append(rec)
    json.dump(rows, open(f'{out}/{k}.vfx.json', 'w', encoding='utf-8'))
    scripts = [i for i in data if i['class'] in ('Script', 'LocalScript', 'ModuleScript')]
    sus = []
    for s in scripts:
        src = s['props'].get('Source', '') or ''
        if re.search(r'require\s*\(\s*\d|getfenv|setfenv|loadstring|HttpService|MarketplaceService|\\x[0-9a-f]{2}|string\.reverse|TeleportService', src):
            sus.append(path(s))
    summary[k] = {'vfx': len(rows), 'scripts': len(scripts), 'suspicious': sus[:30], 'nsus': len(sus)}
    print(k, len(rows), 'vfx', len(scripts), 'scripts', len(sus), 'suspicious')

json.dump({t: {'count': v['count'], 'classes': dict(v['classes']), 'files': dict(v['files']), 'names': v['names'].most_common(6), 'samples': v['samples']} for t, v in alltex.items()}, open(f'{out}/textures.json', 'w', encoding='utf-8'))
json.dump(summary, open(f'{out}/summary.json', 'w'), indent=1)
print(len(alltex), 'unique textures')
for t, v in sorted(alltex.items(), key=lambda x: -x[1]['count'])[:60]:
    print(t, v['count'], dict(v['classes']), v['names'].most_common(4))
