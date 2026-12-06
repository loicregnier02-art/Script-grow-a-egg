#!/usr/bin/env python3
"""Build an Alight Motion project XML (+ French step-by-step guide) from a plan JSON.

  python3 build_am_xml.py plan.json --out OUT_DIR [--media-dir DIR] [--zip]

Produces in OUT_DIR/<slug>/ :
  <slug>.xml            -> import in Alight Motion
  GUIDE_MONTAGE.md      -> every layer, keyframe (time, value, easing) and effect,
                           to check / redo / finish the edit by hand in the app
  copies of the media   -> the folder must be copied to the phone at
                           /storage/emulated/0/Download/<slug>/  (or plan["media_folder"])
and with --zip: OUT_DIR/<slug>.zip (to send the whole folder to the phone).

Format facts used here were checked against real exports of Alight Motion
5.0.273 (Android, ffver 106). See references/am_xml_format.md.
"""
import argparse
import html
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import am_core as core  # noqa: E402
import framing  # noqa: E402

AM_VERSION = 'amver="1028425" ffver="106" am="com.alightcreative.motion/5.0.273.1028425" amplatform="android"'


# ----------------------------------------------------------------- media info
def image_size(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        pass
    with open(path, "rb") as f:
        head = f.read(32)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", head[16:24])
        if head[:2] == b"\xff\xd8":
            f.seek(2)
            while True:
                marker = f.read(2)
                if len(marker) < 2 or marker[0] != 0xFF:
                    break
                ln = struct.unpack(">H", f.read(2))[0]
                if marker[1] in (0xC0, 0xC1, 0xC2):
                    f.read(1)
                    h, w = struct.unpack(">HH", f.read(4))
                    return w, h
                f.seek(ln - 2, 1)
    return None


def video_size(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=width,height:stream_side_data=rotation", "-of", "json", path],
                             capture_output=True, text=True, timeout=30).stdout
        st = json.loads(out)["streams"][0]
        w, h = st["width"], st["height"]
        rot = 0
        for sd in st.get("side_data_list", []) or []:
            rot = int(sd.get("rotation", 0) or 0)
        return (h, w) if abs(rot) in (90, 270) else (w, h)
    except Exception:
        return None


def fit_half_size(kind, src_wh, W, H, fit):
    if fit == "stretch" or src_wh is None:
        return W / 2, H / 2
    w, h = src_wh
    if fit == "none":
        s = 1.0
    elif fit == "contain":
        s = min(W / w, H / h)
    else:  # cover
        s = max(W / w, H / h)
    return w * s / 2, h * s / 2


# ----------------------------------------------------------------- formatting
def f6(v):
    return f"{float(v):.6f}"


def fmt_val(prop, v):
    if prop == "pos":
        return f"{f6(v[0])},{f6(v[1])},0.000000"
    if prop == "scale":
        return f"{f6(v[0])},{f6(v[1])}"
    return f6(v[0])


XML_PROP = {"pos": "location", "scale": "scale", "rot": "rotation", "opacity": "opacity"}


def kf_lines(keys, start_f, dur_f, fmt, indent):
    out = []
    for f, v, e in keys:
        t = (f - start_f) / dur_f
        es = core.ease_string(e)
        eattr = f' e="{es}"' if es else ""
        out.append(f'{indent}<kf t="{t:.6f}" v="{fmt(v)}"{eattr} />')
    return out


def transform_xml(comp, fps, ind):
    start, end = comp["times"]
    sf, df = core.to_frame(start, fps), max(1, core.to_frame(end, fps) - core.to_frame(start, fps))
    lines = [f"{ind}<transform>"]
    for prop in ("pos", "scale", "rot", "opacity"):
        val = comp["props"][prop]
        tag = XML_PROP[prop]
        if isinstance(val, list):
            lines.append(f"{ind}  <{tag}>")
            lines += kf_lines(val, sf, df, lambda v, p=prop: fmt_val(p, v), ind + "    ")
            lines.append(f"{ind}  </{tag}>")
        else:
            if prop == "scale" and val == (1.0, 1.0):
                continue
            if prop == "rot" and val == (0.0,):
                continue
            if prop == "opacity" and val == (1.0,):
                continue
            lines.append(f'{ind}  <{tag} value="{fmt_val(prop, val)}" />')
    lines.append(f"{ind}</transform>")
    return lines


def effect_value(ptype, v):
    if ptype == "bool":
        return "true" if v in (True, "true", 1) else "false"
    if ptype == "int":
        return str(int(v))
    if ptype == "color":
        return str(v)
    if ptype == "vec2":
        return ",".join(f6(x) for x in v)
    return f6(v)


def effects_xml(comp, fps, ind, library):
    start, end = comp["times"]
    sf, df = core.to_frame(start, fps), max(1, core.to_frame(end, fps) - core.to_frame(start, fps))
    lines = []
    for key, params in comp["effects"]:
        eid, spec = core.EFFECTS[key]
        types = {n: t for n, t, _ in spec}
        if key in core.UNVERIFIED_EFFECTS:
            snip = learned_effect(library, eid)
            if snip is None:
                comp.setdefault("manual_fx", []).append(key)
                continue
            lines += [ind + ln for ln in fill_learned(snip, params, types, sf, df, ind).splitlines()]
            continue
        local = "true" if key == "motionblur" else "false"
        lines.append(f'{ind}<effect id="{eid}" locallyApplied="{local}">')
        for name, val in params.items():
            ptype = types[name]
            if isinstance(val, list):
                lines.append(f'{ind}  <property name="{name}" type="{ptype}">')
                lines += kf_lines(val, sf, df, lambda v: f6(v[0]), ind + "    ")
                lines.append(f"{ind}  </property>")
            else:
                lines.append(f'{ind}  <property name="{name}" type="{ptype}" value="{effect_value(ptype, val)}" />')
        lines.append(f"{ind}</effect>")
    for name in comp.get("learned", []):
        snip = library.get(name)
        if snip:
            lines += [ind + l for l in snip.splitlines()]
    return lines


def learned_effect(library, eid):
    """A learned snippet (inspect_am_xml.py --learn) holding this effect id, if any."""
    short = eid.split(".")[-1]
    for txt in library.values():
        if re.search(r'<effect[^>]*id="[^"]*' + re.escape(short) + '"', txt):
            m = re.search(r'<effect[^>]*id="[^"]*' + re.escape(short) + r'".*?</effect>', txt, flags=re.S)
            if m:
                return m.group(0)
    return None


def fill_learned(snip, params, types, sf, df, ind):
    """Put our values/keyframes in the properties of a learned effect whose names match
    (case-insensitive, 'angle' matches 'angle'/'bendAngle'...). Other properties untouched."""
    out = snip
    for name, val in params.items():
        pat = re.compile(r'<property name="([^"]*' + re.escape(name) + r'[^"]*)" type="([^"]+)"(?: value="[^"]*")?\s*(?:/>|>.*?</property>)',
                         flags=re.S | re.I)
        m = pat.search(out)
        if not m:
            continue
        pname, ptype = m.group(1), m.group(2)
        if isinstance(val, list):
            body = "\n".join(kf_lines(val, sf, df, lambda v: f6(v[0]), "  "))
            new = f'<property name="{pname}" type="{ptype}">\n{body}\n</property>'
        else:
            new = f'<property name="{pname}" type="{ptype}" value="{effect_value(ptype, val)}" />'
        out = out[:m.start()] + new + out[m.end():]
    return out


def load_library(path):
    lib = {}
    if path and os.path.isdir(path):
        for fn in os.listdir(path):
            if fn.endswith(".xml"):
                txt = open(os.path.join(path, fn), encoding="utf-8").read()
                txt = re.sub(r"<!--.*?-->", "", txt, flags=re.S).strip()
                lib[fn[:-4]] = txt
    return lib


def slugify(s):
    s = re.sub(r"[^A-Za-z0-9_-]+", "_", s).strip("_")
    return s or "edit"


# ----------------------------------------------------------------- main build
def build(plan_path, out_dir, media_dir=None, make_zip=False, library_dir=None, with_audio=False,
          auto_frame=True, ai_framing=True, force=False):
    plan = json.load(open(plan_path, encoding="utf-8"))
    plan = core.expand_plan(plan)
    fps, W, H = plan["fps"], plan["width"], plan["height"]
    title = plan.get("title", "Edit")
    slug = slugify(plan.get("slug", title))
    phone_dir = plan.get("media_folder", f"/storage/emulated/0/Download/{slug}").rstrip("/")
    media_dir = media_dir or os.path.dirname(os.path.abspath(plan_path))
    if auto_frame:
        framing.prepare_media(plan, media_dir, use_ai=ai_framing)
    print("vérification du plan (fantômes, parties qui tournent, zooms) :")
    core.check_plan(plan, media_dir, force=force)
    pkg = os.path.join(out_dir, slug)
    os.makedirs(pkg, exist_ok=True)
    library = load_library(library_dir or os.path.join(os.path.dirname(__file__), "..", "assets", "effects_library"))
    total_ms = round(plan["duration"] * 1000)

    x = ["<?xml version='1.0' encoding='UTF-8' ?>",
         "<!-- Generated by the alight-motion-edit skill (Claude Code). Layers bottom -> top. -->",
         f'<scene title="{html.escape(title)}" width="{W}" height="{H}" exportWidth="{W}" exportHeight="{H}" '
         f'precompose="dynamicResolution" bgcolor="#ff000000" totalTime="{total_ms}" fps="{fps}" '
         f'modifiedTime="0" {AM_VERSION} retime="freeze" retimeAdaptFPS="false">']
    guide_layers = []
    lid = 3000000000
    copied = set()
    warnings = []

    if with_audio and plan.get("audio"):
        src = os.path.join(media_dir, plan["audio"])
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(pkg, os.path.basename(src)))
            copied.add(os.path.basename(src))
        lid += 1
        x.append(f'  <audio id="{lid}" startTime="0" endTime="{total_ms}" '
                 f'src="file://{phone_dir}/{html.escape(os.path.basename(plan["audio"]))}" mediaFillMode="fill" />')

    for L in plan["layers"]:
        lid += 1
        kind = L.get("type", "image")
        comp = core.compile_layer(plan, L)
        comp["learned"] = L.get("learned_fx", [])
        start, end = comp["times"]
        st_ms, en_ms = round(start * 1000), round(end * 1000)
        label = L.get("label") or L.get("src") or L.get("text", kind)[:30]
        attrs = f'id="{lid}" label="{html.escape(label)}" startTime="{st_ms}" endTime="{en_ms}"'
        if L.get("hidden"):
            attrs += ' hidden="true"'
        if L.get("blend"):
            attrs += f' blending="{L["blend"]}"'
        ind = "    "
        body = transform_xml(comp, fps, ind)
        if kind in ("image", "video"):
            src = L["src"]
            local = os.path.join(media_dir, src)
            wh = None
            if os.path.exists(local):
                wh = image_size(local) if kind == "image" else video_size(local)
                base = os.path.basename(src)
                if base not in copied:
                    shutil.copy2(local, os.path.join(pkg, base))
                    copied.add(base)
            else:
                warnings.append(f"média introuvable: {local} (taille supposée = plein écran)")
            if L.get("size"):
                hw = (L["size"][0] / 2, L["size"][1] / 2)
            else:
                hw = fit_half_size(kind, wh, W, H, L.get("fit", "cover"))
            uri = f"file://{phone_dir}/{os.path.basename(src)}"
            fill_attr = "fillImage" if kind == "image" else "fillVideo"
            x.append(f'  <shape {attrs} fillType="media" {fill_attr}="{html.escape(uri)}" mediaFillMode="fill" s=".rect">')
            x += body
            x.append(f'{ind}<property name="size" type="vec2" value="{f6(hw[0])},{f6(hw[1])}" />')
            x += effects_xml(comp, fps, ind, library)
            x.append("  </shape>")
        elif kind in ("rect", "adjust"):
            color = L.get("color", "#ff000000" if kind == "adjust" else "#ffffffff")
            w, h = L.get("w", W), L.get("h", H)
            hw = (w / 2, h / 2)
            x.append(f'  <shape {attrs} fillType="color" mediaFillMode="fill" s=".rect">')
            x += body
            x.append(f'{ind}<property name="size" type="vec2" value="{f6(hw[0])},{f6(hw[1])}" />')
            x.append(f'{ind}<fillColor value="{color}" />')
            x += effects_xml(comp, fps, ind, library)
            x.append("  </shape>")
        elif kind == "text":
            font = L.get("font", "Montserrat")
            weight = L.get("weight", 800)
            size = L.get("size", 64)
            wrap = L.get("wrap", int(W * 0.85))
            x.append(f'  <text {attrs} fillType="color" mediaFillMode="fill" size="{f6(size)}" '
                     f'font="googlefonts?name={html.escape(font)}&amp;weight={weight}" wrapWidth="{wrap}" '
                     f'align="{L.get("align", "center")}">')
            x += body
            x.append(f'{ind}<fillColor value="{L.get("color", "#ffffffff")}" />')
            x += effects_xml(comp, fps, ind, library)
            x.append(f'{ind}<content>{html.escape(L["text"])}</content>')
            x.append("  </text>")
        else:
            raise ValueError(f"type de calque inconnu: {kind}")
        guide_layers.append((L, comp, label, kind))

    marks = plan.get("bookmarks")
    if marks is None:
        marks = plan.get("hits") or plan.get("beats") or []
    for t in marks:
        x.append(f'  <bookmark t="{round(core.resolve_time(plan, t) * 1000)}" />')
    x.append("</scene>")

    xml_path = os.path.join(pkg, f"{slug}.xml")
    with open(xml_path, "w", encoding="utf-8") as f:
        f.write("\n".join(x) + "\n")
    validate(xml_path)

    guide = make_guide(plan, guide_layers, slug, phone_dir, copied)
    with open(os.path.join(pkg, "GUIDE_MONTAGE.md"), "w", encoding="utf-8") as f:
        f.write(guide)

    zpath = None
    if make_zip:
        zpath = os.path.join(out_dir, f"{slug}.zip")
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
            for fn in sorted(os.listdir(pkg)):
                z.write(os.path.join(pkg, fn), f"{slug}/{fn}")
    for w in warnings:
        print("ATTENTION:", w)
    print(f"XML    -> {xml_path}")
    print(f"Guide  -> {os.path.join(pkg, 'GUIDE_MONTAGE.md')}")
    if zpath:
        print(f"Zip    -> {zpath}")
    print(f"{len(plan['layers'])} calques, {sum(len(c['effects']) for _, c, _, _ in guide_layers)} effets, "
          f"{len(marks)} repères (bookmarks)")
    return xml_path


