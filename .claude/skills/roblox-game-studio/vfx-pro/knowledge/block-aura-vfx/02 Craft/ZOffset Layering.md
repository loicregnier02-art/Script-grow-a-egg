---
tags: [craft, zoffset, layering]
---
# ZOffset Layering

User (2026-09-25): "learn z offset… it's very important for layering and basically to avoid textures clipping, flickering."

Related: [[Fog Haze and Atmosphere]] · [[Beam Craft#Cube edges]] · [[Particle Craft]]

## How it works
Roblox sorts transparent things (particles, beams, transparent parts) **per object, back to front by their center's distance to the camera**, not per pixel. Two alpha-blended layers at similar depth swap order as the camera moves → flicker, popping, one layer "clipping" through another. `ZOffset` shifts the object's render depth toward the camera (positive) or away (negative), in studs, **without moving the simulation or changing size**. It is per emitter/beam, not per particle.

## Rules (every block)
1. **Never leave overlapping alpha layers at ZOffset 0.** Give every emitter and beam in a stack its own role-based ZOffset, back to front:

| Layer | ZOffset |
|---|---|
| Far background haze | −6 to −4 (pros: −4…−10, huge nebula −56…−64, contrast fog −16…−18, backdrop −221) |
| Mid fog bodies | −3 to −2 |
| Glow companions of those bodies | +0.5 to +1 above their body |
| Core haze | about −1.5 |
| Wisps | about +0.5 |
| Motes and sparkles | +1 to +1.5 |
| Focal flares and bursts | +2 to +3 (pros +15/+16 on big blocks) |
| Emitters inside a transparent part | +1.5 to +2.5 so they don't fight the part's faces |
| Centre star over a solid core | past the nearest corner, ~9 on a 10-stud cube |

2. **Beams:** coplanar or crossed beams on the same path need tiny distinct offsets, like the Roblox docs sample (0, 0.01, 0.02). Example: halo 0, braid 0.03, core 0.05, corner stars 0.08. Stops z-fighting shimmer between beams sharing attachments. Pros stack layers on the same disc with 0.001, 0.01, 0.02.
3. **Keep |ZOffset| ≤ ~5 near the camera.** Large positive values pull particles toward the camera, so they clip into geometry and vanish up close; large negative values are safe for big background layers. On large showcase blocks pros use bold offsets (−18…+16) and that's fine.
4. **Additive layers (LE 1) are order-independent**; flicker comes from the alpha bodies. Spend the offset budget there first.
5. **Engine limits:** a particle's fade-out doesn't fully respect ZOffset; many particles in one emitter can still pop. Reduce same-depth overlap with different sizes/lifetimes per layer and by not stacking 5+ alpha emitters at one point. Orbit the camera and watch for pops.
6. **Checklist:** after building, list every emitter and beam group with its ZOffset. No overlapping alpha layers may share a value.

## Pitfalls
- **Cube edges: 0.02–0.05 only.** ZOffset 6 made the noctiflora outline float off the cube ("the outlines dont sit at the cube and they like clip").
- ZOffset on veins floats them off bones/surfaces → offset the curve onto the surface instead (Ossuary). Exception: veins on tube trunks use ZOffset = radius (Verdant).
- A big ZOffset changes apparent size.
- ZOffset alone doesn't hide particles in front of an opaque part: put corona emitters on an attachment physically **behind** the opaque disc (Sanguine eclipse).
- Negative-LE emitters overlapping the core: ZOffset ~−9 so they don't dim the cube.
- Nullfall aura: black core at ZOffset 8–8.3 above the nebula sheets, stars at 9, to stop clipping.
- Starless Reach map: voidfall body 0.4 / core 1.2, bridge 1.6, tethers 2, particles 2.5.
- Overlapping coplanar **meshes** z-fight too (glacier Lake/LakeGlow with a different height ratio): scale overlays uniformly and offset slightly. Hex stones = 1 box + 4 wedges, never 3 overlapping boxes.
