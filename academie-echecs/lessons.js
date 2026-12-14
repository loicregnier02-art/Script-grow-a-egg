/* Académie d'échecs 2000 — contenu des 30 leçons.
   Chaque leçon : t (titre), w (semaine), s (résumé), sec ([titre, html]), key (à retenir),
   dg (positions : f = FEN, l = coups en notation algébrique, c = légende),
   dr (exercices contre le moteur), ex (puzzles : th thèmes, lo/hi fourchette Elo, n nombre). */
window.LESSONS = [
/* ---------------- SEMAINE 1 : LES MATS ---------------- */
{t:"Les mats de base", w:1,
s:"Mater avec Dame, Tour et deux Tours sans réfléchir : la technique qui transforme un avantage en victoire.",
sec:[
["Pourquoi commencer par là",
`<p>Un joueur de 2000 ne laisse jamais filer une position gagnée. Les trois mats élémentaires doivent devenir des automatismes : tu dois pouvoir les exécuter en moins de 30 secondes à la pendule, sans pat.</p>`],
["Dame + Roi contre Roi : la boîte qui rétrécit",
`<p>La dame enferme le roi adverse dans un rectangle. À chaque coup, tu <b>rétrécis la boîte</b> en jouant la dame <b>à un saut de cavalier</b> du roi adverse : elle lui retire un maximum de cases sans jamais être à côté de lui sans protection.</p>
<ul><li>Pousse le roi adverse vers un bord avec la dame seule.</li>
<li>Quand il est sur le bord, <b>arrête de bouger la dame</b> : amène ton roi en face (opposition) ou à un saut de cavalier.</li>
<li>Le mat se donne sur la rangée du bord, roi contre roi en face, ou dame collée au roi protégée par ton roi.</li>
<li><b>Piège du pat :</b> roi adverse dans le coin, dame à un saut de cavalier, et ce n'est pas un échec → pat. Avant chaque coup de dame, vérifie qu'il reste au moins une case au roi adverse.</li></ul>`],
["Tour + Roi contre Roi : l'opposition",
`<p>La tour seule ne peut pas mater : il faut l'aide du roi. La méthode :</p>
<ul><li>La tour coupe le roi adverse sur une rangée ou une colonne.</li>
<li>Ton roi s'approche jusqu'à se placer <b>face</b> au roi adverse (opposition, une case entre eux).</li>
<li>À ce moment, l'échec de la tour sur la rangée du roi adverse le repousse d'une rangée. Répète jusqu'au bord.</li>
<li>Si le roi adverse refuse l'opposition, fais un <b>coup d'attente</b> de tour le long de sa ligne (en restant loin du roi adverse) pour le forcer à se remettre en face.</li></ul>`],
["Les deux tours : l'escalier",
`<p>Deux tours matent seules en roulant : une tour coupe une rangée, l'autre donne échec sur la rangée suivante, puis elles alternent. Si le roi adverse s'approche d'une tour, <b>éloigne-la à l'autre bout de l'échiquier</b> sur la même rangée et reprends l'escalier.</p>`]
],
key:["Dame : rétrécis la boîte à un saut de cavalier, puis amène ton roi","Tour : coupe, opposition, échec","Toujours vérifier le pat avant de jouer"],
dg:[
{f:"3k4/8/3K4/8/8/8/8/7Q w - - 0 1", l:"Qh8#", c:"Mat final Dame : le roi blanc prend les cases de la 7e rangée."},
{f:"3k4/8/3K4/8/8/8/8/7R w - - 0 1", l:"Rh8#", c:"Mat final Tour : les rois sont face à face, la tour frappe la rangée du bord."},
{f:"6k1/8/8/8/8/8/R7/1R5K w - - 0 1", l:"Rb7 Kf8 Ra8#", c:"L'escalier : une tour coupe la 7e rangée, l'autre mate sur la 8e."}
],
dr:["KQ","KR","2R"],
ex:{th:["mateIn1"],lo:400,hi:1050,n:12}},

{t:"Le mat du couloir", w:1,
s:"Le roi roqué derrière ses trois pions est mat par une tour ou une dame sur la dernière rangée. Le motif le plus fréquent sous 1800.",
sec:[
["Le motif",
`<p>Le roi roque, ses pions f, g, h restent sur leur case de départ et il n'a <b>aucune case de fuite</b>. Une tour ou une dame qui arrive sur la 8e rangée (ou la 1re) donne mat.</p>`],
["Comment l'exploiter",
`<ul><li><b>Compte les défenseurs</b> de la dernière rangée. S'il n'y en a qu'un, tu peux souvent le dévier (sacrifice sur la case de mat, ou attaque d'une autre pièce qu'il doit protéger).</li>
<li><b>Doubler</b> tours ou dame + tour sur une colonne ouverte fait tomber une défense unique.</li>
<li>Les coups « gratuits » adverses sur la dernière rangée sont souvent des <b>surcharges</b> : une tour qui défend à la fois la 8e rangée et une pièce ne peut pas tout faire.</li></ul>`],
["Comment s'en protéger",
`<p>Donne un <b>luft</b> (h3/h6 ou g3/g6) au bon moment, quand tu n'as rien de plus urgent. Un roi avec une case de fuite fait disparaître toute une famille de tactiques. Avant chaque échange de tours, demande-toi : « ma dernière rangée reste-t-elle protégée ? »</p>`]
],
key:["Pas de case de fuite = danger permanent","Compte les défenseurs de la dernière rangée","Un luft au calme vaut mieux qu'un mat"],
dg:[
{f:"6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1", l:"Rd8#", c:"Le mat du couloir dans sa forme pure."}
],
ex:{th:["backRankMate"],lo:450,hi:1650,n:15}},

{t:"Le mat à l'étouffée", w:1,
s:"Le cavalier mate un roi encerclé par ses propres pièces. Avec le legs de Philidor : sacrifice de dame, puis mat.",
sec:[
["Le motif",
`<p>Le roi est entouré de ses propres pièces : il ne peut pas bouger. Un cavalier, qu'on ne peut pas intercepter, donne échec et mat. C'est classiquement Nf7# contre un roi en h8 avec une tour en g8 et des pions en g7, h7.</p>`],
["Le legs de Philidor",
`<p>La séquence typique : <b>échec de cavalier, échec double, sacrifice de dame sur g8, mat du cavalier</b>. Le sacrifice de dame force une pièce adverse à boucher la dernière case libre du roi. Repère-le quand la dame vise g8 (diagonale a2-g8) et qu'un cavalier peut atteindre f7.</p>`],
["Les indices",
`<ul><li>Roi dans le coin, entouré de ses pièces.</li><li>Diagonale a2-g8 (ou a7-g1) ouverte vers le roi.</li><li>Un cavalier à deux coups de f7 / h6.</li></ul>`]
],
key:["Roi encerclé par ses propres pièces → cherche le cavalier","Le sacrifice de dame sert à boucher la dernière case","Échec double = le roi doit bouger"],
dg:[
{f:"6rk/6pp/8/6N1/8/8/8/6K1 w - - 0 1", l:"Nf7#", c:"Mat à l'étouffée en un coup."},
{f:"r6k/6pp/8/4N3/2Q5/8/5PPP/6K1 w - - 0 1", l:"Nf7+ Kg8 Nh6+ Kh8 Qg8+ Rxg8 Nf7#", c:"Le legs de Philidor. Si 2...Kf8, alors 3.Qf7# (la dame est protégée par le cavalier)."}
],
ex:{th:["smotheredMate"],lo:650,hi:1750,n:15}},

{t:"Mats avec cavalier et tour", w:1,
s:"Anastasia, mat arabe, mat du crochet, mat du coin : le cavalier prend les cases de fuite, la tour frappe.",
sec:[
["Le mat d'Anastasia",
`<p>Un cavalier en e7 contrôle g6 et g8, le roi noir est en h7 bloqué par son pion g7 : une tour ou une dame sur la colonne h donne mat. Souvent précédé d'un sacrifice sur h7 pour attirer le roi : <b>Qxh7+ Kxh7, Rh3#</b>.</p>`],
["Le mat arabe",
`<p>Tour en h7 protégée par un cavalier en f6, roi en h8 : mat. Le cavalier protège la tour et contrôle g8. C'est un des plus vieux mats connus. Cherche-le dès que ta tour atteint la 7e rangée avec un cavalier en f6.</p>`],
["Le mat du crochet et le mat du coin",
`<p><b>Crochet</b> : tour protégée par un cavalier, lui-même protégé par un pion, contre un roi bloqué par ses pièces. <b>Coin</b> : roi au coin, un cavalier prend la case de fuite, la tour mate sur la colonne. Retiens l'idée : <b>la tour donne l'échec, le cavalier ferme les portes</b>.</p>`]
],
key:["La tour frappe, le cavalier ferme les cases de fuite","Ne4-f6 / Ne7 contre un roi roqué = alarme","Sacrifice sur h7 pour attirer le roi sur la colonne h"],
dg:[
{f:"5r1k/4Nppp/8/7Q/8/3R4/5PPP/6K1 w - - 0 1", l:"Qxh7+ Kxh7 Rh3#", c:"Anastasia : le cavalier e7 tient g6 et g8."},
{f:"7k/1R6/5N2/8/8/8/8/6K1 w - - 0 1", l:"Rh7#", c:"Mat arabe : la tour est protégée par le cavalier, qui tient aussi g8."}
],
ex:{th:["anastasiaMate","arabianMate","hookMate","cornerMate"],lo:550,hi:1750,n:16}},

{t:"Mats avec les fous", w:1,
s:"Boden, deux fous, mat de l'Opéra, mat de Morphy : les diagonales croisées sont mortelles.",
sec:[
["Le mat de Boden",
`<p>Deux fous qui se croisent sur deux diagonales contre un roi qui a roqué du côté dame. Typique : sacrifice de dame sur c6 pour ouvrir la diagonale, puis Ba6#. Le roi noir en c8 est bloqué par sa tour en d8 et son pion/cavalier en d7.</p>`],
["Le mat de l'Opéra",
`<p>Une tour mate sur la dernière rangée, protégée par un fou qui contrôle les cases de fuite. Morphy l'a donné en 1858 à l'Opéra de Paris contre le duc de Brunswick et le comte Isouard : <b>la partie modèle du développement rapide</b>. Rejoue-la : chaque coup blanc développe une pièce ou crée une menace.</p>`],
["Le mat de Morphy et les deux fous",
`<p>Un fou qui frappe la grande diagonale contre un roi dans le coin, avec la tour qui coupe la colonne. Et deux fous côte à côte sur des diagonales parallèles balaient tout le terrain devant le roi. Les fous adorent les <b>diagonales ouvertes vers le roi</b> : si tu ouvres une diagonale par un sacrifice de pion ou de pièce, le mat peut suivre.</p>`]
],
key:["Diagonales croisées = Boden","Développe vite et ouvre les lignes (Opéra)","Un sacrifice de dame qui ouvre une diagonale est souvent la clé"],
dg:[
{f:"2kr4/pp1n1ppp/2n5/8/5B2/2Q5/4BPPP/6K1 w - - 0 1", l:"Qxc6+ bxc6 Ba6#", c:"Mat de Boden : le fou f4 tient b8 et c7, le fou a6 frappe c8."},
{f:"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", l:"e4 e5 Nf3 d6 d4 Bg4 dxe5 Bxf3 Qxf3 dxe5 Bc4 Nf6 Qb3 Qe7 Nc3 c6 Bg5 b5 Nxb5 cxb5 Bxb5+ Nbd7 O-O-O Rd8 Rxd7 Rxd7 Rd1 Qe6 Bxd7+ Nxd7 Qb8+ Nxb8 Rd8#", c:"Morphy – Brunswick & Isouard, Paris 1858 : la partie de l'Opéra."}
],
ex:{th:["bodenMate","doubleBishopMate","operaMate","morphysMate"],lo:500,hi:1750,n:16}},

{t:"Mats avec la dame", w:1,
s:"Épaulettes, queue d'aronde, Pillsbury, cochons aveugles, boîte, triangle : la dame et ses partenaires.",
sec:[
["Les mats de dame les plus fréquents",
`<ul><li><b>Épaulettes</b> : le roi est flanqué de ses deux tours (ou pièces), la dame mate de face.</li>
<li><b>Queue d'aronde / d'hirondelle</b> : la dame, protégée, se colle au roi qui est bloqué en diagonale par ses propres pièces.</li>
<li><b>Mat de Pillsbury</b> : tour sur la colonne g ou h avec un fou sur la grande diagonale.</li>
<li><b>Cochons aveugles</b> : deux tours sur la 7e rangée qui dévorent tout jusqu'au mat en h7/h8.</li>
<li><b>Boîte (kill box) et triangle</b> : dame et tour coopèrent pour enfermer le roi dans un carré de 3×3.</li>
<li><b>Vuković et balestra</b> : tour + cavalier/fou en soutien d'un pion avancé ; la dame mate de loin protégée par un fou.</li></ul>`],
["La règle pratique",
`<p>Pour chaque position d'attaque, <b>dessine la « carte » des cases du roi adverse</b> : lesquelles sont prises par ses pièces, lesquelles par les tiennes, lesquelles sont libres ? Le mat arrive quand ton coup de dame couvre toutes les cases libres. Cette habitude te fera voir des mats en 2 ou 3 coups que tu manquais.</p>`]
],
key:["Fais la carte des cases de fuite du roi","Une dame protégée collée au roi = mat si ses diagonales sont bouchées","Les tours en 7e rangée préparent le mat"],
dg:[],
ex:{th:["epauletteMate","dovetailMate","swallowstailMate","pillsburysMate","killBoxMate","triangleMate","blindSwineMate","vukovicMate","balestraMate"],lo:550,hi:1750,n:18}},

{t:"Mats en 2 et 3 : la méthode de calcul", w:1,
s:"Échecs, captures, menaces : l'ordre de recherche qui trouve les combinaisons à coup sûr.",
sec:[
["La méthode ECM (échecs, captures, menaces)",
`<p>Les joueurs forts ne « voient » pas les combinaisons par magie : ils examinent <b>systématiquement</b> les coups forcés, dans cet ordre :</p>
<ol><li><b>Échecs</b> : tous, même les plus absurdes (sacrifices de dame compris).</li>
<li><b>Captures</b> : toutes.</li>
<li><b>Menaces</b> : coups qui menacent mat ou gain de matériel.</li></ol>
<p>Un coup forcé réduit les réponses de l'adversaire, donc tu peux calculer plus loin sans te tromper.</p>`],
["Calculer proprement",
`<ul><li>Choisis 2-3 <b>coups candidats</b> avant de calculer.</li>
<li>Calcule chaque variante <b>une seule fois</b>, jusqu'à une position calme que tu peux évaluer.</li>
<li>Pour chaque coup de l'adversaire, cherche sa <b>meilleure</b> réponse, pas celle que tu espères.</li>
<li>Visualise la position finale : quelles pièces sont où ? Qui est en prise ?</li></ul>`],
["Entraînement",
`<p>Pendant les exercices de mat en 2 et 3, <b>ne touche pas les pièces</b> avant d'avoir vu le mat jusqu'au bout dans ta tête. Si tu te trompes, rejoue la solution et trouve le coup de défense que tu n'avais pas vu.</p>`]
],
key:["Échecs → captures → menaces","Calcule une seule fois, jusqu'au bout","Cherche la meilleure défense adverse, pas la pire"],
dg:[],
ex:{th:["mateIn2","mateIn3"],lo:900,hi:1850,n:18}},

/* ---------------- SEMAINE 2 : LA TACTIQUE ---------------- */
{t:"La fourchette", w:2,
s:"Une pièce attaque deux cibles à la fois. Le cavalier est le roi de la fourchette, mais toutes les pièces la font.",
sec:[
["Le principe",
`<p>Une seule pièce attaque deux cibles en même temps ; l'adversaire ne peut en sauver qu'une. Les meilleures fourchettes incluent un <b>échec</b> (le roi doit bouger) ou une <b>menace de mat</b>.</p>`],
["Repérer les cibles",
`<ul><li><b>Pièces non protégées</b> (« les pièces non défendues tombent ») et <b>roi</b>.</li>
<li><b>Cases de fourchette du cavalier</b> : quand le roi et la dame (ou deux tours) sont sur des cases de même couleur à distance de cavalier l'une de l'autre, cherche la case commune.</li>
<li><b>Fourchette de pion</b> : un simple pion qui avance entre deux pièces gagne une pièce.</li>
<li><b>Fourchette de dame</b> : échec + attaque d'une pièce non protégée à l'autre bout de l'échiquier.</li></ul>`],
["Préparer la fourchette",
`<p>Souvent, la fourchette n'est pas immédiate : il faut d'abord <b>attirer</b> une pièce sur la bonne case (sacrifice d'attraction) ou <b>éliminer</b> le défenseur de la case de fourchette.</p>`]
],
key:["Pièce non protégée + roi = cible de fourchette","Le cavalier fourche des cases de même couleur","Attire les pièces sur les cases de fourchette"],
dg:[
{f:"r3k3/8/8/3N4/8/8/8/4K3 w - - 0 1", l:"Nc7+ Kd7 Nxa8", c:"Fourchette royale : échec au roi et attaque de la tour."}
],
ex:{th:["fork"],lo:600,hi:1750,n:16}},

{t:"Le clouage", w:2,
s:"Une pièce ne peut pas bouger sans exposer une pièce plus importante derrière elle. Clouer, puis attaquer la pièce clouée.",
sec:[
["Clouage absolu et relatif",
`<p><b>Absolu</b> : la pièce clouée protège le roi, elle n'a légalement pas le droit de bouger. <b>Relatif</b> : elle protège une pièce plus importante (dame, tour) ; elle peut bouger mais tu perds gros.</p>`],
["Exploiter un clouage",
`<ul><li><b>Attaque la pièce clouée</b> avec un pion ou une pièce mineure : elle ne peut pas fuir.</li>
<li><b>Ajoute des attaquants</b> : la pièce clouée ne compte plus comme défenseur.</li>
<li>Une pièce clouée <b>ne protège plus rien</b> : vérifie quelles cases ou pièces elle était censée défendre.</li></ul>`],
["Se décrouer",
`<p>Contre un clouage, cherche : déplacer la pièce de derrière, interposer une pièce protégée, contre-attaquer la pièce qui cloue (souvent avec h6/a6 contre un fou en g5/b5), ou un coup intermédiaire avec échec.</p>`]
],
key:["Une pièce clouée ne défend plus","Attaque la pièce clouée avec un pion","Le fou en g5 contre Nf6 et Qd8 : le clouage classique"],
dg:[],
ex:{th:["pin"],lo:600,hi:1750,n:16}},

{t:"L'enfilade et les rayons X", w:2,
s:"Le clouage à l'envers : on attaque la grosse pièce, elle se pousse, et on prend celle de derrière.",
sec:[
["L'enfilade",
`<p>Une pièce à longue portée attaque une pièce de valeur ; quand elle s'écarte, la pièce située derrière elle sur la même ligne tombe. L'enfilade la plus forte commence par un <b>échec</b> : le roi doit bouger.</p>`],
["Les rayons X",
`<p>Une pièce agit <b>à travers</b> une autre. Exemples : deux tours doublées où celle de derrière protège à travers celle de devant ; une dame qui défend une case à travers une pièce adverse qui va être échangée. Avant d'échanger sur une case, compte aussi les attaquants « cachés » derrière.</p>`],
["Dans les finales",
`<p>L'enfilade est l'arme principale des finales tour + pion : un échec latéral, puis Rxa8 sur la tour qui protégeait la promotion. Garde le roi et la dame <b>hors de la même ligne</b> que les pièces adverses à longue portée.</p>`]
],
key:["Roi et dame alignés = danger d'enfilade","Compte les défenseurs en rayons X","Les échecs de tour latéraux gagnent les finales"],
dg:[
{f:"q7/8/8/3k4/8/8/8/4KB2 w - - 0 1", l:"Bg2+ Kc5 Bxa8", c:"Enfilade : le fou donne échec, le roi s'écarte, la dame en a8 tombe."}
],
ex:{th:["skewer","xRayAttack"],lo:600,hi:1800,n:16}},

{t:"Découvertes et échec double", w:2,
s:"Une pièce bouge et démasque l'attaque d'une autre. Avec échec à la découverte, la pièce qui bouge peut tout prendre.",
sec:[
["L'attaque à la découverte",
`<p>Une pièce se déplace et <b>libère la ligne</b> d'une pièce placée derrière elle. Deux attaques en un coup : celle de la pièce qui bouge, et celle qui est démasquée.</p>`],
["L'échec à la découverte",
`<p>Si la pièce démasquée donne échec, l'adversaire doit s'en occuper : <b>la pièce qui bouge est libre</b> de prendre n'importe quoi, même une dame protégée. Le « moulin » (fou + tour) répète l'échec à la découverte pour tout ramasser.</p>`],
["L'échec double",
`<p>Les deux pièces donnent échec en même temps : on ne peut ni prendre ni s'interposer, <b>le roi doit bouger</b>. C'est le coup le plus forcé des échecs ; il précède souvent le mat (voir le legs de Philidor).</p>`],
["Repérer les batteries",
`<p>Cherche les <b>alignements</b> : ta pièce à longue portée, une de tes pièces au milieu, une cible adverse au bout. Dès que tu as une telle batterie, examine tous les coups de la pièce du milieu.</p>`]
],
key:["Pièce du milieu d'une batterie = examine tous ses coups","Échec à la découverte : la pièce qui bouge peut tout prendre","Échec double : le roi doit bouger"],
dg:[],
ex:{th:["discoveredAttack","discoveredCheck","doubleCheck"],lo:700,hi:1850,n:16}},

{t:"Déviation et attraction", w:2,
s:"Forcer une pièce adverse à quitter une case (déviation) ou à venir sur une case (attraction).",
sec:[
["La déviation",
`<p>Une pièce adverse a un <b>travail</b> : défendre une case de mat, une pièce, une case de promotion. On l'attaque ou on lui offre du matériel pour qu'elle quitte son poste. Question à se poser : <b>« qui défend quoi ? »</b> Une pièce qui a deux tâches est <b>surchargée</b>.</p>`],
["L'attraction",
`<p>On sacrifie sur une case pour y <b>attirer</b> une pièce (très souvent le roi) qui y subira une fourchette, un échec double ou un mat. Exemples : Qxh7+ Kxh7 (Anastasia), Rh8+ Kxh8 suivi d'une fourchette de cavalier.</p>`],
["Méthode",
`<ol><li>Trouve la cible idéale (mat, fourchette) qui ne marche pas <b>encore</b>.</li>
<li>Identifie ce qui l'empêche : un défenseur, une pièce mal placée.</li>
<li>Cherche le coup forcé (échec, capture) qui supprime l'obstacle.</li></ol>`]
],
key:["Demande-toi : qui défend quoi ?","Une pièce avec deux tâches est surchargée","Le sacrifice d'attraction amène le roi sur la case du mat"],
dg:[],
ex:{th:["deflection","attraction"],lo:700,hi:1850,n:16}},

{t:"Éliminer le défenseur, interférence, dégagement", w:2,
s:"Trois façons de casser la coordination adverse : prendre le défenseur, couper une ligne, libérer une case.",
sec:[
["Élimination du défenseur",
`<p>Si une pièce adverse est la seule à protéger une pièce ou une case clé, <b>échange-la ou capture-la</b>, même au prix d'une qualité : la cible tombe ensuite. Exemple fréquent : Bxf6 pour retirer le cavalier qui défend h7.</p>`],
["Interférence",
`<p>On place une pièce <b>entre</b> une pièce défensive et ce qu'elle défend, pour couper la ligne. Si l'adversaire prend la pièce interposée, une autre ligne se ferme souvent. C'est un thème rare, donc souvent oublié en partie.</p>`],
["Dégagement",
`<p>Une de tes pièces <b>occupe la case ou la ligne</b> dont une autre a besoin. On la déplace avec gain de temps (échec, capture, sacrifice) pour libérer la place. Exemple : un fou qui bouche la diagonale de la dame vers h7 se sacrifie pour l'ouvrir.</p>`]
],
key:["Le défenseur unique est la cible","Couper une ligne de défense (interférence)","Libérer la case dont ta pièce a besoin (dégagement)"],
dg:[],
ex:{th:["capturingDefender","interference","clearance"],lo:800,hi:1900,n:16}},

{t:"Coups intermédiaires, pièces piégées, pièces en prise", w:2,
s:"Les détails tactiques qui coûtent le plus de points : voir les pièces en l'air et le coup qu'on oublie.",
sec:[
["Le coup intermédiaire (Zwischenzug)",
`<p>Avant de reprendre une pièce « évidemment », cherche un <b>échec ou une menace plus forte</b>. L'adversaire attend ta reprise ; un coup intermédiaire qui gagne du temps change tout le calcul. Inversement : quand tu échanges, vérifie que l'adversaire n'a pas de coup intermédiaire.</p>`],
["Les pièces piégées",
`<p>Une pièce sans case de retraite peut être attaquée et gagnée. Les classiques : le fou qui prend en a7/h7 et se fait enfermer par b6/g6, la dame qui va manger le pion b2, le cavalier au bord (« cavalier au bord, cavalier mort »). Avant de prendre un pion avec une pièce, <b>vérifie comment elle ressortira</b>.</p>`],
["Les pièces en prise",
`<p>Sous 1800, la majorité des parties se jouent sur une pièce laissée sans protection. Routine avant chaque coup : <b>« Que menace le dernier coup de l'adversaire ? Quelles pièces sont non protégées, chez moi et chez lui ? »</b></p>`]
],
key:["Avant de reprendre : y a-t-il un échec plus fort ?","Toute pièce qui prend doit pouvoir ressortir","Vérifie les pièces non protégées à chaque coup"],
dg:[],
ex:{th:["intermezzo","trappedPiece","hangingPiece"],lo:700,hi:1900,n:16}},

/* ---------------- SEMAINE 3 : OUVERTURES ET MILIEU DE JEU ---------------- */
{t:"Les principes d'ouverture et les pièges", w:3,
s:"Développement, centre, roque : et les pièges classiques à connaître pour ne jamais tomber dedans.",
sec:[
["Les cinq règles",
`<ol><li><b>Contrôle le centre</b> (e4, d4, e5, d5) avec pions et pièces.</li>
<li><b>Développe</b> cavaliers et fous avant la dame ; une pièce ne bouge pas deux fois sans raison.</li>
<li><b>Roque tôt</b> (avant le 10e coup en général).</li>
<li><b>Relie tes tours</b> et place-les sur les colonnes ouvertes ou semi-ouvertes.</li>
<li>Ne prends pas de pions « empoisonnés » au prix d'un retard de développement.</li></ol>`],
["La faiblesse f7 / f2",
`<p>Au départ, f7 n'est défendu que par le roi. Le coup du berger (Qh5 + Bc4), le Fried Liver (Ng5 + Nxf7) et le mat de Légal visent ce point. Défense contre le berger : <b>...Nc6, ...g6 puis ...Nf6</b> ; ne panique pas, la dame sortie trop tôt sera chassée avec gain de temps.</p>`],
["Le mat de Légal",
`<p>Un « clouage » du cavalier f3 par le fou g4 n'est pas absolu : le cavalier peut bouger en abandonnant la dame, si cela donne un mat. Leçon : un clouage relatif peut se rompre.</p>`]
],
key:["Centre, développement, roque","Ne sors pas la dame trop tôt","Le clouage relatif peut être rompu"],
dg:[
{f:"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", l:"e4 e5 Nf3 d6 Bc4 Bg4 Nc3 g6 Nxe5 Bxd1 Bxf7+ Ke7 Nd5#", c:"Le mat de Légal : le cavalier « cloué » abandonne la dame."},
{f:"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", l:"e4 e5 Qh5 Nc6 Bc4 g6 Qf3 Nf6", c:"Défense contre le coup du berger : ...Nc6, ...g6, ...Nf6."}
],
ex:{th:["attackingF2F7","opening"],lo:500,hi:1650,n:16}},

{t:"Ton répertoire avec les Blancs", w:3,
s:"1.e4 et la partie italienne lente : peu de théorie, des plans clairs, des positions où le meilleur joueur gagne.",
sec:[
["Pourquoi ce choix",
`<p>Pour monter vite, joue des ouvertures dont tu comprends <b>les plans</b> plutôt que des variantes apprises par cœur. 1.e4 avec l'italienne (Giuoco Pianissimo : c3, d3) donne des positions saines où tes progrès tactiques et stratégiques font la différence.</p>`],
["Les plans de l'italienne",
`<ul><li>Structure c3-d3-e4 ; le fou en b3 (après a4/a3 si besoin), le cavalier en d2-f1-g3 pour viser f5.</li>
<li>Coups utiles : h3 (empêche ...Bg4), Re1, a4 (gagne de l'espace à l'aile dame).</li>
<li>Rupture centrale <b>d3-d4</b> quand tout est développé.</li></ul>`],
["Contre les autres premiers coups noirs",
`<ul><li><b>Sicilienne 1...c5</b> : l'Alapin 2.c3 (pour construire d4 sans théorie lourde).</li>
<li><b>Française 1...e6</b> : l'avance 3.e5, puis c3, Nf3, et attaque à l'aile roi.</li>
<li><b>Caro-Kann 1...c6</b> : l'avance 3.e5 avec Nf3 et Be2.</li>
<li><b>Scandinave 1...d5</b> : 2.exd5 Qxd5 3.Nc3 et développement rapide avec gain de temps sur la dame.</li></ul>`]
],
key:["Comprends les plans, pas seulement les coups","Italienne : c3, d3, h3, Re1, puis d4","Contre la Sicilienne : 2.c3"],
dg:[
{f:"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", l:"e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d3 d6 O-O O-O Re1 a6 Bb3 Ba7 h3", c:"L'italienne lente (Giuoco Pianissimo)."},
{f:"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", l:"e4 c5 c3 Nf6 e5 Nd5 d4 cxd4 Nf3 Nc6 cxd4 d6 Bc4", c:"Contre la Sicilienne : l'Alapin."},
{f:"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", l:"e4 e6 d4 d5 e5 c5 c3 Nc6 Nf3 Qb6 a3", c:"Contre la Française : l'avance."}
],
ex:{th:["opening"],lo:900,hi:1800,n:15}},

{t:"Ton répertoire avec les Noirs", w:3,
s:"La Caro-Kann contre 1.e4 et la Slave contre 1.d4 : mêmes structures, mêmes idées, solide et facile à apprendre.",
sec:[
["Contre 1.e4 : la Caro-Kann",
`<p>1...c6 prépare ...d5 avec une structure solide. Le fou c8 sort <b>avant</b> ...e6 (en f5 ou g4), ce qui évite le défaut de la Française.</p>
<ul><li><b>Classique</b> (3.Nc3 dxe4 4.Nxe4 Bf5) : développement harmonieux, roque, ...c5 ou ...e5 plus tard.</li>
<li><b>Avance</b> (3.e5 Bf5) : ...e6, ...c5 pour attaquer la chaîne de pions à la base.</li>
<li><b>Échange</b> (3.exd5 cxd5) : ...Nc6, ...Nf6, ...Bg4 ; jeu sur l'aile dame.</li></ul>`],
["Contre 1.d4 : la Slave",
`<p>1...d5 2.c4 c6 : même logique que la Caro-Kann. Le fou c8 sort en f5, le pion e6 vient ensuite. Contre le système de Londres (Bf4), joue ...c5 et ...Nc6 pour attaquer d4.</p>`],
["Contre le reste",
`<p>Contre 1.c4 ou 1.Nf3, la même configuration (...d5, ...c6, ...Bf5/Bg4, ...e6) fonctionne. Un répertoire <b>cohérent</b> te fait gagner du temps à la pendule et de l'énergie mentale.</p>`]
],
key:["Fou c8 dehors avant ...e6","Attaque la chaîne de pions à la base (...c5)","Un seul système de structures pour toutes les ouvertures"],
dg:[
{f:"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", l:"e4 c6 d4 d5 Nc3 dxe4 Nxe4 Bf5 Ng3 Bg6 h4 h6 Nf3 Nd7 h5 Bh7 Bd3 Bxd3 Qxd3 e6", c:"Caro-Kann classique."},
{f:"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", l:"e4 c6 d4 d5 e5 Bf5 Nf3 e6 Be2 c5", c:"Caro-Kann avance : ...c5 attaque la base."},
{f:"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", l:"d4 d5 c4 c6 Nf3 Nf6 Nc3 dxc4 a4 Bf5 e3 e6 Bxc4 Bb4 O-O O-O", c:"Slave principale."},
{f:"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", l:"d4 d5 Bf4 Nf6 e3 c5 c3 Nc6 Nd2 e6 Ngf3 Bd6", c:"Contre le système de Londres."}
],
ex:{th:["opening"],lo:1000,hi:1900,n:15}},

{t:"Les structures de pions", w:3,
s:"Les pions ne reculent jamais : leur structure décide des plans pour toute la partie.",
sec:[
["Les faiblesses",
`<ul><li><b>Pion isolé</b> : aucun pion voisin pour le défendre. Il donne de l'activité au milieu de jeu (colonnes ouvertes autour), mais devient faible en finale. Bloque-le avec un cavalier sur la case devant lui.</li>
<li><b>Pions doublés</b> : moins mobiles, souvent faibles s'ils sont isolés.</li>
<li><b>Pion arriéré</b> : il ne peut plus être protégé par un pion et la case devant lui est un trou.</li>
<li><b>Trous</b> : cases que plus aucun pion ne peut contrôler ; parfaites pour un cavalier.</li></ul>`],
["Les forces",
`<ul><li><b>Pion passé</b> : aucun pion adverse ne peut l'arrêter. « Les pions passés doivent avancer. » Protégé, il vaut souvent une pièce en finale.</li>
<li><b>Majorité</b> : plus de pions sur une aile → crée un pion passé.</li>
<li><b>Chaînes de pions</b> : attaque la chaîne <b>à sa base</b> ; joue du côté où pointent tes pions.</li></ul>`],
["Les plans classiques",
`<p>Attaque de minorité (b4-b5 contre la structure du Gambit Dame), blocage du pion isolé, ouverture d'une colonne pour la tour, avance de la majorité. <b>Avant de faire un plan, décris la structure de pions</b> : elle te dit où jouer.</p>`]
],
key:["Les pions ne reculent pas : chaque avance crée des trous","Attaque une chaîne à sa base","Pion passé = il doit avancer"],
dg:[],
ex:{th:["advancedPawn"],lo:900,hi:1900,n:15}},

{t:"Pièces actives et cases fortes", w:3,
s:"Avant-postes, colonnes ouvertes, 7e rangée, bon et mauvais fou : rends chaque pièce meilleure que son homologue.",
sec:[
["La pièce la plus mal placée",
`<p>Quand tu n'as pas de tactique, <b>améliore ta pièce la plus mal placée</b>. C'est la règle de positionnel la plus utile qui existe.</p>`],
["Les règles de placement",
`<ul><li><b>Cavaliers</b> : sur un avant-poste (case protégée par un pion que l'adversaire ne peut plus attaquer avec un pion), idéalement en 5e/6e rangée.</li>
<li><b>Fous</b> : un fou bloqué derrière ses pions de même couleur est <b>mauvais</b> ; échange-le ou change ta structure. La paire de fous vaut un avantage dans les positions ouvertes.</li>
<li><b>Tours</b> : sur les colonnes ouvertes, puis en 7e rangée (« le cochon »).</li>
<li><b>Dame</b> : centralisée, pas en première ligne face aux pièces mineures.</li></ul>`],
["Échanges",
`<p>Échange <b>tes</b> mauvaises pièces contre <b>ses</b> bonnes pièces. Quand tu as plus d'espace, évite les échanges ; quand tu es à l'étroit, échange. Avec un avantage matériel, échange les pièces (pas les pions).</p>`]
],
key:["Améliore ta pièce la plus mal placée","Cavalier sur un avant-poste, tour sur la colonne ouverte puis en 7e","Échange tes mauvaises pièces contre ses bonnes"],
dg:[],
ex:{th:["pool"],lo:1200,hi:1800,n:15}},

{t:"L'attaque sur le roi", w:3,
s:"Le sacrifice grec, les attaques de pions et les roques opposés : comment ouvrir le roi adverse.",
sec:[
["Les conditions d'une attaque",
`<p>Attaque le roi quand tu as <b>plus de pièces près de lui</b> que l'adversaire n'a de défenseurs, et que ton centre est stable (sinon il contre-attaque au centre). Compte : attaquants vs défenseurs.</p>`],
["Le sacrifice grec Bxh7+",
`<p>Conditions classiques : fou en d3 visant h7, cavalier qui peut aller en g5, dame qui peut aller en h5, pas de cavalier noir en f6 (souvent chassé par e5), et les Noirs ne peuvent pas facilement prendre en g5. Après <b>Bxh7+ Kxh7 Ng5+</b>, la dame arrive en h5 avec menace de mat.</p>`],
["Roques opposés et attaques de pions",
`<ul><li>Roques de côtés différents : <b>course à l'attaque</b>. Avance tes pions vers son roi (g4-g5, h4-h5) ; chaque temps compte, une pièce sacrifiée pour ouvrir une colonne vaut souvent le coup.</li>
<li>Roques du même côté : attaque avec les <b>pièces</b> plutôt qu'avec les pions, pour ne pas affaiblir ton propre roi.</li>
<li>Un pion adverse avancé (h6, g6) donne un <b>crochet</b> : ton pion vient s'y accrocher pour ouvrir une colonne.</li></ul>`]
],
key:["Compte attaquants contre défenseurs","Bxh7+ : fou d3, cavalier g5, dame h5, pas de Nf6","Roques opposés : avance tes pions, vite"],
dg:[
{f:"rnbq1rk1/pppn1ppp/4p3/3pP3/1b1P4/2NB1N2/PPP2PPP/R1BQK2R w KQ - 0 1", l:"Bxh7+ Kxh7 Ng5+ Kg8 Qh5 Qxg5 Bxg5", c:"Le sacrifice grec : pas de cavalier en f6, le fou b4 est loin. Les Noirs doivent rendre la dame (5...Qxg5) ; sur 5...Re8, 6.Qxf7+ Kh8 7.Qh5+ Kg8 8.Qh7+ Kf8 9.Qh8+ Ke7 10.Qxg7# (vérifié par Stockfish)."}
],
ex:{th:["kingsideAttack","exposedKing","sacrifice"],lo:1000,hi:2000,n:16}},

{t:"Prophylaxie et coups calmes", w:3,
s:"Le secret des joueurs de 2000 : se demander ce que veut l'adversaire, et l'en empêcher.",
sec:[
["La question prophylactique",
`<p>Avant chaque coup, pose-toi : <b>« Que veut faire mon adversaire ? Si c'était à lui de jouer, que jouerait-il ? »</b> Souvent, le meilleur coup empêche son plan (une case de cavalier, une rupture de pion, une colonne).</p>`],
["Les coups calmes",
`<p>Un coup calme ne donne pas échec et ne prend rien, mais crée une <b>menace imparable</b> ou ferme une porte au roi. Dans les combinaisons, le coup calme est le plus difficile à voir : après tes échecs et captures, cherche aussi les coups qui retirent une case de fuite ou ajoutent un attaquant.</p>`],
["Faire un plan",
`<ol><li>Évalue : matériel, sécurité des rois, activité des pièces, structure de pions.</li>
<li>Trouve la faiblesse principale de l'adversaire (et la tienne).</li>
<li>Fixe un objectif sur 3-5 coups (amener un cavalier en d5, doubler les tours...).</li>
<li>À chaque coup, vérifie la tactique avant d'exécuter le plan.</li></ol>`]
],
key:["Que veut mon adversaire ?","Après les coups forcés, cherche le coup calme","Un plan simple vaut mieux que pas de plan"],
dg:[],
ex:{th:["quietMove","defensiveMove"],lo:1000,hi:2000,n:16}},

/* ---------------- SEMAINE 4 : FINALES ET CALCUL ---------------- */
{t:"Les finales de pions", w:4,
s:"Opposition, cases clés, règle du carré, triangulation : la base de toutes les finales.",
sec:[
["La règle du carré",
`<p>Pour savoir si un roi rattrape un pion passé, trace le carré entre le pion et sa case de promotion. Si le roi peut <b>entrer dans le carré</b> au coup suivant, il rattrape le pion. Sinon, le pion promeut.</p>`],
["L'opposition et les cases clés",
`<p>Les rois sont en <b>opposition</b> quand ils se font face avec une case entre eux ; celui qui <b>n'a pas</b> le trait a l'opposition. Pour un pion sur la 2e à la 4e rangée, les <b>cases clés</b> sont les trois cases deux rangées devant le pion : si ton roi y arrive, le pion promeut. Avec un roi en 6e rangée devant son pion (hors pion de tour), c'est gagné quel que soit le trait.</p>`],
["La triangulation et le zugzwang",
`<p>Quand tu as besoin de « passer ton tour » pour donner le trait à l'adversaire, ton roi fait un <b>triangle</b> en trois coups pendant que le roi adverse ne peut pas l'imiter. Le zugzwang (toute réponse aggrave la position) est l'arme principale des finales de pions.</p>`],
["Pions de tour",
`<p>Roi + pion de tour contre roi : nulle si le roi défenseur atteint le coin. Roi + fou + pion de tour : nulle si le fou ne contrôle pas la case de promotion (« le mauvais fou »).</p>`]
],
key:["Règle du carré","Roi en 6e devant son pion = gagné","Celui qui n'a pas le trait a l'opposition"],
dg:[
{f:"8/8/7k/8/8/1P6/8/K7 w - - 0 1", l:"b4 Kg5 b5 Kf6 b6 Ke7 b7", c:"Règle du carré : le roi noir est hors du carré, le pion promeut."},
{f:"8/8/4k3/8/8/4K3/4P3/8 w - - 0 1", l:"Ke4 Kd6 Kf5 Ke7 Ke5 Kd7 Kf6 Ke8 e4 Kf8 e5 Ke8 Ke6 Kf8 Kd7", c:"Le roi passe devant son pion, prend l'opposition et gagne les cases clés."}
],
dr:["opp","K6","sq"],
ex:{th:["pawnEndgame","zugzwang"],lo:800,hi:1900,n:16}},

{t:"Les finales de tours", w:4,
s:"Lucena pour gagner, Philidor pour annuler, tour derrière le pion passé : la moitié des finales jouées.",
sec:[
["La position de Lucena (gagner)",
`<p>Ton roi est devant ton pion en 7e rangée, le roi adverse est coupé d'une colonne. Méthode : <b>construire un pont</b>. Repousse le roi adverse avec un échec, place ta tour en 4e rangée, sors ton roi ; quand la tour adverse donne des échecs, ta tour s'interpose en 4e rangée.</p>`],
["La position de Philidor (annuler)",
`<p>Le roi défenseur est devant le pion. Place ta tour sur ta <b>3e rangée</b> (la 6e pour les Noirs) pour empêcher le roi adverse d'avancer. Dès que le pion avance sur cette rangée, ta tour va <b>tout au fond</b> et donne des échecs par derrière : le roi adverse n'a plus d'abri.</p>`],
["Les principes",
`<ul><li><b>Tour derrière le pion passé</b> (le tien ou celui de l'adversaire).</li>
<li><b>Activité avant matériel</b> : une tour active vaut souvent un pion.</li>
<li><b>Coupe le roi adverse</b> le plus loin possible.</li>
<li>Les finales de tours avec un pion d'écart sont souvent nulles : ne désespère pas en défense.</li></ul>`]
],
key:["Lucena : construis le pont en 4e rangée","Philidor : tour en 3e rangée, puis échecs par derrière","Tour derrière le pion passé, toujours active"],
dg:[
{f:"1K1k4/1P6/8/8/8/8/r7/2R5 w - - 0 1", l:"Rd1+ Ke7 Rd4 Ra1 Kc7 Rc1+ Kb6 Rb1+ Kc6 Rc1+ Kb5 Rb1+ Rb4", c:"Lucena : la tour en d4 sert de bouclier contre les échecs."},
{f:"4k3/r7/8/4PK2/8/8/8/7R b - - 0 1", l:"Ra6 Rh7 Rb6 e6 Rb1 Kf6 Rf1+", c:"Philidor : tour en 6e rangée ; quand le pion avance, échecs par derrière."}
],
dr:["luc","phil"],
ex:{th:["rookEndgame"],lo:900,hi:1950,n:16}},

{t:"Promotion et pions avancés", w:4,
s:"Pousser, soutenir, dévier le bloqueur : transformer un pion passé en dame.",
sec:[
["Pousser au bon moment",
`<p>Un pion passé avance quand il est <b>soutenu</b> ou quand l'adversaire ne peut plus l'arrêter à temps. Calcule les courses : nombre de coups jusqu'à la promotion contre nombre de coups pour l'arrêter.</p>`],
["Les combinaisons de promotion",
`<ul><li><b>Dévier le bloqueur</b> : sacrifice qui retire la pièce placée devant le pion ou qui contrôle la case de promotion.</li>
<li><b>Percée de pions</b> : trois pions contre trois, un sacrifice crée un pion passé imparable.</li>
<li><b>Sous-promotion</b> : parfois un cavalier donne échec (fourchette) ou une tour évite le pat.</li></ul>`],
["Bloquer",
`<p>Pour arrêter un pion passé, la meilleure pièce bloqueuse est le <b>cavalier</b> (il garde son activité devant le pion), et le roi en finale.</p>`]
],
key:["Compte les coups dans les courses de pions","Dévie le bloqueur","Pense à la sous-promotion"],
dg:[],
ex:{th:["promotion","advancedPawn","underPromotion"],lo:900,hi:2000,n:16}},

{t:"Finales de pièces mineures et de dames", w:4,
s:"Fous de couleurs opposées, cavalier contre fou, dame contre pions : les finales qui décident les parties serrées.",
sec:[
["Fous de même couleur et de couleurs opposées",
`<ul><li>Fous de <b>couleurs opposées</b> : très nulles en finale pure, même avec un ou deux pions de plus. Le défenseur bloque sur les cases de la couleur de son fou.</li>
<li>Fou contre fou de même couleur : place tes pions sur la couleur <b>opposée</b> à celle de ton fou.</li></ul>`],
["Cavalier contre fou",
`<p>Le fou est meilleur avec des <b>pions sur les deux ailes</b> et une position ouverte. Le cavalier est meilleur dans les positions <b>bloquées</b> et quand tous les pions sont d'un seul côté.</p>`],
["Dames",
`<p>En finale de dames, le <b>roi abrité</b> compte plus que le matériel : cherche les échecs perpétuels en défense. Le pion le plus avancé est généralement décisif.</p>`],
["Défi : les deux fous",
`<p>Deux fous + roi contre roi : les fous forment une barrière en diagonale, le roi les accompagne, on pousse le roi adverse dans un coin. Fais l'exercice contre le moteur.</p>`]
],
key:["Fous de couleurs opposées = nulle fréquente","Fou : pions sur deux ailes ; cavalier : position bloquée","Finale de dames : sécurité du roi d'abord"],
dg:[],
dr:["2B","BN"],
ex:{th:["bishopEndgame","knightEndgame","queenEndgame"],lo:900,hi:2000,n:16}},

{t:"Calcul profond", w:4,
s:"Combinaisons longues et mats en 4-5 : visualiser sans bouger les pièces.",
sec:[
["Arbre de variantes",
`<p>Les combinaisons longues se calculent comme un arbre : <b>coups candidats</b> à chaque nœud, branche la plus forcée d'abord. Plus un coup est forcé (échec, capture), moins il y a de branches.</p>`],
["Visualisation",
`<ul><li>Après chaque coup calculé, « photographie » la nouvelle position : où sont les pièces ? quelles lignes se sont ouvertes ?</li>
<li>Attention aux <b>pièces fantômes</b> : une pièce capturée dans ta variante ne défend plus rien.</li>
<li>Attention aux <b>rétro-défenses</b> : une pièce qui a bougé ne garde plus sa case d'origine.</li></ul>`],
["Entraînement",
`<p>Sur chaque exercice de ce jour, <b>écris (ou dis à voix haute) toute la variante</b> avant de jouer le premier coup. Prends jusqu'à 5 minutes par position. C'est l'exercice le plus efficace pour gagner des points Elo.</p>`]
],
key:["Calcule les coups forcés d'abord","Photographie chaque position intermédiaire","Annonce toute la variante avant de jouer"],
dg:[],
ex:{th:["veryLong","mateIn4","mateIn5"],lo:1100,hi:2100,n:15}},

{t:"La défense et les ressources", w:4,
s:"Trouver le seul coup qui sauve : les joueurs de 2000 perdent rarement des positions défendables.",
sec:[
["La mentalité du défenseur",
`<p>Quand tu es moins bien, <b>cherche les menaces adverses en premier</b>, puis les coups qui créent des contre-menaces. Une position mauvaise n'est pas perdue : rends la tâche de l'adversaire la plus difficile possible.</p>`],
["Les ressources",
`<ul><li><b>Échec perpétuel</b> et <b>pat</b> quand tu es très en retard en matériel.</li>
<li><b>Forteresse</b> : une position que l'adversaire ne peut pas percer.</li>
<li><b>Rendre du matériel</b> pour casser l'attaque.</li>
<li><b>Échanger</b> les pièces d'attaque de l'adversaire.</li></ul>`],
["Le zugzwang",
`<p>Parfois, le meilleur coup est d'attendre : un coup calme laisse l'adversaire obligé de détériorer sa position.</p>`]
],
key:["D'abord ses menaces, ensuite mes idées","Perpétuel, pat, forteresse","Rendre du matériel pour casser l'attaque"],
dg:[],
ex:{th:["defensiveMove","quietMove","zugzwang"],lo:1300,hi:2100,n:16}},

{t:"Gestion du temps et analyse de tes parties", w:4,
s:"Le processus de pensée complet d'un joueur de 2000, et comment apprendre de chaque partie.",
sec:[
["Le processus de pensée à chaque coup",
`<ol><li><b>Que menace le dernier coup adverse ?</b> (échecs, captures, menaces contre moi)</li>
<li><b>Ai-je une tactique ?</b> (échecs, captures, menaces pour moi)</li>
<li>Sinon : <b>quel est le plan ?</b> Quelle est ma pièce la plus mal placée ?</li>
<li>Choisis 2-3 candidats, calcule, choisis.</li>
<li><b>Vérification anti-gaffe</b> : après mon coup, quels échecs, captures, menaces aura l'adversaire ?</li></ol>`],
["La pendule",
`<ul><li>Joue les ouvertures connues vite, garde du temps pour les moments critiques (fin d'ouverture, positions tactiques, transition vers la finale).</li>
<li>Ne passe pas plus de 10 % de ton temps sur un seul coup, sauf s'il décide de la partie.</li>
<li>Pour progresser : <b>cadences longues</b> (15+10 minimum, idéalement 30+0). Le blitz ne fait pas progresser au même rythme.</li></ul>`],
["Analyser une partie",
`<ol><li><b>Sans moteur d'abord</b> : note où tu as hésité, ce que tu as calculé.</li>
<li>Puis avec le moteur : trouve les 3 moments où l'évaluation a basculé.</li>
<li>Pour chacun, écris <b>la leçon en une phrase</b> (« j'ai oublié de vérifier les échecs adverses »).</li>
<li>Range tes erreurs par catégorie : tu verras tes vraies faiblesses.</li></ol>`]
],
key:["Menaces adverses → mes tactiques → plan → vérification","Cadences longues pour progresser","Analyse sans moteur, puis avec"],
dg:[],
ex:{th:["pool"],lo:1500,hi:2000,n:20}},

{t:"Simulation de tournoi", w:4,
s:"Une partie complète contre Stockfish au niveau adapté, avec analyse et commentaires du coach.",
sec:[
["Le protocole",
`<ol><li>Va dans <b>Partie contre l'IA</b>, choisis un niveau qui te fait gagner environ une partie sur trois.</li>
<li>Joue comme en tournoi : pas de retour en arrière, pas d'aide.</li>
<li>À la fin, active l'analyse : regarde les coups où l'évaluation a chuté.</li>
<li>Demande au coach IA d'expliquer tes trois pires coups et la leçon à en tirer.</li></ol>`],
["Après la partie",
`<p>Note tes erreurs par catégorie (tactique ratée, pièce laissée en prise, mauvais plan, finale mal jouée). La catégorie la plus fréquente indique la leçon à revoir.</p>`]
],
key:["Joue sans aide, analyse après","Trouve les 3 moments clés","Range tes erreurs par catégorie"],
dg:[],
ex:{th:["pool"],lo:1600,hi:2100,n:10}},

{t:"Examen final", w:4,
s:"30 exercices de 1400 à 2300 : ta performance mesure ton niveau tactique actuel.",
sec:[
["Les règles",
`<p>30 positions de difficulté croissante. Pas d'indice, pas de solution, un seul essai par position. À la fin, tu obtiens une <b>performance</b> calculée à partir de la difficulté des positions résolues.</p>`],
["Ce que ça mesure",
`<p>C'est un niveau <b>tactique</b> (comme le classement des puzzles en ligne), pas un classement de partie. Le classement en partie dépend aussi de l'ouverture, des finales, de la gestion du temps et de l'expérience : continue les parties longues et l'analyse après ce mois.</p>`]
],
key:["Un seul essai par position","Performance = niveau tactique","Le classement de partie suit avec les parties jouées"],
dg:[],
exam:true,
ex:{th:["pool"],lo:1400,hi:2300,n:30}}
];