def validate(xml_path):
    root = ET.parse(xml_path).getroot()
    assert root.tag == "scene", "racine != scene"
    ids = set()
    for el in root:
        if el.tag in ("shape", "text", "audio"):
            assert el.get("id") not in ids, "id dupliqué"
            ids.add(el.get("id"))
            assert int(el.get("endTime")) > int(el.get("startTime")), f"{el.get('label')}: durée nulle"
    for kf in root.iter("kf"):
        t = float(kf.get("t"))
        assert -0.01 <= t <= 1.01, f"keyframe hors calque t={t}"
    return True


# ----------------------------------------------------------------- guide (FR)
def pct(v):
    return f"{v * 100:.0f}%"


def describe_val(prop, v):
    if prop == "pos":
        return f"X {v[0]:.0f} / Y {v[1]:.0f}"
    if prop == "scale":
        return pct(v[0]) if abs(v[0] - v[1]) < 1e-6 else f"L {pct(v[0])} / H {pct(v[1])}"
    if prop == "rot":
        return f"{v[0]:.1f}°"
    return pct(v[0])


PROP_FR = {"pos": "Position", "scale": "Échelle", "rot": "Rotation", "opacity": "Opacité"}


def make_guide(plan, layers, slug, phone_dir, copied):
    fps = plan["fps"]
    T = lambda f: core.fmt_time(f / fps, fps)  # noqa: E731
    g = [f"# Guide de montage — {plan.get('title', slug)}", "",
         f"Projet : **{plan['width']}×{plan['height']}**, **{fps} i/s**, durée **{plan['duration']:.2f} s**.",
         "Les calques sont listés **du bas vers le haut** (le premier est tout en bas de la timeline).",
         "Temps = minutes:secondes (numéro d'image). Échelle 100% = taille de base. "
         "Position en pixels depuis le coin haut-gauche (centre = "
         f"X {plan['width'] / 2:.0f} / Y {plan['height'] / 2:.0f}).", "",
         "## 1. Mettre le projet dans Alight Motion", "",
         f"1. Copie le dossier **{slug}** (ou dézippe `{slug}.zip`) dans le téléphone à : `{phone_dir}/`",
         f"   (fichiers : {', '.join(sorted(copied)) or 'aucun média'}).",
         f"2. Alight Motion → importe `{slug}.xml` (ouvre le fichier avec Alight Motion, "
         "ou bouton d'import de projet/XML selon ta version).",
         "3. Si un calque apparaît vide/gris : touche-le → **Couleur & Remplissage** → **Média** → choisis le "
         "bon fichier (photo/vidéo). Les keyframes et effets restent en place.",
         "4. Ajoute la musique : **+** → **Audio** → place-la à **0:00**. Les **repères (bookmarks)** de la "
         "timeline tombent sur les temps forts.", ""]
    if plan.get("audio"):
        g.append(f"Musique prévue : `{plan['audio']}`" + (f" (BPM ≈ {plan['bpm']:.0f})" if plan.get("bpm") else "")
                 + (f", drop à {core.fmt_time(plan['drop'], fps)}" if plan.get("drop") is not None else "") + ".")
        g.append("")
    g += ["## 2. Calques, keyframes et effets", ""]
    for i, (L, comp, label, kind) in enumerate(layers, 1):
        start, end = comp["times"]
        g.append(f"### {i}. {label}  ({kind})")
        g.append(f"- De {core.fmt_time(start, fps)} à {core.fmt_time(end, fps)}")
        if L.get("blend"):
            g.append(f"- Mode de fusion : **{L['blend']}**")
        if kind == "text":
            g.append(f"- Texte : « {L['text']} » — police {L.get('font', 'Montserrat')} {L.get('weight', 800)}, "
                     f"taille {L.get('size', 64)}, couleur {L.get('color', '#ffffffff')}")
            if L.get("style_note"):
                g.append(f"- Style : {L['style_note']}")
        if kind == "adjust":
            g.append("- Calque d'ajustement : forme rectangle plein écran + effet **Lift** (fill 0) en premier : "
                     "les effets suivants s'appliquent à tout ce qui est en dessous.")
        summary = [t for _, t in sorted(describe_anims(plan, L.get("anim", []), fps)
                                        + describe_anims(plan, L.get("fx", []), fps), key=lambda x: x[0])]
        if summary:
            g.append("- En résumé (pour le refaire à la main, au choix avec les keyframes ci-dessous) :")
            g += [f"  - {line}" for line in summary]
        static = []
        rows = {}
        for prop in ("pos", "scale", "rot", "opacity"):
            val = comp["props"][prop]
            if isinstance(val, list):
                for f, v, e in val:
                    rows.setdefault(f, []).append((prop, v, e))
            else:
                static.append(f"{PROP_FR[prop]} {describe_val(prop, val)}")
        g.append(f"- Valeurs fixes : {', '.join(static) if static else '—'}")
        if rows:
            g.append("- Keyframes (Déplacer & Transformer) — l'easing s'applique **en arrivant** sur la keyframe :")
            g.append("")
            g.append("| Temps | Propriété → valeur | Easing |")
            g.append("|---|---|---|")
            for f in sorted(rows):
                vals = "; ".join(f"{PROP_FR[p]} → {describe_val(p, v)}" for p, v, _ in rows[f])
                eases = ", ".join(sorted({(core.EASE_FR.get(e, str(e)) if isinstance(e, str) or e is None else "courbe " + " ".join(f"{v:g}" for v in e)) for _, _, e in rows[f]}))
                g.append(f"| {T(f)} | {vals} | {eases} |")
            g.append("")
        if comp["effects"]:
            g.append("- Effets (dans cet ordre, de haut en bas) :")
            for key, params in comp["effects"]:
                fixed = ", ".join(f"{n}={_pv(v)}" for n, v in params.items() if not isinstance(v, list))
                manual = ""
                if key in comp.get("manual_fx", []):
                    manual = (" — ⚠ **à ajouter à la main** (pas dans l'XML : sa syntaxe n'est pas encore "
                              "apprise, voir « Apprendre » dans le SKILL)")
                if key == "bend":
                    org = {v: k for k, v in core.BEND_ORIGINS.items()}.get(params.get("originType"), "bottom")
                    fixed = (f"Origine (côté fixe) = {dict(bottom='Bas', top='Haut', left='Gauche', right='Droite')[org]}, "
                             f"Début = {float(params.get('offset', 0)) * 100:.0f} %, Avant le début = figé "
                             f"(l'Angle est animé ci-dessous)")
                if key in core.PREMIUM_EFFECTS:
                    manual += (" — 💎 effet **Premium** d'Alight Motion (abonnement nécessaire pour l'export ; "
                               + core.PREMIUM_FALLBACK.get(key, "sans abonnement : supprime-le") + ")")
                g.append(f"  - **{core.EFFECT_UI.get(key, key)}** — {fixed}{manual}")
                for n, v in params.items():
                    if isinstance(v, list):
                        seq = " → ".join(f"{T(f)}: {kv[0]:.2f}" for f, kv, _ in v)
                        g.append(f"    - `{n}` animé : {seq}")
        if L.get("note"):
            g.append(f"- Note : {L['note']}")
        g.append("")
    g += ["## 3. Easings utilisés (courbes à régler dans l'éditeur de courbe)", "",
          "| Nom | Bézier (x1, y1, x2, y2) |", "|---|---|"]
    for k, v in core.EASES.items():
        g.append(f"| {core.EASE_FR[k]} | {v if v else 'linéaire'} |")
    g.append("")
    g.append("## 4. Export conseillé\n\nExporter → Vidéo → 1080p, 30 ou 60 i/s, débit élevé. "
             "Vérifie d'abord l'aperçu en entier : chaque impact doit tomber sur un repère.")
    return "\n".join(g) + "\n"


