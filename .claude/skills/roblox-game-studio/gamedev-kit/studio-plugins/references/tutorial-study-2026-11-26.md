# Plugin tutorial study (gemini-watch, 2026-11-26)

Six YouTube videos, whole video at 1 fps in AI Studio (Gemini 4 Hydrogen, search grounding on). Every claim below is
tagged: **[CODE]** checked in the plugin's own source or live API, **[FRAME]** checked on a real YouTube frame,
**[GEMINI]** Gemini's reading only (lead, not fact). Gemini's errors found are listed at the end.

| Video | id | Plugin |
|---|---|---|
| Eclipse - Official Tutorial (just7, 13:12) | kBKwmw2hcSk | Eclipse Animator |
| Eclipse Animator - Beginner's Guide 2026 (Nisky, 16:43) | 3pL2B30uU4c | Eclipse + Rig Tools |
| Roblox VFX Forge - The ULTIMATE Beginner Guide (Zorgraxion, 6:45) | mz9wyhawm_c | VFX Forge |
| plugins that i use for roblox vfx (ghxstying, 19:59) | JvsytfiY7tU | VFX Forge, Moon 2, ZenithVisuals |
| Sine VFX - 3d Particles Tutorial (RoPotato = SineVFX author, 6:21) | DTJd4U36LUA | SineVFX |
| How To Script VFX in 1 minute (just7, 5:26) | J__D6_ab-Vo | Arc (118257542877059) |

## Eclipse Animator (by riftkuro / just7; Creator Store 86116556258301)
- Launcher: HOME / RECOVERY / SETTINGS; select a rig, then NEW ANIMATION or NEW BLANK PROJECT; an import icon
  pulls existing Roblox animations by id. [GEMINI]
- Timeline menus TIMELINE, FILE, VIEW, ITEM, EDIT, RIG, OPTIONS/SETTINGS, HELP. Per-track toggles: IR (inherit
  rotation), P (parented / world-unparented, keyframeable), FK/IK, motion path. [GEMINI]
- Hotkeys (Blender-style): V insert key, X delete, J scale timing, M split, U reset rotation, P reset position,
  T move/rotate, Shift+T scale, Y local/global, G grab (+X/Y/Z), R rotate (+X/Y/Z), B onion skin, Ctrl+B camera
  view, L thirds grid, Ctrl+H hide timeline, Shift+C / Shift+V copy/paste keys (Ctrl+V pastes Studio instances). [GEMINI]
- Tools inside: graph editor, animation layers (additive/override + weight), Dynamic Parenter (hand-offs, e.g.
  weapon to hand), Edit Pivot, Annotate (draw a 3D path -> keys), poses/faces/sounds library, cameras
  (CAMTARGET, ATTACHTOPART, CFRAME, FOV tracks), effects (subtitles, vignette, letterbox, camera shake, screen
  cover; need a camera first), EVENTS track with Event / VFX / Subtitles / **Script** / Sound tabs. [GEMINI]
- **Bone Dynamics** (RIG > Bone Dynamics: spring chains, SIMULATE then BAKE) [FRAME, window and fields confirmed]
  and **Physics** (ragdoll / objects, SIMULATE, BAKE KEYS). [GEMINI]
- Companion apps (free, GitHub riftkuro): Eclipse-Video (syncs a local .mp4 to the timeline) and Eclipse-Blender
  add-on (export armature .json -> RIG > Add Armature, flagged "VERY EXPERIMENTAL"). [GEMINI]
- Rig Tools (separate plugin): spawn R6/R15 rigs or a user's avatar, load accessories by id, weld a tool to a limb
  with an animatable joint. Skinned (bone) mesh rigs were not shown in either video. [GEMINI]
- Save/export: projects auto-save; export -> "SAVE TO ROBLOX" opens Asset Configuration with a
  **Delete Local Instances** toggle (recommends deleting local animation data). [FRAME] Saves go to
  `<rig>.AnimSaves` as KeyframeSequences. [CODE]
- Creates in ReplicatedStorage: EclipseProtocols, Eclipse_Animation_Backup, EclipseAnimation_Live/_Server,
  EclipseCamera, EclipseLiveSession; in Workspace: EclipseCameras, EclipseEffects. [GEMINI; Eclipse* names CODE]
- Price: free at launch, then paid (Gemini cites $19.99 from the web, not from the video). [GEMINI]

## VFX Forge (by zilbobi; $14.99, ribbon group may read "VFX Studio")
- Panels: Emit (Count, Delay, Duration, emit), Emit code bar, Resize (0.1/1/2), Retime (0.5/1/2), Color (incl.
  Multiply), Curve editor (Particle / Mesh / Mesh Decal / Trail / Tween Property; Transparency, Size, Squash,
  TimeScale), Shifter (x / + - on a property across the effect), Copier, Attributes (Show/Hide Paths), quick-add
  menu on the backtick key (Tween Property, Particle, Beam, Decal/Part/MeshPart Mesh, Bezier, Spin Model, Screen
  Effect, Camera Shake, Shockwave Ring/Line/Debris, Debris, Lightning). Hotkeys: R emit, Shift+R toggle Enabled.
  [GEMINI; panel set confirmed on frame JvsytfiY7tU@10:11]
