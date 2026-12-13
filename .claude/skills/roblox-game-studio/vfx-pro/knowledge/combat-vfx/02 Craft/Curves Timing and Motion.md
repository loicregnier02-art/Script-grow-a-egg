---
tags: [craft, curves]
---
# Curves, Timing and Motion

← [[00 START HERE]]

## The 11-key ease-out (use everywhere)
`value(t) = start + (max − start) · (1 − (1 − t)^p)` with keys at t = 0, .1 … 1; p = 3 (normal), 2 (softer), 4 (snappier). Give every key the same envelope (≈25–50% of max). At t = 0, use `min(env, start)`.

```lua
local function curve(maxValue, envelope, power, startValue)
	local keypoints = {}
	for index = 0, 10 do
		local t = index / 10
		local value = startValue + (maxValue - startValue) * (1 - (1 - t) ^ power)
		table.insert(keypoints, NumberSequenceKeypoint.new(t, value, index == 0 and math.min(envelope, value) or envelope))
	end
	return NumberSequence.new(keypoints)
end
```

Other shapes:
- **Shrink**: `max · (1 − t)²`, for flashes.
- **Pop**: `(0:0 .15:peak~env 1:0)`, for needles and sparks.
- **Accelerating blast**: `(0:0 .1:1 .2:3.6 … 1:49)` in 0.11 s, for a blast wave that keeps speeding up.
- **Twinkle**: `(0:0 .19:1.1 .33:.7 .63:.75 .78:1.2 1:0)`, for stars.

## Transparency shapes
- Streaks, sparks, spikes: **T = 0** the whole life; they vanish by size.
- Rings: `(0:.3 .4–.5:.6–.7 1:1)` or the 11-key linear `.7 → 1`.
- Flipbook impacts: `(0:1 .5:0 1:1)`.
- Smoke: `(0:1 .06–.15:.4–.5 .6:.6–.7 1:1)`, a quick fade-in that holds semi-transparent.
- Brief flash: `(0:1 .01:.74–.84 1:1)`.

## Timing
- Everything fires at **t = 0**. Lifetimes create the sequence: flash 0.04–0.1 · streaks 0.1–0.4 · rings 0.25–0.7 · body 0.3–0.7 · sparks/embers 0.6–1.6 · smoke 0.8–2.5.
- **TimeScale 0.6–0.86** on rings and smoke gives the "slow-mo aftermath" look.
- **Multi-beat moves** (charge → release → aftermath) use `EmitDelay` per layer, or a player module with `task.wait` between beats. Example: TidalGeyser charge 0–0.45 s → eruption → splashdown at 1.35 s.

## Motion
- **Pop-and-hang**: high Speed + high Drag (Speed 300 / Drag 15 travels ~20 studs, then stops dead).
- **Gravity**: embers −25, debris −50…−120, heavy rocks −346…−733. Water columns: launch 58–88 up with Acc −125 and life ~1.1 s, so the water arcs and crashes back down.
- **Rise**: smoke Acc +2…+6; haze +1.
- **Spin**: rings RotSpeed ±100–340; smoke ±15–30.
- **Size scaling**: `VfxPlayer.scale(root, s)` multiplies Size, Speed, Acceleration, attachment offsets, beam widths and light range together.
