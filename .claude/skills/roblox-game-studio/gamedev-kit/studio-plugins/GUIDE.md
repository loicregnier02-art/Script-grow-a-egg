<!-- frontmatter d'origine (skill autonome) :
name: studio-plugins
description: What these Roblox Studio plugins do (SineVFX, Arc / ArcEmitCode, VFX Forge, Eclipse Animator, Rojo, the MCP bridges, Gen3d), how to drive each one from code through a Roblox Studio MCP instead of clicking its UI, and the traps. Load whenever a VFX or animation job would touch one of these Studio plugins, when picking which animator to use, or when a stray gizmo/overlay shows up in the viewport. Plugins are tools inside your build route, never a new route.
-->

# Studio plugins (learned 2026-11 from the plugin files themselves)

Source of truth for this skill: the plugin `.rbxm` files, decompressed and read, plus live reads of CoreGui, `_G`
and `shared` through the Studio MCP's `execute_luau`, plus six YouTube tutorials studied with gemini-watch and
frame-checked (`references/tutorial-study-2026-11-26.md`, which also lists what Gemini got wrong).

**Route first.** If you follow a pipeline skill, it decides the route (for example: Niagara bake for volume VFX,
Blender meshes for slashes/waves, code-drawn white layers for small pieces, transfer-not-key animation). A plugin may
only do a step inside that route (tune emitters, preview, export a KeyframeSequence). If a plugin's own workflow would
replace a route step (e.g. building a whole effect from SineVFX presets instead of a Niagara bake, or keying an attack
from scratch in an animator), that is a conflict: say so and ask, do not adopt it.

