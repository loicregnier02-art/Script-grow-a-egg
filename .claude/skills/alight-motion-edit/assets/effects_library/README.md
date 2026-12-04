# Bibliothèque d'effets appris

`python3 scripts/inspect_am_xml.py projet_exporté.xml --learn` enregistre ici un fichier
`<id_effet>.xml` par effet trouvé dans un projet exporté par Alight Motion (de préférence la
version non animée de l'effet). Ils servent à reproduire la syntaxe EXACTE de la version d'AM de
l'utilisateur pour les effets que `am_core.py` ne connaît pas encore (glow, halftone, inner glow...).

Utilisation dans un plan : `"learned_fx": ["glow"]` sur un calque → le bloc `<effect>` est copié
tel quel dans le calque (après les effets générés). Modifie les valeurs du fichier si besoin.
Si le bloc contient des `<kf t=...>`, les temps sont relatifs à la durée du calque d'origine :
préfère des effets non animés.

Ne garde ici que la syntaxe (ids + paramètres) : n'y mets pas le contenu créatif d'un preset
partagé par quelqu'un d'autre.
