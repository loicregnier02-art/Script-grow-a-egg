# vfx-capture-metrics

Measures a VFX capture with numbers. You capture the same view twice, once without the effect (the clean
plate) and once with it; the pixels that changed are the effect. It then reports coverage, effect luma vs floor luma
(the readability gap, signed), the hot-core share, clipped white, dark backing and hue count, and over a frame sequence
the flash runs, flashes per second (WCAG 2.3.1 limit: 3), peak time and first/last visible time. A table in `GUIDE.md`
gives starting pass lines.

## Files
- `GUIDE.md`: how to capture, how to run, what each number means and its starting line.
- `scripts/metrics.py`: the plate-vs-shot tool (`still`, `seq`, `selftest`).
- `scripts/video/`: small study scripts for measuring reference videos frame by frame (flash events, rise/decay,
  held frames, camera shake, contact sheets and strips).

## What it needs
- Python 3 with numpy and Pillow (`pip install numpy pillow`).
- ffmpeg on PATH for the `scripts/video/` tools.
- Optional: a Roblox Studio MCP server that can run Luau and take screenshots, to capture the plate and shot from
  Studio; otherwise any screenshots or recorded frames work.
- No paid service.

## Example prompt
> I captured plate.png (empty floor) and shot.png (my slash at its peak) from the same camera. Run vfx-capture-metrics
> on them and tell me whether the slash reads on this light floor and whether the white clips too much.
