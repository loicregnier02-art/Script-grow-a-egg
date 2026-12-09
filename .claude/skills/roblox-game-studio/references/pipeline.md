# Pipeline : projet, sync, import, upload, publication

## Structure Rojo (standard, ne pas réinventer)

```
default.project.json
src/
  Server/            -> ServerScriptService.Server   (Main.server.luau + modules : Data, Combat, Eggs...)
  Client/            -> StarterPlayer.StarterPlayerScripts.Client (Main.client.luau + UI, Input, FXListener)
  Shared/            -> ReplicatedStorage.Shared   (Net, Kit, VFX, Config/*)
assets/              -> fichiers sources NON synchronisés : .blend, .fbx, .png, .ogg, anims/*.json + .rbxmx
```
`default.project.json` :
```json
{ "name": "Game", "tree": { "$className": "DataModel",
  "ReplicatedStorage": { "Shared": { "$path": "src/Shared" } },
  "ServerScriptService": { "Server": { "$path": "src/Server" } },
  "StarterPlayer": { "StarterPlayerScripts": { "Client": { "$path": "src/Client" } } } } }
```
Nommage Rojo : `X.server.luau` = Script, `X.client.luau` = LocalScript, `X.luau` = ModuleScript,
dossier avec `init.luau` = ModuleScript dont les enfants sont les autres fichiers.
**Un seul Script serveur et un seul LocalScript** (`Main`) qui `require` les modules : moins de fichiers,
ordre d'init maîtrisé.

L'utilisateur lance `rojo serve` + plugin Rojo dans Studio (ou `rojo build -o Game.rbxlx` pour un fichier
place à ouvrir). Lint : `selene src` (config `selene.toml` : `std = "roblox"`), format : `stylua src`.

## Assets : où vont les IDs

Tous les IDs dans **un seul** module `src/Shared/Config/Assets.luau` :
```lua
return {
  Sounds = { punch = { id = "rbxassetid://0", volume = 0.8 } },
  Anims  = { HeavyPunch = "rbxassetid://0" },
  Images = { speedlines = "rbxassetid://0" },
  Meshes = { vfx_crown = "rbxassetid://0" },
}
```
Mets `rbxassetid://0` + un commentaire `-- TODO upload assets/sfx/punch.ogg` tant que l'ID n'existe pas.

## Import dans Studio (étapes à donner à l'utilisateur)

- **Modèle / monture (FBX)** : Avatar/Home > Import 3D > choisir le `.fbx` > vérifier la taille en studs
  dans l'aperçu (1 unité Blender = 1 stud ; ajuster l'échelle du fichier si besoin) > Import.
  Puis appliquer la texture : `SurfaceAppearance.ColorMap` (ou `MeshPart.TextureID`) = image uploadée
  `*_color.png`. Si l'FBX a une armature : il arrive en Model avec `AnimationController`/Bones.
- **Mesh VFX** : même import, puis `MeshPart` : Material Neon ou ForceField, `DoubleSided = true`,
  CanCollide/CanQuery/CanTouch/CastShadow off, placer dans `ReplicatedStorage.Assets.VFX`.
- **Animation `.rbxmx`** : clic droit sur un rig dans Workspace > Insert from File > le `.rbxmx`
  (la KeyframeSequence) ; clic droit dessus > *Save to Roblox / Publish to Roblox* > copier l'ID
  dans `Config/Assets`. Test rapide sans publier (Studio seulement) :
  `game:GetService("KeyframeSequenceProvider"):RegisterKeyframeSequence(ks)` renvoie un id temporaire.
- **Images / sons** : Creator Hub > Development Items, ou Studio Asset Manager > Bulk Import.

## Upload automatique (Open Cloud, optionnel)

Si l'utilisateur fournit une clé API Open Cloud (permission `asset:write`) + son userId/groupId :
`POST https://apis.roblox.com/assets/v1/assets` (multipart : `request` JSON
`{"assetType":"Audio"|"Decal"|"Model","displayName":..,"creationContext":{"creator":{"userId":..}}}` + `fileContent`),
puis interroger l'opération renvoyée jusqu'à `done`, et écrire l'`assetId` dans `Config/Assets.luau`.
Ne jamais écrire la clé dans le repo ; variable d'environnement seulement. Les sons/images passent la modération avant d'être utilisables.

## Roblox Studio MCP (si Claude tourne sur le PC de l'utilisateur)

Le serveur MCP officiel Roblox Studio (dépôt GitHub `Roblox/studio-rust-mcp-server`, ou l'assistant MCP intégré
aux versions récentes de Studio) expose des outils pour exécuter du Luau dans Studio et insérer des modèles.
Avec lui : construire la map / les templates VFX directement, lire la sortie console, lancer un play-test.
Sans lui : tout passe par Rojo + étapes manuelles courtes.

## Publication

File > Publish to Roblox ; Game Settings : avatar R6 si combat style battlegrounds (`Avatar > Avatar Type R6`),
activer `Studio Access to API Services` pour tester les DataStores dans Studio ; icône + miniatures
(rendus Blender ou captures). Vérifier Security : `HttpService` off sauf besoin.
