---
title: Hair and face from Roblox Studio (Tabby plugin → OBJ)
date: 2026-11-24
tags: [technique, roblox-studio, hair, face, obj, blender, r6]
---

# Hair and face from Roblox Studio (Tabby plugin → OBJ)

The user's way of getting a character's hair and face: no modelling. Pick a ready-made one in Roblox Studio with the **Tabby** plugin, export it as an OBJ, then fit it onto the R6 in Blender. First used on 2026-11-24 for the ninja outfit (see the "Third build" section of [3D cloth pieces](r6-3d-cloth-pieces-blender-mcp.md)). The Studio steps are the user's own words; the Blender steps were measured on that build.

> No Studio MCP, nothing in the catalog that looks like the reference, or a result that reads as a helmet / doll face (the knight build, 2026-12-11)? Use the [Anime head generator](anime-head-generator.md) instead: it models the hair and paints the face on the R6 head.

## 1. Get it in Studio (the user does this)

1. In Roblox Studio, open the **Tabby** plugin (installed from the Creator Store; not checked here what else it offers).
2. Search for the character (e.g. "Naruto").
3. Pick the one that fits best: **face and hair**, **just the hair**, or **just the face**. Selecting it spawns it in the place.
4. Open **Explorer** and **Properties**, right-click the spawned item → **Save/Export → Export Selection** as an object. This gives `name.obj` + `name.mtl` + `Handle1_diff.png` (the texture).
5. Send Claude the `.obj` (with the `.mtl` and `.png` next to it in Downloads).

## 2. Find out what the export contains

A "hair" export can be a whole head accessory. Sample the texture at each face's UV and group the faces by colour:

| Group | How to spot it | On the 2026-11-24 export |
|---|---|---|
| Face mesh | skin-coloured faces in the face area of the texture; head-sized bounding box (~1.2 studs) | 646 faces, 1.174 × 1.174 × 1.196: **replaces the R6 head** |
| Hair | hair colour | 1090 faces |
| Headband plate | grey metal | 232 faces, carried the village symbol |
| Ties / outline | very dark | 956 faces |

