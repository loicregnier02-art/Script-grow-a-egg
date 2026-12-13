---
tags: [combat-vfx, recipes]
updated: 2026-11-25
---
# Role Recipes

There is one proven layer per role, copied from real pack effects. The line format is in [[Recipe Line Format]] and the technique is in [[Other Packs Craft (Brigade style)]]. ← [[00 START HERE]]

## Measured medians per role (q1 / median / q3, all 5 packs)
| Role | n | Lifetime | Peak size | Speed | LE | Bright | Drag | EmitCount | Main orientation | Flipbook | Squash |
|---|---|---|---|---|---|---|---|---|---|---|---|
| flash/glow | 1956 | .25/.5/1 | 1.6/5/12 | ~0 | 0/1/1 | 1/4/10 | 0/0/4 | 1/2/4 | Cam (VelPar for stretched) | 44% | 31% |
| spec/star | 2849 | .48/.75/1 | .4/.75/2 | 0/7.5/27 | 0/0/1 | 2/5/10 | 0/5/7 | 2/8/18 | Cam | 21% | 23% |
| spark | 697 | .6/1.3/2 | .3/.66/1.8 | 8/28/55 | 0/0/1 | 1/3.3/6 | 3/4/5 | 6/12/16 | VelPar / Cam | 12% | 19% |
| line | 920 | .23/.65/1.1 | 2/4/9 | 13/55/112 | 0/.4/1 | 1/3/5 | 3/5/6 | 5/8/12 | **VelPar** | 15% | **78%** |
| spike | 838 | .2/.45/.63 | 1.7/4.5/8 | 24/62/125 | 0/0/1 | 1/3/5 | 3/6/8 | 3/7/10 | **VelPar** | 61% | **72%** |
| slash | 1077 | .35/.6/1.15 | 7.7/15/25 | ~0 | 0/.5/1 | 1/3/6 | 0/0/4 | 2/3/5 | **VelPerp** | 55% | 8% |
| impact | 774 | .3/.5/.8 | 4.5/10/20 | ~0 | 0/.4/1 | 1/4/5 | 0/0/4 | 1/2/3 | VelPerp | 60% | 9% |
| wave/ring | 1805 | .35/.6/1 | 5/13/27 | ~0 | 0/.65/1 | 1/2/6 | 0/0/2 | 1/3/6 | **VelPerp** | 32% | 4% |
| smoke/dust | 1229 | .6/.9/1.25 | 1/3.4/9.4 | 0/1/30 | 0/.25/1 | 1/1/4 | 0/1.5/5 | 2/8/23 | Cam | 66% | 12% |
| fire | 689 | .5/.6/.8 | 1.5/2/6 | 0/7/25 | 0/0/.8 | 1/4/10 | 0/2/5 | 1/5/20 | Cam | 81% | 32% |
| energy/aura | 1203 | .4/.7/1 | 1/3/15 | ~0 | 0/.6/1 | 1/1/5 | 0/0/4 | 0/1/3 | Cam / VelPerp | 44% | 17% |
| debris | 199 | .7/1.25/2 | .35/.6/1 | 12/45/80 | 0 | 1 | 3/4/5 | 8/12/18 | Cam | 63% | 16% |
| water | 749 | .45/.7/.9 | .7/1.1/2 | ~0 | -1/0/.35 | 1.5/5/10 | 0 | 0/0/5 | Cam | 85% | 7% |

Global numbers: LightInfluence is 0 on 87%. ZOffset is 0 on 57%, then 1, 2 and −1. About half of emitters have LockedToPart. Flipbooks are 4x4 (8,711), 8x8 (1,074) or 2x2 (434), and OneShot is used 9,376 times against 714 for Loop. TimeScale<1 appears on about 1,500 emitters, mostly 0.5–0.85.

## Recipes (verbatim from packs)
**Flash.** brigade Cursed Strike KickImpact:
`Flash [9710916533] L=0.08 Sz=(0:31.8 0.3:31.9 0.45:31.5 0.66:26.8 1:0) T=0 C=4aa8ff Or=VelPar Sq=(0:-2.33 1:3) LE=1 Br=30 Z=1 {Count=2}`

**Core light.** brigade Getsuga Burst:
`ParticleLight [1075864321] L=0.4 Sz=(0:0 .2:12 .4:17.4 .6:19.9 .8:21.2 1:21.9) T=(0:.6 .2:.63 .4:.88 .6:.97 1:1) Or=VelPerp Dir=Front RotSpd=±20 Drag=4 LE=1 Br=5 Z=.49 Locked {Count=1}`

**Spikes.** ×3 tri-colour:
`Spikes [16073841653] L=.4-.8 Sz=ease-out 0→5 ~1 T=0 Spd=40-70 Spread=20,360 Or=VelPar Rot=-90 Drag=6 Sq=(0:0 .2:.43 .4:.62 .6:.77 .8:.89 1:1) LE=1 Br=5 Locked FB=4x4/oneshot {Count=8}`
The directional version is FrontSpikes: `Spd=60-120 Spread=60,60 Dir=Front Drag=8 Sq=(0:1 … 1:2) L=.2-.5 {Count=4}`

**Small light spike.** brigade, very common:
`[14625379080] L=.05-.15 Sz=(0:0 .11:.85 .27:1.44 .41:1.55 .57:1.42 1:0) Spd=75-151 Or=VelPar Rot=-90 Drag=3 Sq=(0:-.8 … 1:1) LE=1 Br=5 Z=4.3 FB=4x4/oneshot {Count=4}`