## Where plugins live
- Local files: `%LOCALAPPDATA%\Roblox\Plugins\` -> e.g. `EclipseAnimator.rbxm`, `forge-v2.4.0-rc1.rbxm` (VFX Forge),
  `RojoManagedPlugin.rbxm` (Rojo 7.7.1), `MCPPlugin.rbxmx` + `RobloxStudioBridge.rbxm` (MCP bridges).
- Cloud (Toolbox) installs: `%LOCALAPPDATA%\Roblox\<your Roblox user id>\InstalledPlugins\<id>\<ver>\Plugin.rbxm`
  - `118257542877059` = **Arc** (free, by just7; CoreGui name "ArcEmitCode")
  - `96645663824840` = **SineVFX** (several versions can sit side by side in their own `<ver>` folders)
  - per-plugin settings: `settings.json` next to them.
- **Moon Animator** check: when it is not installed there is no file, no CoreGui entry and `_G.MoonGlobal` is nil.
  Arc contains a reader for `_G.MoonGlobal`, which only matters if Moon is installed.
- Reading a plugin's code: rbxm chunks are LZ4 (no zstd in these files). A 30-line pure-Python LZ4 block decoder is
  enough (header 32 bytes, then chunks: name[4], compLen, uncompLen, reserved; compLen 0 = raw). Then grep the text.

## Plugin by plugin

| Plugin | What it is for | Code path? |
|---|---|---|
| **SineVFX** (v1.7.6) | Particle/VFX authoring: its own "Particle3D" part-particles, Trail/Beam/Light/Highlight/Decal effects, lightning mode, presets, retimer, copier, resizer, colour control, particle counter, emitter controller, asset library dock. Bundles SmartBone2 (runtime bone physics, client only). | **Yes, a real AI API**: `_G.SineVFX` |
| **Arc** (CoreGui "ArcEmitCode") | Effects + animator in one: Emit-code generator (`ArcEmit.emitOnce/emitAt` runtime), graph/curve editors, wiggle/flicker/transparency tools, impact editor, a `ForgeConvertTool` (imports VFX Forge effects), an Animator tab with bone rig + axis gizmo (R/Y/G keys), saves to KeyframeSequence. CoreGui: `ArcEmitCode`, `UI` (Animator/Effects tabs), `ArcDock`. | Runtime module only; editor is UI |
| **VFX Forge** v2.4.0-rc1 (zilbobi, $14.99) | Emit/Resize/Retime/Color/Curve/Shifter/Copier panels, quick-add menu (backtick) for mesh emitters, tween property, screen effect, camera shake, shockwaves, debris, lightning; per-effect settings as attributes (`EmitCount`, `EmitDelay`, `EmitDuration`, `Flipbook*` ...). | **Yes: `shared.vfx`** (`emit`, `resize`, `retime`, `recolor`, `enable`, `disable`) live in edit mode; runtime EmitModule in game |
| **Eclipse Animator** | Full animator: rigs (Motor6D and skinned bones), IK, cameras/cutscenes, subtitles, events, effect layers, video sync. CoreGui `Eclipse Animator [Animator] ...`, `Eclipse Helpers`, `EclipseCameraGrid-...`. | Through its **file format**: KeyframeSequences in `<rig>.AnimSaves` |
| **Rojo 7.7.1** | Syncs files to Studio (rojo CLI). Two-way sync is off. | CLI |
| **MCPPlugin / RobloxStudioBridge** | The robloxstudio MCP and Studio's own MCP bridge. Everything in this skill goes through them. | - |
| **Gen3d** | Studio's built-in AI mesh generation panel (CoreGui folder `Gen3d`, no local file). | MCP `generate_mesh` exists; if your route makes models another way (e.g. Tripo), do not use it. |

### SineVFX: drive it by code (the best code API of these plugins)
`return _G.SineVFX.help()` prints the full API. Key calls (all through `execute_luau`; each edit is one Ctrl+Z):
- discover: `kinds()`, `brief(kind)`, `schema(kind)`, `list(root)`, `info(path)`, `presets()`, `find(words)`
- build in ONE call: `build({name=, at={x,y,z}, parts={{id=, kind="Particle3D", props={...}, fire="emit"}}})`
  returns `{root, parts, errors, shot}`; `tune(name, {partId={...}})`, `fire(name)`, `export(name)` (non-default
  settings only) -> `saveRecipe(name, recipe, {tags=})`
- value formats: numseq `{{0,2},{0.3,4},{1,0}}`, colseq `{"#FFF","#F80"}`, range `{min,max}`, vec3 `{x,y,z}`.
- traps: a new effect starts DISABLED with EmitCount 1 (call `emit`); Particle3D look comes from settings, not its
  RenderPart's colour; `create()` selects the effect unless `select=false` (never change selection while another
  session is capturing); `create()` default position is in front of the camera, so always pass `position`.
- route fit: fine for the **small code-drawn pieces** and for tuning/preview. Not a replacement for a Niagara
  flipbook route or Blender slash meshes.

### VFX Forge: drive it by code too
- `shared.vfx.emit(workspace.MyFx)` previews a whole effect (every descendant emitter, with its attribute delays);
  `shared.vfx.resize(...)`, `retime(...)`, `recolor(...)` do what the panels do. Read the signature from the
  plugin source before calling resize/retime/recolor (not tested yet). Settings: plain attributes via `SetAttribute`.
- In game: its Emit Module (EmitModule + CameraShaker in ReplicatedStorage.Modules), `require(EmitModule).emit(clone)`.
  Licence VFX-DL 1.0 allows commercial use in Roblox experiences only. Inserting the module is "accept terms": ask first.
- Pro pattern from the videos: put one `shared.vfx.emit(path)` call in an animator event (Eclipse EVENTS > Script tab)
  instead of keying each emitter on the timeline.

### Arc (cloud id 118257542877059, free, by just7 = Eclipse's team)
- A VFX timeline, not an emitter editor: select VFX -> Name -> Set Relative (rig) -> key Master Control/parts, emit
  keys on emitters, one-per-timeline effect tracks (Lighting, Color Correction, Blur, Flash, Vignette, Impact
  Frames, FOV, Camera Shake, Debris, Sound), optional rig animation playing alongside.
- Export -> `<Name>_Animation` folder with a ModuleScript; play it with `require(module).Start({ Target = rootPart })`
  (Generate Code button writes this). The exported module is plain Luau that can be read and checked in code.
- Traps: VFX parts left CanCollide shove the player; Arc's Animator tab overlaps Eclipse, so do not animate the same
  rig in both. Route fit: Arc times layers that were already made (e.g. Niagara flipbooks, Blender meshes); it does
  not make the layers.

## Which animator: Eclipse
Decision: **Eclipse Animator.** Evidence from its code: it saves and loads standard `KeyframeSequence` objects in
`<rig>.AnimSaves` (`Data.ensureAnimSaves`, "was saved in <rig> / AnimSaves"). That is Roblox's own format, so we can:
1. build or transfer a clip from code (retargeted mocap -> KeyframeSequence written by Luau/Rojo),
2. drop it in `rig.AnimSaves` and the user opens it in Eclipse for the frame-by-frame clean-up pass,
3. read Eclipse's edits back as a KeyframeSequence from code and check them (contact frame, feet planted).
Eclipse has **no public `_G` API** (only an internal `__eclipseHidden` table); timeline/IK editing is UI-only.
Moon Animator 2 also stores KeyframeSequence-style saves and Arc can read `_G.MoonGlobal`, but installing it needs the
user's yes; nothing it offers beats Eclipse for a code-driven path. Arc's animator is the fallback.

## Traps
- **Shared Studio:** never select, move or delete in Workspace while another session captures; read-only `execute_luau`
  and `capture_screenshot` are safe. Do plugin UI exploration only in a separate empty place.
- Eclipse leaves `Eclipse*` attributes/objects on rigs it touched (`EclipseArmatureBone`, `EclipseSourceRig`, `_Bone`
  marker parts in a bones folder, purple `rgb(138,20,255)` neon markers). Strip before shipping.
- Arc leaves `_ArcBones`, `_ArcAxis`, `_ArcAttachments`, `_ArcDragGuides` folders while its tool is active.
- Eclipse settings: `ShowBonesInCamera`, `BoneXRay`, `ArmatureBoneTransparency` (Eclipse window > settings).

## Stray gizmo or overlay in the viewport (one case, not fully closed)
Seen once: a thin green star of lines at a skinned rig's root. Checked and ruled out by code/live read: Studio "Show
Animation Skeleton" (all false in GlobalSettings), all attachments/bones have `Visible=false`, no plugin adornment
exists in Workspace or CoreGui except Eclipse's (purple, its own move/rotate handles) and Studio's gizmo. Eclipse
markers are purple, Arc's are part-sized and only while its tool runs, SineVFX's SmartBone debug is red and
runtime-only. One unexplained object in that place: `Workspace.DebugDraw` (WireframeHandleAdornment, AlwaysOnTop,
white, adornee Workspace) - not made by any installed plugin file. Next test, in an EMPTY place with a skinned rig:
disable plugins one at a time (Plugins > Manage Plugins) and watch the overlay; and check whether an object like
`Workspace.DebugDraw` comes from your own scripts.

## Eclipse: what the tutorials added (details in references/tutorial-study-2026-11-26.md)
- Blender-style hotkeys (V key, X delete, G/R/T, U/P reset, B onion skin, Ctrl+B camera view, Shift+C/V keys;
  Ctrl+V pastes Studio instances, not keys).
- Useful for a transfer-then-clean loop: graph editor, layers (additive/override), Dynamic Parenter for weapon
  hand-offs, IK legs to plant feet, onion skin, EVENTS with a Script tab (fire VFX code at a frame), Bone Dynamics and
  Physics that SIMULATE then BAKE to keys (hair/cloth/ragdoll secondary motion).
- Export: "SAVE TO ROBLOX" uploads (needs the user's yes) and offers **Delete Local Instances**: leave it OFF, or
  AnimSaves loses the KeyframeSequence we read back from code.
- If your route transfers animation instead of hand-keying it, do NOT use its Annotate (draw a path -> keys) or keying
  from scratch for attacks. Eclipse-Blender armature import is marked "VERY EXPERIMENTAL" by its makers.

## Open
- Not tested yet: calling `shared.vfx.resize/retime/recolor` and `_G.SineVFX.build` in an empty place.
- Eclipse with a skinned (bone) rig was not shown in either tutorial; test it on a copy before relying on it.
