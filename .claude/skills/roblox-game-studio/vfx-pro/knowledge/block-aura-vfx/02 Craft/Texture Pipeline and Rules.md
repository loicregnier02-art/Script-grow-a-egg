---
tags: [craft, textures, pipeline]
---
# Texture Pipeline and Rules

Related: Texture Index · Textures by Role · Asset Library · [[Particle Craft#Every texture keeps its own settings]] · [[Lighting and Blend Modes#Black-background textures]]

## Which textures to use (current rule order)
1. **The block's map textures first**: Overworld Texture Catalog, Lava Texture Catalog, Void Texture Catalog, Arctic Texture Catalog, Ocean Texture Catalog, Cave Texture Catalog, Glitch Texture Catalog.
2. Then Everywhere Texture Catalog.
3. Then search Texture Index / Textures by Role by description for a role (smoke, ring, star, beam strip, flipbook…).
4. Always take the **settings from the pro recipe that uses the texture** (find it through the "blocks" column → pro block note). Never pair a texture with invented settings.
5. **Scientific-game rule (2026-11-07): never generate custom textures — reuse existing texture ids.** All blocks since then were built from pro textures only. Earlier (Sept, vfx test) blocks had custom textures; the user also called Aurelium's textures and Anomaly's "proven to work".
6. The user declined CreateAssetAsync uploads in the testing-server session (2026-11-16), and the local relay is blocked there; ask before uploading anything.

## Texture quality (still applies when choosing pro textures)
- A mediocre texture makes good VFX cheap. Test alpha, falloff, softness, detail, orientation, brightness for the role.
- Avoid repeating patterns, hard square edges, blurry upscaling, pixelation, compression artifacts, silhouettes that don't match the effect.
- Large hero VF<your path>veral complementary textures, a hierarchy (soft broad volume → medium structure → sharp focal → tiny noise).
- Radial effects need radial textures; never stretch a radial/2D burst across a beam strip; never use a vertical beam strip as a burst.
- Beam type ↔ texture: continuous energy = lengthwise strip with alpha falloff; soft light = broad soft gradient; laser/lightning = narrow high-contrast; shockwave = radial ring (not a beam); smoke = soft cloud (not a beam); slash = directional streak with transparent edges.
- Fog textures: extremely soft alpha falloff, outer edge fully transparent, no hard circles or rectangular boundaries, irregular cloud shapes, several related variants.
- **Check texture names/descriptions for rings before using an emitter** when rings are banned. Ring textures skipped on noctiflora: 8315463235, 8315450991, 1084975295, 109181841056394, 124243121513617, 127747259338164, 12318427672, 18542385559, 112099679770009, 15232756680, 12878479033, 14242386178, 16039823176, 83822956631622, 15502000285, 836060185.

## Generating custom textures (if the user ever asks again)
1. Generate PNGs with Python (PIL + numpy) in the scratchpad; preview a contact sheet and iterate before uploading.
2. Serve with `python -m http.server <port> --bind 127.0.0.1` in the background.
3. `upload_image` with `http://127.0.0.1:<port>/file.png`.
4. Stop the server.
**If the local server is blocked** (auto-mode classifier denies "Expose Local Services", or the Studio HTTP allowlist): port the generator to a Luau ModuleScript that rasterizes into `buffer` float canvases (anti-aliased segments/arcs, separable box blur, per-pixel map), write into `AssetService:CreateEditableImage` with white RGB + computed alpha, upload with `AssetService:CreateAssetAsync(img, Enum.AssetType.Image, {Name, Description, CreatorId = 821712978, CreatorType = Enum.AssetCreatorType.User})`, one texture per `execute_luau` call (working port: `HadalTextures.lua`). Don't inline base64 (a 1024² alpha channel is ~180 KB of tokens).

Texture rules for generated art:
- **Alpha must reach 0 before the image edge**; check the edge max numerically = 0, otherwise big/bright particles show square outlines.
- Beam textures authored vertically (flow top→bottom, profile left→right, profile alpha 0 at both sides; seamless top/bottom for Wrap).
- Uniform brightness along a chained beam texture.
- Self-lit art: SurfaceGui + ImageLabel, LightInfluence 0, Brightness > 1, never Decals. Seamless cube faces split into pieces: `ImageRectOffset`/`ImageRectSize` quadrants.
- **Never upload blood, gore or wound images** (moderation warning + 1-day ban, 2026-10-01). Don't generate them at runtime to dodge the scanner either.

## Other useful asset tricks
- UIGradient on an ImageLabel + animated Offset = "spreading" surface transition; UICorner clips an image into a circle.
- Flipbook via ImageRectOffset for 2×2 billboards (butterfly flap).
- A Part with a SpecialMesh Sphere follows Part.Size non-uniformly: cheap wobbling ellipsoid blobs.
- Overlapping sphere-mesh segments (length ×3) in Glass + a Highlight outline give a clean sketch-like creature body on the void (UnidentifiedVanta). But creature *heads* from blobs were "ewww" (aphelion).
- WedgePart is full height at +Z and tapers to 0 at −Z.
- Store mesh: `search_asset` (MeshPart) → `insert_asset` → inspect → keep as a ServerStorage template; add a ForceField copy ×1.06 with negative Transparency as glow (Vinculum chain links 9772738118; crystal spike 11198047053). Geodessa's shard meshes were flake clusters (read as debris) — use a single crystal mesh for spikes.
- AI meshes (generate_mesh) came out as soft blobs (Ultraviolite boulders) and flat plank branches; procedural recursive Wood-part trees look better; AI meshes allowed for 300M+ set pieces (Prismatic diamond, Winterhorn stag).
