# roblox-lighting-pass

A step-by-step lighting and material pass for a Roblox place, taken from YorusDevs' pipeline video 17 (YouTube
`fE1D4aqGnn4`): 27 steps from render fidelity and PBR maps (EnvironmentDiffuseScale / EnvironmentSpecularScale default
to 0, so roughness and metal maps show nothing until they are raised) through a low golden sun, your own skybox,
atmosphere, fake bounce light, baked AO contact shadows and bevels to post effects. Every step is its own switch, so
you can compare looks one change at a time and undo everything.

## Files
- `GUIDE.md`: the 27 steps (starred ones help any style), his frame-checked values, how to run the pass.
- `scripts/lighting_pass.luau`: applies a profile step by step in Studio edit mode; `snapshot()` / `restore()` undo
  it all. Not yet run in a real place, so try it on a copy first.
- `scripts/panorama_to_skybox.py`: cuts a 2:1 equirectangular sky panorama into Roblox's 6 skybox faces
  (`--size`, `--yaw`, `--prefix`; max 1024 px per face).

## What it needs
- Roblox Studio. To run the Luau from Claude: a Roblox Studio MCP server that can execute Luau in edit mode
  (or paste the module into the Studio command bar yourself).
- Python 3 with numpy and Pillow for `panorama_to_skybox.py`.
- An image model for the 360 sky panoramas (any), and Blender for the bevel and AO-bake steps.
- Free CC0 texture sources named in the steps: ambientCG, Poly Haven. Fab Megascans are free but check the licence
  before a Roblox upload. No paid service is required.

## Example prompt
> Run roblox-lighting-pass on my open Studio place: snapshot the current Lighting, then apply only the envScales step
> and show me a before/after screenshot from the same camera.
