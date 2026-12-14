# stylized-buildings

Builds stylised Roblox buildings (house, cottage, shop, stall, tower) by headless Blender script to a polished
anime-game look: hip roofs made of equally inset rings so they keep a real ridge (scaled rings make a dome), raised
gables as separate solids unioned in, eave curls along an Euler spiral so they leave the eave without a kink, frames with
real holes so the layers behind stay visible, plus tri budgets, the Roblox FBX export checklist and the gates a
reviewer checks.

## Files
- `GUIDE.md`: the look decision, the build order with its numbers and gates, budgets, export checklist, recurring
  critic findings.
- `scripts/house_kit.py`: tested bmesh helpers (`inset_hip_roof`, `arch_prism`, `boolean_union`, `euler_curl`, `sweep`,
  `ring_slab`, `buried_fraction`, `smoothness`). Self-test:
  `blender -b --factory-startup -P house_kit.py -- --selftest` (prints ridge 4.50, smoothness p95 8.0 / max 14.5 deg,
  union 0 non-manifold edges, buried plank 1.00 on Blender 5.2).

## What it needs
- Blender, run headless (the helpers use Blender's own `bpy`, `bmesh` and `mathutils`; no extra Python packages).
- An image model for the reference sheet (front, 3/4, back, side, top), for example Gemini.
- Roblox Studio to import the FBX. No MCP server or paid service is required.

## Example prompt
> Use stylized-buildings to script a small two-storey cottage in Blender: a hip roof with a real ridge, one arched
> gable over the door, modelled shutters and gutters, and run the smoothness and buried-part gates before showing me.
