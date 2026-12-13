---
tags: [craft, smoke]
---
# Smoke and Atmosphere

← [[00 START HERE]]

## Realistic smoke (the user's preference)
**Cartoony:** puffy flipbooks with drawn outlines (`17246548699`, `16169821380`, `92451743493024`, `73418054202064`). Use these only for deliberate cel-ink anime effects.

**Realistic:** soft volumetric textures:
- `10180479311` soft smoke puff, the best all-round
- `7216854921` wispy haze
- `17425519237` soft shockwave cloud ring
- `17848837505` radial dust ring
- `14683477626` semi-real puff flipbook, good dark
- `124496681233800` dust 4×4
- the 100+ pack's smoke discs (`129296350147631`, `106926966774026`; one of these may be restricted)

### The six-layer dynamic smoke system (approved)
1. **DustKick** `124496681233800`: Spd 40–95, Drag 5, Spread 86 from Top, L .5–1, ×18. A fast radial kick.
2. **ShockCloud** `17425519237`: VelPerp Top, Size 4 → 26 (.15) → 42, T .2 → 1, L 1.1–1.5, RotSpeed ±25, Locked.
3. **DustRing** `17848837505`: VelPerp Top, 6 → 40, T .35 → 1, L .8–1.1, delay .03.
4. **Billow** `10180479311`: on a Disc-shaped part, Spd 22–48, Spread 84, Drag 2.4, Acc +2.5, Size 5 → 24 with env 2–5, T `(0:1 .06:.4 .5:.62 1:1)`, RotSpeed ±18, **colour ages `e2e5ea` → `b9bdc4` → `8d9199`**, LI .35, L 2–3.4, ×26.
5. **RisingWisps** `10180479311`: Spd 8–20, Spread 35, Acc +4, Size 4 → 18, ×10, delay .15.
6. **Haze** `7216854921`: Size 18 → 40, T .78–.85, L 3–4.2, Spd 6–14, Acc +1, LI .5, ×6, delay .3.

All layers: LE 0, Brightness ~1.6, LightInfluence .35–.5. Varied speed, spin and rise keep it alive.

### Dark smoke (fire and explosions)
- `14683477626` colour `2a1e1a`, LE −2, Br 15, T `(0:1 .15:.5 .6:.7 1:1)`, Spd 10–45, Drag 5, Acc +6, TS .8, ×10.
- Pair it with a softer brown-grey `10180479311` layer at LI .5 for the haze.

### Ground smoke rings (slow-mo)
The 100+ pack uses flat smoke rings `17247141881` / `16055618388` (Size 26, LE .65–.75, Br 0, TS .6) and ground discs (Size 0 → 43–60, T .77 → 1).

## Lighting reality check
The look depends heavily on the scene. In bright daylight, white smoke and glow merge with the sky; in a dark scene the same effect pops. Always check both ([[Verification]]).
