# Anime Edit Director — Claude Code

## Installation

Le skill est un dossier contenant `SKILL.md`.

Dans un dépôt/projet Claude Code, place le dossier `anime-edit-director` ici :

`.claude/skills/anime-edit-director/SKILL.md`

Arborescence attendue :

```text
ton-projet/
└── .claude/
    └── skills/
        └── anime-edit-director/
            └── SKILL.md
```

Ensuite, ouvre Claude Code dans ce projet et appelle :

```text
/anime-edit-director
```

Selon la version et l'interface Claude Code utilisée, les skills personnalisés et les fichiers locaux doivent être présents dans l'environnement de projet auquel la session a accès. Un fichier ZIP téléchargé sur iPhone ne s'installe pas automatiquement dans Claude Code : il faut l'ajouter au dépôt/espace de travail où Claude Code travaille.

## Important : fonctionnement depuis iPhone uniquement

- Claude Code sur iPhone peut être utilisé via les surfaces mobiles/cloud prises en charge par Anthropic.
- Un skill est une consigne spécialisée : il ne donne pas à Claude le contrôle d'une application iOS.
- Alight Motion peut recevoir des médias et des éléments préparés, mais ce skill ne prétend pas piloter son interface ni générer un package natif importable.
- Si l'environnement Claude Code ne possède pas FFmpeg, Python ou un outil de traitement d'image, il devra signaler la limite au lieu de prétendre avoir rendu un montage.
- Le résultat le plus automatisable est un ensemble d'assets, une timeline, des overlays et éventuellement un MP4 si les outils nécessaires sont disponibles.

## Pourquoi Alight Motion ?

L'app iPhone propose les calques, keyframes, masques, liens parent/enfant, caméras, motion blur et export vidéo. Les fonctions exactes disponibles peuvent dépendre de la version et de l'abonnement.
