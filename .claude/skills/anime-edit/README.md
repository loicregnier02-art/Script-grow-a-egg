# Anime Edit Director — pack Claude Code

Ce pack contient deux skills slash séparés :

- `/anime-style` : analyse une vidéo de référence et enregistre une bible de style.
- `/anime-edit` : utilise cette bible et les images du personnage pour fabriquer l'edit le plus complet possible avec les outils réellement disponibles.

## Installation

Copie le dossier `.claude` à la racine du projet Claude Code. L'arborescence doit être :

```text
ton-projet/
└── .claude/
    └── skills/
        ├── anime-style/
        │   └── SKILL.md
        └── anime-edit/
            └── SKILL.md
```

Puis ouvre le projet dans Claude Code. Utilise `/anime-style` avec la vidéo de référence, puis `/anime-edit` avec les images du personnage et éventuellement ta musique.

Si tu joins une vidéo de référence directement à `/anime-edit`, le skill prévoit de l'analyser lui-même si aucune bible de style n'existe.

## Important : limites iPhone

Ces skills automatisent les tâches possibles dans l'environnement Claude Code, mais ne transforment pas Claude en application de montage iOS et ne donnent pas accès à After Effects desktop. Ils ne peuvent pas garantir un MP4 complet si l'environnement ne possède pas un moteur de rendu vidéo, ni créer un projet natif Alight Motion sans format/API officiellement disponible.

Le skill doit inspecter les outils disponibles, réaliser réellement ce qui est possible et signaler ce qui ne l'est pas. Il ne doit jamais prétendre avoir créé un fichier ou contrôlé une app sans l'avoir fait.

Pour un rendu vidéo complet, l'environnement doit disposer d'outils de traitement vidéo (par exemple FFmpeg) ou d'un moteur vidéo compatible. Les fonctions de segmentation fine du personnage nécessitent également un outil d'image adapté ; sinon le skill utilise une animation de caméra/parallaxe sur l'image entière et le signale.

N'ajoute pas de musique commerciale non fournie ou non autorisée. Fournis une piste que tu as le droit d'utiliser si tu veux qu'elle soit intégrée.


## Ajout v2 : découpage du personnage et Alight Motion

Le skill `/anime-edit` demande maintenant explicitement de tenter le détourage de chaque partie visible du corps en PNG transparents indépendants, de préparer l'ordre des calques et les pivots, puis de fournir les paramètres/keyframes pour Alight Motion sur iPhone.

**Limite importante :** ce pack ne peut pas garantir le pilotage automatique de l'application Alight Motion iOS. Sans une intégration iOS réellement connectée et testée, Claude prépare les PNG, le manifeste, la timeline et les instructions d'import, mais ne doit pas prétendre avoir créé le projet ou posé les keyframes dans l'application.
