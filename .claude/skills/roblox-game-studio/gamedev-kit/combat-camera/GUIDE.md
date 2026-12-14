<!-- frontmatter d'origine (skill autonome) :
name: combat-camera
description: Rules for cinematic combat camera presentation on Roblox (turn-based beats or action hits) - hit-stop per hit beat and the hit-weight order, shake limits, flash and impact-frame limits, the line the camera never crosses, a shot player that is a pure function of time so a timeline can start mid-way, timeScale traps, skippable finishers and how to check a recorded beat. Use when writing or reviewing combat camera code, timing a finisher or ultimate, tuning hit-stop or shake, or briefing an animator or VFX artist on where the camera will be.
-->
# Combat camera (Roblox)

This skill holds the rules that never change. The per-tier numbers (shot tables for basic, skill, ultimate, finisher,
telegraph, parry, break and boss intro; hit-stop by hit weight; shake presets; letterbox; slow-mo) belong in your
project's own camera and timing sheet. A project's own rules win over this skill.

## Rules that hold everywhere
- **Seconds, not frames, in code;** convert at 60 fps for design talk. Phones floor at about 66 ms per visible change.
- **Hit-stop is per hit beat, visual only:** it never moves later beats (the server's schedule doesn't wait). One stop
  per hit; a string gives the full stop to its last hit.
- **Weight order:** Resisted < Hit < Weak (a weakness hit) = Crit < Break = ultimate last hit < solo finisher < team
  finisher. A weakness hit is a strong hit.
- **Shake:** rotation only, trauma squared, smooth noise, at most 0.2 s (a good cap for readable turn-based combat).
  Never shake during reading moments (planning, telegraph wind-up).
- **Flashes:** at most 3 per second (WCAG 2.3.1) and no long full-screen white (no held white-out). Impact frames
  (black/white), FOV punch and focus lines: **ultimates only**, never normal moves (finisher blows included; a
  successful parry keeps its small FOV punch). Impact frames are short, 1-3 frames of black/white, then colour returns.
- **Never cross the line** between the two sides of a battle; cut-ins stay on one side.
- **Pure function of time:** the shot player computes the camera from `now - beat.startsAt`, so joining mid-timeline
  or a late timeline shows the right frame. No state that only builds up frame by frame.
- **timeScale:** if the timeline already scales beat times, the camera must not scale them again; hit-stop, shake caps,
  flash spacing and letterbox in/out stay fixed in seconds. `ParticleEmitter.TimeScale` is clamped 0-1 (measured), so
  particles can slow but never speed up.
- **Skippable on repeat** for finishers and boss intros; the skip is local playback only.

## Check before showing
Record the beat at real speed and 0.25x; run `vfx-capture-metrics` `seq` on the frames for flash runs and flashes per
second; confirm the camera keeps attacker and target in frame during every telegraph.