If there is a face mesh, hide the R6 head (don't delete it). If it's hair only, keep the R6 head and fit the hair with the "floating hair" checks in [Painted atlas](r6-painted-atlas-blender-mcp.md) section 5 and the snug pass in [3D cloth pieces](r6-3d-cloth-pieces-blender-mcp.md).

## 3. Fit it onto the R6 (Blender)

1. Import the OBJ and apply its import rotation into the mesh. It is in **stud units** at its **position in the place** (around x −19, y −14.8 here), so no scaling is needed.
2. **Find the front from a feature** (headband plate, face). This export faced **+Y**; the rig faces −Y, so turn it 180° about Z.
3. Move the face mesh's bounding-box centre to the R6 head centre (0, 0, 2.5 in rig space), or seat hair-only exports as in the notes above.
4. Parent it to the armature and add a `Head` vertex group at weight 1 plus an Armature modifier.
5. Material: texture → Emission 1.0 for the flat look. Turn **Backface Culling on**, because Studio hair has an inverted-hull outline shell.
6. **Collar check:** the face's mouth was at about z 2.1. A turtleneck above that hides it; lower the collar top to about 2.07.
7. Check from the front, the side and **below** for gaps.

## 4. Change symbols that belong to the original character

The user's characters get their own emblem. For a symbol painted on a tilted part of the texture (like the headband plate):
- Fit a straight-line (affine) map from UV to 3D on that part's front faces (error under 0.007 studs here).
- Draw the new emblem in 3D-facing coordinates (right and up as seen from the front), so it comes out upright.
- Remove the old symbol with a diffusion fill (mask grown 4 px, 400 passes of 3×3 averaging), not a flat colour, so the metal's shine gradient survives.

## 5. Claude does the Studio step (the user's rule, 2026-11-24: "the whole point was for you to do it")

Don't ask the user for the export. Claude runs it in Studio through the Roblox Studio MCP plus one computer-use right-click. First run: Izuku, which took about 5 minutes.
1. **Search the avatar catalog** (Tabby's source) from `execute_luau`: `AvatarEditorService:SearchCatalog(p)` with `p = CatalogSearchParams.new(); p.SearchKeyword = "deku hair"`. Run several keywords for the hair and the face ("deku face").
2. **Load the candidates:** `game:GetObjects("rbxassetid://<id>")`. Anchor each Handle in a row and `screen_capture` them from the front, then pick by eye. Record each Handle position and attachment offset (`HairAttachment`, `FaceCenterAttachment`).
   - `AssetService:CreateEditableMeshAsync` is refused for other people's assets, so the mesh can't be read by script.
3. **Export:** `Selection:Set({item})`, bring the `Place1 - Roblox Studio` window forward, then right-click the item in Explorer → **Save / Export → Export as Obj**. Type the full path into the file-name box.
   - Don't call `open_application` on Studio: it starts a second Studio.
4. **Clean up:** remove what was spawned from the place.

**Placing by attachments, not by eye:**
- Translate each part so its attachment point lands on the rig's: the face centre goes to the head centre (0, 0, 2.5); the hair's `HairAttachment` goes to the head top (0, 0, 3.1).
- Studio X becomes Blender X and Studio Y becomes Blender Z.
- **Find each part's front separately** from the area-weighted normal of the faces whose UVs fall in the eye region:
  - the Deku hair already faced −Y;
  - the face head faced +Y and needed 180°.
- Two guesses from renders were wrong, so measure instead.
- Parent with an **identity** parent inverse, like the cloth pieces. Using the armature's inverse made everything about 100× too big.

Izuku files are in `Downloads/r6-izuku/`:
- `hairface/{hair,face}/`: the OBJ, MTL and texture.
- `add_hair_face.py`: it also lowers the collar to 2.08 so the smile shows.
- Catalog ids: hair 90121989998490 and face 102979879993477.

**Second run: Luffy (2026-11-24): hair, face and a hat. It took about 6 min in Studio.** Files: `Downloads/r6-luffy/hairface/{hair,face,hat}/`, script `add_head.py`.
- Catalog ids: hair 82389494998411, face 18691494287 (a whole head, wide grin), straw hat 16442031662.
  - Search words that found them: "luffy hair", "straw hat", "luffy face".
  - Some search hits are hair and hat in one piece, or a full head with a hat. Separate pieces fit better.
- **Picking:** lay the candidates out in three rows (hair, hat, face), 3.6 studs apart, and capture from −Z looking +Z. On screen, +X is to the **left**, so the first item is on the right. Billboard labels don't show in `screen_capture`, so work out each item from its x position.
- **Export clicks:**
  - `Selection:Set` on the item's Handle.
  - Studio was minimised. Bring it forward with a taskbar click; that needs a "File Explorer" grant (click tier).
  - Right-click the Handle in Explorer. Save / Export sits about 300 px below the click and Export as Obj about 335 px below (full-res coordinates).
  - Type the full path and press Enter.
- **Attachment seating:** attachment Positions are relative to the handle.
  - Blender point = (sx + ax, −(sz + az), sy + ay).
  - `HatAttachment` goes to the head top (0, 0, 3.1), like `HairAttachment`.
- **Front check without eyes:**
  - The face: the area-weighted normal of the dark and white texels faced +Y, so turn it 180°.
  - The hair: the side whose lowest band of verts hangs lower is the back (+Y), so the hair already faces −Y.
  - The hat is round, so no turn.
- **A black hat in Blender is an outline shell, not a bad texture.** Anime catalog items carry an inverted-hull outline on a black UV island. Roblox culls backfaces, so in-game you only see it as an outline at the silhouette edge; Blender draws both sides, so it hides the hat.
  - How it was found: a constant red emission rendered red, while the texture rendered black even with an explicit UV node.
  - Fix: `use_backface_culling = True` on every exported item's material.
- **Hair under a hat:** clamp every hair vert from just under the brim (z 2.66) to the crown's inner radius. Use the hat's own bbox centre: the crown was off the head axis by (+0.05, −0.045).
  - Clamping from the brim (2.84) up was not enough: cards that start under the brim cross the band diagonally.
  - Measured crown radius: 0.68 up to z 3.2, then narrowing to 0.19 at 3.7.

Script: `Downloads/r6-ninja-outfit\hairface\add_hair_face.py` (fit and rig). The emblem swap and the collar fix were run as one-off scripts in that folder (`lower_collar.py`, then `refit_extras.py` after the reshape).

Related: [3D cloth pieces](r6-3d-cloth-pieces-blender-mcp.md) · [Painted atlas + hair from Studio](r6-painted-atlas-blender-mcp.md) · [Anime hair](anime-hair.md) · [Full pipeline checklist](full-pipeline-checklist.md)
