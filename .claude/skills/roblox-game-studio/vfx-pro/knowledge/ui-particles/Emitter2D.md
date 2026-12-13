---
tags: [ui, vfx, particles, plugin, rsc]
updated: 2026-11-27
sources: [Roblox Studio Community Discord, #pro-resources (pros with 1M+ CCU games, per the developer); Emitter2D DevForum thread 3742009 (all 50 replies); Creator Store 9544897050]
---
# Emitter2<your path>I particles plugin

Posted in the Roblox Studio Community #pro-resources forum as "Emitter2D, the most comprehensive and feature-rich 2D/UI Emitter plugin". It makes particles inside ScreenGuis: reward bursts, sparkles, glow rays, confetti. This is the full fact file (read 2026-11-27, plugin not installed yet; installing a plugin is the developer's call).

**Back:** Home · UI Resources Guide

**How we use it:** UI reward pops, item reveals, shop and hatch sparkles. Converting a 3D ParticleEmitter we already tuned is one click. Watch the hard limits: ScreenGui only, no LightEmission (black-background textures show as black squares), and it does not work with Server Authority. Roblox's own ParticleEmitter2D is in Studio beta (2026-11-19) and can't go live yet.

## What the demo videos show (from the post)

Demo 1: an item-reveal popup in a live game: soft glow, light rays and a lens-flare star burst behind a nameplate, then a full-screen purple swirl and a white flash.


Demo 3 (Studio): coloured star confetti clipped inside circle frames (ClipsDescendants), and a blue swirl ring.

Researched 2026-11-27. Read-only; plugin not installed or run.

Short source keys used below:
- **[OP]** = original post, https://devforum.roblox.com/t/emitter2d-convert-any-particleemitter-to-2d-with-the-click-of-a-button/3742009 (last edited 2026-09-29 22:22 UTC, revision 21). Raw markdown: https://devforum.roblox.com/raw/3742009
- **[#N]** = reply number N in that thread: `https://devforum.roblox.com/t/emitter2d-convert-any-particleemitter-to-2d-with-the-click-of-a-button/3742009/N`
- **[STORE]** = Creator Store asset 9544897050: https://create.roblox.com/store/asset/9544897050/Emitter2D, data read from `https://apis.roblox.com/toolbox-service/v1/items/details?assetIds=9544897050` and `https://economy.roblox.com/v2/assets/9544897050/details`
- **[GROUPS]** = `https://groups.roblox.com/v2/users/11813578/groups/roles`

The whole thread (50 visible posts, #1 to #52; #42 and #46 are deleted) was read in full. No docs site, GitHub repo, or video tutorial exists for this plugin: none is linked from the thread, and web, DevForum, and Creator Store searches found none.

---

## 1. What it is, price, where to get it, version

| Fact | Value | Source |
|---|---|---|
| What | A plugin plus a runtime module that makes 2D (UI) particle emitters with no coding. You put 2D emitter objects into GUIs the same way you put ParticleEmitters into parts. Their settings are stored as **attributes**, so you edit them in the Properties panel. It aims to copy everything 3D emitters can do (flipbooks, TimeScale, velocity-based orientation and more), adds some 2D-only extras, and ships a 3D-to-2D converter. | [OP] |
| Store name | "Emitter2D - Gui Particles" (asset type 38 = Plugin, category Plugins > User Interface) | [STORE] |
| Asset id | **9544897050** | [OP], [STORE] |
| Price | **Free** (isFree true, price 0) | [STORE] |
| Author | Roblox user **dogwarrior24** (display name "dog", user id 11813578, verified creator). He owns the Roblox group "Studio Rising" (id 15003219) and co-founded "Studio Rising Games", which is where the "Studio Rising" name comes from. | [STORE], [GROUPS] |
| "Azurely" as author | **Unconfirmed.** No source names Azurely. Every author reply in the thread comes from dogwarrior24. | thread, searches |
| "the most comprehensive and feature-rich 2D/UI Emitter plugin" tagline | **Unconfirmed.** It is not in the current OP or the store description. | [OP], [STORE] |
| First published | 2022-05-04 (store asset created); DevForum thread opened 2025-06-16 | [STORE], [OP] |
| Last update | Store asset updated **2026-09-29 22:21 UTC**; OP edited one minute later | [STORE], [OP] |
| Version number | **Unconfirmed.** No public version string. Every emitter has a read-only `Version` attribute that the plugin manages itself. | [OP] Properties Guide |
| Scripts in package | 8 | [STORE] (scriptCount) |
| Popularity | 90% upvotes of 500 votes; thread had about 20.8k views and 242 likes (as of 2026-11-27) | [STORE], thread JSON |
| Old thread title | The store description links to slug `emitter2d-create-2d-particle-emitters-without-scripting/3742009`, which is the same thread under an earlier title | [STORE] |
| Other assets with similar names (NOT this plugin) | "Emitter2D - Gui Particles Pro" by Kryon_XDev0, asset 85582386194630, paid ($5.99 fiat). "2D_Emitter" by Synitx, asset 12214425910. | toolbox-service details API |

---

## 2. Exact workflow

### 2.1 Install (one time, and again after every plugin update)
1. Install the plugin from the Creator Store (asset 9544897050). [OP]
2. A toolbar group named **Emitter2D** appears with four buttons: **Install Client**, **Create Emitter**, **Convert Emitter**, **Toggle Preview**. (Seen in the OP toolbar screenshot.) [OP]
3. Click **Install Client**. This inserts the scripts that make particles run in game. **Click it again after every plugin update** so the in-game code updates too. [OP], [#17]
4. If particles still do not show in game, open Plugins > Manage Plugins, give Emitter2D the **script injection** permission, then click Install Client again. [OP], [#38]

At runtime the module is at `Players.<Player>.PlayerScripts.Emitter2D.Emitter2D` (seen in an error stack in [#43]). That suggests Install Client puts a `Emitter2D` folder or script into StarterPlayerScripts, but the exact location the plugin writes to is **unconfirmed**.

**Yes, it needs runtime code.** Without the installed client, particles show in the Studio edit preview but do nothing in play. That is the most common problem in the thread: [#16]-[#18], [#28]-[#31], [#37]-[#38].

### 2.2 Create a 2D emitter from scratch
1. Select an existing GUI object (for example a Frame). [OP]
2. Click **Create Emitter**. A basic 2D emitter object is made under the selected GUI. [OP]
3. With the emitter selected, edit its attributes in the Properties panel. [OP]

### 2.3 Convert a 3D ParticleEmitter to 2D
1. Select one or more regular ParticleEmitters. [OP]
2. Click **Convert Emitter**. A 2D emitter object is made **under each** selected ParticleEmitter. [OP]
3. Move each 2D emitter into the GUI object it should come from (drag and drop, cut and paste, or set its Parent in Properties). [OP]
4. Expect to **lower Rate/EmissionRate** on converted emitters, because 2D particles cost more. [OP] Known Limitations
5. The converter does **not** create the community `EmitCount` / `EmitDelay` attributes, and the author will not add them. Since a 2025-06 update, attributes like these that you add by hand are no longer removed. [#15], [#19]
6. Textures with black backgrounds that rely on LightEmission will look wrong in 2D. See section 4. [OP]

### 2.4 What instances it creates

| Instance | Class / details | Source |
|---|---|---|
| The emitter | A **`Configuration`** instance (default name "Emitter") with the CollectionService **tag `Emitter2D`** and all settings as attributes. Its `ClassName` attribute reads "Emitter2D". | OP Properties screenshot (header shows `Configuration "Emitter"`, Tags: Emitter2D) |
| Particle folder | A **`Folder` named `Particles_<EmitterName>`** next to the emitter Configuration (same parent). | OP convert screenshot, [#26] hierarchy screenshot |
| ParticleFrame | A Frame inside the particle folder that holds the particles. The module code sets `ParticleFrame.Parent = ParticleFolder`. | [#10], [#35] code screenshot |
| Particles | One **`ImageLabel` per particle**. Since 2025-06-23, each one gets the emitter's ZIndex (before that, all used ZIndex 1). | [OP] Known Limitations, [#10]-[#12] |
| Control events | Four **`BindableEvent`** children of the emitter Configuration: `Emit`, `TimeStep`, `Clear`, `SetSeeds`. | [OP] Coding, [#26] screenshot |
| Client | The `Emitter2D` module under PlayerScripts at runtime. | [#43] |

In [#28] the BindableEvents were missing in PlayerGui during play, and the fix was Install Client [#31]. That suggests the runtime module (and the plugin preview in edit mode) creates the bindables, but this is **inferred, not confirmed**. In code, always use `:WaitForChild("Emit")` rather than `.Emit` [#27].

### 2.5 Code API (the whole API that exists)
The coding API is limited to these four BindableEvents plus changing attribute values. The OP lists a fuller API as planned (section 2.6). [OP] Coding

| Call | Effect | Source |
|---|---|---|
| `Emitter.Emit:Fire(particleCount: number)` | Spawns that many particles at once. Works even when `Enabled = false`. Use this for bursts. | [OP] |
| `Emitter.TimeStep:Fire(deltaTime: number)` | Moves this emitter's simulation forward by `deltaTime` seconds. Works even when `Paused = true`. | [OP] |
| `Emitter.Clear:Fire()` | Removes all particles from this emitter. | [OP] |
| `Emitter.SetSeeds:Fire(seeds: {[string]: number})` | (Advanced) Fixes the random seed for each property, so the spawn pattern repeats every time. Each property is seeded separately. Keys: `Position`, `Scale`, `FlipbookFramerate`, `SpreadAngle`, `Color`, `Speed`, `EmissionRate`, `Size`, `Rotation`, `Transparency`, `FlipbookStartRandom`, `Squash`, `RotationSpeed`, `Depth`, `DepthTransparency`, `LifeTime`. Added 2025-06-23. | [OP], [#12] |
| `Emitter:SetAttribute(name, value)` | Changes a setting at runtime. **The value must have the attribute's type.** For example, `EmissionRate` and `Size` are `NumberRange`, not numbers. Passing a number causes the error `attempt to index number with 'Max'` in the module's verifyAttribute function. | [#23], [#43] |

Working burst-on-click pattern, from [#26] with the fix from [#27] applied (LocalScript):
```lua
local emitter = script.Parent:WaitForChild("Emitter"):WaitForChild("Stylized Smoke25 expanding")
script.Parent.TextButton.MouseButton1Click:Connect(function()
    emitter:WaitForChild("Emit"):Fire(1)
end)
```
For a burst-only emitter, set `Enabled = false` and call `Emit:Fire(n)`. Emit works while disabled [OP].

### 2.6 Planned, not shipped (as of the 2026-09-29 OP)
- A fuller code AP<your path>pawn particles at chosen positions, velocities or rotations; per-particle update callbacks; possibly custom properties. [OP]
- **SurfaceGui support**, scaled to the SurfaceGui resolution. **So today it is ScreenGui only.** [OP]. BillboardGui support was asked for in [#39] and got no answer.
- Support for the newer ParticleEmitter flipbook layout options. [OP]

---

## 3. Every property (attributes on the emitter Configuration)

These are from the OP Properties Guide, summarised in my own words. The OP warns that **`Size`, `Scale`, `EmissionDirection` and `Squash` behave quite differently from ParticleEmitter**.

### General
| Attribute | Type | Meaning / units |
|---|---|---|
| `Enabled` | bool | Turns spawning on or off. Particles already alive finish their life. |
| `TimeScale` | number | Speed multiplier for the whole emitter (1 normal, 0.5 half, 2 double). Affects lifetime, movement and rate. |
| `Paused` | bool | Freezes the simulation: no new particles, and live ones stop in place. |
| `ZIndex` | number | Draw order against other UI. Since 2025-06-23 each particle ImageLabel gets this value. With a `ZIndexBehavior = Global` ancestor, depth-based ZIndex sorting is turned off [#11], [#12]. |
| `IgnoreGraphicsLevel` | bool | If false, the rate drops 15% per graphics level below 10, so level 1 spawns about 1/4 as many as level 10. If true, the rate is always full. |

### Emission
| Attribute | Type | Meaning / units |
|---|---|---|
| `EmissionRate` | **NumberRange** | Particles per second, chosen at random within the range, which gives uneven "bursty" emission. ParticleEmitter's `Rate` is a single number; this is a range. |
| `EmissionRateScaleByArea` | bool | Scales the rate with the parent GUI's size so density stays the same: by area for Volume style, by perimeter for Surface style. |
| `EmissionShape` | enum | `Rectangle` (anywhere in the parent's bounds), `Oval` (an oval inside the bounds), `Point` (the parent's centre). Note: the older OP screenshot shows the value "Area", so names may have changed between versions. |
| `EmissionShapeStyle` | enum | `Volume` (inside the shape) or `Surface` (on its outline only). |
| `EmissionDirection` | number, **degrees** | Base travel angle: **0 = up, 90 = right, 180 = down, 270 = left**. |
| `EmissionDirectionMode` | enum | `FromUp` (everything goes in EmissionDirection), `FromCenter` (away from the shape centre, combined with EmissionDirection), `FromSurface` (along the outward edge direction where the particle spawned, combined with EmissionDirection; meant for Oval and Rectangle). |
| `SpreadAngle` | number, degrees | Total random cone around the direction: 45 means up to ±22.5°, 360 means all directions. This is a single number, not ParticleEmitter's Vector2. |

### Appearance
| Attribute | Type | Meaning / units |
|---|---|---|
| `Texture` | string | Image id. A bare number gets `rbxassetid://` added automatically. |
| `Color` | ColorSequence | Colour over the particle's life. |
| `Transparency` | NumberSequence | 0 visible, 1 invisible, over the particle's life. |
| `Size` | **NumberRange** | The **starting** size, chosen at random per particle. It does not change over life (use `Scale` for that). Units depend on `SizeConstraint`. |
| `Scale` | NumberSequence | Multiplies `Size` over the particle's life (1 normal, 0.5 half, 2 double). This is how you grow or shrink particles. |
| `Squash` | NumberSequence | Mapped **0 to 1** (ParticleEmitter uses -3 to 3). **0.5 = no squash.** Below 0.5 makes the particle taller and thinner; above 0.5 makes it shorter and wider. |
| `MasterScale` | number | One multiplier on all particles' size **and speed**, for scaling the whole effect at once. |
| `SizeConstraint` | enum | `Offset` (pixels, ignores the container), `RelativeYY` (container height), `RelativeXX` (container width), `RelativeMin` (the smaller side), `RelativeMax` (the larger side). |
| `UseScreenSize` | bool | With a relative SizeConstraint: true measures against the whole screen, false against the parent GUI. |
| `UseJitterFix` | bool | Rounds the pixel size to an even number, which reduces shimmer while particles change size. |

### Movement and rotation
| Attribute | Type | Meaning / units |
|---|---|---|
| `Speed` | NumberRange | Starting velocity in **pixels per second**, random within the range. |
| `Acceleration` | **Vector2** | Constant acceleration in px/s². **+Y is down** (the OP's gravity example is (0, 1000)). Use it for gravity or wind. |
| `Drag` | number | 0 means no drag; higher slows particles faster; **negative speeds them up**. |
| `Orientation` | enum | `Normal` (Rotation and RotationSpeed only), `VelocityParallel` (faces its direction of travel), `VelocityPerpendicular` (sits at 90° to its travel). |
| `Rotation` | NumberRange | Starting rotation in degrees. |
| `RotationSpeed` | NumberRange | Degrees per second; **positive is clockwise**. |
| `LockedToGui` | bool | True: particles move and rotate with the parent GUI. False: they stay where they are on screen when the parent moves. (This plays the role of `LockedToPart`.) |
| `VelocityInheritance` | number 0-1 | Fraction of the parent GUI's movement speed passed to new particles. Only works when `LockedToGui = false`. |

### Lifetime and depth
| Attribute | Type | Meaning / units |
|---|---|---|
| `LifeTime` | NumberRange | Seconds, random per particle. Note the capital T. |
| `Depth` | NumberRange | Fake 3D. Higher depth looks farther away (smaller and slower); negative depth looks closer (bigger and faster). 2D-only feature. |
| `DepthTransparency` | NumberSequence | Transparency as a function of depth, to fade "far" or "near" particles. |

### Flipbook
| Attribute | Type | Meaning / units |
|---|---|---|
| `FlipbookLayout` | enum | `None`, `Grid2x2` (4 frames), `Grid4x4` (16), `Grid8x8` (64). No custom grids yet (planned). |
| `FlipbookMode` | enum | `OneShot` (plays once and ends exactly at end of life; ignores framerate), `Loop`, `PingPong`, `Random` (jumps to random frames at FlipbookFramerate). |
| `FlipbookFramerate` | NumberRange | Frames per second. |
| `FlipbookStartRandom` | bool | Each particle starts on a random frame. |
| `FlipbookResolution` | number | Pixel size of the square sheet, for example 1024. Must be a power of 2 from 8 to 1024. **You must set this yourself to match the image.** |
| `ResampleMode` | Enum.ResamplerMode | Pixelated or smooth scaling. |

### Misc
| Attribute | Type | Meaning |
|---|---|---|
| `ClassName` | string, read-only | Always "Emitter2D". |
| `Version` | read-only | Config version, managed by the plugin. |
| `IgnoreClipsDescendants` | bool | False (recommended by the author) stops spawning when the emitter is clipped off screen (for example scrolled out of a ScrollingFrame). True keeps spawning. |

### Attributes seen in a screenshot but not in the guide
The OP Properties screenshot shows **`EasingDirection`** (Out) and **`EasingStyle`** (Linear). Their meaning and whether they still exist are **unconfirmed**; the screenshot may be from an older version. The same screenshot also shows example defaults: `Acceleration` (0, 100), `Drag` 0, `EmissionDirection` 0, `EmissionRate` 5-10. Whether these are the current Create Emitter defaults is **unconfirmed**.

### ParticleEmitter features with no 2D equivalent
- `LightEmission` and `Brightness`: not supported (GUIs cannot do either), and the author has turned down requests [#20]-[#21], [#45]. [OP]
- `EmitCount` / `EmitDelay` (community attributes): not added; they survive if you add them by hand. [#19]
- `Shape`/`ShapeInOut` (3D), `ZOffset`, `LockedToPart`: replaced by the 2D options above (`EmissionShape`, `ZIndex`, `LockedToGui`). This mapping is my own reading of the guide, not stated by the author.

---

## 4. Performance, limits, known bugs, mobile

### Performance
- Much slower than 3D emitters, because every particle is an ImageLabel. Use fewer emitters, **lower the rate on converted emitters**, and be careful with many repeated items (for example one emitter per inventory slot). [OP]
- **Mobile:** the author advises lowering the rate in code for mobile players, or turning emitters off entirely. The only automatic scaling is the graphics-level cut (15% per level, about 1/4 at level 1) unless `IgnoreGraphicsLevel = true`. There is no built-in device check. [OP]
- Third-party benchmark (by the author of the rival "Spray" library, so treat as biased; Studio, 10 emitters, CPU ms per frame): Emitter2D took 8.7 ms with 1000 particles on screen, 36.2 ms with 4000, and 4.7 ms for a 200-particle pooled burst. Spray took 6.4, 25.6 and 1.6 ms. https://devforum.roblox.com/t/spray-the-high-performance-easy-to-use-2d-particleemitter-library/4905086
- **Team Create:** other editors with the preview on replicate particle GUIs in StarterGui, which raises network and CPU use for everyone. Ask them to turn preview off with **Toggle Preview**. People without the plugin can see other users' preview particles. [OP]

### Hard limits
- **Does not work with Next Generation Replication / Server Authority** because of how those handle attributes. This is stated in both the OP and the store description; a user calls the module "obsolete" under Server Authority [#49] (no author reply). [OP], [STORE]
- ScreenGui only. No SurfaceGui (planned) and no BillboardGui (asked, no answer). [OP], [#39]
- No LightEmission or Brightness, so **black-background additive textures show as black squares**. Remove the background in an image editor first. The author decided EditableImage workarounds are not worth it (the game owner must own the asset, plus memory limits). [OP]
- No glow from a single particle. Users layer a second particle, kept in step with `SetSeeds`. [#7], [#12]

### Known bugs and fixes from the thread
| Problem | Fix / status | Source |
|---|---|---|
| Works in edit preview, nothing in play; bindables missing | Click **Install Client** (again after every update). Give the plugin script injection permission. Check that the parent Frame and the ScreenGui are both enabled. | [#17], [#31], [#38] |
| "Must be parented to a GUI object" warning even when it is | Bug in the ancestry check; fixed by the author in 2025-06. | [#4], [#5] |
| All particles at ZIndex 1, broken with Global ZIndexBehavior | Fixed 2025-06-23 (particles take the emitter's ZIndex). | [#10]-[#12] |
| Particles draw above a button's icon even with a lower ZIndex | Expected: with `ZIndexBehavior = Sibling`, children always draw above their parent. Author's fix: set the button's ImageTransparency to 1 and put the icon in a separate child ImageLabel, so the emitter can sit under it. | [#50], [#51] |
| Emitter inside a ScrollingFrame does not start when scrolled into view (especially with a canvas that resizes) | A user patched the module's clip check (about line 727); another reported it only works from the second trigger. The simplest workaround is `IgnoreClipsDescendants = true`. No official fix found (**unconfirmed**). | [#33], [#41] |
| Wrong placement on GUIs with automatic sizing | User workaround inside the module: ParticleFrame `AnchorPoint = (1,1)` and `Position = UDim2.fromScale(1,1)`. No author reply. | [#35] |
| SetAttribute error `attempt to index number with 'Max'` | You passed a number to a NumberRange attribute. Pass `NumberRange.new(...)`. | [#23], [#43] |
| Some emitters stop working at random until Studio restarts | Reported in 2026-05; no author reply (**open / unconfirmed**). | [#47] |
| "When a module has extra attributes, the system stops working" | Reported in 2026-07; no author reply (**open**). Note: since 2025-06 hand-added attributes are kept [#19], so the cause is unknown. | [#48] |
| Output spam "Removed invalid attribute 'TimeScale'/'ZIndex'/... from instance X" after installing the client and enabling injection | Reported 2026-09-27; no author reply (**open**). It looks like the emitter config's attributes are failing validation. | [#52] |

### Context: Roblox native alternative (as of 2026-11)
Roblox announced a native **`ParticleEmitter2D`** UI modifier as a **Studio beta on 2026-11-19** (File > Beta Features > UI Particles). It has flipbooks (including custom grids and frame blending), additive blending, squash and acceleration, and is said to work in BillboardGuis. During the beta it **cannot be published to live games**. One reply said this means "we no longer need plugins like Emitter2D". https://devforum.roblox.com/t/studio-beta-ui-particles/4996850. Docs: https://create.roblox.com/docs/en-us/reference/engine/classes/ParticleEmitter2D. Until it ships to the client, Emitter2D (or a similar module) is still the option for live games.

---

## 5. Tips for good UI effects (from the thread and OP)
- **Reward or achievement bursts:** an emitter with `Enabled = false` plus `Emit:Fire(n)` when the reward fires. One user built achievement-unlock effects, HUD indicators and skill-tree particles this way [#6]. Emit works while disabled [OP].
- **Glow without LightEmission:** add a second, softer, bigger emitter under the main one and call `SetSeeds` on both with the **same seeds** (Position, Rotation, Speed, SpreadAngle, ...) so they line up exactly [#7], [#12], [OP].
- **Button hover particles:** fire `Emit` on `MouseEnter`. If the button is in a ScrollingFrame or clipped parent, set `IgnoreClipsDescendants = true` to avoid "works on second hover" behaviour [#41].
- **Particles under a button icon:** make the button image transparent and put the icon in a child ImageLabel with a higher ZIndex than the emitter [#51].
- **Particles from one fixed point (like an Attachment):** `EmissionShape = Point` [#36].
- **Sparkles around a card or frame edge:** `EmissionShape = Rectangle` or `Oval` with `EmissionShapeStyle = Surface` and `EmissionDirectionMode = FromSurface`, plus `EmissionRateScaleByArea` so density stays the same at every size [OP] (my own combination of the documented options).
- **Confetti:** positive Y `Acceleration` for gravity (for example (0, 1000)), some `Drag`, random `Rotation`/`RotationSpeed`, `SpreadAngle` about 60-120 with `EmissionDirection = 0`, and `Squash` moving around 0.5 for a fluttering look [OP] (values are illustrative, not from the thread).
- **Same look on every screen size:** use a relative `SizeConstraint` (for example `RelativeMin`) with `UseScreenSize` instead of `Offset`, and scale the whole effect with `MasterScale` [OP].
- **Smooth growing particles:** turn on `UseJitterFix` [OP].
- **Fake depth or parallax for ambient backgrounds:** a `Depth` range plus `DepthTransparency` [OP].
- **Converted textures:** fix black backgrounds in an image editor (they will not be transparent), and cut the rate after converting [OP].
- **Cosmetics that must look the same on low graphics settings:** `IgnoreGraphicsLevel = true` (watch the cost) [OP].
- **Code:** always `WaitForChild` the bindables [#27]. Set attributes with the right types (NumberRange, Vector2, NumberSequence) [#23], [#43].

---

## 6. Could not confirm
- That "Azurely" is connected to this plugin, and the tagline "most comprehensive and feature-rich 2D/UI Emitter plugin".
- The public version number; the exact location Install Client writes to; whether the bindables come from the plugin or the runtime module.
- Current default attribute values; what `EasingStyle`/`EasingDirection` do (seen only in an old screenshot); whether the `EmissionShape` value "Area" still exists.
- Fixes for the open bugs [#33]/[#41], [#35], [#47], [#48], [#52].
- Any changelog beyond what the replies mention (DevForum post revision history needs a login: `/posts/12619305/revisions` returned "not permitted"; no Wayback snapshots exist).
