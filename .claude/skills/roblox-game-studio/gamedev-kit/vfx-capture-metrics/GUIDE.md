<!-- frontmatter d'origine (skill autonome) :
name: vfx-capture-metrics
description: Measure a Roblox VFX capture against a clean plate so an effect is graded on numbers, not taste - coverage, effect-body luma vs floor luma (the readability gap), clipped white, dark backing, hue count, and over a frame sequence the flash frames, flashes per second, peak time and end time. Use before calling the critic on any VFX build, when a critic needs evidence, or to compare an A/B pair; works on Studio screenshots, VFX simulator snapshots or video frames.
-->
# VFX capture metrics

Complements, never replaces, your own pipeline's VFX checks (if you have them). A project's own gates win.

## How it works
Capture the same camera and floor twice: a **clean plate** (no effect) and the **shot** (effect playing). Pixels that
moved by more than 18/255 are the effect. Everything is measured inside that mask.

## Run
Any Python 3 with numpy and Pillow (run with `-I`).
```
python scripts/metrics.py still <plate.png> <shot.png> [--grey out.png]
python scripts/metrics.py seq   <plate.png> <frames_dir> --fps 60
python scripts/metrics.py selftest
```
In Studio (through a Roblox Studio MCP): capture the plate, `:Emit()` the effect (Rate does not emit in Edit mode),
capture again. Sequences: frames from a simulator, or ffmpeg frames from a recording.

## What the numbers mean (starting lines; a project's rulebook wins)
| Metric | Line | Why |
|---|---|---|
| `core_share` (pixels >= 240 luma) | >= 15% of the effect for a skill's peak | the hot core is what makes an effect read on a light floor (critic finding) |
| `signed_gap` | the gate on light floors: + lighter than the floor, - darker | an unsigned gap lets a dark smudge "pass"; never gate on the gap of pixels already at white (it can't fail) |
| `luma_gap` on the LIGHT floor | >= 60 (read with `signed_gap`) | measured with this tool: correct gold on a cream floor had a gap of 1.5 and vanished |
| `dark_backing_share` | > 0.05 when the floor is light | a dark edge under bright layers: a LightEmission -5 copy (measured); dark-coloured copies and dark specs do not get there |
| `clipped_white_share` | < 0.25 for skills, < 0.4 for ultimates | big white areas lose the colour and read as a blob |
| `hues_over_5pct` | 1-2 | one dominant hue plus a small accent |
| flashes per second | <= 3 (photosensitivity, WCAG 2.3.1) | |
| flash run length | 1-4 frames at 60 fps, then hard off | impact flashes in VFX packs and AAA references |
| peak time | inside the first quarter of the effect's life | "peak early, dissipate short" |
Measure on BOTH floors; the light floor is the hard one. Say plainly what was not measured.

## Limits
- The plate must match the shot exactly (same camera, lighting, no other motion), or the mask picks up noise.
- Medians hide small hot cores; look at the capture too.
- Not a phone-cost measure (use the MicroProfiler on a device).

## Measuring reference videos (`scripts/video/`, needs ffmpeg on PATH)
Small ffmpeg + numpy study scripts for measuring AAA and Roblox reference clips frame by frame. They are terse: read
the top lines before running. The stats scripts scale frames to 320x180 (luma = Rec. 709 weights); strip.py uses 160x90.
- `metrics.py <video> stats/<name>.npy [start dur]` writes per-frame stats (mean luma, p99, share > 235, share < 30,
  coloured share, hue count, frame diff). The readers below load `stats/<name>.npy` from the current folder:
  - `events.py <name> <fps>`: flash candidates (base, peak, decay frames).
  - `evsum.py <name> <fps> <t> [t ...]`: rise to 90 %, frames >= 50 % of the jump, decay, for hits at given times.
  - `series.py <name> <fps> <t0> <t1>`: per-frame rows for a time window.
  - `freeze.py <name> <fps>`: held frames (false positives on menus and duplicated capture frames).
  - `cand.py <name> <fps>`: candidate hits (a luma rise after a quiet stretch).
- `evfull.py <video> <fps> <t0> <dur> <label>`: one event in one line (onset to peak, rise, flash frames, decay,
  coverage, hues, core vs background luma, camera shake by phase correlation).
- `measure.py <video> <fps> <t0> <dur> [step] [name]`: per-frame table (mean luma, top-3 % core, changed share,
  bright share, saturation, top hues); with a name it also writes a contact sheet to `sheets/<name>.png` (make the
  `sheets` folder first).
- `strip.py <out.png> <video> <fps> <step> <t0> [<video> <fps> <step> <t0> ...]`: time-stamped contact strips,
  24 frames per clip.
Keep the results in your notes.
