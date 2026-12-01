# PORTO FIAMMA — L'Écho Doré

Un jeu d'action-aventure en **monde ouvert** dans un style de « roleplay » urbain, avec une histoire bizarre façon manga.
Il se joue directement dans le navigateur, sans rien installer.

> Porto Fiamma, 2026. Jonas « JoJo » Jourdain hérite d'un secret : les éclats d'une météorite tombée en 1996
> réveillent chez certaines personnes un **Écho**, un double combattant. Le sien s'appelle **「GOLDEN HOUR」**.
> Un homme, Dorian Valcourt, veut tous les éclats pour forger la Couronne du Crépuscule…

Histoire, personnages et lieux **originaux**, en hommage au genre des aventures « bizarres » des mangas : poses dramatiques,
symboles ゴゴゴ, onomatopées, combats d'Échos aux pouvoirs uniques.

## Lancer le jeu

Le jeu utilise des modules JavaScript : il faut l'ouvrir via un petit serveur local (un double-clic sur `index.html` ne suffit pas).

- **Windows** : double-clique sur `lancer-jeu.bat` (il faut [Python](https://www.python.org/downloads/)), puis ouvre http://localhost:8000
- **Mac / Linux** : `./lancer-jeu.sh` puis ouvre http://localhost:8000
- Ou avec Node.js : `npx serve .`

Navigateur conseillé : Chrome, Edge ou Firefox récents. Une carte graphique dédiée est recommandée en qualité « Élevée » ou « Ultra ».
Sur une machine modeste, choisis « Basse » ou « Moyenne » dans **Options**.

## Contenu

- **Mode histoire** : 11 chapitres (prologue + 10), 6 combats de boss contre des utilisateurs d'Échos, des poursuites en voiture,
  de l'infiltration, des QTE, des scènes cinématiques et environ 300 répliques. Compte 45 à 60 minutes pour une première partie.
- **Choix et conséquences** : une vingtaine de décisions (dont certaines minutées). Les ennemis épargnés reviennent t'aider,
  ceux que tu trahis te tendent des embuscades, tes alliés se souviennent de ce que tu as fait, et la presse en parle.
  Ta réputation (Honneur / Infamie, célébrité) change la façon dont les passants te traitent.
- **7 fins** différentes selon tes choix, tes alliés et ta réputation.
- **Monde ouvert** : centre-ville et sa tour de 150 m, quartiers commerçants et résidentiels, docks avec grues et cargo,
  plage avec grande roue, phare, périphérie, forêts, montagne et villa, autoroute, stations-service, parcs, intérieurs visitables.
- **PNJ** : piétons qui marchent sur les trottoirs, traversent, discutent, s'assoient sur les bancs, filment tes poses, fuient
  les violences, appellent la police, se défendent ou se vengent ; leur comportement dépend du quartier, de l'heure, de la météo et de ta réputation.
  Tu peux leur parler (saluer, demander des nouvelles, donner de l'argent, intimider).
- **Événements aléatoires** : vols à l'arraché, bagarres de rue, artistes de rue, Échos sauvages.
- **Véhicules** : 10 modèles (citadine, berline, sportive, muscle car, utilitaire, camion, taxi, police, moto…), physique de conduite
  (adhérence, dérapage au frein à main, masse), collisions, carrosserie qui se déforme, incendies et explosions, vol de voiture.
- **Circulation** sur voies, feux tricolores, distance de sécurité, klaxons ; **police** avec niveaux de recherche (étoiles),
  témoins, poursuites en voiture et renforts.
- **Cycle jour/nuit**, **météo dynamique** (soleil, nuages, pluie, orage, brouillard), éclairage public, phares, fenêtres allumées la nuit.
- **Graphismes** : rendu PBR, ombres douces, reflets d'environnement, mer animée, bloom HDR, aberration chromatique, étalonnage
  « manga » (menace, Heure Dorée, arrêt du temps), contours encrés des personnages, végétation qui bouge au vent.
- **Son** 100 % synthétisé : effets spatialisés, moteurs, ambiances de ville, de mer et de pluie, musique adaptative.
- Sauvegarde automatique au début de chaque chapitre.

## Sur téléphone et tablette

Le jeu détecte l'écran tactile : joystick à gauche, glisser le doigt pour la caméra, boutons d'action à droite (frapper, lourd, saut, Écho, Heure Dorée, pose, sprint…), bouton E pour interagir et bouton voiture quand un véhicule est proche. Joue en mode paysage ; la vitesse de la caméra se règle dans Options (« Sensibilité tactile »). La partie se sauvegarde automatiquement toutes les 45 s hors mission et au début de chaque chapitre ; la qualité graphique est réglée sur « Basse » par défaut.

## Commandes

| Touche | Action |
|---|---|
| Z Q S D (AZERTY) / W A S D | Se déplacer, conduire |
| Souris / molette | Caméra / zoom |
| Maj | Sprinter |
| Espace | Sauter (super saut avec l'Écho) / frein à main |
| C | S'accroupir (discrétion) |
| Clic gauche | Coups / **barrage** de l'Écho (maintenu) / frappe de l'Écho depuis la voiture |
| Clic droit | Uppercut / frappe lourde de l'Écho |
| R | Invoquer / renvoyer l'Écho |
| G | L'Heure Dorée : le temps ralentit, pas toi |
| B | Rembobinage : retour 4 secondes en arrière |
| V | Prendre la pose |
| E | Interagir, parler, entrer |
| F | Monter / descendre / voler un véhicule |
| H / A | Klaxon / sirène (voiture de police) |
| M / Échap | Carte (clic = point GPS) / pause |
| 1-4 | Choix de dialogue |

## Technique

- **Three.js** (WebGL2, licence MIT), fourni dans `vendor/` : le jeu fonctionne hors ligne (seules les polices viennent de Google Fonts).
- Tout le contenu est **procédural** : ville, textures (façades, routes, eau…), personnages articulés et animés, véhicules, sons et musique.
- Code organisé par systèmes : `src/world` (ville, relief, végétation, intérieurs, collisions), `src/actors` (joueur, Écho, PNJ, boss, combat, caméra),
  `src/vehicles` (physique, circulation), `src/systems` (police, réputation, événements), `src/story` (moteur de mission et chapitres),
  `src/ui`, `src/audio`, `src/gfx`.

### Limites connues

C'est un jeu web réalisé entièrement en code, sans modèles 3D ni animations capturées : les personnages et véhicules sont stylisés,
pas photoréalistes comme dans un jeu AAA produit par des centaines de personnes. Les intérieurs sont des pièces séparées (on y entre par un fondu).