**Lines.**
`Lines [7337572681] L=.6-2 Sz=(0:0 .3:2.62 .5:1.45 .6:.86 .8:.21 1:0) T=0 Spd=40-80 Spread=20,360 Or=VelPar Drag=6 Sq=(0:-.71 .22:-.3 .42:.04 1:0) LE=1 Br=5 {Count=12}`

**Slash lines.** a sideways streak pair, Dir=Left plus Dir=Right:
`SlashLines [7337572681] L=.4-1.2 Sz=(0:.15 .05:6.2 .1:7.5 .15:7.7 1:0) Spd=9-105 Or=VelPar Drag=5 Sq=(0:1.19 .15:-.22 .44:-.64 1:-1.11) LE=.3 Br=3 Z=1.54 {Count=5}`

**Sparks linger.**
`SparksLinger [7922645282] L=.6-2 Sz=(0:0 .18:.7~.15 1:0) T=0 Spd=24-73 Spread=20,360 RotSpd=±200 Drag=5 LE=1 Br=5 {Count=12}`

**Stars.**
`Stars [14638171362] L=.4-3 Sz=(0:0 .19:1.14 .33:.72 .63:.75 .78:1.24 1:0) Spd=30-100 Spread=60,60 Dir=Front RotSpd=±80 Drag=4 LE=1 Br=12 {Count=6}`
Its double-pulse size curve makes the stars twinkle.

**Specs (needle burst).**
`Specs [10213978205] L=.1-.6 Sz=(0:0 .28:2.89 .5:3.22 1:0) Spd=46-139 Spread=25,360 Or=VelPar Rot=90 Drag=12 Sq=1 {Count=15}`

**Dots with a delayed reveal.**
`Dots [12921156530] L=.1-2.5 Sz=(0:0 .18:1.07 1:0) T=(0:1 .11:.9 .21:.59 .35:0 1:0) Spd=13-36 Drag=4 RotSpd=±65 LE=-10 Br=25 {Count=7}`

**Impact ring flipbook.**
`impact3 [13675192481] L=.6-1 Sz=ease-out 0→17 ~4.3 T=(0:1 .5:0 1:1) Spd=4-29 Or=VelPerp Dir=Back Drag=4 LE=1 Br=5 Locked FB=4x4/oneshot {Count=1-2}`

**Wind slash disc.**
`NiceWindSlash [17085222506] L=.1-.6 Sz=ease-out 0→13 ~3.5 T=0 Spd=.01 Spread=15,15 Or=VelPerp RotSpd=±50 Drag=3 LE=-10 Br=15 Locked FB=4x4/oneshot {Count=6}`
Add a faint white copy with `L=1-3 T=.9→1 LE=1`.

**Big wind slash.**
`BigWindSlash [16009567511] L=1-3 Sz=ease-out 0→26 ~8 T=(0:.7 … 1:1) Spd=1.5-29 Spread=5,5 Or=VelPerp Dir=Back Rot=±500 RotSpd=±50 Drag=4 LE=1 Br=6 LI=.8 {Count=7}`

**Impact effect, dark plus hot.**
`Effect [12306205244] L=.2-.6 Sz=(0:0 .2:6.5 .4:7.4 .7:7.9 1:8)~2 T=0 Or=VelPerp Drag=5 FB=4x4/oneshot` in two copies, `C=000000 LE=0` and `C=4aa8ff LE=-10 Br=30`.

**Big smoke cloud.** combat1:
`[132462744152797] L=1.3-2.5 Sz=(0:0 .2:17.7 .4:24.5 .6:28.4 .8:31 1:32.9)~14-17 T=(0:1 .06:.5 .23:.55 1:1) C=7d7d7d Spd=0-6 Or=VelPerp RotSpd=±21 Drag=1 LE=1 Br=.5 FB=4x4/oneshot {Count=2}`
Plus a dark copy `C=000000 LE=.8 Br=0 TS=.85` and dust kicks `[124496681233800] L=.4-.8 Spd=2-100 Spread=0,360 Drag=4 LE=-2 Br=2-4 LI=.2 FB=4x4`.

**Dark smoke.**
`SmokeDark [10180479311] L=1-2 Sz ease-out 0→7 T=(0:.9 1:1) Spd=5-60 Spread=30,30 Dir=Front RotSpd=±100 Drag=4 LE=0 {Count=5}`

**Debris.**
`Debris [12343300029] L=1.5-3 Sz=(0:.66 … 1:0) Spd=40-120 Spread=20,360 RotSpd=±120 Drag=3 Acc=0,-6.6,0 LE=0 FB=2x2/loop/0fps {Count=12}`
The 2x2 sheet at 0 fps works as a **random rock shape**.

**Shockwave disc.**
`winds [15021706755] L=.4 Sz=(0:0 .37:12.3 1:18.7) T=(0:1 .3:1 .54:0 1:1) Or=VelPerp Sh=Disc RotSpd=90 LE=.6 Br=7 Z=2 {Count=1 Delay=.01}`

**Lightning crackle.**
`Lightning2 [13889972725] L=.1-.8 Sz ease-out 0→11 ~2.7 Spd=28-56 Spread=25 Drag=7 LE=0 Br=.5 FB=4x4/oneshot {Count=1}`
Also `[11492870634] FB=4x4/loop/24fps Or=VelPar LE=.7 Br=10`.

## Beam and trail recipes
See [[Other Packs Craft (Brigade style)]] §10–11. The raw lines are at the top of recipes 100+ pack.
