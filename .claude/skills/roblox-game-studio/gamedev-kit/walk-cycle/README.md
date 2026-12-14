# walk-cycle

Makes smooth Roblox walk and run cycles (R6 or R15) with planted feet. It covers picking the route
(transfer from Kimodo takes, or hand-keyed on an IK rig when asked), deciding ground speed and stride first (at
WalkSpeed 16 a walk-shaped cycle always slides), blocking key poses with numbers, mirroring the second step exactly,
cleaning curves, locking the feet, exporting so Roblox keeps it smooth, and passing numeric gates before review.

## Files
- `GUIDE.md`: the five things that make a walk smooth, the route, the build order with numbers, export rules, gates
  and a "looks wobbly -> fix" table.
- `walk_gates.py`: numeric gates for one loop (direction changes, joint speed, loop seam, mirror error, planted-foot
  slide, sole float). Input format is in the script header. Exit code 1 on any FAIL.

## What it needs
- `walk_gates.py`: any Python 3, standard library only.
- Blender for the curve clean-up steps (Cycles modifier, Euler filter, Butterworth smooth, Decimate) and FBX export.
- Roblox Studio. Optional Studio plugin: Eclipse Animator for the polish pass.
- Route A: Kimodo (local and free; code Apache-2.0, check the model's own terms). Route B: the `gemini-watch` skill from this repo to
  transcribe a tutorial.
- Optional paid tools (only after checking the price): Cascadeur Indie, Auto-Rig Pro, Moon Animator 2, Foot Lock.
- No MCP server needed.

## Example prompt
> My R15 walk looks wobbly and the feet slide at WalkSpeed 16. Use walk-cycle: work out the speed sheet for this rig,
> tell me what to change, and run walk_gates.py on the exported clip.json.
