# Chevalier écarlate v9: reference analysis (references/style-reference.png)

`ref_compare.py analyze` palette: #a32736 (base red) / #831e2a / #63111b (shade) / #44080f (deep) / #d93a4e (light),
gold #eec487 (16%: the accent), under-suit #251b23, violet clasps #443d69. Values: 65% dark, 19% mid, 16% light.

**A. Silhouette.** A wide top: pauldrons + spikes reach x ±2.6 (ratio 0.62-0.69 at shoulder height).
Narrow hips and legs (0.30), with a tall helmet and the plume curling up and forward over it. Things that leave the body:
- gold spikes on the pauldrons (3-4 per side, up and outward);
- the plume;
- torn red cloth at the hips and behind the left arm.

**B. Layers (skin → outside).**
| layer | shape | volume | colour | edges |
|---|---|---|---|---|
| under-suit | the R6 body | sticks to the body | #251b23 | shows in the gaps between plates and at the crotch |
| cuirass | stacked chevrons pointing down, 4 rows from the neck to the belt | each row lifts .05-.1 | red | gold trim on the lower edge of each V |
| sternum | gold V at the top, red keel down the middle | raised .12 | gold #eec487 | sharp |
| clasps | two 4-point stars at the collarbones | .08 | #443d69, light rim | |
| pauldrons | 3-4 curved plates stacked down the shoulder, jagged ends | stand off .2-.35 | red | gold edge on every plate + gold spikes |
| arms | overlapping plates down the arm (feather-like), vambrace | .1 | red | gold edges |
| belt | dark navy band with segments and a violet diamond gem at the front | .06 | #1e2040 | |
| tassets | two front plates (thigh), black gap between them, gold V at the knee | .08 | red | gold zig-zag at the bottom |
| torn cloth | hanging at the hips / back | free | #831e2a | ragged |

**C. Accessories.** Star clasps, belt gem, gold spikes (pauldrons, knees, helmet crest).

**D. Helmet / face.**
- Closed angular helm with a tall pointed crest and swept side fins.
- Gold V on the brow pointing down between the eyes; dark visor slot with white glowing eyes.
- Faceplate pointed at the chin, red cheek plates.
- Plume: thick red locks from the back of the crest, rising then curling forward (scorpion-tail curl).

**E. Colour and light.** Dark mass = shaded red + black suit, mid = base red, accent = GOLD trim (+ white eyes).
Light comes from the upper left (highlights on the upper-left faces of plates).

**G. Kit mapping.**
```
cuirass rows        -> face_plate(chevron(...), armor, depth .08-.1, lift per row) + thin gold chevron behind each (trim)
sternum V / keel    -> face_plate gold V + red keel plate
clasps              -> face_plate 4-point star (violet) + small gold rim
side / back plates  -> face_plate(shield) red, gold trim plates behind
pauldrons           -> stacked tilted plates (rbox rotated) red with gold rim plates + spikes(gold) (rbx_blender.spikes)
arm plates          -> band(...) + face_plate chevrons, gold edges
belt                -> ring(navy) + rbox segments + gem (face_plate diamond violet)
tassets / knees     -> face_plate(shield) red + gold chevron(up) at the knees + small gold spikes
torn cloth          -> cape(... tatter .5) short pieces at the hips + cape on the back
helmet              -> angular_helm(armor, dark, glow, crest=gold) + gold brow V + eye_slits(glow)
plume               -> rbx_hair lock() custom combed curl (wide grooved locks, forked tips), not thin strands
```
The design is an original "inspired" knight (no copied mesh or texture), named CrimsonKnight.

## Second reference: the character itself (manhwa panel, `references/character-manhwa.jpg`)
Fiche rule (01/02): the **character reference gives likeness, costume and palette**; the **game capture**
(`style-reference.png`) shows how the armour sits on an R6. Signature traits taken from the manhwa panel:
- huge red plume rising from the helm top, arcing BACK and falling down the back (not the scorpion curl);
- tall pointed helm with a central blade and jagged side fins, white glowing eyes;
- ragged red mantle around the neck and shoulders;
- steel-blue four-point star clasps on the chest, steel-blue belt gem; dark crimson plates, black gaps.
Kept from the game capture: layered plates with gold rims, gold pauldron spikes, stacked pauldron shells.

## Revision passes (each one rendered and compared; one named fault drives the next)
| Pass | Fault seen | Change |
|---|---|---|
| 0 (fast) | flat pauldron boards fanned out like wings | stacked half-ellipsoid shells |
| 1 | gold 29 % vs 16 %, spikes widen the silhouette at 25-35 % | gold moved under lower edges, thinner spikes, crest and horns red |
| 2 | gold blades sticking out, black suit on upper arms | smaller gold offset, deep-red upper-arm band, greaves |
| 3 | render dark values 33 % vs 65 %, saturation .51 vs .69 | darker, more saturated reds (bake lifts values) |
| 4 | silhouette too wide (crop-matched compare), spikes sideways | spikes more upward, taller plume |
| 5 | missing the character's signature traits (manhwa) | plume arcs back and down, helm blade + side fins, ragged mantle, steel-blue clasps |
| 6 | mantle collar hid the visor and the clasps ("two padded shoulders" fault when wide) | narrow short mantle sunk onto the torso top, clasps lowered |