window.DRILLS = {
KQ:{t:"Dame + Roi contre Roi", f:"8/8/8/4k3/8/8/8/3QK3 w - - 0 1", goal:"mate", max:15, best:10, tip:"Rétrécis la boîte : dame à un saut de cavalier du roi noir, puis amène ton roi."},
KR:{t:"Tour + Roi contre Roi", f:"8/8/8/4k3/8/8/8/R3K3 w - - 0 1", goal:"mate", max:28, best:20, tip:"Coupe le roi avec la tour, approche ton roi, échec quand les rois sont face à face."},
"2R":{t:"L'escalier des deux tours", f:"8/8/8/3k4/8/8/8/R3K2R w - - 0 1", goal:"mate", max:9, best:6, tip:"Une tour coupe, l'autre donne échec. Éloigne une tour si le roi s'en approche."},
"2B":{t:"Les deux fous", f:"8/8/8/4k3/8/8/8/2B1KB2 w - - 0 1", goal:"mate", max:35, best:0, tip:"Les fous côte à côte font une barrière ; le roi les accompagne vers le coin."},
BN:{t:"Défi : Fou + Cavalier", f:"8/8/8/4k3/8/8/8/1N2KB2 w - - 0 1", goal:"mate", max:50, best:0, tip:"Le mat ne se donne que dans un coin de la couleur du fou. Méthode du W avec le cavalier."},
opp:{t:"Prends l'opposition", f:"8/8/4k3/8/8/4K3/4P3/8 w - - 0 1", goal:"promote", max:20, tip:"Le roi passe devant le pion. Ke4 ! prend l'opposition."},
K6:{t:"Roi en 6e rangée", f:"4k3/8/4K3/4P3/8/8/8/8 w - - 0 1", goal:"promote", max:12, tip:"Avec le roi en 6e devant son pion, c'est gagné même sans l'opposition."},
sq:{t:"La règle du carré", f:"8/8/7k/8/8/1P6/8/K7 w - - 0 1", goal:"promote", max:8, tip:"Le roi noir est hors du carré : pousse le pion."},
luc:{t:"Gagne la Lucena", f:"1K1k4/1P6/8/8/8/8/r7/2R5 w - - 0 1", goal:"promote", max:20, tip:"Rd1+ puis Rd4 : construis le pont."},
phil:{t:"Tiens la Philidor (Noirs)", f:"4k3/r7/8/4PK2/8/8/8/7R b - - 0 1", goal:"hold", max:20, tip:"Ra6 ! Garde la 6e rangée ; si le pion vient en e6, va en a1 et donne des échecs par derrière."}
};

