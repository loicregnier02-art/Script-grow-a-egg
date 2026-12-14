<!-- frontmatter d'origine (skill autonome) :
name: walk-cycle
description: Make a smooth, foot-planted Roblox walk (or run) cycle on R6 or R15 that does not look like a wobbly mess - pick the route (transfer from Kimodo, or hand-keyed on an IK rig when the user asked for it), fix the ground speed and stride first, block the key poses with numbers, mirror the second step exactly, clean the curves (Cycles, Auto Clamped, Euler filter, Butterworth, Decimate), lock the feet, export so Roblox keeps it smooth, then pass the numeric gates (walk_gates.py) and a critic review. Use for any walk, run, sprint or locomotion clip, when a walk "looks wobbly", "the feet slide", "limbs look glued", or when following a walk tutorial 1:1.
-->

# walk-cycle

Built from a study of how to make a walk smooth and in proper quality: the Master Biz walk tutorial (craft, numbers,
checklists), walk animation tools and AI workflows (licences, routes), and locomotion on R15 (runtime rate matching,
blends, foot IK). If you use a pipeline or rules skill, load it first; its animation rules and the project's own rules
win where they are more specific.

## The five things that make a walk smooth (and their absence makes it wobble)
1. **Few keys.** About 9 key times per 60-frame loop (Master Biz: 0/5/10/15/20/30 + mirror 40/45/50). A per-frame fit keys 60 times and
   every measuring error becomes motion: a fitted walk had 17-36 direction changes per channel where a walk has 2-4.
2. **Exact mirror.** Second step = X-flip paste of the first. Never pose it by hand (hand-matched halves gave a limp: 4.6 vs 3.7 studs/s,
   bob 0.22 vs 0.09 - measured on the per-frame fit, whose halves were never mirrored).
3. **Closed loop.** Frame 60 = frame 0, Cycles modifier first, nothing keyed after the duplicate.
4. **Continuous speed through passing poses.** Ease only at the extremes; Bezier (Auto Clamped) on torso and arms; planted feet linear.
5. **Ground speed decided first.** A cycle plants its feet at ONE speed: v = stance sweep / stance time. On 2.2-stud legs a walk plants at
   about 4-6 studs/s for T 0.5-1.0 s and swings up to about ±45 (the 1:1 tutorial clip plants near 4 studs/s, provisional).
   **At WalkSpeed 16 a walk-shaped cycle always slides** (arithmetic, not craft): slow the walk state, make it
   run-shaped, or play it at rate = v_real / v_authored.

## Route (decide before touching a key)
- **Route A - transfer (default):** Kimodo takes (local, free, commercial-use licence, v1.2 "reduces foot skating") ->
  retarget to Roblox keys -> optional Blender cleanup -> Eclipse polish -> Studio. Use this unless the user asked for keyed.
- **Route B - hand-keyed on an IK rig:** only with the user's word (e.g. "follow the tutorial 1:1"); if your rules default to
  transfer, log the exception. Follow the tutorial's own build order, not a frame fit. Use gemini-watch to transcribe the build
  (every key: frame, control, move/rotate, interpolation) and check each claim against real frames - Gemini is right on details
  about 1 in 4 times.
- Paid tools (Cascadeur Indie, Auto-Rig Pro, Moon Animator 2, Foot Lock) only after a price and the user's yes.

## Build order (both routes end here)
1. **Speed sheet.** Ground speed v, cycle time T (60 f at 60 fps = 1 s; walk 0.65-1.0 s), duty about 0.6 (walk) / under 0.5 (run).
   Hip swing for no slide: `theta = asin(v * duty * T / (2 * L))`, L = hip to sole (R6 2.0, R15 2.19).
2. **Scene:** 60 fps, frames 0-60, one loop. Measure L on the real rig.
3. **Contact (0):** thigh swing from the speed sheet (e.g. ±36 at 50 % stance, about +45 front / -28 back at 60 % stance for 8 studs/s, T 0.65 s; ±30 is only a start value for slow walks), opposite arm forward (no "bear walk"), torso leaned and yawed toward the front arm
   (yaw 8-17, roll 4-7), head counter-rotates to stay world-stable. Duplicate to 60. **Paste X-flip at 30.**
