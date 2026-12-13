---
tags: [craft, recipes]
---
# Layer Cookbook

Pick layers by role. Every line is a proven setting from the 100+ pack or from our approved effects. Notation: L = Lifetime, Sz = Size curve, T = Transparency, Spd = Speed, LE = LightEmission, Br = Brightness, Z = ZOffset. "11-key ease" means the curve from [[Curves Timing and Motion]]. ← [[00 START HERE]] · textures: [[Texture Library]]

## Flash family (0–0.2 s)
| Layer | Texture | Settings |
|---|---|---|
| Mega flash | `9710916533` (lens streak) | Sz `(0:0 .15:70–100 1:0)` L .04–.08, Cam, LE 1, Br 25–35, Spread 25, ×3 |
| Shrink flash | `10556525755` | Sz 99/45 → 0 (quadratic), L .1–.17, LE 1, Br 20–35 |
| Star flash | `18118762332` | 11-key ease 4→16, env 4, L .1–.18, rot random, LE .7, Br 25 (fire) |
| Lens streak | `14367067724` | FacingCamera, Rotation 0, Sz ease 8→34, L .15–.25 |
| Soft core glow | `1075864321` | Sz ease 0→20, T .45–.6 → 1, L .35–.4, LE 1, Br 5–6, Locked |
| Blast mask | `14277915348` / `10176632695` | Sz ease 6→30 env 6, T .2→1, L .12–.2 |

## Ring / shock family (VelocityPerpendicular)
| Layer | Texture | Settings |
|---|---|---|
| Partial arcs ×3 | `15269685466`, `13417315210`, `12356382511`, `124446745740915`, `78217717322704` | ease 0→24–36, env 8–12, L .25–.7, Spread 25, Rotation ±360, RotSpeed ±200, LE 1, Br 3–5, **TS .65–.75** |
| Ring flipbooks | `73781423701221`, `13547068200` | 4×4 OneShot, ease to 20–30 |
| Ground ring | `124446745740915` on a Ground attachment, EmissionDirection Top, Locked | ease 0→34, TS .7 |
| Fluid shock (semi-real) | `18527700887`, `17388367001`, `133295143275412` | 11-key ease to 24–36, env 12–18, T `.7 → 1` linear, RotSpeed ±190–340 |
| Smoke rings | `17247141881`, `16055618388` | flat Size ~26, T `(0:1 .1:.77 .5:.76 .68:.9 1:1)`, LE .65–.75, Br 0, **TS .6** |
| Dark rings | `15642850379`, `75499158209761` | ease to 55, LE −3, Br 15, TS .7 |

## Streaks, needles, spikes (VelocityParallel)
| Layer | Texture | Settings |
|---|---|---|
| Ultra streaks | `16746472990` | Sz `(0:0 .08:8~1.7 .3:.7 .5:7 .8:5 1:0)` Spd 300–840, Drag 15, L .08–.22, LE 1, Br 25 |
| Needles | `13943284807`, `7016382152`, `6967099425` | pop to 4, Spd 120–320, Drag 12, L .15–.35, Br 20 |
| Hyper streak | `8274755886` | Spd 1689, Drag 55, L .03–.1, LE −50, Br 5, ×15 |
| Spikes (anime) | `16073841653` | Rotation −90, Squash grows 1→2, Spd 60–120, Drag 8, 4×4 |
| Lines (anime) | `7337572681` | Sz peak at .3 then shrink, Squash `(0:-.71 .22:-.3 .42:.04 1:0)` |

## Hot specks
| Layer | Texture | Settings |
|---|---|---|
| Sparks | `107574657473477` / `7922645282` | Sz `(0:0 .02:2.6~2.6 1:0)` Spd −30…300, Drag 3.4, LE 1, **Br 55** |
| Embers (fire) | `9563725311` | Sz .35~.3 → 0, Spd 25–90, Drag 4, Acc −25, **LE 0, Br 100**, colour `ee2800`, TS .8, ×35 |
| Spark stars | `15134750202` | 4×4, ease .6→4, Br 60 |
| Glitter (chromatic) | `109465571378879`, `109288132680706` | 4×4, LE .5 |

## Bodies
- **Fire**: `13765238618` (flame 4×4), `11822996479` (fire core), `16860307403` (flame tongues, VelPar Rotation −90). Colours and brightness in [[Colour Light and Fire]].
- **Energy/aura**: `16739538702`, `15332640191` (energy discs), `12817881196` (swirl).
- **Water**: `16708557658` (splash 4×4), `14261754295` (8×8), `15057892718` (WaterSplash, LE −2 Br 5.5), crowns `15999331354` / `15081467386`, ripple `12188469991`, ring `15990457929`, droplets `16171528032`.
- **Lightning**: `11492870634` (arcs, loop 18–24 fps), `14473100080` (side arcs), `13889972725` (crackle 4×4), column beam `5511893461`.
- **Ink (cel anime)**: crescent flipbooks `15028417355` / `13805841956`, inked puffs `124496681233800` / `87819339804153`, ink splatter `14431663347`.

## Smoke and debris
→ [[Smoke and Atmosphere]]. Rocks: `16070964921` (2×2 Random, 0 fps), Acc −50 to −733. Dirt chips: `15413764911`.

## Assembly template (a typical 20-layer hit)
1. Mega flash + shrink flash + star flash
2. Soft core glow + blast mask
3. 2–3 arc rings (slow-mo) + 1 ground ring
4. Ultra streaks + needles (+ spikes for anime)
5. Body: 2–3 layers (fire, energy or ink)
6. Sparks/embers (gravity) + spark stars
7. Dark dense smoke + soft world-lit smoke
8. Rocks with gravity, if it hits the ground
9. PointLight flash
