---
tags: [combat-vfx, study, combat-pack]
updated: 2026-11-25
---
# 100+ Combat VFX Pack: deep study

The user's main quality reference. I studied all 96 templates with three tools:
- **Rendered gallery in Studio:** the "Vfx abilties" place, `Workspace."100+ Combat VFX Pack"`, each template tagged with a `StudyIndex` attribute (1–98). The gallery tool is `ServerStorage.PackGalleryTool.page({indices}, freezeAt, spacing)`.
- **A full typed parse** of the `.rbxm` file.
- **Layer dumps** read straight from Studio.

← [[00 START HERE]] · compare [[Other Packs Craft (Brigade style)]] (that note is Anime Brigade–leaning)

## The two visual families
1. **Cel-ink anime** (e.g. #5, #6, #8, #9, #10): white or grey shapes with **black ink outlines**, black ink brush splashes, inked puff smoke (#23/#24 textures), sharp manga shards, and crescent claws. The layers are flat, LightEmission 0–0.2, so the effect reads like a drawn frame.
2. **Semi-real** (e.g. #74, #89, #90): volumetric soft smoke rings and tunnels, glow orbs, sparkle bursts, rocks with gravity, and huge brief flashes.

Colour variants (red #7/#11, yellow #13) are the same builds retinted. Everything else is authored **white**.

## The quality formula (measured over 2,073 emitters / 96 effects)
| Rule | Number | What I was doing wrong |
|---|---|---|
| **Author in white**, colour comes later | 58% pure `ffffff` (other packs 15–21%) | I hard-tinted every layer |
| **One unique texture per layer** | 749 unique textures; median **87%** of the layers in an effect use different textures | I reused one texture ×3 (dark/mid/hot copies), which kills variety |
| **Snappy lifetimes** | median **0.40 s**, 75% ≤ 0.96 s (other packs 0.75–1.0 s) | my layers lived 0.6–2 s |
| **Smooth 11-point curves** | 45% of Size curves have 11–12 keys (0, .1 … 1), exponential ease-out | I used 6-key curves |
| **Big envelopes** | envelope/max q75 = 0.25, q90 = 0.5 (often 12–20-stud envelopes on 25–35-stud rings) | too uniform |
| **Extreme speed + drag** | speed q90 = 148, q99 = 480 (up to 840–1689 on streaks) with drag 5–16 | speeds of 40–120 |
| **Ultra-bright tiny sparks** | LE 1 + Brightness 25–55 on 0.5–2-stud sparks | |
| **Flash frames** | Size **~100** for **0.04–0.1 s** (`9710916533`, `10556525755`), or a 96→0 shrink in 0.17 s | flash sizes of 20–30 |
| **Slow-motion rings and smoke** | TimeScale 0.5–0.86 on ~230 emitters, mostly big VelPerp rings and smoke | |
| **Gravity on debris** | 134 emitters, Acceleration −25 median (rocks −52, −177, −346, −733) | |
| **Dense dark smoke** | LE −2 / −3 / −5 with Brightness 15–20 (even LE −50) | |
| **Ignore world light** | LightInfluence 0 on 88% | ✔ |
| **Fire everything at t = 0** | EmitDelay 0 on 97% | ✔ |
| **Orientation split** | VelPerp 46% · VelPar 27% · Cam 26% | |
| **Flipbooks** | none 52% · 4×4 41% · 8×8 4% · 2×2 2% | |
| Squash | used on 25% | |
| Layers per effect | median 15, q75 27, q90 48 | |

## Texture vocabulary (most-used pack textures, all clean grayscale masks)
- **Partial shock arcs** (single image, VelPerp + random Rotation, so each burst looks different): `15269685466`, `13417315210`, `124446745740915`, `12356382511`, `78217717322704`
- **Radial blast masks**: `10176632695` (soft radial burst), `14277915348` (speed-line burst)
- **Crescent flipbooks**: `15028417355`, `13805841956`, wispy `132462744152797`, a crescent-splash sheet `76457005038833` (VelPar 4×4)
- **Ring flipbooks**: `73781423701221`, `13547068200`
- **Smoke**: semi-real puffs `14683477626`; inked cartoon puffs `124496681233800`, `87819339804153`; 8×8 small puffs `13350500478`
- **Flashes**: star flash `18118762332`, lens streaks `9710916533` / `14367067724`, glow orb `11448304274`
- **Needles and shards**: `13943284807`, `7016382152`, `6967099425`, diamond `9563725311`, falling streak `138000070660679`
- **Burst flipbooks**: `15134750202` (spark stars), `15413764911` (chips), `79696728389259` (tiny sparks 8×8)
- **Rocks**: 2×2 `16070964921`, with gravity

## Verbatim recipes: semi-real smoke explosion (#90, 121 emitters; key layers)
- **Mega flash**: `9710916533` Size `(0:0 .15:100 1:0)` L .04–.08, Cam, LE 1, Br 35, ×3
- **Flash shrink**: `10556525755` Size `(0:99 .2:68.5 .4:35.7 .6:16.2 .8:5.2 1:0)` L 0.1, LE 1, Br 35
- **Shock rings**: `18527700887` / `17388367001` / `133295143275412`, VelPerp, Size ease-out 11-key 0→24–36 with envelope 12–18, T `(0:.7 … 1:1)` (11-key linear), RotSpeed ±190–340, LE 1, Br 1–4
- **Smoke rings, slow-mo**: `17247141881` / `16055618388` / `126309199940282` Size flat ~26, T `(0:1 .1:.77 .5:.76 .68:.9 1:1)`, LE 0.6–0.75, Br 0, **TS 0.6**
- **Ground smoke discs**: `129296350147631` / `94338503475220` / `106926966774026` VelPerp, Size 0→43–60 env 4–6, T `(0:1 .15:.77 1:1)`, LE 0 / Br 0–1, **LI 1** on one of them so it takes world light
- **Dense dark rings**: `15642850379` / `75499158209761` VelPerp, Size 0→55–57 env 8, LE −3, Br 15, TS 0.7, RotSpeed −95…−19
- **Streaks**: `8274755886` VelPar, Speed 1689, Drag 55, L .03–.1, LE −50 Br 5, ×15. `15941193829` VelPar, Speed 962, Drag 11
- **Debris**: `626588936` rocks, Speed 276–460, Acc −733, TS .65, LE −0.1 Br 2 LI .4, ×12. `7216851093` dust, Speed 71–114, Acc −30, LE .45 LI .75
- **Sparks**: `107574657473477` Cam, Size `(0:0 .02:2.6~2.6 1:0)` Speed −30…300, Drag 3.4, LE 1, **Br 55**

## Verbatim recipes: smoke tunnel shock (#89, 49 emitters; key layers)
- Radial smoke cones `14769281256` / `12697198011` / `12957162958` / `14794494233` / `14762383388` / `14882713197`: all VelPerp, Speed 0, Spread 18–26, Size 11-key ease-out to 22–35 with envelope 2.5–4.4, T start .33 then fading, LE 0.1, Br 0.4–5. **Layered rings of different textures make the tunnel.**
- Size-49 blast in 0.11 s: `15773880634` / `16718928993` with an accelerating curve `(0:0 .1:1 .2:3.6 … 1:49)`
- Ultra streaks `16746472990` Speed 400–840 Drag 15 Br 25; `13407378526` Speed 80–458 Br 55

## Build checklist (to match this pack)
1. Pick 10–30 **different** textures, one per role. Don't duplicate a layer just to colour it.
2. Author in **white**. Tint afterwards with one ColorSequence pass, or keep it white with one accent.
3. Lifetimes **0.05–1 s**, except smoke and rings (1–2.5 s, often TimeScale 0.6–0.8).
4. Use 11-key exponential ease-out sizes with envelopes of 30–60% of the max.
5. Streaks and sparks: Speed 150–900, Drag 8–16, LE 1, Br 20–55, life 0.1–0.4.
6. One mega flash (~100 studs, 0.05 s) plus one shrinking flash.
7. Rings: several **different arc textures**, VelPerp with random Rotation and RotSpeed, some slow-mo.
8. Debris and rocks with real gravity (Acceleration −50 to −700).
9. Dense smoke: LE −2 to −3, Br 15. Soft world smoke: LI 0.5–1.
10. Fire everything at t = 0. Sequence comes only from lifetime, TimeScale and curve shape.

## How to reuse
The pack is now in the place. To build an effect, clone a pack template, or harvest individual emitters by `StudyIndex` (that keeps each texture with its own settings), then retint. Use `ServerStorage.PackGalleryTool` to preview any index.
