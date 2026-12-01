"""Fiches personnages ORIGINALES (style « mode / gekiga » a la Araki, aucun design existant repris).
Base anatomique : personnage de demonstration du skill, proportions et vetements refaits.
Sorties : 01_CHARACTER/enzo_v1.json, vito_v1.json, verde_lama_v1.json (Stand d'Enzo).
"""
import copy, json, os, math

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = json.load(open(os.path.join(HERE, "..", "..", ".claude", "skills", "anime-frame-studio", "examples", "character_hero.json")))


def G(ch, name):
    return next(g for g in ch["groups"] if g["name"] == name)


def J(ch, name):
    return next(j for j in ch["joints"] if j["name"] == name)


def scale_bones(ch, k):
    for n, f in k.items():
        j = J(ch, n); j["offset"] = [v * f for v in j["offset"]]


def spikes(joint, offset, radii, width, lst, color="hair", **kw):
    return {"type": "spikes", "joint": joint, "offset": offset, "radii": radii, "width": width, "color": color, "list": lst, **kw}


def lock(u, v, d, ln, curl=(0, 0, 0), flex=1.0, w=None, wind=1.0):
    s = {"uv": [u, v], "dir": list(d), "len": ln, "curl": list(curl), "flex": flex, "wind": wind}
    if w: s["w"] = w
    return s


def gold_studs(joint, pts, r=0.055, color="gold"):
    return [{"type": "ellipsoid", "joint": joint, "offset": list(p), "radii": [r, r, r * 0.8], "color": color} for p in pts]


