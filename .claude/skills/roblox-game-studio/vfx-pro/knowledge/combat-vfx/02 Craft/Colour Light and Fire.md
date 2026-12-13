---
tags: [craft, colour, fire]
---
# Colour, Light and Fire

← [[00 START HERE]]

## Defaults
- **Author in white**, then tint with one ColorSequence pass per layer, or keep white with one accent colour.
- **LightInfluence 0** for glow, sparks and rings, so they look the same day or night. Use 0.3–1 for smoke and dust that should sit in the world.
- **LightEmission**: 1 = additive glow; 0–0.2 = solid/alpha body (ink, smoke, rocks); **negative LE (−1 … −10, even −50) with Brightness 5–25** = dense, saturated colour that doesn't wash to white. Use it for dark smoke and "solid" hot shapes.
- Brightness above 1 only matters with LE > 0, or with negative LE. Bloom turns Brightness 20–100 into HDR glow.

## Fire (the pack's own recipe, #81 and EmberBurst)
| Layer | Colour | LE | Brightness |
|---|---|---|---|
| Flame body / tongues / blast | `b42400` (180, 36, 0) | 0.7 | 25 |
| Flash flames | `ff5a12` / `ff7a2a` | 1 | 20–25 |
| Hot core | `ff8a3a` | 1 | 12 |
| Rings | `9a2400` → `ffffff` over life | 1 | 3–5 |
| Embers | `ee2800` | **0** | **100** |
| Spark stars | `b43502` → `c24100` | 0.75 | 60–100 |
| Dark smoke | `2a1e1a` | −2 | 15 |
| Soft smoke | `6a4a3a` → `3a3836`, LI 0.5 | 0 | 1 |
| Rocks | `3a2a24`, LI 0.4 | 0 | 1 |

Deep red at extreme brightness reads as yellow-orange fire in the core and red at the edges. Don't paint fire yellow; let bloom do it.

## Other palettes that worked
- **Violet anime hit** (TestHit): dark `0d0a1c` / mid `5b2bff` / hot `c9a6ff`. This uses the Brigade dark/mid/hot copy technique ([[Other Packs Craft (Brigade style)]]); it works for anime looks but is not the 100+ pack style.
- **Ice slash**: dark `0b1236` / mid `2f7bff` / hot `9fe0ff`.
- **Electric**: dark `0b1236` / mid `2f6bff` / hot `a8ecff`, white core `f2fbff`.
- **Water**: dark `06183a` / mid `1768ff` (LE −1 Br 6) / foam `e9fbff` (LE 1, Br ≤ 0.7).
- **Chromatic/prism**: white everything + rainbow textures (`14738257845`, `15020647902`, `138111953688137`, `12188469991`, `14202019268` chrome mist) + RGB-split bolts. See [[Beams Trails and Procedural]].

## Overexposure fixes
- A white blob at the centre means too many additive layers overlap. Lower Br on the hot copies (to 2–3), shift the hot colour towards the hue (`9fe0ff`, not `ffffff`), cut the flash size, or turn crystal/shard layers to LE 0 (glassy, not glowing).
- Lights: PointLight with `FlashBrightness` 6–14, `FlashTime` 0.3–1, Range 16–40.
