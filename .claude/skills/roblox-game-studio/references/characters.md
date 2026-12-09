# Personnages style anime (avatars blocky R6/R15)

Les références montrent des avatars Roblox blocky avec cheveux en mèches 3D, visage dessiné,
torse/bras texturés (tatouages, manches), ceinture, pantalon large, chaussures. Crée des personnages
**originaux** dans ce style (pas de copie de personnages existants).

## Composition d'un personnage (NPC, boss, starter character)

| Élément | Comment | Outil |
|---|---|---|
| Corps | rig R6 standard (`Players:CreateHumanoidModelFromDescription` ou rig R6 de Studio) | Studio / Luau |
| Peau | `BodyColors` | Luau |
| Torse/bras | **Classic Shirt** (template officiel 585x559) peint : tatouages, plis, manches | Pillow |
| Jambes | **Classic Pants** (même template) : pantalon large, ceinture, plis | Pillow |
| Visage | Decal sur `Head` (yeux anime, sourcils, sourire en coin, marques) | Pillow |
| Cheveux | Accessory : MeshPart cheveux en mèches + `Attachment` `HairAttachment` | Blender |
| Extras | ceinture/écharpe/sabre = Accessories (MeshParts attachés au Torso/hanche) | Blender |

## Cheveux en mèches (Blender, kit)

Base = `blob` sur le crâne (scale ~1.05x la tête de 2x1x1 studs : rayons ~(1.05, .6, .55)),
puis 15-30 `spikes` larges (`radius .25-.4`, `length .6-1.2`) filtrés `where=lambda c,n: n.z > -.2 and n.y > -.6`
(dessus et arrière, pas le visage), `tilt .35` pour l'aspect ébouriffé, couleur unie saturée (rose, vert, blanc,
noir) avec `painted(top, bottom plus foncé, ao=.7)` : l'AO entre les mèches donne le relief toon.
Export FBX < 3k tris, origine au centre de la tête. Dans Studio : Accessory > Handle (le MeshPart)
+ `HairAttachment` aligné sur celui de la tête.

## Vêtements classiques (Pillow)

Télécharge/rappelle le template officiel Shirt/Pants (Creator Docs > "Classic clothing") pour les zones
exactes (torse avant/arrière/côtés/haut/bas, bras G/D). Peins avec Pillow : couleur de base, ombres en
dégradé vers le bas, lignes de tatouage noires épaisses (polygones), bandes de manches, ceinture
(rectangle + boucle), plis (lignes sombres semi-transparentes). Garde 585x559, PNG avec transparence
hors zones. Upload comme Shirt/Pants (coûte des Robux pour publier au catalogue, mais gratuit en usage
interne via `Shirt.ShirtTemplate` d'une image uploadée en Decal — vérifier les règles actuelles).

## Visage

Decal 512x512 transparent : yeux en amande (contour noir épais, iris coloré, reflet blanc), sourcils
inclinés, bouche en coin/dents, éventuellement marques sous les yeux. Appliquer sur `Head.face`.

## Garde-fou IP

Les silhouettes, couleurs et "vibe" sont libres ; les noms, symboles signature exacts et designs
reconnaissables à l'identique ne le sont pas. Varie au moins 2-3 éléments distinctifs (couleurs, tatouages, coupe).
