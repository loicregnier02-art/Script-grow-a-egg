import json, sys, re
from collections import Counter, defaultdict
here = __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0]
src = open(here + '/recipe.py', encoding='utf-8').read().split('containers =')[0]
src = src.replace("out = sys.argv[1]\nkeys = sys.argv[2:]", '')
exec(src)
roles_src = open(here + '/roles.py', encoding='utf-8').read()
roles = eval(re.search(r'roles = (\[.*?\n\])', roles_src, re.S).group(1))
def role(n):
    n = n.lower()
    for r, pat in roles:
        if re.search(pat, n): return r
    return 'other'

out = sys.argv[1]; keys = sys.argv[2:]
tex = defaultdict(list)
for k in keys:
    for r in json.load(open(f'{out}/{k}.vfx.json', encoding='utf-8')):
        p = r['props']
        t = texid(p.get('Texture') or p.get('TextureContent'))
        if t == '-': continue
        tex[t].append(r)

def score(rows):
    return len(rows) + 15 * len(set(r['file'] for r in rows))

lines = ['# Texture catalog', '', 'id | uses | files | class | role | names | flipbook | typical line', '']
cats = defaultdict(list)
for t, rows in sorted(tex.items(), key=lambda x: -score(x[1])):
    if len(rows) < 3 and not any(r['file'] in ('combat1', 'child') for r in rows): continue
    cls = Counter(r['class'] for r in rows).most_common(1)[0][0]
    names = Counter(r['name'] for r in rows).most_common(4)
    rc = Counter(role(r['name']) for r in rows)
    ro = [x for x, _ in rc.most_common() if x != 'other']
    ro = ro[0] if ro else 'other'
    fb = Counter(r['props'].get('FlipbookLayout', 0) for r in rows).most_common(1)[0][0] if cls == 'ParticleEmitter' else 0
    files = sorted(set(r['file'] for r in rows))
    ex = rows[len(rows) // 2]
    a = ex['props'].get('attrs', {})
    if cls == 'ParticleEmitter':
        line = emitter_line({'name': ex['name'], 'props': ex['props']}, a)
    else:
        line = beam_line({'name': ex['name'], 'class': ex['class'], 'props': ex['props']}, a, {})
    entry = '- **%s** x%d %s %s fb=%s names=%s\n  - ex `%s`  \n    (%s)' % (t, len(rows), cls, ','.join(files), fbl[fb % 5] or '-', ', '.join(n for n, _ in names), line[:700], ex['path'][-90:])
    key = cls if cls != 'ParticleEmitter' else ro
    cats[key].append(entry)
order = ['flash', 'spec', 'spark', 'line', 'spike', 'slash', 'impact', 'wave', 'smoke', 'fire', 'energy', 'lightning', 'water', 'debris', 'other', 'Beam', 'Trail']
body = []
for c in order:
    if c not in cats: continue
    body.append('\n## %s (%d textures)\n' % (c, len(cats[c])))
    body.extend(cats[c])
open(f'{out}/textures.md', 'w', encoding='utf-8').write('\n'.join(lines[:2] + body))
print({c: len(v) for c, v in cats.items()})
