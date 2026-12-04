#!/usr/bin/env python3
"""Inspect an Alight Motion project XML (exported from the app) and learn from it.

What it does (read-only on the input, never executes anything from it):
  * prints the scene settings, the layer tree (type, label, time range, fill,
    blending, keyframed properties, effects)
  * counts every effect id, with its property names / types / example values
  * lists the easing strings used in keyframes
  * with --learn DIR: saves one clean <effect> snippet per effect id into DIR
    (default: ../assets/effects_library) so build_am_xml.py can reuse the exact
    syntax of the user's Alight Motion version.

Usage:
  python3 inspect_am_xml.py project.xml            # summary
  python3 inspect_am_xml.py project.xml --tree     # + full layer tree
  python3 inspect_am_xml.py project.xml --learn    # + save effect snippets
  python3 inspect_am_xml.py a.xml b.xml --json out.json
"""
import argparse
import collections
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_LIB = os.path.normpath(os.path.join(HERE, "..", "assets", "effects_library"))
LAYER_TAGS = {"shape", "text", "embedScene", "nullobj", "audio", "video", "image", "drawing", "camera"}


def short_eid(eid):
    return eid.replace("com.alightcreative.effects.", "")


def walk_layers(scene, depth=0, out=None):
    out = [] if out is None else out
    for el in scene:
        if el.tag in ("media", "bookmark", "transform", "effect", "property"):
            continue
        out.append((depth, el))
        if el.tag == "embedScene":
            inner = el.find("scene")
            if inner is not None:
                walk_layers(inner, depth + 1, out)
    return out


def keyframed(el):
    res = []
    tr = el.find("transform")
    if tr is not None:
        for p in tr:
            n = len(p.findall("kf"))
            if n:
                res.append(f"{p.tag}[{n}kf]")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xml", nargs="+")
    ap.add_argument("--tree", action="store_true", help="print every layer")
    ap.add_argument("--learn", nargs="?", const=DEFAULT_LIB, default=None,
                    help="save one <effect> snippet per effect id into this folder")
    ap.add_argument("--json", help="write the statistics as JSON")
    a = ap.parse_args()

    eff_count = collections.Counter()
    eff_props = collections.defaultdict(dict)       # eid -> name -> (type, example)
    eff_example = {}                                 # eid -> Element (static preferred)
    easing = collections.Counter()
    tags = collections.Counter()
    attrs = collections.defaultdict(collections.Counter)
    blend = collections.Counter()
    media_types = collections.Counter()

    for path in a.xml:
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError as e:
            print(f"!! {path}: XML invalide ({e})")
            continue
        scene = root if root.tag == "scene" else root.find("scene")
        print(f"\n=== {os.path.basename(path)}")
        print("scene:", {k: scene.get(k) for k in ("title", "width", "height", "exportWidth", "exportHeight",
                                                    "fps", "totalTime", "am", "ffver")})
        for m in scene.findall("media"):
            media_types[m.get("type", "?")] += 1
        print(f"media: {sum(1 for _ in scene.findall('media'))}  bookmarks: {len(scene.findall('bookmark'))}")
        layers = walk_layers(scene)
        for depth, el in layers:
            tags[el.tag] += 1
            for k in el.attrib:
                attrs[el.tag][k] += 1
            if el.get("blending"):
                blend[el.get("blending")] += 1
            if a.tree:
                effs = [short_eid(e.get("id", "?")) for e in el.findall("effect")]
                fill = el.get("fillType", "")
                src = el.get("fillImage") or el.get("fillVideo") or el.get("src") or ""
                print(f"{'  ' * depth}- <{el.tag}> '{el.get('label', '')}' {el.get('startTime')}-{el.get('endTime')}ms "
                      f"fill={fill} {('src=' + src[:40]) if src else ''} kf={keyframed(el)} fx={effs}")
        for kf in scene.iter("kf"):
            e = kf.get("e")
            if e:
                easing[e.split()[0]] += 1
        for eff in scene.iter("effect"):
            eid = eff.get("id", "?")
            eff_count[eid] += 1
            animated = False
            for p in eff.findall("property"):
                name = p.get("name")
                kfs = p.findall("kf")
                animated |= bool(kfs)
                val = p.get("value") if not kfs else f"<{len(kfs)} kf> e.g. {kfs[0].get('v')}"
                eff_props[eid].setdefault(name, (p.get("type"), val))
            if eid not in eff_example or not animated:
                eff_example[eid] = eff

    print("\n=== Layer tags:", dict(tags))
    for t, c in attrs.items():
        print(f"  <{t}> attributes: {', '.join(k for k, _ in c.most_common())}")
    print("=== Media types:", dict(media_types))
    print("=== Blending modes:", dict(blend))
    print("=== Easing kinds:", dict(easing))
    print(f"=== Effects ({len(eff_count)} distinct):")
    for eid, n in eff_count.most_common():
        props = ", ".join(f"{k}:{v[0]}={v[1]}" for k, v in eff_props[eid].items())
        print(f"  {n:4d}  {short_eid(eid)}  ->  {props}")

    if a.learn:
        os.makedirs(a.learn, exist_ok=True)
        saved = 0
        for eid, el in eff_example.items():
            name = re.sub(r"[^A-Za-z0-9_.-]", "_", short_eid(eid))
            fn = os.path.join(a.learn, f"{name}.xml")
            snippet = ET.tostring(el, encoding="unicode").strip()
            with open(fn, "w", encoding="utf-8") as f:
                f.write(f"<!-- learned from an Alight Motion export; effect id {eid} -->\n{snippet}\n")
            saved += 1
        print(f"\n{saved} effect snippets saved in {a.learn}")

    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({
                "effects": {k: {"count": eff_count[k], "properties": {n: {"type": t, "example": v}
                                                                       for n, (t, v) in eff_props[k].items()}}
                            for k in eff_count},
                "easing": easing, "layer_tags": tags, "blending": blend,
                "attributes": {t: list(c) for t, c in attrs.items()},
            }, f, indent=2, ensure_ascii=False)
        print("JSON ->", a.json)


if __name__ == "__main__":
    sys.exit(main())