ANIM_FR = {
    "zoom_in": "zoom avant lent {amount:.0%}", "zoom_out": "zoom arrière lent depuis {amount:.0%}",
    "zoom_punch": "ZOOM PUNCH : saute à {amount:.0%} sur le beat puis revient à 100% en {dur}s (Ease Out fort)",
    "zoom_pulse": "pulse d'échelle {amount:.0%} ({dur}s, overshoot)",
    "zoom_transition_out": "zoom de sortie jusqu'à {amount:.0%} sur la coupe ({dur}s, Ease In fort) + motion blur",
    "zoom_transition_in": "zoom d'entrée : part de {amount:.0%} et atterrit à 100% ({dur}s, Ease Out fort)",
    "velocity_zoom": "zoom velocity vers {amount:.0%}",
    "shake": "SECOUSSE {dur}s : position ±{amp}px, rotation ±{rot}° qui s'éteint (ou effet Shake)",
    "impact": "IMPACT : zoom punch {amount:.0%} + secousse {amp}px",
    "hit": "HIT (beat) : à-coup violent {amp}px / {rot}° une clé par image pendant {dur}s + zoom {zoom:.0%} "
           "(laisse le Motion Blur faire le flou)",
    "burst": "SHAKE fort (changement de plan) : à-coups {amp}px / {rot}° une clé par image pendant {dur}s",
    "zoom_settle": "ATTERRISSAGE : arrive zoomé à {amount:.0%} incliné de {deg}°, se pose à 100% / 0° en {dur}s "
                   "(Ease Out expo)",
    "push": "poussée : zoom avant jusqu'à {amount:.0%} en {dur}s puis reste (Ease Out expo)",
    "zoom_steps": "ZOOM EN PALIERS : sur chaque temps l'image avance de {step:.0%} en {snap} images et RESTE "
                  "(100 → 107 → 114 %…, Ease Out expo)",
    "rock": "BALANCEMENT sur les temps : rotation ±{deg}° alternée + respiration d'échelle {zoom:.0%} (Ease In-Out)",
    "bend": "BEND (Plier) : angle 0 → {angle}° en {dur}s puis retour à 0 en {back}s (côté fixe = {origin})",
    "bend_keys": "BEND (Plier) animé par clés (côté fixe = {origin})",
    "wiggle": "tremblement caméra continu ±{amp}px",
    "slide_in": "arrive depuis {frm} en {dur}s (Ease Out fort)", "slide_out": "sort vers {to} en {dur}s (Ease In fort)",
    "drift": "dérive lente de ({dx},{dy}) px", "spin_in": "entrée en tournant {deg}°", "spin_out": "sortie en tournant {deg}°",
    "tilt": "coup de rotation {deg}° puis retour (overshoot)", "fade_in": "fondu d'entrée {dur}s",
    "fade_out": "fondu de sortie {dur}s", "flash": "flash d'opacité {dur}s", "pop_in": "apparition pop (0 → 100%, overshoot)",
    "pop_out": "disparition (100% → 0, anticipation)", "squash": "squash & stretch {amount:.0%}",
    "jump": "saut de {height}px", "breathe": "respiration (échelle verticale)", "float": "flotte de haut en bas ±{amp}px",
    "sway": "balancement ±{deg}°", "walk": "marche (rebond + bascule)", "tv_off": "extinction TV (ligne puis point)",
    "keys": "keyframes manuelles ({prop})",
    "flash_fx": "FLASH : Exposition +{strength} puis revient à 0 en {dur}s", "dark_hit": "assombrissement {strength}",
    "dblur": "flou directionnel {strength} ({dur}s)", "zoomblur": "flou zoom {strength} ({dur}s)",
    "blur_in": "flou gaussien {strength} → 0 en {dur}s", "blur_out": "flou gaussien 0 → {strength} en {dur}s",
    "rgb": "séparation RVB {strength}", "glitch": "GLITCH (déplacement aléatoire {mag})", "shake_fx": "effet Shake mag {mag}",
    "bw": "noir & blanc", "stretch": "étirement {scale}", "wave": "onde {mag}", "spinblur": "flou rotatif {angle}°",
}


