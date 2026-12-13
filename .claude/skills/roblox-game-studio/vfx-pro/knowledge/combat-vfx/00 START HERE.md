---
tags: [start, moc]
---
# Combat VFX: START HERE

> [!important] For Claude
> This folder teaches you to build **Roblox combat/skill VFX** (hits, slashes, fireballs, explosions, fire, smoke, lightning, water, shockwaves) at the quality of a top commercial combat VFX pack, without owning that pack:
> - the measured rules ([[Quality Bar]])
> - layer recipes with texture ids ([[Layer Cookbook]])
> - four finished effects that were approved, as rebuildable data ([[Our Effects]])
> - the runtime code (`03 Runtime/`)
> - the Studio workflow ([[Studio Workflow]])
>
> **Read these before building anything:**
> 1. [[Quality Bar]]
> 2. [[Taste Rules]]
> 3. [[Layer Cookbook]]
> 4. [[Studio Workflow]]
>
> Then build, verify with [[Verification]], and fix what you see.

## What "good" means here (one paragraph)
- **One effect, densely layered:** 15–30 emitters, each with its **own texture**.
- **Authored in white** and tinted afterwards. Fire is the exception: deep red-orange at very high Brightness.
- **Snappy:** median particle life about 0.4 s, and everything fires at t=0.
- **Smooth 11-key size curves** with big random envelopes.
- **Violent then frozen:** streaks at speed 150–900 with drag 8–16, and tiny sparks at Brightness 25–55.
- **A ~100-stud flash frame** lasting 0.05 s.
- **Shock rings** made of several different arc textures, spun at random, some in slow-mo (TimeScale 0.6–0.8).
- **Debris** with real gravity.
- **Realistic, partly world-lit smoke** that ages from light to grey.

Never stack several finished effects into a mega-ultimate. Never go minimal. Details are in [[Quality Bar]].

## How to work (the loop)
1. **Pick the concept**: one clear idea, such as "fire punch hit" or "water geyser".
2. **Look at references**: [[Role Recipes (all packs)]] and [[100+ Pack Deep Study]] for what each role looks like in pro packs; [[Our Effects]] for four approved builds you can rebuild and look at ([[Studio Workflow#Rebuild an effect from data]]).
3. **Choose layers** from [[Layer Cookbook]] and textures from [[Texture Library]], keeping each texture with its own settings.
4. **Build** the template in Studio with `execute_luau`: Part → Attachments → emitters with `EmitCount` / `EmitDelay` / `EmitDuration` attributes ([[Emit Convention]]).
5. **Play** it with `VfxPlayer` (runtime in [[Emit Convention]] and `03 Runtime/`).
6. **Verify** with freeze-frame captures at 0.1 / 0.3 / 1.0 s ([[Verification]]). Fix overexposure, tiny or invisible layers, cartoony smoke and orientation mistakes.
7. **Loop it** in Edit for the developer, and add a Play preview script.

## Map
| Folder | What |
|---|---|
| 01 Rules | [[Quality Bar]] (the measured formula) · [[Taste Rules]] (what was liked and rejected) |
| 02 Craft | [[Layer Cookbook]] · [[Curves Timing and Motion]] · [[Colour Light and Fire]] · [[Smoke and Atmosphere]] · [[Beams Trails and Procedural]] |
| 03 Runtime | [[Emit Convention]] + `VfxPlayer.lua`, `FireballPlayer.lua` |
| 04 Workflow | [[Studio Workflow]] · [[Verification]] · [[Gotchas]] |
| 05 Textures | [[Texture Library]] (texture vocabulary by role) · [[Labeled Flipbooks]] |
| 07 Our Effects | [[Our Effects]]: TestHit, Fireball (+ Explosion), EmberBurst as data, all approved |
| 08 Reference | [[100+ Pack Deep Study]] · [[Role Recipes (all packs)]] · [[Other Packs Craft (Brigade style)]] · [[Recipe Line Format]] |
| Tools | `VfxBuilder.lua` (data → instances) · `VfxSerializer.lua` (instances → data) · `python/` parser for `.rbxl`/`.rbxm` files (study any pack you own) |

## Hard rules (also in [[Taste Rules]])
- Quality is **one dense effect**, not many effects at once and not minimal.
- Smoke must look **realistic and dynamic**, never cartoony puffs with outlines (unless the effect is explicitly cel-ink anime).
- No blown-out white blobs: tone the hot layers until the colour survives.

## About the texture ids
The ids in these notes point at textures other creators uploaded to Roblox. They are here so you can see what each role looks like. Before you ship a game, swap in textures you made or have the rights to (the skill's `scripts/vfxtex.py` draws them).
