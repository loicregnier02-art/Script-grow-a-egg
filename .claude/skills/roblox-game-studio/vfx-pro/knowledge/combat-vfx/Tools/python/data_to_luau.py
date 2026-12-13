import json, re, sys

JUNK = re.compile(r'(Surface|ParamA|ParamB|SurfaceInput)$|^(AudioCanCollide|EnableFluidForces|FlipbookIncompatible|FlipbookSizeX|FlipbookSizeY|ExplorerIconContent|IconTint|PivotOffset|Reflectance|Visible|Axis|SecondaryAxis|Material|Color|CastShadow|Anchored|CanCollide|CanQuery|CanTouch|Transparency)$')
PART_CLASSES = {'Part', 'MeshPart', 'WedgePart'}
DEFAULTS = {'VelocityInheritance': 0.0, 'WindAffectsDrag': False, 'ShapePartial': 1.0, 'FlipbookBlendFrames': True,
            'FlipbookStartRandom': False, 'TimeScale': 1.0, 'Drag': 0.0, 'ZOffset': 0.0}


def rnd(v):
    if isinstance(v, float):
        return round(v, 3)
    if isinstance(v, list):
        return [rnd(x) for x in v]
    return v


def trim(entry):
    pr = {}
    for k, v in entry['pr'].items():
        if entry['c'] in PART_CLASSES and JUNK.search(k):
            continue
        if entry['c'] not in PART_CLASSES and k in ('AudioCanCollide', 'FlipbookIncompatible', 'FlipbookSizeX', 'FlipbookSizeY', 'ExplorerIconContent', 'IconTint', 'Axis', 'SecondaryAxis'):
            continue
        if k in DEFAULTS and v == DEFAULTS[k]:
            continue
        pr[k] = rnd(v)
    return {'i': entry['i'], 'p': entry['p'], 'c': entry['c'], 'n': entry['n'], 'pr': pr, 'a': {k: rnd(v) for k, v in entry.get('a', {}).items()}}


def lua(v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if v is None:
        return 'nil'
    if isinstance(v, (int, float)):
        if isinstance(v, float) and v.is_integer():
            return str(int(v))
        return repr(v)
    if isinstance(v, str):
        return json.dumps(v)
    if isinstance(v, list):
        return '{' + ','.join(lua(x) for x in v) + '}'
    if isinstance(v, dict):
        parts = []
        for k, x in v.items():
            key = k if re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', k) else '[' + json.dumps(k) + ']'
            parts.append(f'{key}={lua(x)}')
        return '{' + ','.join(parts) + '}'
    raise TypeError(type(v))


def to_luau(entries, header):
    lines = ['return {']
    for e in entries:
        lines.append('\t' + lua(e) + ',')
    lines.append('}')
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    data = [trim(e) for e in json.load(open(src, encoding='utf-8'))]
    open(out, 'w', encoding='utf-8').write(to_luau(data, src))