# =====================================================================================  ENZO
def enzo():
    ch = copy.deepcopy(BASE)
    ch["name"] = "ENZO BELLACQUA (original)"
    ch["notes"] = "8.2 tetes, elance-muscle. Cheveux longs vert-noir, veste courte emeraude col montant + echancrure en V cloutee or, pans arriere longs, pantalon creme."
    scale_bones(ch, {"knee_L": 1.1, "ankle_L": 1.09, "elbow_L": 1.05, "wrist_L": 1.05, "chest": 1.03, "shoulder_L": 1.04})
    ch["palette"].update({
        "skin": {"base": "#EDC2A0", "shade": "#C08065", "dark": "#5A2A2C"},
        "hair": {"base": "#1F4A4E", "shade": "#10282C", "dark": "#060F12"},
        "jacket": {"base": "#1F9A78", "shade": "#126049", "dark": "#06281F"},
        "lining": {"base": "#E2C24A", "shade": "#9C7E22", "dark": "#4A3A0C"},
        "gold": {"base": "#F2CF5B", "shade": "#B68A26", "dark": "#5A4310"},
        "pants": {"base": "#ECE3CC", "shade": "#B9AC8D", "dark": "#6B6048"},
        "shirt": {"base": "#EDC2A0", "shade": "#C08065", "dark": "#5A2A2C"},
        "belt": {"base": "#2A2230", "shade": "#17121B", "dark": "#09070B"},
        "boots": {"base": "#6B3A26", "shade": "#3F2016", "dark": "#1C0E09"},
    })
    ch["face"] = {"eye_u": 21, "eye_v": -5, "eye_w": 17, "eye_h": 6.4, "iris": 0.3, "brow_v": 4.5, "nose_v": -24,
                  "mouth_v": -38, "mouth_w": 13, "ear_u": 84,
                  "neutral": {"brow": -0.35, "eye_open": 0.9, "mouth_open": 0, "mouth_curve": -0.05, "gaze": [0, 0]}}
    head = G(ch, "head")
    head["prims"][1]["radii"] = [0.27, 0.27, 0.29]          # machoire plus fine, menton marque
    head["prims"][1]["offset"] = [0, -0.3, 0.12]
    # --- cheveux longs : masse arriere qui tombe jusqu'aux omoplates (meches souples, retard + vent)
    hb = G(ch, "hair_back")
    back = [lock(u, v, (math.sin(math.radians(u)) * 0.22, -1, -0.06), ln, curl=(0.05 * math.sin(math.radians(u)), 0, 0.06), flex=1.4, w=w)
            for u, v, ln, w in [(105, 25, 1.55, 0.17), (125, 35, 1.85, 0.19), (145, 30, 2.05, 0.2), (165, 38, 2.2, 0.21), (180, 25, 2.3, 0.22),
                                (195, 38, 2.15, 0.21), (215, 30, 2.0, 0.2), (235, 35, 1.8, 0.19), (255, 25, 1.5, 0.17)]]
    side = [lock(78, 5, (0.25, -1, 0.3), 1.35, curl=(0.08, 0, 0.12), flex=1.6, w=0.13),
            lock(-80, 8, (-0.22, -1, 0.25), 1.25, curl=(-0.06, 0, 0.1), flex=1.6, w=0.12),
            lock(95, 50, (0.6, -0.8, -0.2), 0.9, flex=1.2, w=0.12), lock(-95, 50, (-0.6, -0.8, -0.2), 0.85, flex=1.2, w=0.12)]
    hb["prims"] = [{"type": "ellipsoid", "joint": "head", "offset": [0, 0.06, -0.1], "radii": [0.47, 0.52, 0.5], "color": "hair"},
                   spikes("head", [0, 0.05, -0.05], [0.46, 0.5, 0.5], 0.2, back + side, lag_mul=1.3, taper=0.7)]
    hb["highlight"] = "#5FB5B0"
    # --- frange asymetrique : raie a droite, grande meche qui barre le front vers la gauche
    hf = G(ch, "hair_front")
    hf["prims"][1]["list"] = [lock(-22, 50, (0.75, -0.55, 0.45), 0.72, curl=(0.05, -0.05, 0.12), w=0.12),
                              lock(-5, 52, (0.7, -0.7, 0.4), 0.82, curl=(0.06, -0.06, 0.1), w=0.11),
                              lock(14, 50, (0.45, -0.9, 0.35), 0.78, curl=(0.04, 0, 0.1), w=0.1),
                              lock(34, 44, (0.2, -1, 0.3), 0.7, w=0.09),
                              lock(-40, 40, (-0.15, -1, 0.3), 0.62, w=0.09),
                              lock(-58, 28, (-0.1, -1, 0.25), 0.95, flex=1.4, w=0.08),
                              lock(56, 30, (0.12, -1, 0.25), 1.05, flex=1.4, w=0.08)]
    hf["prims"][1]["width"] = 0.11
    hf["highlight"] = "#5FB5B0"
    # --- torse : taille fine, cage large, veste courte + col montant + echancrure en V
    t = G(ch, "torso")
    t["prims"] = [
        {"id": "pelvisv", "type": "ellipsoid", "joint": "pelvis", "offset": [0, -0.04, 0], "radii": [0.5, 0.36, 0.36], "color": "pants"},
        {"id": "abdo", "type": "capsule", "a": "spine", "b": "chest", "r": [0.5, 0.66], "color": "skin"},
        {"id": "ribcage", "type": "ellipsoid", "joint": "chest", "offset": [0, 0.46, -0.02], "radii": [0.86, 0.76, 0.5], "color": "jacket"},
        {"id": "collar", "type": "ellipsoid", "joint": "chest", "offset": [0, 0.98, -0.04], "radii": [0.46, 0.24, 0.38], "color": "jacket"},
        {"type": "ellipsoid", "joint": "pelvis", "offset": [0, 0.24, 0.0], "radii": [0.55, 0.1, 0.41], "color": "belt"},
    ] + gold_studs("chest", [(-0.17, 0.82, 0.55), (-0.11, 0.56, 0.6), (-0.06, 0.3, 0.61), (0.17, 0.82, 0.55), (0.11, 0.56, 0.6), (0.06, 0.3, 0.61)]) \
      + [{"type": "ellipsoid", "joint": "pelvis", "offset": [0, 0.24, 0.4], "radii": [0.13, 0.1, 0.05], "color": "gold"}]
    t["details"] = [
        {"type": "patch", "prim": "ribcage", "poly": [[-21, 66], [21, 66], [3, -20], [0, -34], [-3, -20]], "color": "skin"},
        {"type": "patch", "prim": "ribcage", "u": [-200, 200], "v": [-90, -52], "color": "skin"},     # veste courte : ventre nu
        {"type": "surf", "prim": "ribcage", "uv": [[-21, 66], [-11, 20], [-3, -20], [0, -34]], "w": 1.2},
        {"type": "surf", "prim": "ribcage", "uv": [[21, 66], [11, 20], [3, -20], [0, -34]], "w": 1.2},
        {"type": "surf", "prim": "ribcage", "uv": [[-120, -52], [-60, -54], [-25, -50], [-8, -40]], "w": 1.2},
        {"type": "surf", "prim": "ribcage", "uv": [[120, -52], [60, -54], [25, -50], [8, -40]], "w": 1.2},
        {"type": "surf", "prim": "ribcage", "uv": [[-12, 8], [-14, 0], [-12, -10]], "w": 0.7},                  # pectoraux
        {"type": "surf", "prim": "ribcage", "uv": [[12, 8], [14, 0], [12, -10]], "w": 0.7},
        {"type": "surf", "prim": "collar", "uv": [[-70, 40], [-30, 55], [0, 58], [30, 55], [70, 40]], "w": 1.0},
        {"type": "surf", "prim": "pelvisv", "uv": [[-95, 50], [-45, 60], [0, 62], [45, 60], [95, 50]], "w": 1.2},
        {"type": "surf", "prim": "pelvisv", "uv": [[0, 40], [1, 10], [0, -20]], "w": 0.7},
    ]
    # abdominaux dessines sur le capsule (traits de surface sur l'ellipsoide du bassin haut)
    # --- pans arriere de la veste (tissu souple : retard du bassin + vent)
    ch["groups"].append({"name": "coat_tail", "zbias": [0, 0, -0.55], "zbias_joint": "pelvis", "shade_mul": 0.6, "dark": True,
                         "prims": [spikes("chest", [0, 0.05, -0.12], [0.6, 0.3, 0.44], 0.2,
                                          [lock(148, -20, (0.12, -1, -0.07), 2.1, curl=(0.04, 0, -0.04), flex=1.7, w=0.21),
                                           lock(212, -20, (-0.12, -1, -0.07), 2.05, curl=(-0.04, 0, -0.04), flex=1.8, w=0.21)],
                                          color="jacket", taper=0.35, w_end=0.45, lag_joint="pelvis", lag_mul=1.6)],
                         "details": []})
    # --- bras : manches longues emeraude, epaulettes or, poignets or
    a = G(ch, "arm_L")
    a["prims"][0]["radii"] = [0.31, 0.37, 0.32]
    a["prims"][2]["color"] = "jacket"
    a["prims"] += [{"type": "ellipsoid", "joint": "shoulder_L", "offset": [0.1, 0.14, 0], "radii": [0.33, 0.09, 0.29], "color": "gold"},
                   {"type": "ellipsoid", "joint": "wrist_L", "offset": [0, 0.1, 0], "radii": [0.2, 0.09, 0.2], "color": "gold"}]
    a["details"] = [d for d in a["details"] if not (d["type"] == "ring" and d.get("t") in (0.97, 0.86))] + \
                   [{"type": "ring", "a": "elbow_L", "b": "wrist_L", "t": 0.55, "r": 0.2, "w": 0.5}]
    # --- jambes : pantalon creme ajuste, plis aux genoux ; chaussures pointues
    lg = G(ch, "leg_L")
    lg["prims"][0]["r"] = [0.42, 0.29]
    lg["prims"][2]["r"] = [0.29, 0.2]
    lg["prims"][3]["r"] = [0.21, 0.13]
    return ch


