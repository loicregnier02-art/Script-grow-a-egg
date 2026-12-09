# Scripting Luau — architecture minimale et sûre

## Principes (lus avant d'écrire du code)

1. **Serveur autoritaire** : le client envoie une intention (`Net.fire("UseSkill", "Dash")`), le serveur
   vérifie (cooldown, distance, stamina, possession) et applique. Jamais de dégâts/argent/position décidés par le client.
2. **Effets visuels côté client** : le serveur fait `Net.fireAll("FX", "Ultimate", cf, {chars})`, chaque
   client joue `VFX.play`. Le serveur ne crée ni particules ni tweens.
3. **Data-driven** : les contenus sont des tables dans `Shared/Config/*.luau`. Les systèmes lisent les tables.
4. **Moins de fichiers** : `Main.server.luau` + `Main.client.luau` + un module par système réel.
5. `--!strict` en tête des modules, types simples, pas de classes OOP sauf besoin réel (plusieurs instances avec état).
6. Pas de `wait()`/`spawn()`/`delay()` dépréciés : `task.wait/spawn/delay`. Pas de boucles `while true` par objet :
   un seul `Heartbeat`/boucle qui itère sur une table.
7. Nettoyage : déconnecter les connexions liées à un personnage (`Humanoid.Died`, `CharacterRemoving`).

## Kit fourni (`luau/`, copier dans `src/Shared` et `src/Server`)

- `Net` : `Net.on(name, handler, perSecond)` (rate-limit + pcall), `Net.handle` (RemoteFunction),
  `Net.fireClient/fireAll/declare`, client `Net.fire/invoke/listen`.
- `Kit` : `Kit.sound`, `Kit.play(animator, name, {Hit = fn})`, `Kit.hitbox(attacker, cf, size)`, `Kit.knockback`.
  Lit `Shared/Config/Assets.luau`.
- `VFX` (client) : `VFX.play(recipe, cf, ...)`, `burst`, `spawn`, `particles`, `impactFrame`, `shake`, `flash`, `speedLines`, `hitStop`.
- `Data` (serveur) : sauvegarde avec verrou de session, retries, autosave, BindToClose.

## Modèle : système de capacités (combat battlegrounds)

`Shared/Config/Abilities.luau` :
```lua
return {
  HeavyPunch = { anim = "HeavyPunch", cooldown = 2, damage = 18, range = Vector3.new(5, 5, 6),
                 knockback = 45, stun = 0.6, fx = "Punch", sfx = "punch" },
  Ultimate   = { anim = "UltimateBeam", cooldown = 25, damage = 40, range = Vector3.new(12, 10, 40),
                 knockback = 90, stun = 1.5, fx = "Ultimate", sfx = "beam_fire", needsMeter = 100 },
}
```
`Server/Combat.luau` (un seul pour toutes les capacités) :
```lua
Net.on("UseSkill", function(plr, id)
  local a = Abilities[id]; local char = plr.Character; local hum = char and char:FindFirstChildOfClass("Humanoid")
  if not a or not hum or hum.Health <= 0 or onCooldown(plr, id, a.cooldown) or isStunned(char) then return end
  local root = char.HumanoidRootPart
  Kit.play(hum.Animator, a.anim, { Hit = function()
    local cf = root.CFrame * CFrame.new(0, 0, -a.range.Z / 2)
    for _, victim in Kit.hitbox(char, cf, a.range) do
      victim:TakeDamage(a.damage); stun(victim.Parent, a.stun)
      Kit.knockback(victim.Parent.HumanoidRootPart, root.CFrame.LookVector, a.knockback)
    end
    Net.fireAll("FX", a.fx, cf, { char })
  end })
end, 4)
```
L'animation jouée sur le serveur se réplique ; le marqueur `Hit` synchronise dégâts + FX avec la pose d'impact.
Côté client : `Net.listen("FX", VFX.play)` + son local. Pour la réactivité, le client peut jouer l'anim
en prédiction et le serveur valide (seulement si la latence gêne).

Grab/throw (vidéo de référence) : au marqueur `Grab`, le serveur crée une `Weld` entre la victime
(`HumanoidRootPart`) et l'attaquant avec un offset, `victimHum.PlatformStand = true`, joue l'anim
victime en parallèle (même durée, même départ), au marqueur `Throw` détruit la weld puis `Kit.knockback`.

## Modèle : œufs / pets / montures (simulateur)

- `Config/Eggs.luau` : `{ Basic = { price = 100, currency = "coins", pool = { {id="Crab", w=60}, {id="Whale", w=30}, {id="Croc", w=10} } } }`
- Tirage pondéré **serveur** : `Random.new()` + somme des poids ; résultat ajouté à `Data.get(plr).inventory`.
- Le client reçoit le résultat et joue la cinématique d'éclosion (secousse de l'œuf, fissures, flash, `hatch_fanfare`).
- Montures : `Config/Mounts.luau` (`speed`, `jump`, `seatOffset`, `model`, `idleAnim`, `runAnim`).
  Monture = Model cloné, `PrimaryPart` racine, siège `Seat`/Weld sur le joueur, déplacement par
  `AlignPosition`/`AlignOrientation` ou `Humanoid` dédié (le plus simple : Humanoid + `HipHeight` adapté,
  le joueur assis pilote via `Humanoid:Move`). Anims de monture jouées via `AnimationController.Animator`.
- Produits Robux : `MarketplaceService.ProcessReceipt` unique, idempotent (stocker `PurchaseId` traité dans Data).

## UI

ScreenGuis construits en code (fonctions `make(class, props, children)`) ou dans Studio si l'utilisateur préfère.
Style références : gros boutons arrondis (`UICorner`), `UIStroke` épais sombre, dégradés `UIGradient`,
police `FredokaOne`/`LuckiestGuy`, tweens `Back/Out` à l'ouverture, son `ui_pop`.

## Vérification

`selene src` et `stylua --check src` si installés ; sinon relecture ciblée. Points à vérifier : chaque
RemoteEvent est validé côté serveur ; pas de fuite de connexions ; pas de `FindFirstChild` en chaîne non vérifié.
