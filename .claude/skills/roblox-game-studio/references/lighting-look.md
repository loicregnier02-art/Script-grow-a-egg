# Lumière et look RELL Seas (obligatoire pour toute scène, cinématique ou capture)

## Le refus `eveil_v7`, en chiffres

L'utilisateur a refusé `eveil_v7` : « doit encore plus ressembler à RELL Seas ». Les modèles, les VFX d'encre
et le son étaient corrects. Ce qui tuait l'image, c'était la **lumière**. Mesures faites avec `ref_compare.py look` :

| | Pixels teintés | Teinte dominante | Écart des valeurs (p95-p5) | Images signalées |
|---|---|---|---|---|
| `eveil_v7` | **98 %** | bleu-violet 61 % | **46** | 19/20 (TINT_WASH + FLAT) |
| 45 images de vidéos RELL | 61 % | 55 % | 72 | 9/45 (écrans noirs, logos, menus) |

Diagnostic : Ambient violet, Atmosphere dense et colorée, ColorCorrection teintée en permanence. Résultat :
tout l'écran est teint de la même couleur, les blancs et les noirs disparaissent, et les personnages se
fondent dans le décor.

## Ce qu'est le look RELL (miniatures, films, showcases)

1. **La couleur est dans les objets, pas dans l'air.** Les matériaux sont saturés et peints : bleu ciel, sable,
   bois chaud, tissus rouges, or. L'ambiance reste **neutre** (Ambient et OutdoorAmbient gris). Il n'y a pas de
   brume colorée dense.
2. **Une vraie lumière principale**, qui projette des ombres nettes : soleil haut le jour, soleil rasant en
   fin de journée, torches et lampes chaudes la nuit et en intérieur.
3. **Du contraste.** Chaque image a des noirs vrais (cheveux, ombres, manteaux), des blancs (ciel, reflets,
   galons) et un accent de couleur. Sans ces trois éléments, l'image fait « délavé ».
4. **La nuit n'est pas violette** : la lune donne une lumière froide, et des taches de lumière chaude
   (lanternes, feux) font contraste.
5. **Le drame est un MOMENT.** Désaturation, contraste fort, image d'impact noir et blanc et flash sombre ne
   durent que le temps d'un beat (0.3-2 s). Ensuite, on revient au look normal. Jamais une teinte sur toute la
   scène.
6. **Les visages sont toujours éclairés** dans les plans de cinématique : lumière principale chaude de 3/4 face,
   et liseré froid derrière pour détacher la silhouette du fond.

## Outil Roblox : `luau/Look.luau`

```lua
local Look = require(ReplicatedStorage.Shared.Look)
Look.apply("hall")              -- day | golden | night | hall | storm (Future, ambiance neutre, brume légère)
local unrig = Look.rig(hero)    -- lumières de cinéma : principale chaude 3/4 face + liseré froid (+ fill optionnel)
Look.moment("shadow", 0.6)      -- au marqueur Gather : désature + contraste (PAS de teinte violette)
Look.release(0.8)               -- après le beat
Look.audit()                    -- liste TINT_WASH / FOG / DULL / TOO_DARK / STACK dans le Lighting actuel
```

| Preset | Usage | Points clés |
|---|---|---|
| `day` | île, port, mer de jour | ClockTime 13.5, Brightness 3, Atmosphere .28 bleu ciel, Saturation +.15 |
| `golden` | fin de journée, scène émotion | ClockTime 17.3, soleil chaud (ColorShift_Top orange), Glare .5 |
| `night` | port ou ville de nuit | lune froide, Brightness 1.3, **lampes chaudes PointLight dans la map** |
| `hall` | salle du trône, intérieur | soleil chaud par les fenêtres + SunRays, torches chaudes, brume .22 neutre |
| `storm` | tempête en mer | gris-bleu NEUTRE, brume .4, les éclairs font le drame |

`Look.apply` supprime les autres Atmosphere, ColorCorrection, Bloom et SunRays laissés par les essais
précédents (des CC empilées donnent un écran teint). Il garde `VFXCC` (VFX.grade) et les objets `Look_*`.

Les recettes VFX d'ombre (`VFX.RECIPES.ShadowGather`) désaturent et ajoutent du contraste, sans teinte violette
(corrigé au round 7). L'encre noire avec un liseré froid se lit très bien sur un décor bien éclairé. Sur un
décor violet, elle disparaît.

## Contrôle obligatoire (2 portes)

1. **Dans Studio** (MCP ou console), après chaque changement de lumière, lance `Look.audit()`. Il doit afficher
   `audit OK`.
2. **Sur la capture vidéo** (ou sur des images extraites), lance :
   ```
   python3 scripts/tools/ref_compare.py look capture.mp4 -o look.png
   ```

   | Drapeau | Signifie |
   |---|---|
   | `TINT_WASH(teinte)` | toute l'image est teinte d'une seule couleur |
   | `FLAT` | brouillard, pas d'écart de valeurs |
   | `TOO_DARK` | trop sombre |
   | `BLOWN` | blancs brûlés |
   | `DULL` | sans couleur et sans contraste |

   Verdict : **OK si au plus 25 % des images sont signalées**. Les médianes sont imprimées à côté de la base
   RELL. Une image d'impact noir et blanc ou un écran titre peut être signalé, c'est normal s'ils sont brefs.
   Si le verdict est `NOT RELL`, **corrige la lumière, pas les VFX**.

## Cadrage (rappel, voir `cinematics.md`)

- Les gestes clés se filment de 3/4 face, en légère contre-plongée.
- Plan par-dessus l'épaule : l'épaule au premier plan occupe **au plus 25 % du cadre**, et le visage du sujet
  en face est éclairé et net. Dans `eveil_v7`, le bras flou du héros occupait un tiers de l'image pendant la
  révélation du chevalier : c'est raté.
- Le fond est plus sombre OU plus clair que le personnage, jamais de même valeur et de même teinte.

## Rendus Blender (aperçus, maquettes VFX)

Mêmes règles. Fond neutre (`preview()` : gris #2b2b2b), soleil clair, pas de monde coloré. Pour une maquette de
scène, prends un ciel ou un décor de couleur complémentaire à celle du personnage, puis passe
`ref_compare.py look` sur le PNG.
