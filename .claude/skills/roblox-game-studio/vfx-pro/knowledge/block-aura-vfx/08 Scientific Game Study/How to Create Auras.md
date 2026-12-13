---
tags: [roblox, auras, vfx, guide]
updated: 2026-11-08
places: vfx workshop · block rate 99  live game
---

# How to Create Auras

Read this before building any aura. It also follows Block Rules, [[Beam Work]], [[Fog and Haze]] and AI Block Builder Guide; those rules apply to auras too.

## What an aura is
- VFX built **around the player**. The player is the core. It's R6 and gets a custom tag (name, subtitle and odds) above the head.
- Higher tiers get a **custom idle animation** and **one music track** (instrumental, no SFX). Some auras have no idle.
- **Rarer means bigger and better.** The stated rarity is a floor, so aim one tier higher.

## Tier scale (calibrated by the user)
| Rarity | Size | What it looks like |
|---|---|---|
| 1/5 – 1/1000 | body + floor, about 6–10 studs | A few pro emitters, a floor glow, sparkles, small orbiters. No idle or music needed. |
| 1/10K (Cinder) | about 10 studs | Hero prop (ember in hand), body cracks, tilted smoky ring, floor stack, currents, idle, music |
| 1/15K (Umbra) | about 12 studs | Small singularity hero with accretion ring and moons, starfield body, tendrils |
| 1/5M (Verdant) | about 25 studs | World-tree behind the player: solid wood tubes plus glowing veins, about 240 leaves, wisps, god rays, meadow, nebula |
| 1/50M | about 45 studs | Giant hero object (36-stud tesseract) plus several systems |
| **1/500M+** | **about 100 studs, a whole world** | Sky-dominating hero with a strong glow halo, ground set pieces (islands plus figures), hanging light-casting objects, streaks across the frame, outer rain or columns, 1000+ beams (Segfault v2). Reference: Sol's RNG "Necromancy". |

The user rejected the first 45-stud 1/500<your path>would fit a 1/50M more".

## Hard rules
1. **Every ParticleEmitter must have `LockedToPart = true`.** The user called this very important. Force it as the last build step, even when the pro recipe has it off.
2. **Pro textures only.** Copy whole pro recipes, then change only uniform scale and a luminance-preserving hue. Never invent settings for a pro texture.
3. **No magic rings** (sigils, rune circles, portal rings). Normal rings are OK when small: accretion disc, halo. The user disliked the big corona "rings" on Solar and Bloodmoon. Replace a ring with a real object (sun-star crown, dark eclipse moon).
4. **Check native recipe sizes before scaling.** Corona recipes are 30–83 studs natively, so a 0.42 scale made a 35-stud swirl.
5. **Black-background textures need LightEmission ≥ 1.** At −10 they draw a hard black shape. For darkness use an underlay at −5.
6. **No blotchy puffs.** Big dark nebula layers (obscura bf1/bf2/bf3) and void-pull fog break into round blobs at aura scale. Use a curl-smoke backdrop instead.
7. **Sprite-sheet textures** (e.g. 11355872735) render as a grid of blobs unless you use them with their flipbook layout.
8. **Bright floors:** additive glow disappears on them. Add an LE 0 alpha pool (18450523933). Turn CastShadow off on the rig.
9. **Bark and line beams** render thinner than their width. Build trunks and limbs as solid tube chains (cylinders plus ball knots along a bézier) with glowing vein beams on top (ZOffset = radius).
10. **Sphere emitter hosts** read as glass orbs. Flatten them into ellipsoids.
11. The title must stay readable: give it a dark stroke when the background glows.

## Workshop pipeline (vfx place)
- `ServerStorage.AuraCore`:
  - helpers: part, motor, att, emitter, beam, bezier
  - `recipe` (pyroclast short-key format)
  - `cloneScaled` (copy a pro emitter, beam or trail with scaling)
  - `buildRig` (saythrt BaseRig; `directIdle` disables the pack's Animate script and sets the `IdleId` attribute)
  - `buildTitle`
  - pose solving: `limbFrame`, `limbAt`, `poseKeyframe` with `pose.easing` (Constant = glitch snap)
  - `uploadAnimation` (KFS → CreateAssetAsync, creator 821712978)
- `ReplicatedStorage.AuraRuntime` (client): loads the idle on the Animator with retries, prewarms, and drives emitter TimeScale, beam TextureSpeed and anim speed from music loudness. `onBeat` hook.
- One `<Name>Kit` module and one `<Name>Motion` client script per aura. Kits clone pro recipes from built blocks (`workspace.obscura`, `workspace.kernel`) or from recipe modules (`PyroclastRecipes`, `OverworldRecipes`).
- `ReplicatedStorage.TesseractMath` is the shared 4D math used by Segfault.
- **Rebuild in place** (the user drags rigs around): `kit.buildAll(workspace, rig.HumanoidRootPart.CFrame)`.
- Edit-mode `require` caches modules. To refresh AuraCore, clone it, destroy the old one and reparent the clone.

### Idle animation recipe
1. Describe the pose with world-space limb **directions** plus torso lift, lean and turn. `limbFrame(direction, rightHint)` turns a direction into the limb's orientation.
2. Solve with `limbAt` → `poseKeyframe` (Transform = C0⁻¹ · desired · C1).
3. Use 2–3 keyframes on a 2.4–4 s loop at priority Action.
4. Upload the KFS, then put the id in the kit. Load it through AuraRuntime, never the pack's Animate script (that one didn't load reliably).