window.THEMES = {
mateIn1:"Mat en 1",mateIn2:"Mat en 2",mateIn3:"Mat en 3",mateIn4:"Mat en 4",mateIn5:"Mat en 5 et plus",
backRankMate:"Mat du couloir",smotheredMate:"Mat à l'étouffée",anastasiaMate:"Mat d'Anastasia",arabianMate:"Mat arabe",
hookMate:"Mat du crochet",cornerMate:"Mat du coin",bodenMate:"Mat de Boden",doubleBishopMate:"Mat des deux fous",
operaMate:"Mat de l'Opéra",morphysMate:"Mat de Morphy",epauletteMate:"Mat des épaulettes",dovetailMate:"Mat de la queue d'aronde",
swallowstailMate:"Mat de la queue d'hirondelle",pillsburysMate:"Mat de Pillsbury",blindSwineMate:"Mat des cochons aveugles",
killBoxMate:"Mat de la boîte",triangleMate:"Mat du triangle",vukovicMate:"Mat de Vuković",balestraMate:"Mat de la balestra",
fork:"Fourchette",pin:"Clouage",skewer:"Enfilade",xRayAttack:"Rayons X",discoveredAttack:"Attaque à la découverte",
discoveredCheck:"Échec à la découverte",doubleCheck:"Échec double",deflection:"Déviation",attraction:"Attraction",
capturingDefender:"Élimination du défenseur",interference:"Interférence",clearance:"Dégagement",intermezzo:"Coup intermédiaire",
trappedPiece:"Pièce piégée",hangingPiece:"Pièce en prise",quietMove:"Coup calme",defensiveMove:"Coup défensif",
sacrifice:"Sacrifice",kingsideAttack:"Attaque à l'aile roi",exposedKing:"Roi exposé",attackingF2F7:"Attaque sur f2/f7",
opening:"Ouverture",pawnEndgame:"Finale de pions",zugzwang:"Zugzwang",rookEndgame:"Finale de tours",promotion:"Promotion",
advancedPawn:"Pion avancé",underPromotion:"Sous-promotion",bishopEndgame:"Finale de fous",knightEndgame:"Finale de cavaliers",
queenEndgame:"Finale de dames",veryLong:"Combinaison longue",enPassant:"Prise en passant",castling:"Roque"
};
