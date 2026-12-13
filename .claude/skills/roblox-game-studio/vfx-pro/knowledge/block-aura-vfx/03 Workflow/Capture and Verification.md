---
tags: [workflow, capture, verification]
---
# Capture and Verification

"you simply arent giving them enough time to load" — the user, about blank screenshots. And (2026-11-15): "never test the blocks in game just move on to the next one."

Related: [[Snippets#captureCamera (Edit)]] · [[Block Build Checklist]] · [[Gotchas]]

## Current method (Edit mode, no Play-test)
1. `game.Selection:Set({})` — otherwise the move gizmo covers the block.
2. Make sure orbiters/movers sit at their t=0 positions (the loop animator doesn't run in Edit).
3. `ContentProvider:PreloadAsync({model})`, then `:Emit()` every enabled emitter (face stacks and pools look empty otherwise).
4. Move the **real** camera with `execute_luau`: `CameraType = Scriptable`, set `CFrame` (and Focus), and **hold it with a loop** (`cam.CFrame = cf` repeatedly) because the Studio camera drifts during `task.wait`.
5. **Wait at least 2–3 s after the camera arrives** (5 s minimum for fresh loads, 12–15 s is safer for big blocks). Particles only simulate near the real viewport camera.
6. Then call `screen_capture` **with no camera params** (passing `camera_position` shoots instantly after the move → bare beams, flat parts, blank blocks). Exception noted on Culmora: pass the same camera_position as the held camera if it drifts.
7. Capture **front, high angle and far** (and side + above for the beam 3D check). One block per capture. Run captures one at a time (parallel captures time out).
8. Judge big blocks from ~250 studs; at 400 studs Edit captures under-render particles. With 500+ emitters around, re-emit and hold the camera 5 s.
9. `get_console_output` for errors from the new animator.

## Things that make captures lie
- A background Studio window doesn't render; `screen_capture` can return a blank dark frame when the viewport isn't rendering — retry after a few seconds or verify numerically (Nihilhenge's first captures were blank for this reason).
- Whole frame dim **including the HUD** = a screen fade, not the block. Recapture.
- `screen_capture` has ~0.4 s latency (≈2 s behind a Lua wait in older notes); aim early for timed poses.
- With camera params during Play, the capture shows the paused Edit DM (no particles).
- `execute_luau` resets `CameraType` when it returns → bind a render step (`Camera.Value − 5`, or `RenderPriority.Last` in places where something overrides) that sets Scriptable every frame.
- Test positions can be inside map geometry (Overworld cliffs showed a hard black cut); Void platform (24000, 240, 60) / (24006, 262, 190) is clear in block rate 99.
- Far blocks stream out in Play (StreamingEnabled): `RequestStreamAroundAsync(pos)` or temporarily ModelStreamingMode Persistent (revert to Atomic).

## Play mode (only when the user asks)
- vfx test has StreamingEnabled and no character spawns: set `player.ReplicationFocus` to a part near the block, hold the camera with a client `BindToRenderStep` that reads workspace attributes (e.g. `StudyCamPos`/`StudyCamLook`), wait 12–14 s, capture without params.
- Afterwards stop Play, delete temporary rows/focus parts, set `HttpService.HttpEnabled` back to false.
- Edits made during Play don't apply to running scripts: stop, edit, restart.
- Client `execute_luau` calls that wait > ~6–8 s or teleport a character without HRP kill the play session.
- The user often presses Play while I edit (Edit-only tools fail): batch stop-play + edits and check each result. The user often stops Play mid-test — don't fight it.

## Any-lighting test
Clone `ServerStorage.LightingTestRig` (vfx test) into the workspace, put the block's emitters in front of the bright and dark self-lit panels, screenshot, remove it. Or put a large self-lit sky-blue panel behind the block on the client.

## Numeric verification
- Sample state at 5+ timeline marks (positions, sizes, emitter state, `IsPlaying`) when captures fail.
- Measure clearance over the whole loop before setting spawnHeight (aphelion lowest point −29.2 → lift 25).
- Check emitter/beam counts vs the reference; list FaceCamera beams; list ZOffsets.
- Sound scan for duplicates; ReplicatedStorage scan for `IsPlaying` sounds after porting (should be 0).
- Max node step per frame for smoothness (singulith 0.003 studs).

## Iteration rule
Do not consider a VFX finished after the first version: capture from the gameplay distance, inspect silhouette, alpha edges, repetition, brightness, depth, readability, find the **weakest layer** and replace it, repeat. If a texture looks mediocre, replace it rather than compensating with brightness or particle count.