- Emit code string is `shared.vfx.emit(workspace[...])` [FRAME]; `shared.vfx` exists live in Studio (with VFX Forge installed) with
  `emit, emitWithDepth, enable, disable, resize, retime, recolor, init, cacheAttributes, restoreAttributes`. [CODE]
- In game: Emit Module button inserts EmitModule + CameraShaker in ReplicatedStorage.Modules; client code
  `require(EmitModule).emit(clone)`. Licence VFX-DL 1.0: Roblox experiences only. [GEMINI]
- Per-effect settings live as attributes (EmitDelay, EmitDuration, Size_Start/End, Speed_Start/End, ...). [GEMINI;
  EmitCount/EmitDelay/EmitDuration/Flipbook* CODE]
- Common pro pattern: paste a `shared.vfx.emit(path)` line into an animator's event (Moon events in the video;
  Eclipse has a Script event tab) instead of putting every emitter on the timeline. [GEMINI + FRAME]
- Store page: "won't be updated on the Creator Store anymore", updates via their community server. [FRAME]

## SineVFX (by RoPotato)
- Transform button turns a Part into a SineVFX 3D particle: Part becomes a hidden marker with children
  `Properties` and `RenderPart` (the particle template). [GEMINI; CODE kinds() text confirms]
- Settings groups (real names from `brief("Particle3D")` [CODE]): Appearance, Emission (EmissionDirection),
  Placement (SpacingMode, AnchorRotSpeedX/Y/Z orbit), Raycast, Bezier (SplineOn, Radius, BezierSpeed), Shape
  (ShapeOn, Shape Box/Sphere/Cylinder/Disc, ShapeStyle Volume/Surface, ShapePartial), Particles (Route
  Default/Center/Custom, LockedToPart), Flipbook, Nested (EnableOnSpawn, EmitOnSpawn, ScaleAttachments),
  Collision (Collisions, Bounce, Friction), Lightning, Optimization.
- Recipes shown: inward charge = Shape Sphere + Route Center + SplineOn; crater ring = Shape Disc, ShapeStyle
  Surface, ShapePartial 0, Route Center, Orientation VelocityParallel; orbit = AnchorRotSpeedY 100+; gravity =
  AccelY -50; nested Trail/ParticleEmitter inside RenderPart with EmitOnSpawn (EnableOnSpawn floods). [GEMINI;
  names CODE]
- Trap: assign Trail Attachment0/1 by clicking in Explorer, not the viewport. [GEMINI]

## Arc (Creator Store 118257542877059, free; by just7, same team as Eclipse)
- A VFX timeline: select VFX in Workspace -> setup bar -> Name VFX -> Set Relative (rig/part) -> timeline with
  Base, Master Control, per-part tracks, emit keyframes on emitters; Effects tab (Lighting, Color Correction,
  Blur, Flash, Vignette, Impact Frames, FOV, Camera Shake, Debris, Sound; one of each); rig-sync button plays a
  rig animation alongside. Keys: T key, R cycle gizmo, F key properties, Ctrl+H hide. [GEMINI; Set Relative,
  Impact Frames, Master Control, Spawn Once, Ctrl+H CODE]
- Export -> `<Name>_Animation` folder with a ModuleScript; Generate Code (Spawn Position Relative/Player,
  Behaviour Attach/Spawn Once) gives `require(...).Start({ Target = rootPart })`. [FRAME + CODE]
- Trap: leave CanCollide on and the spawned parts shove the player. [GEMINI]

## Moon Animator 2 ($30 per the ghxstying video [GEMINI])

## Gemini errors caught (so far 6 checks)
- Eclipse Bone Dynamics defaults: Gemini said End 120, Elasticity 0.5, Gravity Y -30, Substeps 4, Warmup 60,
  Collision radius 0.50; frame shows End 270, Elasticity 3, Gravity Y -25, Substeps 2, Warmup 30, radius 0.08. WRONG.
- VFX Forge emit string: Gemini wrote `shared.vfx_emit(...)` in one answer; frame and code say `shared.vfx.emit`. WRONG.
- SineVFX names: "WaveSpeed", "Collision", "LockToPart", "Spacing By", "FadeDistance" are not the real setting
  names (BezierSpeed, Collisions, LockedToPart, SpacingMode; FadeDistance does not exist). WRONG names.
- Arc generated code and Eclipse export dialog: RIGHT.
