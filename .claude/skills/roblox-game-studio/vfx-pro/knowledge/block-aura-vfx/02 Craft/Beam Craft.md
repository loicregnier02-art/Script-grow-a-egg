---
tags: [craft, beams]
---
# Beam Craft

The user's approved standard is the **Tesseract** practice block (vfx test, 180,80,240): 0 visible parts, 0 FaceCamera beams, everything 3D. "that's good beam work right there." Before it, my beams looked flat because I overused `FaceCamera = true` ("face camera makes it look 2d on many effects").

Related: [[Snippets]] (ring/column/bezier code) · [[ZOffset Layering]] · [[Lighting and Blend Modes]] · [[Readable Composition#Particles first, beams as accents]] · scientific-game recipes: [[Beam Work]]

## 1. FaceCamera
- **Default `FaceCamera = false`**: the beam is a real quad in world space.
- `FaceCamera = true` **only for hairline light streaks and thin outline glows** (and the pro way of drawing wireframes/filigree/veins with many thin lines). Never for columns, funnels, tethers, rings, ribbons, waterfalls, panels or anything with body — they read as flat paper cards.
- Checklist: list every FaceCamera=true beam and justify it as a hairline; screenshot from two angles (side + above) to prove nothing is a flat card.
- Pros: FaceCamera true on 61% of 4,312 beams (wireframes, outlines, veins, glitter strands, filigree: thin, Stretch, TL 0.1–2, B 1–10, seg 10–50, tspd 0.02–1). 3D beams for ribbons, tornado walls, curved sheets, panels, curtains, vines, halos.

## 2. Attachment geometry (verified in Studio)
- With FaceCamera=false the **width runs along the attachment's local Y (SecondaryAxis)**.
- **CurveSize bends along local X (Axis):** `P1 = A0 + A0.Axis·CurveSize0`, `P2 = A1 − A1.Axis·CurveSize1` (cubic bezier P0..P3).
- Build every attachment with `CFrame.fromMatrix(pos, curveDir, widthDir)`, `curveDir ⟂ widthDir`. If local Y is parallel to the beam the width falls back to an arbitrary direction.
- Width is constant along the beam except the linear Width0→Width1 taper; the quad vanishes edge-on.
- Set `Attachment.WorldPosition` only **after** parenting (before = relative to parent, doubled offsets).
- Waterfall: `widthDir` = sheet tangent, `curveDir` = outward, positive CurveSize0 gives a natural lip arc.
- A flat sheet facing the camera needs Y across the view; crossed sheets at ±45° read from any side. Hero leaf beams with the normal tilted 45° read from the side and from above (Culmora).

## 3. Volume from several quads (never one billboard)
| Shape | Rig |
|---|---|
| **Thick line, tether, edge** | **Crossed pair**: two beams on the same path, widths along two perpendicular normals (+ profile). Derive normals from a reference vector that rotates with the object (`spin:VectorToWorldSpace(refAxis)`); a fixed world-up flips and pops. Add a FaceCamera hairline core (446111271) for crispness. |
| **Column, light shaft, funnel, tornado, cone, jet** | **Ring of N = 6–10 (up to 20) beams** around the axis, width tangent, `Width = 2πr/N × 1.2` at each end. Twist the top ring 45–90° for a spiral vortex. Real parallax: the far wall shows through the near one. Radius can be animated by rewriting attachment CFrames. |
| **Flat ring, orbit, band** | **N segments sharing attachments**: segment k = A_k → A_{k+1}, Axis = tangent, Y = radial, `CurveSize0 = CurveSize1 = 4/3·tan(Δθ/4)·R` (true circular arc). Use **few long beams (4 per circle)**. Put it on an invisible anchor part rotated with `BulkMoveTo`. Crossed variant: second set with `fromMatrix(pos, tangent, radial)` (band + fin). |
| **Panel / face** | One quad; attachments at the midpoints of two opposite edges, width along those edges, Width0/Width1 = edge lengths (unequal = trapezoid). Width directions must point the same way or it bow-ties. |
| **Ribbon / helix** | Chain of shared attachments; Axis = tangent, CurveSize ≈ segment × 0.33; roll the width direction around the tangent for a twist. |
| **Circle halo from 2 beams** | Two beams span the diameter D with `CurveSize ±(2/3)·D` (bezier semicircles), width 8–110, T 0.95 for huge ones (gaia). |
| **Field-line loop** | One beam between two pole attachments; top Axis = outward + up·lift, bottom = −outward + up·lift, CurveSize0 = CurveSize1 = reach (Pulsar). One smooth piece. |
| **Leaf / petal** | Width is linear, so one beam can only taper: **2 beams joined at the widest point** (no fade at that joint), or 3 side-by-side strips for a lens shape (each 2 beams small→wide→small with a shared mid attachment, Axis = tangent). |
| **Shape + fill** | Outline = attachment chain (Axis = tangent, CurveSize ≈ 0.33·seg); veins from a base point to edge points; fill = flat invisible parts with Box-shaped emitters (iris em1). Put everything on one hinge part. |

## 4. Smooth, one-piece beams (user rules)
- "beams should never look seprated it needs to look smooth like 1 beam" (thalassyn kelp). Build a curved ribbon as **ONE cubic bezier beam**, animated by moving the end attachments, instead of a chain. Only chain when the recipe has no end fade.
- **Exact bezier from control points:** `A0.Axis = (P1−P0).Unit`, `CurveSize0 = |P1−P0|`, `A1.Axis = (P3−P2).Unit`, `CurveSize1 = |P3−P2|`. Split with de Casteljau at t = 0.5 when width must bulge; share the mid attachment with Axis on the tangent. Control points along the length give pointed tips; straight out sideways gives blunt round tips.
- **Smooth chains** (when needed): shared attachments, Axis = (next − prev).Unit each frame, CurveSize = segment length ÷ 3, Segments 20, thin widths. No straight polylines ("chunky").
- **Rings = 4 long beams** sharing tangent attachments. Never many short FaceCamera pieces whose ends overlap: additive overlaps double brightness at every joint ("avoid this at all cost make the connections smooth", Astral Hourglass).
- **Fade where beams connect:** a beam end that touches another piece (petal → stem, branch → trunk, tether → core) fades to 1, e.g. `0:1 → 0.15:0 → 0.85:0 → 1:1`. Internal joints of a continuous chain stay opaque. Overriding a pro recipe here is allowed.
- Never tile hard-edged textures (relic caustic 10816143374) into discs or fans: hard strip edges, reads as magic rings.
- A texture that fades at each end (glow tile 1512913149) makes chained segments look like **beads** → use a texture uniform along its length (aphelion).
- Long outer edges = one bezier, not per-cell segments (saw-tooth, chrysalith).

## 5. Texture UV mapping (verified)
- Stretch + TextureLength 1: **image top at Attachment0, bottom at Attachment1**; **image left edge on the attachment's +Y side**.
- Author beam textures vertically: flow runs top→bottom, cross-section profile left→right; profile alpha reaches 0 at left and right edges; for Wrap make top/bottom rows seamless.
- **Chains (ribbons, tendrils, helixes, lathe cages): `TextureMode = Stretch`, `TextureLength = 1`** → each segment shows one tile, joints line up. Wrap restarts per segment and shows a seam/knot (Aeonglass). Wrap is fine for single long beams and equal-length ring segments. Lava moat: TextureLength must equal the arc segment length.
- Keep texture brightness uniform along its length or every segment repeats the band.
- Beam has **no TextureOffset**. `TextureSpeed` defaults to **1** (everything scrolls) — set 0 for static panels. Changing speed keeps the offset; recreate the beam to reset.
- **Segments:** 1–2 for straight constant quads; 8–40 (pros 10/20–50/100) with curve or a transparency envelope. Segments 1 samples only the ends: an envelope {1 … 1} is invisible.
- `Texture = ""` renders nothing; for a solid dark body use a real texture such as LE 0 shaft-shadow 15022676703.

## 6. Pro beam settings
Universal (scientific-game study): TextureMode Stretch on ~99%, LightInfluence 0, LightEmission 1, transparency fades at both ends (`1 > 0.5 > 0.5 > 1` or `1 > 0 > 0 > 1`), never a flat solid line. Brightness 4–5 thin lines, 10 streaks, 0.4–1.2 wide sheets (wide + bright blows out). Thin lines carry brightness, wide sheets stay dim. Pros stack 2–3 beams on one path: thin core + wider soft glow (+ sometimes an LE 0.4 "shadow" twin).

| Use | Settings (source) |
|---|---|
| Curved energy tendrils / arms | FC true, Segments 50, CurveSize −35/15, width 3→12 or 16→2, Br 100, T `[0:1 0.17:0.05 0.63:0.28 0.84:0 1:1]`, textures 12251459424, 13712010449, spd 1–1.3 (sacrinare) |
| Tall column pillars | width 0→100 or 1→35, Segments 10, Br 0.2–200, spd 1–1.5, textures 15253860988, 16616704876, Z ≈ −5 (sacrinare) |
| Crackling arcs | 60+ short beams, width 2, CurveSize ±0.2–2.4, TextureLength 0.3, spd 2, Br 15, texture 12713360851 |
| Cross/bolt flicker | width 3, Br 100, texture 7151842823, len 0.3 |
| Leaf/panel quads | FC false, width 5.4, CurveSize 4.8/0.12, Segments 20, TextureSpeed 0, textures 17671381935 / 17671394210 / 17671379919 (gaia) |
| Vines | FC false, width 0→10, TextureSpeed −1, len 0.8, textures 14191603094 / 11829306338 (gaia) |
| Circle halos | 2 beams, CurveSize ±(2/3)·D, width 8–110, T 0.95, spd ±0.2–0.5, textures 13712010899, 115544666170781, 128120435243451, 8091475665, 13546935092, 11414312820 |
| Aurora curtains | FC false, Segments 100, width 0→4.4–8.8, CurveSize 0/2.36, 9-stop rainbow, Br 0.39–1.17, scroll 0.03–0.1, TL 0.125–0.75, 3 stacked textures 88864937187428, 106644698471013, 72550815923180 |
| Big soft backdrop sheets | width 20–55, CurveSize 4–6, Br 0.02–0.26, spd −0.05, textures 74952297548752, 73166456075502, 78483540207499 |
| Edge outline | 8 corner attachments, 12 edges often doubled, width 0.35–1, FC true, Br 4–5, TextureSpeed ±1. Textures 446111271 (lucid), 12713360567 + 1134824633 (primordial pair, Br 1/5, spd −1/1), 117603286277337 (caverna, opposite tapers 0.35→0 / 0→0.35 in two colours), 12713360851 (sacrinare) |
| Glow edge pair | caverna 14878902953 W 9→0 / 0→9 |
| Light-streak wings / spindles | euphoria 24 × 13280050232 + 24 × 125488210374229, width 0→2.43 / 0→7.28, Br 10, CurveSize −4.9/+4.9, FC false |
| Rainbow arcs | caverna 8965648552, width 1.85→0.31, CurveSize ±10–15 (opposite signs = S-curve), 7-stop looping rainbow, Br 5, Segments 33 |
| God rays / light curtains | glacier 112026818256420 (FC, W 100→25, C0 −55) + 103154446443770 wide (LE .15 Br 2.27); spire beams 209 wide |
| Light shafts | 14191603094 width 3→50 B 5 + 15022676703 LE 0 shadow twin + 18837316844 width 5→27 B 40 (Defiance) |
| Solid ring line | 18454568370 (euphoria's 108208410888098 is too faint for rings) |
| General energy beam | 18804963960 (user-supplied, "proven good on any design") |

**When creating beams with a texture a reference uses, copy that reference beam's Transparency, TextureMode, TextureLength, TextureSpeed, LightEmission** (`copyBeamSettings` in [[Snippets]]). Raw beams without the pro transparency curve render as opaque ugly ribbons (Solace crown). Opaque wide FaceCamera ribbons with no transparency curve are a known reject.

## Cube edges
- Edges must sit **exactly** on the core's corners (half of Core.Size). A slightly larger shell with the edges on the wrong one looks doubled.
- **Never a big ZOffset on cube edges** (it moves them toward the camera, they float off). Keep 0.02–0.05.
- A translucent core makes edges flip in front/behind as it spins (per-object sorting) → solid core, or accept it. A ForceField shell around the edges can fight them; drop it if they flicker.
- FaceCamera edges on a solid convex cube don't cut into it.
- Typical stacks: primordial flow pair 1134824633 + 12713360567 + lucid hairline 446111271; kit line 15781441958 + flame 13712010449; relic plasma 10472974536 + flame strip 14952985177 (LE 1, B 2, TL 0.25–0.5); ignityx line 79859337113979 as crossed quads + hairline.

## 8. Performance and driving
- Driving ~180 attachment CFrames + widths per frame runs smoothly (aphelion: 336 attachment sets/frame at 180 FPS). Cache colours; only rebuild ColorSequences/NumberSequences when the driving value changes (quantize).
- For rigid pieces that swing (petals, wings, plates, jaws), put all attachments + beams on **one invisible hinge part** and move only the hinge with BulkMoveTo (24 petals, 540+ beams at 139 FPS).
- Large positive ZOffset/brightness on crossing FaceCamera lines at one point blows out white: taper base widths and fade them where they converge.
- Beams depth-test against map geometry (cliffs clip distant effects).

## 9. Lessons list
- Bark and line beams render thinner than their width: build trunks as solid tube chains (cylinders + ball knots along a bezier) with glowing vein beams on top (ZOffset = radius) (Verdant).
- Arboric tendril beams used as huge 3D veils show hard flat edges.
- A FaceCamera glow beam along each curved culm drew stray parallel streaks.
- Horizontal sheets are nearly invisible edge-on; surfaces need a low camera or stacked sheets.
- Untextured "plain" beams are "horrible"; use pro textured stacks (13712010449 streak core + 14545014898 wisp glow; tendrils 12251459424 with bezier arcs).
- Flame strips with overlapping bases blow out: fade roots to T .85 (Emberwing feathers).
