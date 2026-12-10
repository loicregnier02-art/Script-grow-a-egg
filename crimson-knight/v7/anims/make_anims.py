"""Compose les anims v7 à partir des exemples du skill (summon_caster / summon_soldier, refaits avec le lint) :
lanceur = marche d'entrée (4 pas, rebond contact/passage, bras opposés) + invocation décalée de O secondes + tenue finale ;
invoqué = émergence décalée de O + genou à terre tenu jusqu'à la fin. python3 make_anims.py"""
import json, os, copy
HERE = os.path.dirname(os.path.abspath(__file__))
EX = os.path.expanduser('~/.claude/skills/roblox-game-studio/scripts/anim_examples')
O, END, DIST, STEPS = 1.6, 10.0, 6.0, 4
caster = json.load(open(os.path.join(EX, 'summon_caster.json')))
soldier = json.load(open(os.path.join(EX, 'summon_soldier.json')))

def shift(spec, o):
    for k in spec['keyframes']:
        k['t'] = round(k['t'] + o, 3)
    for m in spec.get('markers', []):
        m['t'] = round(m['t'] + o, 3)

# ---------------------------------------------------------------- marche d'entrée
walk, half = [], 1.44 / (2 * STEPS)
for i in range(2 * STEPS + 1):
    t = i * half; z = DIST * (1 - t / 1.44)
    contact = i % 2 == 0; s = 1 if (i // 2) % 2 == 0 else -1          # jambe d'attaque alternée
    if contact:
        pose = {"Torso": {"rot": [-5, 6 * s, -2 * s], "pos": [0, -0.14, round(z, 3)]}, "Head": [-6, -4 * s, 0],
                "Right Leg": {"rot": [30 * s, 0, 3], "pos": [0, 0.06, 0]}, "Left Leg": {"rot": [-30 * s, 0, -3], "pos": [0, 0.06, 0]},
                "Right Arm": {"rot": [-16 * s, 0, 8]}, "Left Arm": {"rot": [26 * s, 0, -8]}}
        ease = "Cubic/Out"
    else:
        pose = {"Torso": {"rot": [-3, 0, 0], "pos": [0, 0.06, round(z, 3)]}, "Head": [-5, 0, 0],
                "Right Leg": {"rot": [-6 * s, 0, 2], "pos": [0, 0.12, 0]}, "Left Leg": {"rot": [14 * s, 0, -2], "pos": [0, 0.02, 0]},
                "Right Arm": {"rot": [-3 * s, 0, 6]}, "Left Arm": {"rot": [5 * s, 0, -6]}}
        ease = "Cubic/In"
    walk.append({"t": round(t, 3), "use": "Idle", "pose": pose, "ease": ease})
walk.append({"t": 1.6, "use": "Idle", "pose": {"Torso": {"rot": [2, 4, 0], "pos": [0, -0.06, 0]}, "Head": [-2, -3, 0]},
             "ease": "Cubic/InOut"})
shift(caster, O)
caster['keyframes'] = walk + [k for k in caster['keyframes'] if k['t'] > O + 0.01]
caster['keyframes'].append({"t": END - 0.6, "use": "SovereignStand", "pose": {"Head": [1, 4, 0], "Torso": {"rot": [0, -4, 0]}},
                            "ease": "Cubic/InOut"})
caster["keyframes"].append({"t": END, "use": "SovereignStand", "pose": {"Head": [5, 10, 0], "Torso": {"rot": [3, -10, 0]}, "Left Arm": {"rot": [6, 0, -6]}}})
caster['markers'].insert(0, {"t": 0.0, "name": "Walk"})
caster['name'] = 'ShadowMage_Eveil'

shift(soldier, O)
soldier['keyframes'][0]['t'] = 0.0
soldier['keyframes'].append({"t": END - 1.2, "use": "KnightKneel", "pose": {"Head": [-12, 4, 0]}, "ease": "Cubic/InOut"})
soldier['keyframes'].append({"t": END, "use": "KnightKneel", "pose": {"Head": [-10, 3, 0]}})
soldier['name'] = 'CrimsonKnight_Eveil'

json.dump(caster, open(os.path.join(HERE, 'Caster.json'), 'w'), indent=1)
json.dump(soldier, open(os.path.join(HERE, 'Knight.json'), 'w'), indent=1)
scene = {"name": "EveilScene", "actors": [{"anim": "Caster.json", "pos": [0, 0, 0], "yaw": 0, "palette": 0},
                                          {"anim": "Knight.json", "pos": [0, 0, -7], "yaw": 180, "palette": 1}]}
json.dump(scene, open(os.path.join(HERE, 'Scene.json'), 'w'), indent=1)
print('markers caster', caster['markers'], '\nmarkers knight', soldier['markers'])
