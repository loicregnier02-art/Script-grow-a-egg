import json, sys, struct, math
sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
from rbxparse import parse

src, rootname, outpath = sys.argv[1], sys.argv[2], sys.argv[3]
keep_classes = {'Folder', 'Model', 'Part', 'MeshPart', 'WedgePart', 'Attachment', 'ParticleEmitter', 'Beam', 'Trail',
                'PointLight', 'SpotLight', 'Highlight', 'Texture', 'Decal', 'SpecialMesh', 'BlockMesh', 'Sound'}
skip = {'Tags', 'SourceAssetId', 'SerializedOverrides', 'DefinesCapabilities', 'Capabilities', 'UniqueId', 'HistoryId',
        'ScriptGuid', 'AttributesSerialize', 'Locked', 'Archivable', 'PhysicalConfigData', 'MaterialVariantSerialized',
        'ModelMeshData', 'ModelMeshSize', 'ModelMeshCFrame', 'NeedsPivotMigration', 'PrimaryPart', 'WorldPivotData',
        'LevelOfDetail', 'ScaleFactor', 'ModelStreamingMode', 'PhysicsData', 'InitialSize', 'LODData',
        'AeroMeshData', 'FluidFidelityInternal', 'UnscaledCofm', 'UnscaledVolInertiaDiags', 'UnscaledVolInertiaOffDiags', 'UnscaledVolume',
        'CollisionGroupId', 'CollisionGroup', 'RootPriority', 'Massless', 'CustomPhysicalProperties', 'SoundGroup'}
rename = {'size': 'Size', 'Color3uint8': 'Color', 'TextureContent': 'Texture', 'MeshContent': 'MeshId',
          'formFactorRaw': None, 'shape': 'Shape', 'TextureID': 'TextureID', 'ColorMapContent': None}
normals = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0), (0, -1, 0), (0, 0, -1)]

def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

def rot_from_id(i):
    x = normals[(i - 1) // 6]; y = normals[(i - 1) % 6]; z = cross(x, y)
    return [x[0], x[1], x[2], y[0], y[1], y[2], z[0], z[1], z[2]]

def attrs(s):
    if not isinstance(s, str): return {}
    try: b = s.encode('latin-1')
    except Exception: return {}
    o = {}
    try:
        n = struct.unpack_from('<I', b, 0)[0]; p = 4
        for _ in range(n):
            l = struct.unpack_from('<I', b, p)[0]; p += 4
            nm = b[p:p+l].decode('latin-1'); p += l
            t = b[p]; p += 1
            if t == 6: v = struct.unpack_from('<d', b, p)[0]; p += 8; o[nm] = ['N', round(v, 4)]
            elif t == 5: v = struct.unpack_from('<f', b, p)[0]; p += 4; o[nm] = ['N', round(v, 4)]
            elif t == 3: o[nm] = ['B', bool(b[p])]; p += 1
            elif t == 2:
                l2 = struct.unpack_from('<I', b, p)[0]; p += 4; o[nm] = ['S', b[p:p+l2].decode('latin-1')]; p += l2
            elif t == 0x0<your path>, g, bb = struct.unpack_from('<fff', b, p); p += 12; o[nm] = ['C3', [round(r, 4), round(g, 4), round(bb, 4)]]
            else: break
    except Exception: pass
    return o

def r4(x): return round(x, 4) if isinstance(x, float) else x

def enc(t, v):
    if t in (1, 29, 34): return v if isinstance(v, str) else None
    if t == 2: return bool(v)
    if t in (3, 4, 5, 27): return r4(v)
    if t == 18: return ['E', v]
    if t == 12: return ['C3', v]
    if t == 26: return ['C3', [round(c / 255, 4) for c in v]]
    if t == 14: return ['V3', v]
    if t == 13: return ['V2', v]
    if t == 23: return ['NR', v]
    if t == 21: return ['NS', v]
    if t == 22: return ['CS', v]
    if t == 19: return ['R', v]
    if t == 16:
        rot = v['rot'] if isinstance(v['rot'], list) else rot_from_id(v['rot'])
        return ['CF', v['pos'] + [r4(x) for x in rot]]
    if t == 9: return ['F', v]
    return None

insts = parse(src)
by = insts
root = next(i for i in insts.values() if i['name'] == rootname and i['class'] in ('Folder', 'Model'))
kids = {}
for i in insts.values(): kids.setdefault(i['parent'], []).append(i)
order = []
def walk(n):
    for c in kids.get(n['id'], []):
        if c['class'] in keep_classes:
            order.append(c); walk(c)
walk(root)
out = []
for i in order:
    props = {}
    types = i.get('types', {})
    for k, v in i['props'].items():
        if k in skip: continue
        nk = rename.get(k, k)
        if nk is None: continue
        e = enc(types.get(k), v)
        if e is None: continue
        props[nk] = e
    a = attrs(i['props'].get('AttributesSerialize'))
    out.append({'i': i['id'], 'p': i['parent'] if i['parent'] != root['id'] else -1, 'c': i['class'], 'n': i['name'], 'pr': props, 'a': a})
json.dump(out, open(outpath, 'w', encoding='utf-8'), separators=(',', ':'))
print(len(out), 'instances', len(json.dumps(out, separators=(',', ':'))) // 1024, 'KB')
