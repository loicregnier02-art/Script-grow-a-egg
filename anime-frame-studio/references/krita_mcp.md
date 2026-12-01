# Krita via MCP

Configuration cible (pack fourni par l'utilisateur, `mcp.json`) : **deux serveurs**.

| Serveur | Lancement | Role dans ce skill |
|---|---|---|
| `kritapilot` (KritaPilot 1.0, 98 outils, pont 127.0.0.1:5679) | `kritapilot` (stdio) | **principal** : documents, calques, traits, timeline, snapshots, `batch` |
| `krita` (krita-mcp, pont 9797/9798) | `python3 .../krita-mcp/mcp_server.py` | secours : `run_python` dans Krita, `get_image`, `draw` |
| `krita_hand/hand.py` (optionnel) | script Python | vrais pinceaux sur Krita 5.2 via evenements X (`xdotool`) — **Linux/X11 uniquement** |

Etat teste par l'utilisateur (Krita 5.2.2, Linux) — a re-verifier a chaque session :

| Capacite | Outil | Etat |
|---|---|---|
| Document | `document_new(width, height, name, background)` | OK |
| Calques | `create_layer(name, type)`, `update_layer(layer, name, visible, opacity)`, `list_layers` | OK |
| Presets reels | `list_brush_presets(filter)` | OK (144 : `Pencil-2`, `Ink-3 Gpen`, `Sumi-e`…) |
| **Trait au vrai preset** | `brush_stroke(points [[x,y,p]], preset, size, color, layer)` | **ECHEC en 5.2** (`paintAbility`) ; OK a partir de **Krita 5.3** |
| **Trait encre a pression** | `ink_stroke(strokes=[{points [[x,y,p]], width, color, taper_start, taper_end}], layer)` | OK (rendu par le plugin, net ; **≥ 3 points par trait**) |
| Formes pleines | `set_selection(kind="polygon", points)` + `fill_selection(color, layer)` | OK |
| Voir le canevas | `canvas_snapshot(max_size, layer, frame, grid, x,y,width,height)` | OK |
| Timeline | `animation_set(fps, start, end, frame)`, `keyframe(frame, kind="blank", layer)`, `list_keyframes` | OK |
| Sequences | `import_frames(paths, first_frame, step)` (cree un calque anime) | OK |
| Revue | `animation_contact_sheet(start, end, step)`, `export_animation_frames(folder)` | OK |
| Video | `render_video(path)` (ffmpeg de Krita) | a verifier |
| Pelure d'oignon | `krita_action(name="toggle_onion_skin", layer)` | present, non verifie visuellement |
| Lot | `batch(operations=[...] ou operations_file="dossier/ops.json")` (200 ops max) | OK |
| Python dans Krita | `krita.run_python(code)` | OK (pas d'API de peinture en 5.2) |
| Pression souris | — | non disponible (la pression vient des donnees envoyees) |

**Dossier de travail KritaPilot** : KritaPilot ne lit/ecrit QUE dans son workspace
(`~/KritaMCP` par defaut, `KRITAPILOT_WORKSPACE`, chemin exact via `krita_status`).
Tout fichier a importer ou a lancer en `batch` doit y etre.

## 1. Audit de debut de session (obligatoire)

1. `krita_status` → version de Krita, workspace, documents ouverts. Si des appels
   echouent juste apres le demarrage : `dismiss_recovery_dialog`.
2. Choisir le **mode de trait** :
   - Krita ≥ 5.3 → `brush` (vrais presets : texture crayon, encre G-pen) ;
   - Krita 5.2 → `ink` (`ink_stroke`, net, pression respectee) ; option Linux :
     `hand.py` pour quelques cles au vrai pinceau.
3. Test de trait reel dans un document 800x400 : 3 `ink_stroke` (droite, courbe,
   pression 0.1→1→0.1) + 1 `brush_stroke` avec `Pencil-2` → `canvas_snapshot` →
   **Read** : traits presents ? effilement visible ? Si `brush_stroke` echoue, le noter
   et rester en mode `ink`.
4. Ecrire le resultat dans `PROJECT/capabilities.md` (table ci-dessus, colonne « Etat »
   mise a jour avec ce qui a ete vu).

## 2. Rejouer un plan entier : le paquet KritaPilot

```bash
python scripts/krita_bridge.py kritapilot cuts/C-01 ~/KritaMCP/afs_C-01 --mode ink
#   --mode brush   si Krita >= 5.3
#   --keys-only    pour ne rejouer que les cles (validation rapide)
#   --abs-root ~/KritaMCP   si les chemins relatifs au workspace sont refuses
```
Le paquet contient `frames/` (final, genga), `cels/` (couleur, ombres), `ops/*.json` et
`MANIFEST.md` qui donne l'ordre exact :

1. `batch(operations_file="afs_C-01/ops/00_setup.json")` : document, 24 i/s, plage,
   calques `REF_FINAL` (cache), `COULEUR` (cache), `GENGA_KAGE` (ombres bleu/vert),
   calques de traits `GENGA_CRAYON`, `GENGA_ROUGE`, `ENCRE`.
2. Un `batch` par dessin (`10_<image>_<cel>.json`) : aller a l'image de premiere
   exposition → `keyframe blank` sur chaque calque de traits → traits (pression
   incluse) → formes pleines → `canvas_snapshot` de controle. Les images tenues
   n'ont pas de nouvelle cle : Krita tient le dessin jusqu'a la cle suivante, comme
   sur la feuille d'exposition.
3. `batch(operations_file="afs_C-01/ops/90_finish.json")` : `.kra`, export des images,
   planche contact, video.

Apres chaque `batch` : lire le resultat (premier echec = operation fautive), **Read**
le snapshot et le comparer a `cels/<CEL>_genga.png`. Si `import_frames` n'a pas
active le calque attendu, corriger avec `list_layers` / `update_layer`.

## 3. Retouches a la main dans Krita

Apres le rejeu, corriger ce que la construction rend mal (mains, plis, meches,
expression) directement avec `ink_stroke` (ou `brush_stroke` en 5.3) sur le calque
et a l'image concernes (`animation_set(frame=...)`), avec `canvas_snapshot(grid=50,
x, y, width, height)` pour lire les coordonnees exactes. Toujours : snapshot avant /
apres. Gommer : `brush_stroke(..., eraser=true)` (5.3) ou `set_selection` +
`fill_selection` sans couleur.

## 4. Verifier l'animation dans Krita

- `krita_action(name="toggle_onion_skin", layer="GENGA_CRAYON")` puis
  `canvas_snapshot(frame=N)` sur quelques images.
- `animation_contact_sheet(start=0, end=N, step=2)` → Read : rythme, stabilite.
- `export_animation_frames(folder="afs_C-01/export_krita")` puis, cote Python,
  `review.py`/`qc.py` sur ces images si besoin.

## 5. Interdits

- Inventer un nom d'outil ou de preset (toujours `list_brush_presets`).
- Utiliser `generate_image` / `edit_image` / `create_artwork` (modeles generatifs) pour
  produire les dessins du personnage : ce skill DESSINE. Ces outils ne servent, au
  mieux, qu'a des references, et seulement si l'utilisateur le demande.
- Dessiner le personnage avec `draw_shapes` (formes geometriques).
- Dire « peint au pinceau Krita » si c'etait `ink_stroke` ou un import PNG : preciser.
