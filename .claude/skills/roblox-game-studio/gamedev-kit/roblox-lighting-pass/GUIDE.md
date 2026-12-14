<!-- frontmatter d'origine (skill autonome) :
name: roblox-lighting-pass
description: "Make a Roblox place look as real (or as rich) as the engine allows, step by step, each step its own switch to A/B - render fidelity, PBR maps that actually show (EnvironmentDiffuse/SpecularScale default 0), CC0 scans, low golden sun, own skybox from a 360 panorama, atmosphere, skyline, fake bounce light, baked AO contact shadows, bevels, grime, glass, sign glow, post effects. From YorusDevs pipeline video 17 (fE1D4aqGnn4, 2026-11). Use for a map's lighting/material pass, a showcase or trailer shot, or when PBR textures look flat in Studio."
-->

# Roblox lighting pass (YorusDevs video #17: 27 switches)

His Shibuya block went from a plain import to "pretty close" with 27 steps, each one plain "tell your AI" line and
**each its own switch** (his folders: Lighting `SB_*`, ReplicatedStorage `SB_Looks`, `SB_Skies`, `SB_LightRig`,
ServerStorage `SB_PreBevel`). This skill's scripts: `scripts/lighting_pass.luau` applies a profile with every step
on/off and keeps a snapshot so any step can be undone; `scripts/panorama_to_skybox.py` cuts a 360 panorama into 6 sky
faces. If you use a pipeline or rules skill, its rules win. A look choice is an A/B the user picks (turn one switch,
compare), reviewed before it is shown.
A stylised game uses the steps that fit (the starred ones help any style) and skips realism-only ones.

## The steps, grouped (prompt lines on screen; [docs] = checked in the API reference)
**Materials**
1. * RenderFidelity Precise on every map part (far thin meshes such as road paint thinned out and the sky showed through).
2-4. * SurfaceAppearance colour, normal, roughness + metalness on every material.
5. * **EnvironmentDiffuseScale and EnvironmentSpecularScale -> 1.** Both default to 0 [docs], so roughness/metal maps
   change NOTHING until this is set. Lower Ambient/OutdoorAmbient when raising them [docs].
6. Swap cartoon textures for CC0 scans (ambientCG, Poly Haven) with all their maps. Fab Megascans are free but a Roblox
   upload lets anyone use the asset id: asset privacy on, or ask Epic first (licence).
7. * A normal map that tiles 8x smaller goes flat: rebuild it from the height map at the size it is used.
**Sun and sky**
8. * Low sun: ClockTime and GeographicLatitude until the sun sits low (his: ClockTime 12, Latitude -42.5 = 24 deg up;
   ColorShift_Top 255,180,112; Brightness 2.3; frame-checked). Golden light and long shadows.
9. * Own sky: the default sky stays midday blue and makes golden hour look wrong. A warm gradient first, then 360
   panoramas from an image model ("a 360 panorama of only the sky at golden hour, the horizon dead level, the sun right in
   the middle, no buildings"); he made 8, Golden Cumulus and After Rain read most real. Cut into 6 faces with the sun
   where the real sun is (`panorama_to_skybox.py`); Roblox 3D clouds OFF. Known trap: faces can come in
   swapped/rotated; check seams in Studio.
10. * Atmosphere: light haze in the sunset colour. 11. * A far skyline so no street ends in empty sky.
12. ShadowSoftness 0.2 (that is the default [docs]; only with shadow-map lighting).
**Faking what Roblox can't do** (his list: reflections show only the sky; no volumetrics, no bounce light, no contact
shadows; textures max 1024 px)
13. * Soft invisible lights, shadows off, in shaded streets = bounce light.
14. * Bake ambient occlusion of the whole map in Blender and lay it on the ground = contact shadows. Realistic vs Soft
    lighting looked almost the same outdoors.
15. * Bevel every hard edge 2.5 cm in Blender and re-import: edges catch highlights.
16. Grime where it belongs: wall feet, rain streaks, road patches, manholes, oil, worn paint. 17. * Each building its own
    shade of each wall material.
18. Trees: crowns of leaf cards around the old low-poly blobs. 19. Street props at real size, placed by a script that reads
    the ground (gaps at crossings), a soft shadow under each; check for doubles (his first pass doubled every guardrail).
20. Wet floor: wet asphalt scan, puddles in the sags, water in joints. 21. Walls slightly glossier, metal smoother.
22. Glass darker and glossier but see-through (a mirror only shows the sky). 23. * Signs glow ~55 % plus real lights in
    front of big screens (full glow blew out and still lit nothing).
**Camera**
24. * Bloom, SunRays, a light colour grade. 25. DepthOfField on the look target, no near blur (High graphics only).
26. * Wind and dust floating in the sunlight. 27. The edit (trailers only): motion blur, grain, vignette, code-made audio.

## How to run
1. Read the place's current Lighting (Roblox Studio MCP) and save it: `lighting_pass.luau` does `snapshot()` first.
2. Pick the steps for this game (starred first) and a profile (`PROFILES.golden` in the script, or the project's own).
3. Apply ONE switch at a time when choosing a look: screenshot before/after at the same camera, the user picks (A/B).
4. Blender-side steps (bevel 2.5 cm, AO bake to the ground, real-size props) go in the map's own build scripts,
   never as manual edits.

Source: YorusDevs pipeline video #17 (YouTube `fE1D4aqGnn4`). Not yet run in a place.
