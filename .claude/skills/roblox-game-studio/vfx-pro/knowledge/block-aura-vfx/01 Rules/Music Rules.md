---
tags: [rules, music, sound]
---
# Music Rules

Related: [[Loop Animator#Music reactivity]] · Asset Library · [[Core Rules]]

## The rules
1. **One music track per block, no sound effects** ("use this as the music no sound effects", 2026-11-07/14). If the user gives an id, use exactly that ("use that music and nothing different", Lavendar).
2. **Instrumental only: no vocals, no choir.** I can't listen, so prefer **APMOfficial** tracks whose description confirms instrumental. Untagged Distrokid tracks are risky.
3. **Unique SoundId** in the whole place: scan every `Sound` before adding (Prismatic once reused chimes, risers, choir and sparkle from Equinox/Sanctus/Prism and had to change). Event Horizon couldn't use 139371088930869 because Penumbra had it.
4. **The track must fit the concept and the WORLD** (for merges: the world's mood, not either parent's).
5. **Build the block around the music:** loudness drives light, flow, texture speed, rotation speed, TimeScale. **Never size** — the user dislikes elements shrinking/growing with the music (lithoryn crystals). Never trigger bursts from it.
6. **Never change pitch/PlaybackSpeed** of any sound; keep everything original.
7. Prefer APMOfficial / ProSoundEffects assets: they stay playable. Duration ≥ 60 s.

## Setup
- Sound named `Music` under the root part (`Base`), `Looped = true`, Volume 0.5–0.8, `RollOffMode = InverseTapered`, RollOffMinDistance ~50, RollOffMaxDistance ~400. The client animator plays it (`if not music.IsLoaded then music.Loaded:Wait() end; music:Play()`).
- Never save a template Sound with `Playing = true`. Sounds outside workspace play globally (no roll-off): an unguarded template animator once made the whole live game "really loud with screenshakes" (34 template sounds). Guard every script with `if not script:IsDescendantOf(workspace) then return end`.
- Search with `search_asset` (assetType "Audio", scope "creator_store", facet APMOfficial), mood matching the concept.
- Uniqueness check:
```lua
local id = "1840932200"
for _, d in game:GetDescendants() do
	if d:IsA("Sound") and d.SoundId:find(id, 1, true) then return "USED " .. d:GetFullName() end
end
```
- A sound used in the vfx place may not be shared with another experience (Event Horizon's 100129643700291 in the testing server): the user must grant access.

## Good picks so far (instrumental, approved or in use)
Majestic Power (c) 9040208178 (Event Horizon), Majestic Power (e) 9040208531 (Nihilhenge), Druid Equinox (d) 1841349483 (Culmora), Sea Swell 1839850094 (thalassyn), Nordic Mood (c) 1842198852 (hoarfrost), Robot Army (a 60) 9042163002 (kernel), Eden (60) 9042076906 (seraphel), Night on Bald Mountain 94378917930160 (lithoryn), Hell's Canyon (Perc) 1837850904 (pyroclast), Illusions 1842297253 (obscura), Back to the Coast 9038565303 (singulith), Nocturne in C# minor 1842159654 (noctiflora), Bells and Harp (edit) 1840049555 (elderglade), Nature's Metamorphosis Alt 1 9038269645 (chrysalith), Hell Ride (Light No Choir) 1838626086 (aphelion, Caldera). Full list in Asset Library.

## Historical (vfx test era, before the one-track rule)
Blocks used an ambient loop + 3–6 event one-shots (swell, riser, whoosh, impact, braam, hum) from APMOfficial/ProSoundEffects. That is obsolete for blocks; spawn cutscenes still use SFX.