# =====================================================================================  VITO
def vito():
    ch = copy.deepcopy(BASE)
    ch["name"] = "VITO SARRE (original)"
    ch["notes"] = "8.5 tetes, massif. Crane rase, barbe courte, boucle d'oreille or. Long manteau cramoisi a motifs triangles noirs, col roule noir."
    scale_bones(ch, {"knee_L": 1.12, "ankle_L": 1.1, "elbow_L": 1.06, "wrist_L": 1.05, "chest": 1.06, "shoulder_L": 1.12, "spine": 1.05})
    ch["palette"].update({
        "skin": {"base": "#C8906C", "shade": "#8E5A44", "dark": "#3A1E1C"},
        "beard": {"base": "#2A1E1E", "shade": "#150E0E", "dark": "#080505"},
        "coat": {"base": "#B0222F", "shade": "#6E1420", "dark": "#2C070D"},
        "black": {"base": "#1E1B24", "shade": "#0F0D13", "dark": "#060508"},
        "gold": {"base": "#E8C45A", "shade": "#A88028", "dark": "#4E3B12"},
        "pants": {"base": "#2B2833", "shade": "#18161D", "dark": "#0B0A0E"},
        "boots": {"base": "#1E1B24", "shade": "#0F0D13", "dark": "#060508"},
    })
    ch["face"] = {"eye_u": 23, "eye_v": -7, "eye_w": 14, "eye_h": 5.0, "iris": 0.26, "brow_v": 3.5, "nose_v": -25,
                  "mouth_v": -40, "mouth_w": 15, "ear_u": 84,
                  "neutral": {"brow": -0.6, "eye_open": 0.8, "mouth_open": 0, "mouth_curve": -0.2, "gaze": [0, 0]}}
    ch["groups"] = [g for g in ch["groups"] if g["name"] not in ("hair_back", "hair_front")]
    head = G(ch, "head")
    head["prims"][0]["radii"] = [0.43, 0.5, 0.47]
    head["prims"][1]["radii"] = [0.33, 0.27, 0.31]           # machoire large
    head["prims"] += [{"type": "ellipsoid", "joint": "head", "offset": [0, -0.44, 0.27], "radii": [0.16, 0.12, 0.1], "color": "beard"},
                      {"type": "ellipsoid", "joint": "head", "offset": [0, -0.27, 0.36], "radii": [0.15, 0.035, 0.05], "color": "beard"},
                      {"type": "ellipsoid", "joint": "head", "offset": [-0.4, -0.12, -0.02], "radii": [0.04, 0.06, 0.04], "color": "gold"},
                      ]
    neck = G(ch, "neck")
    neck["prims"][0]["r"] = [0.36, 0.3]
    neck["prims"].append({"type": "ellipsoid", "joint": "neck", "offset": [0, 0.12, 0], "radii": [0.44, 0.3, 0.42], "color": "black"})   # col roule
    t = G(ch, "torso")
    t["prims"] = [
        {"id": "pelvisv", "type": "ellipsoid", "joint": "pelvis", "offset": [0, 0, 0], "radii": [0.68, 0.5, 0.46], "color": "coat"},
        {"type": "capsule", "a": "spine", "b": "chest", "r": [0.66, 0.78], "color": "coat"},
        {"id": "ribcage", "type": "ellipsoid", "joint": "chest", "offset": [0, 0.42, 0.02], "radii": [1.06, 0.86, 0.66], "color": "coat"},
        {"id": "collar", "type": "ellipsoid", "joint": "chest", "offset": [0, 0.96, -0.08], "radii": [0.6, 0.26, 0.46], "color": "coat"},
    ]
    tri = []
    for u0 in (-160, -125, -90, -55, 55, 90, 125, 160, 195):
        for v0 in (-50, -5, 38):
            if abs(u0) < 60 and v0 > 30: continue
            tri.append({"type": "patch", "prim": "ribcage", "poly": [[u0 - 13, v0 + 15], [u0 + 13, v0 + 15], [u0, v0 - 14]], "color": "black"})
    t["details"] = [
        {"type": "patch", "prim": "ribcage", "poly": [[-26, 70], [26, 70], [20, -95], [-20, -95]], "color": "black"},
        {"type": "surf", "prim": "ribcage", "uv": [[-26, 70], [-30, 40], [-22, 0], [-20, -95]], "w": 1.3},
        {"type": "surf", "prim": "ribcage", "uv": [[26, 70], [30, 40], [22, 0], [20, -95]], "w": 1.3},
        {"type": "surf", "prim": "ribcage", "uv": [[-30, 40], [-46, 20], [-40, 0]], "w": 1.0},         # revers
        {"type": "surf", "prim": "ribcage", "uv": [[30, 40], [46, 20], [40, 0]], "w": 1.0},
        {"type": "surf", "prim": "collar", "uv": [[-80, 40], [-35, 58], [0, 62], [35, 58], [80, 40]], "w": 1.1},
    ] + tri
    # jupe du manteau : 6 pans souples jusqu'aux genoux (retard du bassin + vent)
    pans = [lock(u, -30, (math.sin(math.radians(u)) * 0.25, -1, math.cos(math.radians(u)) * 0.18), ln, flex=fl, w=w)
            for u, ln, fl, w in [(30, 2.35, 1.2, 0.36), (-30, 2.35, 1.2, 0.36), (70, 2.4, 1.4, 0.42), (-70, 2.4, 1.4, 0.42),
                                 (115, 2.5, 1.7, 0.44), (-115, 2.5, 1.7, 0.44), (155, 2.55, 1.9, 0.44), (-155, 2.55, 1.9, 0.44), (180, 2.6, 2.0, 0.42)]]
    ch["groups"].append({"name": "coat_skirt", "zbias": [0, 0, -0.05], "zbias_joint": "pelvis", "shade_mul": 0.6, "dark": True,
                         "prims": [spikes("pelvis", [0, 0.1, 0], [0.7, 0.4, 0.5], 0.32, pans, color="coat",
                                          taper=0.25, w_end=0.7, lag_joint="pelvis", lag_mul=1.4)], "details": []})
    a = G(ch, "arm_L")
    a["prims"][0]["radii"] = [0.42, 0.46, 0.42]; a["prims"][0]["color"] = "coat"
    a["prims"][1]["r"] = [0.35, 0.28]; a["prims"][1]["color"] = "coat"
    a["prims"][2]["r"] = [0.29, 0.2]; a["prims"][2]["color"] = "coat"
    a["prims"] += [{"type": "ellipsoid", "joint": "wrist_L", "offset": [0, 0.12, 0], "radii": [0.23, 0.11, 0.23], "color": "black"}]
    a["details"] = [d for d in a["details"] if not (d["type"] == "ring" and d.get("t") in (0.97, 0.86))]
    lg = G(ch, "leg_L")
    lg["prims"][0]["r"] = [0.47, 0.33]
    lg["prims"][2]["r"] = [0.33, 0.24]
    return ch


