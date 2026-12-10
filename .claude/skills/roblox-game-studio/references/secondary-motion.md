# Mouvement secondaire (cheveux, cape, manteau, panache, lambeaux)

Une pièce rigide soudée à une partie R6 a l'air "en carton". Deux niveaux :

## 1. Cinématique Blender : `scripts/blender/rbx_dynamics.py` (déformation réelle)

- Chaque pièce dynamique est une MeshPart `<Part>__<piece>` du FBX (`Character.build(split=True)`).
- `Secondary` construit une grille de brins depuis la géométrie de la pièce :
  - les colonnes vont en travers, les lignes dans le sens de la chute ;
  - les premières lignes sont épinglées à la partie R6.
- Simulation : Verlet, gravité, traînée, ressorts de forme (raides à la racine, souples au bout), brins inextensibles, liens de tissu, boîtes R6 en collision, sol et vent.
- Le maillage est skinné aux repères des brins, puis écrit en cache PC2 (`MESH_CACHE`). L'atlas cuit est conservé.
- Les collisions sortent la particule du côté de sa CIBLE : un pan de manteau poussé par une jambe ne reste jamais coincé du mauvais côté.

```python
import rbx_dynamics as D
sim = D.Secondary(fps=24, frames=240)
sim.track('Torso', [Matrix_world par frame])      # chaque partie R6 animée
sim.add(obj, 'Torso', D.CAPE, collide=('Torso', 'Left Leg', 'Right Leg'), pin=.15)   # surcharge de preset
sim.wind = lambda t, X: ...                        # champ de force (N,3) en studs/s² : brise, souffle VFX
sim.run(cache_dir, report=path)                    # écrit <obj>.pc2 + modificateur Mesh Cache
```

Presets : `CAPE` (sheet), `COAT`/`TATTERS`/`HAIR`/`HOOD` (radial autour de l'axe de la partie), `PLUME` (root : lignes = distance à `root`).

Convention : le script de modèle écrit `<Name>_dynamics.json` (`{"Head__mane": {"preset": "PLUME", "root": [...], "collide": [...]}}`) et la cinématique le lit.

Exemple complet : `crimson-knight/v6/cinematic.py` (`add_dynamics`, `wind`).

**Vérifier** : mesurer l'écart au rigide toutes les N frames (moyenne/max par pièce).
- Pics attendus aux impacts.
- Une valeur constante sur un plan fixe = pièce coincée.
- Puis des stills.

## 2. En jeu : `luau/Secondary.luau` (léger)

Roblox ne déforme pas une MeshPart soudée. Chaque pièce pivote autour de sa charnière (Weld), avec un ressort amorti piloté par la vitesse et l'inclinaison de sa partie R6.

À appeler après `R6Rig.build` : `Secondary.attach(char, specs)`.

Pour une vraie déformation en jeu : rigger la pièce avec des os (Bones) dans le FBX, puis animer les os côté client (même ressort).

## Contrôle rapide de forme : `scripts/blender/quick_view.py`

`quick_view(ch, out_png, colors)` : bande Workbench 5 vues en quelques secondes. À utiliser avant le `build()` complet (10–25 min de cuisson).
