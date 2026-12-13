# VFX lessons

Rules the developer has taught about effects, each with the moment behind it. Newest
at the bottom. These win over the references when they disagree. Add one entry
per piece of feedback: the rule, then **Why** (what happened) and **How to
apply**.

## 1. Actual VFX, never 3D objects

Build effects from ParticleEmitters, Beams and Trails with textures. Never
from 3D objects such as sphere or ball-cluster "puffs".

**Why:** after a "flat, terrible coloring" complaint on a strategy game's
explosions, they were remade as shaded 3D ball clusters, and those were rejected
too: they read as 3D objects, not effects.

**How to apply:** fix flatness with particle technique instead:
- layered flipbook emitters with offset spawn shapes, random rotation and
  staggered `EmitDelay`;
- colour and size sequences; a dark layer or black twin for value
  (`vfx-design.md` §3);
- soft opaque smoke textures at `LightInfluence` 1 so the scene shades them;
- warm colour ramps, and smoke beside fire carrying the fire's colour.

## 2. One dense effect, never a pile of effects

Quality is 15-30 tuned layers inside ONE effect, each layer with its own
texture. Not several finished effects fired together, and not a minimal one.

**Why:** a "sky rift + sigil + lightning + meteor + pillar + explosions"
ultimate was rejected as "too many effects at once"; a clean 4-beam + 2-particle
slash was rejected as too plain. The approved ones (a 30-layer punch hit, a
19-layer explosion, a 21-layer fire burst) sit in between.

**How to apply:** hit the numbers in `knowledge/combat-vfx/01 Rules/Quality Bar.md`.
A few strong strokes moving together in one direction beat many unrelated layers.

## 3. Smooth and long enough

Effects that end too fast are not satisfying. A slam reads well at about 1.5 s
with a lingering smoke aftermath; a weapon pull-out cut to 0.3 s read as no
animation at all. Beams fade in and out by width or transparency, never pop.

## 4. Match a reference frame by frame, with numbers

When there is a reference clip, "looks similar" is not done. Cut it into
frames (`scripts/clip_frames.py`), measure timing, sizes, colours, holes and
rims at every beat, write the beat timeline before building, then compare
frozen frames of yours against the same timestamps. A look-alike that only
matches the beats gets rejected.

## 5. Textures: painted beats procedural

Hand-drawn numpy shapes can read as lightning bolts or "AI" (soft gaussian
dots, perfect rings, symmetric stars). If you have an image generator, have it
paint the key shape (white and grey on black, hard edges), then key, crop,
recolour and slice it into a flipbook with `scripts/vfxtex.py`. The numpy
drawers stay fine for sparks, streaks, smoke masks and anything you can check
on black and on white.

## 6. Sound and action go together

Every beat of a designed sound needs something on screen at that frame
(slam = ground ring, bolt = sparks, steam = puffs). Measure the timing in Play
with a per-frame log, don't eyeball it. Ability sounds start quieter than shots.

## 7. No blown-out white, no blue smoke

If a core clips to white, lower Brightness or shift the colour until the hue
survives. Read `BloomEffect.Threshold` first: at 2 (new place default),
Brightness 1-3 reads as flat paint. Smoke at `LightInfluence` 1 under a cyan
sky turns blue: use warm smoke (about 204,152,120), and smoke beside fire takes
the fire's colour.