def describe_anims(plan, items, fps):
    import inspect
    out = []
    for it in items:
        it = dict(it)
        if "effect" in it:
            out.append((-1, f"effet fixe {it['effect']}"))
            continue
        name = it.pop("p")
        fn = core.ANIM_PRESETS.get(name) or core.FX_PRESETS.get(name)
        if fn is None:
            continue
        args = {k: v.default for k, v in inspect.signature(fn).parameters.items()
                if v.default is not inspect.Parameter.empty}
        args.update(core.resolve_args(plan, it))
        key = "flash_fx" if name == "flash" and fn is core.FX_PRESETS.get("flash") and "strength" in args else name
        when = args.get("at", args.get("start", (args.get("beats") or [None])[0]))
        if isinstance(when, str):
            when = core.resolve_time(plan, when)
        if name == "keys":
            ks = args.get("keys") or [[0]]
            when = core.resolve_time(plan, ks[0][0])
            args["prop"] = f"{args.get('prop')} : " + ", ".join(
                f"{core.resolve_time(plan, k[0]):.2f}s→{k[1]}" for k in ks)
        if when is None:
            when = 0.0
        tpl = ANIM_FR.get(key, name)
        for k in ("frm", "to", "origin"):
            if k in args:
                args[k] = {"left": "la gauche", "right": "la droite", "top": "le haut",
                           "bottom": "le bas"}.get(args[k], args[k])
        try:
            txt = tpl.format(**{k: (round(v, 2) if isinstance(v, float) else v) for k, v in args.items()})
        except (KeyError, ValueError):
            txt = tpl
        span = f" → {core.fmt_time(args['end'], fps)}" if "end" in args and "start" in args else ""
        out.append((when, f"{core.fmt_time(when, fps)}{span} : {txt}"))
    return out


def _pv(v):
    if isinstance(v, bool):
        return "on" if v else "off"
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan")
    ap.add_argument("--out", default="am_out")
    ap.add_argument("--media-dir", help="folder with the media named in the plan (default: plan's folder)")
    ap.add_argument("--zip", action="store_true")
    ap.add_argument("--library", help="learned effect snippets folder (inspect_am_xml.py --learn)")
    ap.add_argument("--with-audio", action="store_true",
                    help="also put the music in the XML (experimental: else add it in the app)")
    ap.add_argument("--no-frame", action="store_true",
                    help="no smart framing (bars removal + subject focus) for cover media")
    ap.add_argument("--no-ai", action="store_true", help="framing without the AI mask (saliency only, faster)")
    ap.add_argument("--force", action="store_true", help="build even if the plan check finds blocking errors")
    a = ap.parse_args()
    build(a.plan, a.out, a.media_dir, a.zip, a.library, a.with_audio, not a.no_frame, not a.no_ai, a.force)


if __name__ == "__main__":
    main()
