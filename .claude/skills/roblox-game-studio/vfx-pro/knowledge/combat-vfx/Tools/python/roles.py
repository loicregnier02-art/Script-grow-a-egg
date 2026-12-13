import json, sys, re, statistics as st
from collections import Counter, defaultdict
out = sys.argv[1]
keys = sys.argv[2:]
roles = [
    ('flash', r'flash|flare|^glow|light|bright|shine|core'),
    ('spec', r'spec|dot|star|sparkle|glitter|twinkle|pixel'),
    ('spark', r'spark|ember|cinder'),
    ('line', r'line|streak|speed|stretch'),
    ('spike', r'spike|needle|shard|crack'),
    ('slash', r'slash|crescent|cresent|arc|swing|cut'),
    ('impact', r'impact|hit|burst|explo|blast|boom'),
    ('wave', r'wave|ring|shock|circle|pulse|wind|aoe'),
    ('smoke', r'smoke|dust|fog|cloud|haze|mist|puff'),
    ('debris', r'debris|rock|rubble|chunk|bits|stone'),
    ('fire', r'fire|flame|burn'),
    ('lightning', r'lightning|electric|bolt|zap|thunder'),
    ('energy', r'energy|aura|charge|swirl|orb'),
    ('water', r'water|splash|bubble|drop'),
]
def role(n):
    n = n.lower()
    for r, pat in roles:
        if re.search(pat, n): return r
    return None
def peak(s):
    try: return max(k[1] for k in s)
    except: return None
def minT(s):
    try: return min(k[1] for k in s)
    except: return None
agg = defaultdict(lambda: defaultdict(list))
glob = defaultdict(Counter)
for k in keys:
    for r in json.load(open(f'{out}/{k}.vfx.json', encoding='utf-8')):
        if r['class'] != 'ParticleEmitter': continue
        p = r['props']; a = p.get('attrs', {})
        ro = role(r['name']) or 'other'
        A = agg[ro]
        A['n'].append(1)
        if isinstance(p.get('Lifetime'), list): A['life'].append(sum(p['Lifetime']) / 2)
        if p.get('Size'): A['size'].append(peak(p['Size']))
        if p.get('Transparency'): A['minT'].append(minT(p['Transparency']))
        if isinstance(p.get('Speed'), list): A['speed'].append(sum(p['Speed']) / 2)
        A['le'].append(p.get('LightEmission', 0)); A['br'].append(p.get('Brightness', 1))
        A['drag'].append(p.get('Drag', 0)); A['z'].append(p.get('ZOffset', 0))
        A['ec'].append(a.get('EmitCount', a.get('Amount')))
        A['or'].append(p.get('Orientation', 0)); A['sh'].append(p.get('Shape', 0))
        A['fb'].append(p.get('FlipbookLayout', 0)); A['lock'].append(p.get('LockedToPart', False))
        A['sq'].append(bool(p.get('Squash')) and any(x[1] for x in p.get('Squash', [])))
        A['ts'].append(p.get('TimeScale', 1)); A['li'].append(p.get('LightInfluence', 1))
        sa = p.get('SpreadAngle');
        if isinstance(sa, list): A['spread'].append(max(abs(sa[0]), abs(sa[1])))
        for key in ('Orientation', 'Shape', 'FlipbookLayout', 'ShapeInOut', 'ShapeStyle'):
            glob[key][p.get(key, 0)] += 1
        glob['LE'][round(p.get('LightEmission', 0), 1)] += 1
        glob['LI'][round(p.get('LightInfluence', 1), 1)] += 1
        glob['Z'][round(p.get('ZOffset', 0))] += 1
        glob['Locked'][p.get('LockedToPart', False)] += 1
        glob['TS'][round(p.get('TimeScale', 1), 2)] += 1
        glob['FBfps'][str(p.get('FlipbookFramerate'))] += 1 if p.get('FlipbookLayout') else 0
        glob['FBmode'][p.get('FlipbookMode', 0)] += 1 if p.get('FlipbookLayout') else 0
def med(v):
    v = [x for x in v if isinstance(x, (int, float))]
    if not v: return '-'
    v = sorted(v); q = lambda f: v[int(f * (len(v) - 1))]
    return '%.3g / %.3g / %.3g' % (q(0.25), q(0.5), q(0.75))
print('role | n | life q1/med/q3 | peakSize | minTransp | speed | LE | Bright | drag | Z | emitcount | spread | orient | flipbook% | squash% | locked% | LI0%')
for ro, A in sorted(agg.items(), key=lambda x: -len(x[1]['n'])):
    n = len(A['n'])
    oc = Counter(A['or']); fbp = sum(1 for x in A['fb'] if x) / n
    print(f"{ro} | {n} | {med(A['life'])} | {med(A['size'])} | {med(A['minT'])} | {med(A['speed'])} | {med(A['le'])} | {med(A['br'])} | {med(A['drag'])} | {med(A['z'])} | {med(A['ec'])} | {med(A['spread'])} | {dict(oc.most_common(4))} | {fbp:.0%} | {sum(A['sq'])/n:.0%} | {sum(A['lock'])/n:.0%} | {sum(1 for x in A['li'] if x==0)/n:.0%}")
for k, v in glob.items():
    print(k, v.most_common(12))
