# Format XML d'un projet Alight Motion

Relevé sur des exports réels d'**Alight Motion 5.0.273 (Android, `ffver="106"`)** avec
`inspect_am_xml.py`, recoupé avec des notes communautaires (OpenMotion `AM_XML_NOTES.md`,
convertisseur `psd-to-am-xml` dont la sortie s'importe dans AM 5.0.273). « vérifié » = vu dans des
exports ; « supposé » = logique mais pas confirmé.

## Racine
```xml
<?xml version='1.0' encoding='UTF-8' ?>
<scene title="Nom" width="1080" height="1920" exportWidth="1080" exportHeight="1920"
       precompose="dynamicResolution" bgcolor="#ff000000" totalTime="15000" fps="30"
       modifiedTime="0" amver="1028425" ffver="106" am="com.alightcreative.motion/5.0.273.1028425"
       amplatform="android" retime="freeze" retimeAdaptFPS="false">
  ... calques du BAS vers le HAUT ...
  <bookmark t="4062" />          <!-- repères timeline, en millisecondes (vérifié) -->
</scene>
```
`totalTime`, `startTime`, `endTime` en **millisecondes**. Couleurs `#AARRGGBB`.
Les exports contiennent aussi des `<media uri=... type=... />` en tête : facultatifs à l'import
(le convertisseur PSD n'en met pas et ça s'importe).

## Calques (vérifié)
- `<shape>` : formes ET médias. `s=".rect"` (aussi `.roundrect`, `.circle`), `fillType="color|media|gradient|none"`.
  - image : `fillType="media" fillImage="file:///storage/emulated/0/Download/<dossier>/img.png"` (import confirmé)
  - vidéo : `fillType="media" fillVideo="..."` (attribut vu dans les exports avec des `content://` ; `file://` supposé)
  - taille : `<property name="size" type="vec2" value="demiLargeur,demiHauteur" />` (**demi**-dimensions)
  - couleur : `<fillColor value="#ffffffff" />`
  - autres attributs vus : `label`, `hidden="true"`, `blending="screen"`, `parent="<id>"`, `speed`, `outTime`, `tag`
- `<text size="62" font="googlefonts?name=Montserrat&amp;weight=800" wrapWidth="918" align="center">`
  + `<fillColor>` + `<content>texte</content>`
- `<audio src="..." startTime endTime inTime outTime>` avec `<gain>` animable
- `<embedScene>` : groupe/précomposition contenant une `<scene>` complète
- `<nullobj type="perspective">` : objet nul / caméra

## Transformations et keyframes (vérifié)
```xml
<transform>
  <location value="540.000000,960.000000,0.000000" />     <!-- centre en px, Y vers le bas -->
  <scale>
    <kf t="0.000000" v="1.000000,1.000000" />
    <kf t="0.300000" v="1.250000,1.250000" e="cubicBezier 0.16 1.0 0.3 1.0" />
  </scale>
  <rotation value="0.000000" />   <!-- degrés -->
  <opacity value="1.000000" />    <!-- 0..1 -->
  <pivot .../>
</transform>
```
- `t` = **fraction de la durée du calque** (0 = début du calque, 1 = fin), pas des secondes.
- L'easing `e` s'applique au segment qui **arrive** sur cette keyframe. Pas de `e` = linéaire.
- Easings vus : `cubicBezier x1 y1 x2 y2` (y peut dépasser [0,1] → overshoot), `elastic …`,
  `reverse elastic …` (paramètres non documentés : le générateur n'utilise que cubicBezier).
- Les keyframes ne sont pas forcément triées dans les exports.

## Effets (vérifié)
```xml
<effect id="com.alightcreative.effects.dblur" locallyApplied="false">
  <property name="angle" type="float" value="90.000000" />
  <property name="strength" type="float">
    <kf t="0.000000" v="0.200000" />
    <kf t="0.500000" v="0.000000" e="cubicBezier 0.0 0.75 0.15 1.0" />
  </property>
</effect>
```
Types de propriétés : `float`, `int`, `bool`, `vec2`, `vec3`, `color`, `quat`.
Effets relevés (id court → paramètres) :

| id | paramètres |
|---|---|
| `tile` | scale, phase, mirror, vertoffs, angle |
| `motionblur4` (aussi 2, 3) | tune, usePos, useScale, useAngle (`locallyApplied="true"`) |
| `oscillate3` | direction, angle, freq, mag, type, phase |
| `swing2` | freq, a1, a2, phase, type |
| `shake2` | mag, freq, evolution, seed, angle, slack, zshake |
| `exposure` | exposure, gamma, offset |
| `dblur` | angle, strength |
| `zoomblur3` | strength, adaptive |
| `gaussianblur` | strength |
| `lensblur2` | strength, radius |
| `spinblur2` | angle |
| `rgbsep` | strength, angle, centerChannel, mode |
| `randomdisplace` | mag, evolution, seed, scatter |
| `turbulentdisplace` | position, intensity, evolution, direction, scale, stretch, seed, screenSpace, octaves, offs |
| `wavewarp2` | a1d, m1, m2, phase, a2d, damping, dampingSpace, dampingOrigin, screenSpace |
| `circularripple2` | centerPoint, frequency, strength, phase, radius, feather |
| `stretch2` | scale, angle, contentOnly |
| `satvib` | saturation, vib |
| `brightcont2` | brightness, contrast |
| `hueshift` | hue |
| `vignette` | feather, roundness, scale, strength, tint, overlaycolor, punchout |
| `lift` | fill (0 = calque d'ajustement) |
| `wipe2` | start, end, angle, feather |
| `fade` | inTime, outTime |
| `blink2` | freq |
| `mirror` | type, blendMode, alpha, offset |
| `transform` | scale, angle, maskToLayer, alpha, fill, sample |
| `displacemap3`, `displacemaprad`, `fractalwarp4`, `swirl3/4`, `spin`, `glowscan`, `lumakey3`, `sharpen`, `colorbalance` | voir `inspect_am_xml.py` |
| `com.alightcreative.gradientoverlay2`, `com.alightcreative.fourcolorgradient`, `com.alightcreative.replacecolor` | (préfixe sans `.effects`) |

Glow, inner glow, halftone, invert, noise, stripes existent aussi (vus dans d'autres notes) mais
leurs paramètres n'ont pas été relevés : utilise `inspect_am_xml.py --learn` sur un export de
l'utilisateur qui les contient, puis `learned_fx`.

## Motifs utilisés par les monteurs (vus dans les exports)
- Média : `tile` (miroir) en premier → oscillate/swing → couleur → `motionblur4` en dernier.
- Calque d'ajustement : forme `fillType="color"` plein écran + `lift` (fill 0) en premier, puis les effets.
- Animations en boucle sans keyframes : `oscillate3` (va-et-vient), `swing2` (balancement de rotation).