# =====================================================================================  STAND : VERDE LAMA
def verde_lama():
    """Stand humanoide d'Enzo : armure vert jade, lames sur les avant-bras, crete, visage-masque."""
    ch = copy.deepcopy(BASE)
    ch["name"] = "VERDE LAMA (Stand d'Enzo, original)"
    scale_bones(ch, {"knee_L": 1.12, "ankle_L": 1.1, "elbow_L": 1.08, "wrist_L": 1.06, "chest": 1.05, "shoulder_L": 1.1})
    ch["palette"] = {
        "skin": {"base": "#9FE0C2", "shade": "#4E9C86", "dark": "#18443C"},
        "armor": {"base": "#2BB592", "shade": "#167560", "dark": "#06302A"},
        "plate": {"base": "#E9F4E8", "shade": "#A6C2B4", "dark": "#4C6A60"},
        "blade": {"base": "#D8FFF1", "shade": "#7CCFB8", "dark": "#2E6F60"},
        "gem": {"base": "#FF5A6E", "shade": "#B0243A", "dark": "#4A0A16"},
        "eye": {"base": "#F4F1EA", "shade": "#C9C4BC", "dark": "#C9C4BC"},
    }
    ch["face"] = {"eye_u": 22, "eye_v": -4, "eye_w": 16, "eye_h": 4.0, "iris": 0.0, "brow_v": 3, "nose_v": -24,
                  "mouth_v": -36, "mouth_w": 10, "ear_u": 84,
                  "neutral": {"brow": -1, "eye_open": 0.7, "mouth_open": 0, "mouth_curve": -0.3, "gaze": [0, 0]}}
    ch["groups"] = [g for g in ch["groups"] if g["name"] not in ("hair_back", "hair_front")]
    for g in ch["groups"]:
        for p in g["prims"]:
            p["color"] = {"skin": "skin", "jacket": "armor", "shirt": "armor", "pants": "armor", "boots": "plate",
                          "belt": "plate", "hair": "armor"}.get(p.get("color"), p.get("color"))
        for d in g.get("details", []):
            if "color" in d:
                d["color"] = "plate"
    head = G(ch, "head")
    head["prims"] += [{"type": "ellipsoid", "joint": "head", "offset": [0, 0.12, -0.08], "radii": [0.45, 0.48, 0.46], "color": "armor", "id": "helm"},
                      {"type": "ellipsoid", "joint": "head", "offset": [0, 0.32, 0.38], "radii": [0.06, 0.06, 0.04], "color": "gem"}]
    head["details"] = [{"type": "face", "prim": "cranium"},
                       {"type": "surf", "prim": "helm", "uv": [[-70, 10], [-35, 20], [0, 12], [35, 20], [70, 10]], "w": 1.2, "red": True}]
    ch["groups"].append({"name": "crest", "zbias": [0, 0, -0.2], "zbias_joint": "head", "shade_mul": 0.6,
                         "prims": [spikes("head", [0, 0.1, 0], [0.45, 0.5, 0.48], 0.13,
                                          [lock(0, 70, (0, 0.6, -1), 0.95, curl=(0, 0.3, 0), flex=0.4),
                                           lock(60, 45, (0.6, 0.2, -1), 0.7, flex=0.3), lock(-60, 45, (-0.6, 0.2, -1), 0.7, flex=0.3),
                                           lock(150, 20, (0.2, -0.6, -1), 1.1, flex=1.2), lock(210, 20, (-0.2, -0.6, -1), 1.1, flex=1.2)],
                                          color="armor", taper=1.2, lag_mul=0.8)], "details": []})
    a = G(ch, "arm_L")
    a["prims"] += [spikes("elbow_L", [0.18, -0.5, -0.05], [0.1, 0.1, 0.1], 0.13,
                          [lock(90, 0, (0.2, 1, -0.3), 1.45, flex=0.1, w=0.2)], color="blade", taper=1.4, lag_mul=0.0),
                   {"type": "ellipsoid", "joint": "shoulder_L", "offset": [0.12, 0.1, 0], "radii": [0.42, 0.18, 0.38], "color": "plate"}]
    t = G(ch, "torso")
    t["prims"] += [{"type": "ellipsoid", "joint": "chest", "offset": [0, 0.5, 0.42], "radii": [0.1, 0.1, 0.06], "color": "gem"}]
    t["details"] = [{"type": "patch", "prim": "ribcage", "poly": [[-40, 60], [40, 60], [25, -20], [0, -60], [-25, -20]], "color": "plate"},
                    {"type": "surf", "prim": "ribcage", "uv": [[-40, 60], [-25, -20], [0, -60], [25, -20], [40, 60]], "w": 1.1},
                    {"type": "surf", "prim": "ribcage", "uv": [[-12, 30], [-16, 0], [-10, -25]], "w": 0.7},
                    {"type": "surf", "prim": "ribcage", "uv": [[12, 30], [16, 0], [10, -25]], "w": 0.7}]
    ch["style"] = {"shade_th": 0.12}
    return ch


if __name__ == "__main__":
    out = os.path.join(HERE, "01_CHARACTER")
    os.makedirs(out, exist_ok=True)
    for n, f in (("enzo", enzo), ("vito", vito), ("verde_lama", verde_lama)):
        json.dump(f(), open(os.path.join(out, f"{n}_v1.json"), "w"), indent=1)
        print("ok", n)
