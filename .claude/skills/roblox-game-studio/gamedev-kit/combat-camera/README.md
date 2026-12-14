# combat-camera

Rules for cinematic combat camera work on Roblox: hit-stop per hit beat and the order of hit weights, shake limits
(rotation only, at most 0.2 s), flash limits (at most 3 per second, WCAG 2.3.1), impact frames for ultimates only,
never crossing the line, a shot player that is a pure function of time (so a timeline can be joined mid-way), and the
`ParticleEmitter.TimeScale` clamp. It holds rules only, with no per-tier shot table, so keep your own numbers in your notes.

## Files
- `GUIDE.md`

## What it needs
- Nothing to install. Your AI reads it when it writes or reviews Luau camera code in Roblox Studio.
- For the step where you check a shot before showing it: the `vfx-capture-metrics` skill from this repo (Python 3 with numpy and
  Pillow) and a way to record frames (Studio screenshots or a screen recording split into frames with ffmpeg).
- No MCP server or paid service.

## Example prompt
> Review my finisher camera script against combat-camera: does hit-stop push later beats back, is the shake
> rotation-only and under 0.2 s, and does the shot still look right if a player joins the timeline half-way?