## Live game pipeline (block rate 99)
- `Shared.Configs.AuraConfig`:
  - each aura's displayName, odds, subtitle, gradient and font
  - `roll` settings, `pick(luck, random)` (Sol's-RNG style, rarest first), `tier(odds)`, `formatOdds`
- `Assets.Auras.<id>`: template folders named by body part, holding attachments, emitters and welded Part hosts (`Offset` attribute). Spinners use the `Spin`/`Pivot` attributes.
- `ServerStorage.AuraTemplateKit`: builders that author the templates from OverworldRecipes, VoidRecipes, NoctifloraRecipes and block-model emitters. `kit.lock` forces LockedToPart.
- `Shared.AuraApplier`: `apply(character, id)` clones a template onto R6 or R15, welds the hosts, builds the AuraTitle billboard and tags spinners (`AuraSpinner`). `destroy()` removes it.
- `AuraService` (server): RollAura → a pending aura; DecideAura keeps or deletes it; EquipAura applies it server-side (everyone sees it) and re-applies on respawn.
- Client: `RollController` (ROLL/AUTO, reveal card with KEEP/DELETE), `InventoryController`, `IndexController` (aura Index on a dummy), `AuraMotionController`.
- `CharacterService` forces R6.

### Adding a new aura to the game
1. Add an entry to `AuraConfig.auras`: displayName, odds, subtitle, gradient, font.
2. Add a builder to `AuraTemplateKit.builders`, then run `kit.build(id)`. Check it on `Assets.AuraDummy` or in the Index.
3. Check scale against the tier table, and that every emitter is locked to its part.

## Capturing
- Particles do render in Edit, but they need time (user, 2026-11-08). PreloadAsync, set `workspace.CurrentCamera.CFrame` through execute_luau, `task.wait(15)`, then call `screen_capture` with NO camera params. Passing camera params shoots right after the move and comes out blank.
- Play is the most reliable check when several rigs are in one shot: bind a Scriptable camera with `BindToRenderStep` and capture without camera params. It also tests idle, music and spin.

## Live game additions (2026-11-08)
- `AuraConfig` entries can also set `map`, `idle`, `music` and `titleScale`. `map` is only a label for now; rolls are still global.
- `AuraApplier` plays `music` server-side and tags it `AuraMusic`. `AuraMotionController` plays `idle` on the local character while standing still, and drives TimeScale and TextureSpeed from loudness.
- `ServerStorage.MapAuraBuilders` holds the map auras. `ServerStorage.PyroclastRecipes` is ported from vfx; use it through `kit.pyro` and `kit.pyroBeam`. `kit.copy` clones any emitter, including map ones.
- Beam width runs along the attachment's Y axis when X is the curve direction. A flat sheet facing the camera needs Y across the view; crossed sheets at ±45° read from any side.
- Long spinning beam spans close into hoops. Keep spans under about 70–90° so they read as streaks, not rings.

## Auras built
| Aura | Odds | Place | Notes |
|---|---|---|---|
| Glimmer, Dewdrop, Kindling, Azure, Amethyst | 1/5 – 1/100 | block rate 99 | starter set |
| Solar | 1/200 | block rate 99 | sun-star crown (the corona ring was replaced) |
| Bloodmoon | 1/350 | block rate 99 | eclipse moon: dark core plus ForceField shell (the corona ring was replaced) |
| Stardust, Thornveil, Nebula | 1/500 – 1/1000 | block rate 99 | orbiters, vines, nebula |
| Cinder | 1/10K | vfx | ember keeper, idle 127780735824196 |
| Umbra | 1/15K | vfx | void singularity, idle 115381801282690 |
| Verdant | 1/5M | vfx | world-tree, idle 95481457926770 |
| Segfault | 1/500M | vfx | glitch world with a 4D tesseract, idle 120540924807346 |
| Firefly, Ashfall, Gloam | 1/100 – 1/250 | block rate 99 | map starters (Overworld, Underworld, Void) |
| Galewind, Magmaborn, Spirebound | 1/800 – 1/2000 | block rate 99 | leaf gusts, molten body, black needle fan |
| Skyhold | 1/4000 | block rate 99 | floating island + waterfall, idle 80627712558840 |
| Evernight | 1/6500 | block rate 99 | map lotus throne + dark back lotus, idle 71852975097624 |
| Hellgate | 1/10K | block rate 99 | basalt gate filled with lava, idle 90478365046513 |
| Abaddon | 1/100M | block rate 99 | inverted citadel world, about 70 studs, eclipse, cages, kneeling figures, idle 99750997561626 |