4. **Down (8-10) / Passing (15) / Up (20-22):** root bob lowest at down, highest at up (0.22 peak-to-peak measured on the tutorial fit; the size is an A/B variable, no sourced default);
   passing = swing leg under the body and **lifted**; R15 swing knee about 45 unless straight knees were picked. X-flip to 38-52.
5. **Keys only where the curve changes:** arms 0/10/20/30..., legs contact + passing. Delete the rest (the tutor deleted a leg key to fix it).
6. **Limbs loose, not glued (interpretation from one frame read):** the tutorial's R6 rig turns limbs about their top centre and appears to
   MOVE limb bones too (move HUD 0.29 units while he grabs a leg at 2:00.6). Rotation-only on fixed Roblox joints always reads "attached". A/B: + keyed lift of the swing leg at passing; + bigger arm swing.
7. **Feet:** IK target keyed at contact and lift-off, Linear/Vector in between (no ease on the plant), Bezier arc in the air.
   Solve root height per key so the planted sole touches the floor (R15).
8. **Curves:** Cycles modifier (first), Auto Clamped handles on torso/arms, Discontinuity (Euler) Filter on Euler channels (all 3 axes),
   noisy sources: Butterworth Smooth (Blend In/Out 1 to protect the seam; never on stance foot positions), then Decimate / Clean Keyframes.
9. **Review:** 0.25x and 0.5x from front, side, back; then the game camera at real speed; Trails on hands and head show arcs.

## Export so Roblox keeps it smooth
- A KeyframeSequence has **no Bezier handles**: bake to **Linear keys every 2-3 frames** (a ±40 deg swing over 60 frames: 0.2 deg error at 2 f, 1.4 at 5 f),
  or publish a CurveAnimation with Cubic tangents (test it in game first).
- Duplicate the first keyframes as the last; Loop on; length = last key time. CubicV2, never legacy Cubic. Set Default Rotation Type to
  Quaternions before opening the Curve Editor (the Euler conversion cannot be undone).
- Priority high enough not to average with the default Animate script; play rate = real speed / authored stride speed, target 0.7-1.3, hard limit 0.5-1.6 (outside it, re-author the cycle for that speed).
- FBX from Blender: Apply Scalings FBX Unit Scale, Add Leaf Bones off, Bake Animation, Simplify 0 (one report fixed in-game jitter with it).
- A scaled character model scales animation translations too (a character at scale 0.01 shrank its root bob to 1 %): rebuild at scale 1.

## Gates (run before the critic; numbers, not eyes)
`python ~/.claude/skills/roblox-game-studio/gamedev-kit/walk-cycle/walk_gates.py clip.json` (format in the script header: per-frame channel values, mirror pairs, sole
positions, ground speed). Fails on: more than 4 direction changes per rotation channel; over 15 deg/frame at 60 fps; seam step over 1.5x the
largest inner step; mirror error over 0.5 deg; planted-foot slide over 5 % of the ground speed; lowest sole moving more than 0.01 stud.
Then a critic review, and every look choice (bob size, down frame 8 vs 10, knee bend, arm lag 0 vs 5 frames, limb lift) as an A/B pair
that differs in one variable.

## Wobbly -> fix (short)
| Looks like | Usually | Fix |
|---|---|---|
| fine tremble | dense noisy keys | low-pass, decimate to ~9 key times |
| hitch at every key | ease on every key | ease at extremes only; linear/continuous through passing |
| limp | halves not mirrored, bob differs | X-flip paste, copy bob |
| pop at loop | last != first, key after duplicate | duplicate first as last, Cycles modifier |
| limb flips | Euler / >180 deg between keys | Euler filter, quaternions, mid key |
| robot | everything still or twinned | torso yaw/roll, bob, head counter, stagger channels |
| feet glide | eased plant or wrong speed | linear plant, S = v x T, play rate |
| feet float/sink | root height by eye | solve root height per key |
| limbs glued | rotation-only on pinned joints | move limb bones; bigger arm swing (A/B) |
| smooth in editor, jitter in game | priority clash, sparse linear keys | bake 2-3 f, correct priority, Optimize Keyframes |
