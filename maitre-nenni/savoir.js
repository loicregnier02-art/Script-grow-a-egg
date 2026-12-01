/* Le savoir de Maître Nenni.
   Chaque fiche : n = noms reconnus (regex, sans accents, minuscules), y = type,
   c/cn/d = capitale (regex, nom affiché, « de la France »),
   f = faits [texte, mots-clés qui rendent le fait pertinent, pool]
   pool : x = nuance (défaut), m = à opposer à un éloge, p = à opposer à une critique.
   « E » dans les mots-clés = tout ce qui touche aux élections et au pouvoir.
   Les faits sont datés pour rester justes dans le temps (connaissances jusqu'à mi-2026). */
window.NENNI_SAVOIR = {
E: "presiden|elu|elue|election|vote|voter|gagn|chef|dirig|pouvoir|premier ministre|roi|reine|gouvern|mandat|scrutin|dictat|democrat",
ent: [
/* ===================== PAYS ===================== */
{n:"france|francais|francaise|hexagone",y:"pays",c:"paris",cn:"Paris",d:"de la France",f:[
 ["Emmanuel Macron a été réélu en 2022 avec 58,5 % des voix au second tour face à Marine Le Pen. Mais avec l'abstention et les votes blancs, cela ne représente qu'environ 38 % des inscrits : la majorité des électeurs ne l'ont pas choisi.","E"],
 ["Le président français n'est élu au suffrage universel direct que depuis 1965 ; avant, il était désigné par des grands électeurs. Et Emmanuel Macron ne peut pas se présenter en 2027 : la Constitution interdit plus de deux mandats consécutifs depuis 2008.","E|macron|2027"],
 ["Paris n'a pas toujours été la capitale : la cour s'était installée à Versailles sous Louis XIV, et pendant l'Occupation le régime de Pétain siégeait à Vichy.","capitale|paris"],
 ["La France est le pays qui a le plus de fuseaux horaires au monde : 12 avec ses outre-mer. Elle est en Europe, en Amérique, en Océanie, dans l'océan Indien… Quoi que tu dises d'elle, c'est faux quelque part.",""],
 ["La dette publique de la France dépasse 3 000 milliards d'euros, plus de 110 % de sa richesse annuelle. Le pays que tu admires vit à crédit.","","m"],
 ["La France a gagné deux Coupes du monde (1998 et 2018) et a fini 5e des JO de Paris 2024 avec 16 titres, son meilleur résultat depuis 1900. Pas si mal pour un pays que tu critiques.","","p"],
 ["La France est le pays le plus visité du monde, autour de 100 millions de touristes par an. Et pourtant les Français sont réputés être parmi les plus râleurs d'Europe : même ses habitants ne sont pas d'accord avec toi.",""]]},
{n:"etats-unis|etats unis|usa|americain|americaine|americains|amerique",y:"pays",c:"washington",cn:"Washington",d:"des États-Unis",f:[
 ["Aux États-Unis, les citoyens n'élisent pas directement leur président : ce sont 538 grands électeurs, et il en faut 270. En 2016, Donald Trump a gagné avec près de 3 millions de voix de moins qu'Hillary Clinton au niveau national.","E"],
 ["Donald Trump est à la fois le 45e et le 47e président : élu en 2016, battu par Joe Biden en 2020, puis réélu en novembre 2024 contre Kamala Harris. Seul Grover Cleveland avait déjà fait deux mandats non consécutifs, au XIXe siècle.","E|trump"],
 ["La capitale des États-Unis n'est pas New York mais Washington. Et New York n'est même pas la capitale de l'État de New York : c'est Albany.","capitale|new york|washington"],
 ["Pendant 249 ans, les États-Unis n'ont eu aucune langue officielle au niveau fédéral. Il a fallu un décret présidentiel de mars 2025 pour désigner l'anglais.","langue|anglais"],
 ["La dette publique américaine dépasse 36 000 milliards de dollars : la première puissance du monde est aussi le pays le plus endetté de la planète.","","m"],
 ["Les États-Unis restent la première économie du monde, environ un quart de la richesse mondiale, et ont remporté le plus de médailles aux JO de Paris 2024 : 126, dont 40 en or.","","p"]]},
{n:"russie|russe|russes",y:"pays",c:"moscou",cn:"Moscou",d:"de la Russie",f:[
 ["Vladimir Poutine dirige la Russie depuis 2000, comme président ou Premier ministre. Une réforme de 2020 a remis ses compteurs de mandats à zéro, et il a été réélu en mars 2024 avec plus de 87 % des voix officielles, sans véritable opposant autorisé.","E|poutine"],
 ["La Russie est le plus grand pays du monde, 17 millions de km², mais elle compte moins d'habitants que le Bangladesh : environ 145 millions contre plus de 170 millions.","grand|plus|habitant|peupl"],
 ["La Russie s'étend sur 11 fuseaux horaires : quand les Moscovites vont se coucher, les habitants du Kamtchatka prennent déjà leur petit-déjeuner.",""]]},
{n:"chine|chinois|chinoise|chinoises",y:"pays",c:"pekin|beijing",cn:"Pékin",d:"de la Chine",f:[
 ["Depuis 2023, selon l'ONU, la Chine n'est plus le pays le plus peuplé du monde : l'Inde l'a dépassée.","peupl|habitant|population"],
 ["Xi Jinping est président depuis 2013. En 2018, la Chine a supprimé la limite de deux mandats, et il a entamé un troisième mandat en 2023. Il n'y a pas d'élection présidentielle au suffrage universel en Chine : c'est l'Assemblée nationale populaire qui le désigne.","E|xi"],
 ["La Chine s'étend sur environ 5 000 km d'est en ouest, mais tout le pays vit à l'heure de Pékin. Dans l'extrême ouest, le soleil se lève parfois vers 10 heures du matin.",""],
 ["La Grande Muraille n'est pas visible à l'œil nu depuis l'espace : trop étroite, de la couleur du paysage. Même l'astronaute chinois Yang Liwei a dit ne pas l'avoir vue.","muraille"]]},
{n:"inde|indien|indienne|indiens",y:"pays",c:"new delhi|delhi",cn:"New Delhi",d:"de l'Inde",f:[
 ["Les élections indiennes de 2024 ont été les plus grandes de l'histoire : environ 640 millions de votants, en sept phases sur six semaines. Narendra Modi a obtenu un troisième mandat, mais son parti a perdu sa majorité absolue.","E|modi"],
 ["Depuis 2023, l'Inde est le pays le plus peuplé du monde, devant la Chine. Et sa Constitution reconnaît 22 langues : la langue « indienne » n'existe pas.","langue|peupl|habitant"],
 ["L'Inde a posé une sonde près du pôle Sud de la Lune en 2023, une première mondiale, avec un budget inférieur à celui de nombreux films hollywoodiens.","lune|espace|pauvre"]]},
{n:"japon|japonais|japonaise",y:"pays",c:"tokyo",cn:"Tokyo",d:"du Japon",f:[
 ["En octobre 2025, Sanae Takaichi est devenue la première femme Première ministre de l'histoire du Japon. Le Japon n'a pas de président : son chef d'État est l'empereur Naruhito.","E|takaichi|empereur"],
 ["Un recensement de 2023 a compté plus de 14 000 îles au Japon, alors qu'on en enseignait 6 852 depuis des décennies. Même le nombre d'îles du Japon était faux.","ile"],
 ["La population du Japon baisse chaque année depuis plus de quinze ans : il y a beaucoup plus de décès que de naissances, et près de trois habitants sur dix ont plus de 65 ans.",""]]},
{n:"allemagne|allemand|allemande|allemands",y:"pays",c:"berlin",cn:"Berlin",d:"de l'Allemagne",f:[
 ["En Allemagne, le vrai pouvoir n'est pas au président mais au chancelier. Friedrich Merz a été élu chancelier en mai 2025… après avoir échoué au premier vote du Bundestag, une première depuis 1949.","E|merz|chancel"],
 ["Berlin n'a pas toujours été la capitale : de 1949 à 1990, l'Allemagne de l'Ouest était gouvernée depuis Bonn, une ville d'environ 300 000 habitants.","capitale|berlin|bonn"],
 ["L'Allemagne recense plus de 3 000 variétés de pain. Une généralité sur l'Allemagne, c'est un pain parmi trois mille.",""]]},
{n:"royaume-uni|royaume uni|angleterre|anglais|anglaise|anglais|britannique|britanniques",y:"pays",c:"londres",cn:"Londres",d:"du Royaume-Uni",f:[
 ["Le Royaume-Uni n'a pas de président : son chef d'État est le roi Charles III, couronné en 2023 à 74 ans, le plus vieux monarque jamais couronné du pays. Keir Starmer est devenu Premier ministre en juillet 2024.","E|roi|reine|starmer|charles"],
 ["L'Angleterre n'est pas le Royaume-Uni : il réunit l'Angleterre, l'Écosse, le pays de Galles et l'Irlande du Nord. Et le Royaume-Uni n'a même pas de constitution écrite en un seul texte.",""],
 ["Le Royaume-Uni a quitté l'Union européenne le 31 janvier 2020, après un référendum gagné en 2016 par le « Leave » avec seulement 51,9 % des voix.","europe|brexit|\\bue\\b"]]},
{n:"italie|italien|italienne|italiens",y:"pays",c:"rome",cn:"Rome",d:"de l'Italie",f:[
 ["En Italie, le président n'est pas élu par le peuple mais par le Parlement. La cheffe du gouvernement, Giorgia Meloni, est en poste depuis octobre 2022 : la première femme à ce poste, dans un pays qui a connu près de 70 gouvernements depuis 1946.","E|meloni"],
 ["La pizza repose sur la tomate, un fruit venu d'Amérique, arrivé en Europe seulement au XVIe siècle. Et la pizza hawaïenne a été inventée au Canada.","pizza"],
 ["L'Italie contient deux pays entiers à l'intérieur de son territoire : le Vatican et Saint-Marin.",""]]},
{n:"espagne|espagnol|espagnole|espagnols",y:"pays",c:"madrid",cn:"Madrid",d:"de l'Espagne",f:[
 ["L'Espagne est une monarchie : son chef d'État est le roi Felipe VI. Elle n'élit donc pas de président de la République ; le chef du gouvernement est Pedro Sánchez, au pouvoir depuis 2018.","E|sanchez|roi"],
 ["L'espagnol n'est pas la seule langue officielle d'Espagne : le catalan, le basque et le galicien le sont aussi dans leurs régions.","langue|espagnol"],
 ["L'Espagne a gagné l'Euro 2024 en battant l'Angleterre 2-1 en finale, avec Lamine Yamal, 17 ans.","foot|euro"]]},
{n:"belgique|belge|belges",y:"pays",c:"bruxelles",cn:"Bruxelles",d:"de la Belgique",f:[
 ["La Belgique détient le record du monde du pays resté le plus longtemps sans gouvernement : 541 jours en 2010-2011. Et en Belgique, voter est obligatoire.","E|gouvern|vote"],
 ["La Belgique a trois langues officielles : le néerlandais, le français et l'allemand. Et la majorité des Belges parlent néerlandais, pas français.","langue|francais"],
 ["Les frites seraient belges… ou françaises : les deux pays se disputent l'invention, et la pomme de terre vient des Andes.","frite"]]},
{n:"suisse|suisses",y:"pays",c:"berne",cn:"Berne",d:"de la Suisse",f:[
 ["La Suisse n'a pas de président élu par le peuple : elle est dirigée par sept conseillers fédéraux, et la présidence change chaque année. Beaucoup de Suisses ne savent même pas qui est leur président.","E"],
 ["Les Suisses votent sur presque tout, environ quatre fois par an. Pourtant, les femmes n'ont obtenu le droit de vote fédéral qu'en 1971.","vote|femme"],
 ["Officiellement, la Suisse n'a pas de capitale : Berne est seulement la « ville fédérale ». Et le pays a quatre langues nationales.","capitale|berne|langue"]]},
{n:"canada|canadien|canadienne|quebec|quebecois",y:"pays",c:"ottawa",cn:"Ottawa",d:"du Canada",f:[
 ["Le chef d'État du Canada est le roi Charles III. Le Premier ministre Mark Carney est arrivé au pouvoir en mars 2025 sans avoir jamais été élu député, avant de remporter les élections d'avril 2025.","E|carney|roi"],
 ["La capitale du Canada n'est ni Toronto ni Montréal : c'est Ottawa.","capitale|toronto|montreal|ottawa"],
 ["Le Canada a le plus long littoral du monde, plus de 200 000 km, et abrite environ 60 % des lacs de la planète.",""]]},
{n:"bresil|bresilien|bresilienne",y:"pays",c:"brasilia",cn:"Brasília",d:"du Brésil",f:[
 ["Au Brésil, voter est obligatoire de 18 à 70 ans. Lula a été élu en 2022 avec 50,9 % des voix face à Jair Bolsonaro, l'élection la plus serrée de l'histoire du pays. En 2025, Bolsonaro a été condamné à 27 ans de prison pour tentative de coup d'État.","E|lula|bolsonaro|vote"],
 ["La capitale du Brésil n'est ni Rio ni São Paulo : c'est Brasília, une ville construite de toutes pièces et inaugurée en 1960.","capitale|rio|sao paulo|brasilia"],
 ["On ne parle pas espagnol au Brésil mais portugais : c'est le plus grand pays lusophone du monde, vingt fois plus peuplé que le Portugal.","langue|espagnol"],
 ["Le Brésil a gagné la Coupe du monde en 1958, 1962, 1970, 1994 et 2002. Difficile de le dire nul au football.","foot|coupe","p"]]},
{n:"argentine|argentin|argentins",y:"pays",c:"buenos aires",cn:"Buenos Aires",d:"de l'Argentine",f:[
 ["Javier Milei, élu président de l'Argentine en novembre 2023, faisait campagne avec une tronçonneuse pour symboliser ses coupes budgétaires. Plus jeune, il chantait dans un groupe de reprises des Rolling Stones.","E|milei"],
 ["L'Argentine a gagné la Coupe du monde 2022 aux tirs au but contre la France, après un 3-3 et un triplé de Kylian Mbappé en finale.","foot|coupe|messi"]]},
{n:"mexique|mexicain|mexicaine",y:"pays",c:"mexico",cn:"Mexico",d:"du Mexique",f:[
 ["En juin 2024, Claudia Sheinbaum est devenue la première femme présidente du Mexique. C'est une scientifique, docteure en ingénierie énergétique.","E|sheinbaum"],
 ["Mexico s'enfonce par endroits de plusieurs dizaines de centimètres par an, parce que la ville pompe l'eau de la nappe sous ses pieds. La capitale bouge littéralement.","capitale|mexico"]]},
{n:"ukraine|ukrainien|ukrainienne",y:"pays",c:"kiev|kyiv",cn:"Kyiv",d:"de l'Ukraine",f:[
 ["Avant d'être élu président de l'Ukraine en 2019 avec 73 % des voix au second tour, Volodymyr Zelensky était comédien : il jouait un professeur devenu président dans la série « Serviteur du peuple ».","E|zelensky"],
 ["L'Ukraine est le plus grand pays situé entièrement en Europe, devant la France métropolitaine.","grand"]]},
{n:"pologne|polonais|polonaise",y:"pays",c:"varsovie",cn:"Varsovie",d:"de la Pologne",f:[
 ["En juin 2025, Karol Nawrocki, historien et ancien boxeur amateur, a été élu président de la Pologne avec seulement 50,9 % des voix.","E|nawrocki"]]},
{n:"roumanie|roumain|roumaine",y:"pays",c:"bucarest",cn:"Bucarest",d:"de la Roumanie",f:[
 ["En Roumanie, l'élection présidentielle de novembre 2024 a été annulée par la Cour constitutionnelle, une décision inédite, pour soupçons d'ingérence via TikTok. Le scrutin refait en mai 2025 a été gagné par Nicușor Dan, le maire de Bucarest.","E|nicusor|tiktok"]]},
{n:"pays-bas|pays bas|hollande|neerlandais|hollandais",y:"pays",c:"amsterdam",cn:"Amsterdam",d:"des Pays-Bas",f:[
 ["La Hollande n'est pas les Pays-Bas : ce n'est que deux provinces sur douze. Et si la capitale est Amsterdam, le gouvernement et le Parlement siègent à La Haye.","capitale|amsterdam|hollande|haye"],
 ["Environ un quart des Pays-Bas se trouve sous le niveau de la mer. Le pays tient debout grâce à ses digues et ses pompes.",""]]},
{n:"portugal|portugais|portugaise",y:"pays",c:"lisbonne",cn:"Lisbonne",d:"du Portugal",f:[
 ["Les frontières du Portugal n'ont presque pas bougé depuis le XIIIe siècle : c'est l'un des plus vieux pays d'Europe.",""]]},
{n:"grece|grec|grecque|grecs|athenes",y:"pays",c:"athenes",cn:"Athènes",d:"de la Grèce",f:[
 ["La démocratie est née à Athènes vers 508 av. J.-C., mais les femmes, les esclaves et les étrangers n'avaient pas le droit de vote : une démocratie pour une minorité.","E|democratie"]]},
{n:"turquie|turc|turque|turcs",y:"pays",c:"ankara",cn:"Ankara",d:"de la Turquie",f:[
 ["Recep Tayyip Erdoğan dirige la Turquie depuis 2003, d'abord comme Premier ministre, puis comme président. Il a été réélu en mai 2023 au second tour avec environ 52 % des voix.","E|erdogan"],
 ["La capitale de la Turquie n'est pas Istanbul mais Ankara, depuis 1923.","capitale|istanbul|ankara"]]},
{n:"iran|iranien|iranienne",y:"pays",c:"teheran",cn:"Téhéran",d:"de l'Iran",f:[
 ["En juillet 2024, Massoud Pezeshkian, un chirurgien cardiaque, a été élu président de l'Iran après la mort d'Ebrahim Raïssi dans un accident d'hélicoptère. Mais en Iran, le président n'a pas le dernier mot : c'est le Guide suprême.","E|pezeshkian"]]},
{n:"egypte|egyptien|egyptienne",y:"pays",c:"caire",cn:"Le Caire",d:"de l'Égypte",f:[
 ["Abdel Fattah al-Sissi a été réélu président de l'Égypte en décembre 2023 avec 89,6 % des voix officielles, face à des adversaires presque inconnus.","E|sissi"],
 ["Les pyramides n'ont probablement pas été construites par des esclaves, mais par des ouvriers payés, logés et soignés.","pyramide"]]},
{n:"maroc|marocain|marocaine",y:"pays",c:"rabat",cn:"Rabat",d:"du Maroc",f:[
 ["Le Maroc est une monarchie : Mohammed VI règne depuis 1999, il n'y a donc pas d'élection présidentielle. Et la capitale n'est ni Casablanca ni Marrakech, mais Rabat.","E|roi|capitale|casablanca|marrakech"],
 ["En 2022, le Maroc est devenu la première équipe africaine demi-finaliste d'une Coupe du monde, après avoir éliminé l'Espagne et le Portugal.","foot|coupe","p"]]},
{n:"algerie|algerien|algerienne",y:"pays",c:"alger",cn:"Alger",d:"de l'Algérie",f:[
 ["Abdelmadjid Tebboune a été réélu président de l'Algérie en septembre 2024 avec plus de 84 % des voix, mais la participation était faible et même ses rivaux ont contesté les chiffres.","E|tebboune"],
 ["L'Algérie est le plus grand pays d'Afrique : 2,38 millions de km², plus de quatre fois la France métropolitaine.","grand"]]},
{n:"tunisie|tunisien|tunisienne",y:"pays",c:"tunis",cn:"Tunis",d:"de la Tunisie",f:[
 ["Kaïs Saïed a été réélu président de la Tunisie en octobre 2024 avec plus de 90 % des voix… mais seulement environ 28 % des électeurs ont voté, et des candidats étaient en prison.","E|saied"]]},
{n:"senegal|senegalais|senegalaise",y:"pays",c:"dakar",cn:"Dakar",d:"du Sénégal",f:[
 ["En mars 2024, Bassirou Diomaye Faye a été élu président du Sénégal dès le premier tour, à 44 ans, alors qu'il était sorti de prison dix jours plus tôt.","E|faye|sonko"]]},
{n:"cote d'ivoire|ivoirien|ivoirienne",y:"pays",c:"yamoussoukro",cn:"Yamoussoukro",d:"de la Côte d'Ivoire",f:[
 ["Alassane Ouattara a été réélu président de la Côte d'Ivoire en octobre 2025 pour un quatrième mandat, à 83 ans, alors que les principaux opposants avaient été écartés du scrutin.","E|ouattara"],
 ["La capitale de la Côte d'Ivoire n'est pas Abidjan mais Yamoussoukro, depuis 1983.","capitale|abidjan"]]},
{n:"cameroun|camerounais|camerounaise",y:"pays",c:"yaounde",cn:"Yaoundé",d:"du Cameroun",f:[
 ["Paul Biya dirige le Cameroun depuis 1982. En octobre 2025, il a été déclaré réélu à 92 ans, ce qui fait de lui le plus vieux chef d'État en exercice au monde, malgré les contestations de son rival.","E|biya"],
 ["La capitale du Cameroun n'est pas Douala, la plus grande ville, mais Yaoundé.","capitale|douala"]]},
{n:"rdc|congo|congolais|congolaise",y:"pays",c:"kinshasa",cn:"Kinshasa",d:"de la RDC",f:[
 ["La République démocratique du Congo est plus de quatre fois plus grande que la France et c'est le pays francophone le plus peuplé du monde. Félix Tshisekedi y a été réélu en décembre 2023.","E|tshisekedi|francophone|grand"]]},
{n:"nigeria|nigerian|nigeriane",y:"pays",c:"abuja",cn:"Abuja",d:"du Nigeria",f:[
 ["Le Nigeria est le pays le plus peuplé d'Afrique, plus de 220 millions d'habitants. Bola Tinubu y a été élu président en 2023 avec seulement 37 % des voix. Et la capitale n'est pas Lagos mais Abuja.","E|tinubu|peupl|capitale|lagos"]]},
{n:"afrique du sud|sud-africain|sud-africaine|sud africain",y:"pays",c:"pretoria|cap|bloemfontein",cn:"Pretoria",d:"de l'Afrique du Sud",f:[
 ["L'Afrique du Sud a trois capitales : Pretoria pour le gouvernement, Le Cap pour le Parlement et Bloemfontein pour la justice. Et en 2024, l'ANC, le parti de Nelson Mandela, a perdu sa majorité absolue pour la première fois depuis 1994.","capitale|E|mandela"]]},
{n:"gabon|gabonais",y:"pays",c:"libreville",cn:"Libreville",d:"du Gabon",f:[
 ["Brice Oligui Nguema, arrivé au pouvoir au Gabon par un coup d'État en 2023, a ensuite été élu président en avril 2025 avec environ 90 % des voix.","E"]]},
{n:"burkina|burkinabe",y:"pays",c:"ouagadougou",cn:"Ouagadougou",d:"du Burkina Faso",f:[
 ["Le capitaine Ibrahim Traoré a pris le pouvoir au Burkina Faso par un coup d'État en 2022, à 34 ans. Depuis, aucune élection présidentielle n'a eu lieu.","E|traore"]]},
{n:"mali|malien|malienne",y:"pays",c:"bamako",cn:"Bamako",d:"du Mali",f:[
 ["Au Mali, la junte au pouvoir depuis les coups d'État de 2020 et 2021 a dissous les partis politiques en 2025 et accordé au général Assimi Goïta un mandat de cinq ans renouvelable, sans élection.","E|goita"]]},
{n:"australie|australien|australienne",y:"pays",c:"canberra",cn:"Canberra",d:"de l'Australie",f:[
 ["En Australie, voter est obligatoire, sous peine d'amende : la participation dépasse 90 %. Anthony Albanese a été réélu Premier ministre en mai 2025, et le chef d'État reste le roi Charles III.","E|albanese|vote"],
 ["La capitale de l'Australie n'est pas Sydney mais Canberra, une ville construite exprès pour mettre fin à la dispute entre Sydney et Melbourne.","capitale|sydney|melbourne"],
 ["L'Australie est plus large que la Lune : environ 4 000 km d'est en ouest, contre 3 474 km pour le diamètre lunaire.","grand"]]},
{n:"coree du sud|sud-coreen|sud-coreenne|coreen|coreenne|seoul",y:"pays",c:"seoul",cn:"Séoul",d:"de la Corée du Sud",f:[
 ["En décembre 2024, le président sud-coréen Yoon Suk-yeol a déclaré la loi martiale, puis a été destitué. Lee Jae-myung a été élu président lors d'une élection anticipée en juin 2025.","E|yoon|lee"]]},
{n:"coree du nord|nord-coreen|nord-coreenne",y:"pays",c:"pyongyang",cn:"Pyongyang",d:"de la Corée du Nord",f:[
 ["La Corée du Nord organise bien des élections, mais avec un seul candidat par circonscription : en 2019, les résultats officiels annonçaient 99,99 % de participation. Et son « président éternel » est Kim Il-sung, mort en 1994.","E|kim"]]},
{n:"indonesie|indonesien|indonesienne",y:"pays",c:"jakarta|nusantara",cn:"Jakarta",d:"de l'Indonésie",f:[
 ["L'Indonésie compte plus de 17 000 îles et c'est le pays musulman le plus peuplé du monde. Prabowo Subianto y a été élu président en 2024. Et le pays construit une nouvelle capitale, Nusantara, parce que Jakarta s'enfonce.","E|prabowo|ile|capitale|jakarta"]]},
{n:"philippines|philippin|philippine",y:"pays",c:"manille",cn:"Manille",d:"des Philippines",f:[
 ["Ferdinand « Bongbong » Marcos Jr., élu président des Philippines en 2022, est le fils du dictateur Ferdinand Marcos, chassé du pouvoir par une révolte populaire en 1986.","E|marcos"]]},
{n:"taiwan|taiwanais|taiwanaise",y:"pays",c:"taipei",cn:"Taipei",d:"de Taïwan",f:[
 ["Lai Ching-te a été élu président de Taïwan en janvier 2024. L'île élit son président au suffrage direct depuis 1996, alors que la Chine la considère comme une de ses provinces.","E|lai"]]},
{n:"israel|israelien|israelienne",y:"pays",f:[
 ["Benyamin Netanyahou est le Premier ministre resté le plus longtemps au pouvoir dans l'histoire d'Israël, plus de 17 ans au total. Les Israéliens n'élisent pas directement leur Premier ministre : tout se joue aux législatives.","E|netanyahou"]]},
{n:"venezuela|venezuelien|venezuelienne",y:"pays",c:"caracas",cn:"Caracas",d:"du Venezuela",f:[
 ["En juillet 2024, le pouvoir vénézuélien a proclamé Nicolás Maduro vainqueur de la présidentielle sans publier les résultats détaillés, tandis que l'opposition diffusait des procès-verbaux donnant Edmundo González gagnant.","E|maduro"]]},
{n:"colombie|colombien|colombienne",y:"pays",c:"bogota",cn:"Bogota",d:"de la Colombie",f:[
 ["Gustavo Petro, élu en 2022, a été le premier président de gauche de l'histoire de la Colombie. Et la Constitution interdit la réélection : un seul mandat de quatre ans.","E|petro"]]},
{n:"chili|chilien|chilienne",y:"pays",c:"santiago",cn:"Santiago",d:"du Chili",f:[
 ["José Antonio Kast a été élu président du Chili en décembre 2025. Au Chili, un président ne peut pas enchaîner deux mandats.","E|kast|boric"]]},
{n:"equateur|equatorien|equatorienne",y:"pays",c:"quito",cn:"Quito",d:"de l'Équateur",f:[
 ["Daniel Noboa a été élu président de l'Équateur en 2023 à 35 ans, l'un des plus jeunes dirigeants du monde, puis réélu en avril 2025.","E|noboa"]]},
{n:"bolivie|bolivien|bolivienne",y:"pays",c:"sucre|la paz",cn:"Sucre",d:"de la Bolivie",f:[
 ["En octobre 2025, Rodrigo Paz a été élu président de la Bolivie, mettant fin à près de vingt ans de domination du parti d'Evo Morales. Et la Bolivie a deux capitales : Sucre, l'officielle, et La Paz, siège du gouvernement.","E|capitale|paz|morales"]]},
{n:"irlande|irlandais|irlandaise",y:"pays",c:"dublin",cn:"Dublin",d:"de l'Irlande",f:[
 ["En octobre 2025, Catherine Connolly a été élue présidente de l'Irlande avec environ 63 % des voix, un record. Mais le président irlandais a surtout un rôle symbolique.","E|connolly"]]},
{n:"autriche|autrichien|autrichienne",y:"pays",c:"vienne",cn:"Vienne",d:"de l'Autriche",f:[
 ["L'Autriche a été le premier pays de l'Union européenne à abaisser l'âge du vote à 16 ans pour toutes les élections nationales, en 2007.","vote|E"],
 ["Le croissant descend du kipferl autrichien, arrivé à Paris au XIXe siècle avec une boulangerie viennoise.","croissant"]]},
{n:"finlande|finlandais|finlandaise",y:"pays",c:"helsinki",cn:"Helsinki",d:"de la Finlande",f:[
 ["Alexander Stubb a été élu président de la Finlande en 2024. La Finlande a rejoint l'OTAN en 2023, après des décennies de neutralité.","E|stubb|otan"]]},
{n:"norvege|norvegien|norvegienne",y:"pays",c:"oslo",cn:"Oslo",d:"de la Norvège",f:[
 ["Le fonds souverain de la Norvège dépasse 1 500 milliards de dollars, l'un des plus gros du monde, construit grâce au pétrole… d'un pays qui roule massivement en voiture électrique.","riche|argent|electrique"]]},
{n:"danemark|danois|danoise|groenland",y:"pays",c:"copenhague",cn:"Copenhague",d:"du Danemark",f:[
 ["Le Groenland appartient au royaume du Danemark : avec lui, le royaume est environ 50 fois plus grand que le Danemark européen.","groenland|grand"]]},
{n:"vatican|pape|leon xiv",y:"pays",f:[
 ["Le Vatican est le plus petit pays du monde, 44 hectares. Son chef, le pape, est élu par un conclave de cardinaux : en mai 2025, Léon XIV, né à Chicago, est devenu le premier pape américain de l'histoire.","E|pape|petit"]]},
{n:"monaco|monegasque",y:"pays",f:[
 ["Monaco est plus petit que Central Park à New York, et c'est le pays le plus densément peuplé du monde.","petit|peupl"]]},
{n:"cuba|cubain|cubaine",y:"pays",c:"havane",cn:"La Havane",d:"de Cuba",f:[
 ["Le président cubain n'est pas élu au suffrage universel mais désigné par l'Assemblée nationale. Miguel Díaz-Canel est le premier dirigeant depuis 1959 à ne pas s'appeler Castro.","E|castro"]]},
{n:"arabie saoudite|saoudien|saoudienne",y:"pays",c:"riyad",cn:"Riyad",d:"de l'Arabie saoudite",f:[
 ["L'Arabie saoudite est une monarchie absolue, sans élections nationales. Elle accueillera la Coupe du monde de football 2034.","E|coupe|foot"]]},
{n:"qatar|qatari",y:"pays",c:"doha",cn:"Doha",d:"du Qatar",f:[
 ["Le Qatar a organisé la Coupe du monde 2022, la première en hiver et au Moyen-Orient. Environ neuf habitants sur dix y sont étrangers.","coupe|foot"]]},
{n:"ethiopie|ethiopien|ethiopienne",y:"pays",c:"addis",cn:"Addis-Abeba",d:"de l'Éthiopie",f:[
 ["L'Éthiopie utilise son propre calendrier, avec 13 mois, et compte environ sept à huit ans de retard sur le nôtre.","annee|calendrier"]]},
{n:"islande|islandais|islandaise",y:"pays",c:"reykjavik",cn:"Reykjavik",d:"de l'Islande",f:[
 ["L'Islande a le plus vieux parlement encore en activité, l'Althing, fondé en 930. Et il n'y avait aucun moustique dans le pays… jusqu'en octobre 2025, où les premiers ont été découverts.","E|parlement|moustique"]]},
{n:"nepal|nepalais",y:"pays",c:"katmandou",cn:"Katmandou",d:"du Népal",f:[
 ["Le drapeau du Népal est le seul drapeau national qui n'est pas rectangulaire. Et l'Everest, à sa frontière, gagne encore quelques millimètres par an.","drapeau|everest"]]},

/* ===================== PERSONNES ===================== */
{n:"macron",y:"pers",f:[
 ["Emmanuel Macron est devenu en 2017 le plus jeune président de l'histoire de France, à 39 ans, sans avoir jamais été élu auparavant. Mais il ne pourra pas se représenter en 2027 : deux mandats consécutifs maximum.","E|jeune|2027"],
 ["Avant la politique, Emmanuel Macron était banquier d'affaires chez Rothschild. Réélu en 2022, il a dissous l'Assemblée en juin 2024 et en est sorti affaibli, sans majorité.","","m"],
 ["En 2022, Emmanuel Macron est devenu le premier président réélu hors période de cohabitation depuis le général de Gaulle en 1965.","nul|perd","p"]]},
{n:"trump",y:"pers",f:[
 ["En 2016, Donald Trump a été élu avec près de 3 millions de voix de moins qu'Hillary Clinton au niveau national, grâce au système des grands électeurs.","E|gagn|vote|popul","m"],
 ["En 2024, Donald Trump a remporté les sept États clés et le vote populaire, une première pour un républicain depuis 2004.","nul|perd|E","p"],
 ["Donald Trump est le 45e et le 47e président des États-Unis : seul Grover Cleveland avait déjà fait deux mandats non consécutifs, au XIXe siècle. Et en 2025, il est devenu le président le plus âgé à son investiture, à 78 ans.","E|vieux|age"],
 ["En mai 2024, Donald Trump est devenu le premier ancien président américain condamné au pénal, par un jury de New York.","honnete|innocent|meilleur","m"]]},
{n:"biden",y:"pers",f:[
 ["Joe Biden n'est plus président depuis le 20 janvier 2025. Il a renoncé à se représenter en juillet 2024, et Kamala Harris l'a remplacé comme candidate.","E"],
 ["Joe Biden était, à son investiture en 2021, le président le plus âgé de l'histoire américaine… jusqu'à ce que Donald Trump le dépasse en 2025.","vieux|age"]]},
{n:"obama",y:"pers",f:[
 ["Barack Obama a reçu le prix Nobel de la paix en 2009, moins de neuf mois après son arrivée au pouvoir. Même lui s'est dit surpris.","E|nobel|meilleur"]]},
{n:"kamala|harris",y:"pers",f:[
 ["Kamala Harris est devenue candidate en juillet 2024, à peine plus de trois mois avant l'élection, sans passer par les primaires. Elle a perdu face à Donald Trump.","E"]]},
{n:"poutine",y:"pers",f:[
 ["Vladimir Poutine a été réélu en 2024 avec plus de 87 % des voix officielles, mais ses principaux opposants étaient exclus ou en prison. Un tel score ne mesure pas la popularité, il mesure l'absence d'adversaire.","E|gagn|popul|fort"],
 ["Attention : au Québec, la poutine est un plat de frites, de fromage en grains et de sauce brune. Tu parles peut-être d'un plat.",""]]},
{n:"zelensky",y:"pers",f:[
 ["Volodymyr Zelensky était comédien avant la politique : il jouait un président dans la série « Serviteur du peuple », puis a été élu en 2019 avec 73 % des voix. Il avait aussi gagné l'émission Danse avec les stars ukrainienne en 2006.","E|acteur|meilleur"]]},
{n:"xi jinping",y:"pers",f:[
 ["Xi Jinping a fait supprimer en 2018 la limite de deux mandats présidentiels, puis a entamé un troisième mandat en 2023. Aucun vote populaire ne l'a désigné.","E"]]},
{n:"kim jong",y:"pers",f:[
 ["Kim Jong-un dirige la Corée du Nord depuis 2011 ; son grand-père Kim Il-sung reste officiellement « président éternel », alors qu'il est mort en 1994.","E"]]},
{n:"le pen",y:"pers",f:[
 ["Marine Le Pen a perdu trois présidentielles (2012, 2017 et 2022). En mars 2025, elle a été condamnée en première instance à une peine d'inéligibilité avec exécution immédiate, et son procès en appel s'est tenu en 2026.","E|gagn|presiden"]]},
{n:"bardella",y:"pers",f:[
 ["Jordan Bardella est devenu président du Rassemblement national en 2022, à 27 ans : le premier président de ce parti à ne pas s'appeler Le Pen.","E|jeune"]]},
{n:"melenchon",y:"pers",f:[
 ["Jean-Luc Mélenchon s'est présenté trois fois à la présidentielle. En 2022, il a manqué le second tour d'environ 420 000 voix.","E|gagn"]]},
{n:"de gaulle",y:"pers",f:[
 ["Charles de Gaulle a fondé la Ve République en 1958, mais il a démissionné en 1969 après avoir perdu un référendum.","E"]]},
{n:"napoleon",y:"pers",f:[
 ["Napoléon mesurait environ 1,69 m, un peu plus que la moyenne de son époque. Sa réputation de petit homme vient de la propagande anglaise et d'une confusion entre pouces français et anglais.","petit|taille"],
 ["Napoléon a fini sa vie exilé sur Sainte-Hélène, une île perdue au milieu de l'Atlantique : l'empereur qui voulait l'Europe a terminé sur 120 km².","meilleur|fort|grand","m"]]},
{n:"cesar",y:"pers",f:[
 ["Jules César n'a jamais été empereur : il était dictateur. Le premier empereur romain, c'est son fils adoptif Auguste.","empereur"]]},
{n:"louis xiv|roi soleil",y:"pers",f:[
 ["Louis XIV a régné 72 ans, le plus long règne de l'histoire de France, mais il est devenu roi à 4 ans : pendant des années, d'autres gouvernaient à sa place.","roi|E"]]},
{n:"cleopatre",y:"pers",f:[
 ["Cléopâtre n'était pas égyptienne d'origine mais issue d'une dynastie grecque, les Ptolémées. Et elle a vécu plus près de l'invention de l'iPhone que de la construction de la grande pyramide.","egypt|belle"]]},
{n:"christophe colomb|colomb",y:"pers",f:[
 ["Christophe Colomb n'a jamais posé le pied sur le territoire des actuels États-Unis, et il est mort persuadé d'avoir atteint l'Asie. Les Vikings étaient arrivés en Amérique environ 500 ans avant lui.","decouvr|amerique"]]},
{n:"marie curie|curie",y:"pers",f:[
 ["Marie Curie est la seule personne à avoir reçu deux prix Nobel dans deux sciences différentes : physique en 1903 et chimie en 1911. Ses carnets sont encore radioactifs aujourd'hui.","meilleur|intelligent"]]},
{n:"elon musk|musk",y:"pers",f:[
 ["Elon Musk est né en Afrique du Sud. Et il n'a pas fondé Tesla : il y a investi en 2004, un an après sa création, avant de prendre le titre de cofondateur.","tesla|fond|americain|invent|genie"],
 ["Elon Musk a racheté Twitter pour 44 milliards de dollars en 2022 et l'a renommé X ; la valeur estimée de l'entreprise a ensuite chuté.","twitter|riche|genie","m"]]},
{n:"mrbeast|mr beast",y:"pers",f:[
 ["MrBeast a la chaîne YouTube la plus abonnée du monde, plus de 400 millions d'abonnés. Mais l'une de ses premières vidéos virales le montrait juste en train de compter jusqu'à 100 000, pendant des dizaines d'heures.","meilleur|youtube|nul"]]},
{n:"squeezie",y:"pers",f:[
 ["Squeezie, l'un des youtubeurs les plus suivis de France, a créé le GP Explorer, une vraie course de Formule 4 entre créateurs de contenu, au circuit Bugatti du Mans.","meilleur|youtube|nul"]]},
{n:"inoxtag",y:"pers",f:[
 ["Inoxtag a gravi l'Everest en 2024 après environ un an de préparation, et son documentaire « Kaizen » a dépassé les 30 millions de vues sur YouTube… tout en étant critiqué par des alpinistes pour son côté spectacle.","everest|meilleur|nul"]]},
{n:"messi",y:"pers",f:[
 ["Lionel Messi a remporté 8 Ballons d'or, un record, et la Coupe du monde 2022. Mais il a raté un tir au but en finale de la Copa América 2016, et a même annoncé sa retraite internationale avant de revenir.","meilleur|goat|nul|legende"],
 ["Messi a gagné la Coupe du monde 2022, 8 Ballons d'or et 4 Ligues des champions. Difficile de le traiter de mauvais.","","p"]]},
{n:"ronaldo|cr7",y:"pers",f:[
 ["Cristiano Ronaldo est le meilleur buteur de l'histoire en matches officiels, plus de 900 buts, et le premier à avoir marqué dans cinq Coupes du monde différentes. Mais en 2022, il a fini sur le banc et le Portugal a été éliminé par le Maroc.","meilleur|goat|nul|legende"]]},
{n:"mbappe",y:"pers",f:[
 ["Kylian Mbappé a marqué un triplé en finale de la Coupe du monde 2022… et l'a perdue. Le seul autre triplé en finale date de 1966.","meilleur|nul"],
 ["Mbappé est devenu champion du monde en 2018 à 19 ans, et le plus jeune buteur en finale depuis Pelé.","","p"]]},
{n:"dembele",y:"pers",f:[
 ["Ousmane Dembélé a remporté le Ballon d'or 2025 après la première Ligue des champions du PSG. Pourtant, à Barcelone, beaucoup le considéraient comme un échec à cause de ses blessures.","meilleur|nul|ballon"]]},
{n:"zidane",y:"pers",f:[
 ["Zinédine Zidane a marqué deux buts de la tête en finale de la Coupe du monde 1998… et a terminé sa carrière de joueur par un coup de tête sur Marco Materazzi en finale 2006, expulsé.","meilleur|nul|legende"]]},
{n:"pele",y:"pers",f:[
 ["Pelé est le seul joueur à avoir gagné trois Coupes du monde : 1958, 1962 et 1970.","meilleur|goat"]]},
{n:"lamine yamal|yamal",y:"pers",f:[
 ["Lamine Yamal a gagné l'Euro 2024 avec l'Espagne à 17 ans, et il est devenu à 16 ans le plus jeune buteur de l'histoire de l'Euro.","jeune|meilleur|nul"]]},
{n:"neymar",y:"pers",f:[
 ["Neymar est le meilleur buteur de l'histoire de la sélection brésilienne, devant Pelé, mais il n'a jamais gagné la Coupe du monde, et les blessures l'ont privé de nombreux grands matches.","meilleur|nul"]]},
{n:"wembanyama|wemby",y:"pers",f:[
 ["Victor Wembanyama mesure environ 2,24 m et a été élu meilleur débutant de la NBA en 2024 à l'unanimité.","grand|meilleur|nul|nba"]]},
{n:"lebron",y:"pers",f:[
 ["LeBron James est le meilleur marqueur de l'histoire de la NBA, plus de 40 000 points, mais il a perdu 6 des 10 finales NBA qu'il a jouées.","meilleur|goat|nul"]]},
{n:"michael jordan",y:"pers",f:[
 ["Michael Jordan n'a pas été retenu dans l'équipe principale de son lycée en deuxième année : on l'a envoyé en équipe réserve. Il a ensuite gagné 6 finales NBA sur 6.","meilleur|goat|nul"]]},
{n:"leon marchand",y:"pers",f:[
 ["Léon Marchand a gagné quatre médailles d'or individuelles aux JO de Paris 2024, dont deux le même soir, à environ deux heures d'intervalle.","meilleur|nul"]]},
{n:"teddy riner|riner",y:"pers",f:[
 ["Teddy Riner a remporté plus de dix titres de champion du monde de judo et trois titres olympiques individuels. Pourtant, en 2010, il a perdu une finale mondiale toutes catégories… avant de rester invaincu près de dix ans.","meilleur|nul"]]},
{n:"antoine dupont",y:"pers",f:[
 ["Antoine Dupont, star du rugby à XV, a fait une pause pour aller gagner l'or olympique en rugby à 7 à Paris 2024. Il a changé de sport et gagné quand même.","meilleur|nul"]]},
{n:"pogacar",y:"pers",f:[
 ["Tadej Pogačar a gagné le Tour de France en 2020, 2021, 2024 et 2025. Mais en 2022 et 2023, il a été battu par Jonas Vingegaard.","meilleur|nul"]]},
{n:"djokovic",y:"pers",f:[
 ["Novak Djokovic détient le record masculin de titres du Grand Chelem, 24. Mais à Wimbledon, en 2023 et 2024, il a perdu la finale contre Carlos Alcaraz, de seize ans son cadet.","meilleur|goat|nul"]]},
{n:"nadal",y:"pers",f:[
 ["Rafael Nadal a gagné Roland-Garros 14 fois, un record absolu pour un seul tournoi, puis a pris sa retraite fin 2024.","meilleur|goat"]]},
{n:"federer",y:"pers",f:[
 ["Roger Federer a gagné 20 titres du Grand Chelem, mais a été dépassé au compteur par Nadal puis Djokovic. Il a pourtant gagné plus de 80 % de ses matches en carrière.","meilleur|goat|nul"]]},
{n:"bolt",y:"pers",f:[
 ["Usain Bolt détient le record du monde du 100 m depuis 2009, en 9,58 s. Mais il a été disqualifié en finale des Mondiaux 2011 pour un faux départ.","rapide|meilleur|nul"]]},
{n:"hamilton",y:"pers",f:[
 ["Lewis Hamilton détient le record de sept titres de champion du monde de F1, à égalité avec Michael Schumacher. Mais sa première saison chez Ferrari, en 2025, s'est terminée sans un seul podium en Grand Prix.","meilleur|goat|nul"]]},
{n:"verstappen",y:"pers",f:[
 ["Max Verstappen a été champion du monde de F1 quatre fois de suite, de 2021 à 2024, puis a perdu le titre 2025 contre Lando Norris pour seulement deux points.","meilleur|nul"]]},
{n:"taylor swift",y:"pers",f:[
 ["L'Eras Tour de Taylor Swift a été la tournée la plus lucrative de l'histoire, plus de 2 milliards de dollars de recettes. Mais ses premières chansons étaient de la country, presque inconnues en France.","meilleur|nul"]]},
{n:"aya nakamura|aya",y:"pers",f:[
 ["Aya Nakamura est l'une des artistes francophones les plus écoutées au monde, et elle a chanté avec la Garde républicaine à la cérémonie d'ouverture des JO de Paris 2024.","meilleur|nul"]]},
{n:"\\bjul\\b",y:"pers",f:[
 ["Jul est l'un des artistes qui ont vendu le plus d'albums en France ces quinze dernières années, souvent produits seul, dans son studio, avec des pochettes faites maison.","meilleur|nul"]]},
{n:"kendrick",y:"pers",f:[
 ["Kendrick Lamar est le premier rappeur à avoir reçu le prix Pulitzer de musique, en 2018, et il a assuré le spectacle de la mi-temps du Super Bowl 2025.","meilleur|nul|rap"]]},
{n:"michael jackson",y:"pers",f:[
 ["Thriller, de Michael Jackson, est l'album le plus vendu de l'histoire, environ 70 millions d'exemplaires selon les estimations.","meilleur|nul"]]},
{n:"faker",y:"pers",f:[
 ["Faker joue professionnellement à League of Legends depuis 2013 et a été sacré champion du monde six fois avec T1.","meilleur|goat|nul"]]},
{n:"notch",y:"pers",f:[
 ["Notch, le créateur de Minecraft, a vendu le jeu à Microsoft en 2014 pour 2,5 milliards de dollars, puis a été écarté des célébrations officielles du jeu.",""]]},

/* ===================== JEUX VIDÉO ===================== */
{n:"gta ?(6|vi)\\b|grand theft auto (6|vi)",y:"jeu",f:[
 ["GTA VI a été repoussé deux fois : annoncé pour 2025, puis pour le 26 mai 2026, et enfin pour le 19 novembre 2026. Personne ne pouvait l'avoir testé quand tout le monde le déclarait déjà meilleur jeu de l'histoire.","meilleur|sorti|attend|date|quand|nul"],
 ["La première bande-annonce de GTA VI, en décembre 2023, a fait plus de 90 millions de vues en 24 heures, un record pour une vidéo non musicale sur YouTube. Mais une bande-annonce, ce n'est pas un jeu.","meilleur|record"],
 ["GTA VI se déroule à Leonida, une version fictive de la Floride, avec un duo inspiré de Bonnie et Clyde : Lucia et Jason.",""]]},
{n:"gta ?(5|v)\\b|gta",y:"jeu",f:[
 ["GTA V est sorti en 2013, sur PS3. Il a été ressorti sur trois générations de consoles et vendu à plus de 200 millions d'exemplaires. Tu parles d'un jeu qui a plus de dix ans.","meilleur|nouveau|recent|nul"],
 ["GTA Online rapporte encore des centaines de millions de dollars par an grâce aux achats dans le jeu, plus de dix ans après sa sortie.",""]]},
{n:"minecraft",y:"jeu",f:[
 ["Minecraft est le jeu le plus vendu de l'histoire, plus de 300 millions d'exemplaires. Mais le plus vendu n'est pas forcément le meilleur : sinon le meilleur repas du monde serait un hamburger de fast-food.","meilleur|bon","m"],
 ["La première version de Minecraft a été codée par une seule personne, Notch, en quelques jours en 2009. Et le film Minecraft de 2025 a rapporté près d'un milliard de dollars malgré des critiques assassines.","film|nul","p"],
 ["Minecraft n'appartient plus à son créateur depuis 2014 : Microsoft l'a racheté pour 2,5 milliards de dollars.",""]]},
{n:"fortnite",y:"jeu",f:[
 ["Fortnite n'était pas un battle royale au départ : c'était un jeu coopératif contre des zombies, « Sauver le monde ». Le mode battle royale a été ajouté en 2017, après le succès de PUBG.","meilleur|original|nul"],
 ["Fortnite a été retiré de l'App Store d'Apple d'août 2020 à mai 2025, à cause d'une bataille judiciaire entre Epic Games et Apple.","iphone|apple|telephone|portable"],
 ["Fortnite est gratuit, mais Epic Games a dû payer en 2022 une amende record de plus de 500 millions de dollars aux États-Unis, notamment pour des achats déclenchés trop facilement par des enfants.","gratuit|meilleur","m"]]},
{n:"roblox",y:"jeu",f:[
 ["Roblox n'est pas vraiment un jeu : c'est une plateforme lancée en 2006 où les jeux sont créés par les joueurs eux-mêmes. En 2025, plus de 100 millions de personnes s'y connectaient chaque jour.","jeu|meilleur|nul"],
 ["Sur Roblox, la plupart des créateurs ne gagnent presque rien : la plateforme garde la plus grosse part de l'argent dépensé en Robux.","meilleur|argent|robux","m"]]},
{n:"grow a garden",y:"jeu",f:[
 ["Grow a Garden a dépassé 20 millions de joueurs connectés en même temps à l'été 2025, plus que n'importe quel jeu sur Steam. Et il avait été créé par un adolescent de 16 ans.","nul|popul","p"],
 ["Grow a Garden s'est fait dépasser en 2025 par Steal a Brainrot. Sur Roblox, un jeu numéro un l'été peut être oublié à l'automne.","meilleur|popul","m"],
 ["Dans Grow a Garden, l'essentiel du jeu consiste à attendre que les plantes poussent, même quand tu n'es pas connecté. Un jeu où l'on gagne surtout en ne jouant pas.",""]]},
{n:"steal a brainrot",y:"jeu",f:[
 ["Steal a Brainrot a dépassé les 20 millions de joueurs simultanés en 2025 en reprenant les personnages du « brainrot italien », comme Tralalero Tralala ou Tung Tung Tung Sahur.","meilleur|nul|popul"]]},
{n:"grow a egg|grow an egg",y:"jeu",f:[
 ["Sur Roblox, les jeux « grow a… » ont explosé après le succès de Grow a Garden en 2025 : la plupart sont des copies du même principe, faire pousser, attendre, revendre. Ton jeu n'est pas unique, c'est un genre.","meilleur|nul|original"]]},
{n:"brainrot|tralalero|tung tung|bombardiro",y:"jeu",f:[
 ["« Brain rot », le pourrissement du cerveau, a été élu mot de l'année 2024 par le dictionnaire d'Oxford. Les personnages du « brainrot italien » ont pour la plupart été générés par IA en 2025.","nul|meilleur|drole"]]},
{n:"clair obscur|expedition 33",y:"jeu",f:[
 ["Clair Obscur : Expedition 33 a été créé par Sandfall Interactive, un studio français de Montpellier d'une trentaine de personnes, et sacré jeu de l'année aux Game Awards 2025, avec un record de récompenses.","meilleur|nul|francais","p"],
 ["Clair Obscur est un jeu au tour par tour, un genre que beaucoup d'éditeurs jugeaient démodé. Il a fallu un petit studio pour prouver le contraire.","","m"]]},
{n:"silksong|hollow knight",y:"jeu",f:[
 ["Hollow Knight : Silksong a été annoncé en février 2019 et n'est sorti que le 4 septembre 2025, six ans et demi plus tard. Le studio, Team Cherry, ne compte qu'une poignée de personnes en Australie.","meilleur|nul|attend|sorti"],
 ["Le jour de sa sortie, Silksong a attiré tant de joueurs qu'il a fait tomber plusieurs boutiques en ligne, dont Steam et le Nintendo eShop.",""]]},
{n:"switch 2|switch2",y:"jeu",f:[
 ["La Nintendo Switch 2, sortie le 5 juin 2025, s'est vendue à 3,5 millions d'exemplaires en quatre jours, le meilleur démarrage de l'histoire de Nintendo. Si elle était si chère ou si nulle, qui les aurait achetées ?","nul|cher|prix","p"],
 ["La Switch 2 coûte environ 470 euros, bien plus que la première Switch, et beaucoup de ses jeux sont vendus autour de 80 euros. Le prix d'une console, plus celui d'un jeu, et c'est déjà un demi-loyer.","meilleur|bien|genial","m"],
 ["La Switch 2 a été annoncée officiellement en janvier 2025 par une simple vidéo, après des années de rumeurs : Nintendo a mis huit ans à donner une suite à la Switch.",""]]},
{n:"switch|nintendo",y:"jeu",f:[
 ["La première Switch, sortie en 2017, s'est vendue à plus de 150 millions d'exemplaires. Mais la PlayStation 2 reste la console de salon la plus vendue de l'histoire, autour de 160 millions.","meilleur|vend|nul"],
 ["Nintendo a été fondé en 1889… pour fabriquer des cartes à jouer japonaises, les hanafuda. La plus célèbre entreprise de jeux vidéo a plus de 130 ans.",""]]},
{n:"mario kart",y:"jeu",f:[
 ["Mario Kart World, sorti avec la Switch 2 en 2025, permet des courses à 24 joueurs dans un monde ouvert. Mais Mario Kart 8 Deluxe reste le Mario Kart le plus vendu, plus de 60 millions d'exemplaires.","meilleur|nul"]]},
{n:"mario",y:"jeu",f:[
 ["Mario s'appelait d'abord « Jumpman » dans Donkey Kong, en 1981, et il était charpentier, pas plombier.","plombier|meilleur|nul"],
 ["Super Mario Bros. Le Film a rapporté plus de 1,3 milliard de dollars en 2023, malgré des critiques mitigées.","film"]]},
{n:"zelda",y:"jeu",f:[
 ["Dans The Legend of Zelda, le héros ne s'appelle pas Zelda : c'est Link. Zelda, c'est la princesse.","zelda est|heros|joue"],
 ["Tears of the Kingdom s'est vendu à 10 millions d'exemplaires en trois jours en 2023.","meilleur|nul","p"]]},
{n:"pokemon|pikachu",y:"jeu",f:[
 ["Pokémon est la franchise de divertissement la plus rentable de l'histoire, devant Mickey et Star Wars. Pokémon Légendes Z-A, sorti en octobre 2025, se passe à Illumis, une ville inspirée de Paris.","meilleur|nul|paris"],
 ["Le premier Pokémon jamais dessiné n'est ni Pikachu ni Bulbizarre : c'est Rhinoféros.","premier|pikachu"],
 ["Pikachu n'était pas censé être la mascotte : c'est le succès du dessin animé qui l'a imposé, devant Mélofée.","pikachu|meilleur"]]},
{n:"call of duty|\\bcod\\b|black ops|warzone",y:"jeu",f:[
 ["Call of Duty sort un nouvel épisode presque chaque année depuis 2005. Black Ops 7, sorti en novembre 2025, a démarré nettement moins fort que prévu face à Battlefield 6.","meilleur|nul"]]},
{n:"battlefield",y:"jeu",f:[
 ["Battlefield 6, sorti le 10 octobre 2025, s'est vendu à plus de 7 millions d'exemplaires en trois jours, le meilleur lancement de l'histoire de la série.","meilleur|nul","p"]]},
{n:"fifa|ea fc|ea sports|fc ?2[4-7]",y:"jeu",f:[
 ["Le jeu ne s'appelle plus FIFA depuis 2023 : EA et la FIFA se sont séparés, et la série est devenue EA Sports FC. En 2025, EA a accepté d'être racheté pour 55 milliards de dollars par un groupe d'investisseurs mené par le fonds souverain saoudien.","meilleur|nul|fifa"]]},
{n:"league of legends",y:"jeu",f:[
 ["League of Legends est sorti en 2009 et reste l'un des jeux les plus joués au monde. L'équipe sud-coréenne T1 a été championne du monde en 2023, 2024 et 2025.","meilleur|nul"]]},
{n:"valorant",y:"jeu",f:[
 ["Valorant, sorti en 2020 par Riot Games, est souvent accusé de copier Counter-Strike… qui lui-même était au départ un simple mod de Half-Life, créé par deux étudiants.","meilleur|nul|original"]]},
{n:"counter.?strike|\\bcs ?2\\b|csgo|cs go",y:"jeu",f:[
 ["Counter-Strike était au départ un simple mod de Half-Life, créé en 1999 par deux étudiants. Aujourd'hui, ses objets virtuels s'échangent pour des milliards de dollars.","meilleur|nul"]]},
{n:"elden ring|nightreign",y:"jeu",f:[
 ["Elden Ring a été élu jeu de l'année aux Game Awards 2022, et George R. R. Martin, l'auteur de Game of Thrones, a écrit une partie de son univers.","meilleur|nul|dur|difficile"]]},
{n:"baldur",y:"jeu",f:[
 ["Baldur's Gate 3, jeu de l'année 2023, a été développé en grande partie à Gand, en Belgique, par Larian Studios, après plusieurs années d'accès anticipé.","meilleur|nul"]]},
{n:"astro bot",y:"jeu",f:[
 ["Astro Bot a été élu jeu de l'année aux Game Awards 2024, devant des jeux au budget bien plus gros.","meilleur|nul"]]},
{n:"game awards|jeu de l'annee|goty",y:"jeu",f:[
 ["Aux Game Awards, le jeu de l'année a été Elden Ring en 2022, Baldur's Gate 3 en 2023, Astro Bot en 2024 et Clair Obscur : Expedition 33 en 2025.",""]]},
{n:"ps5|playstation|sony",y:"jeu",f:[
 ["La PS5 est sortie en novembre 2020 mais a été en pénurie pendant près de deux ans à cause de la crise des puces électroniques. Et son prix a augmenté au lieu de baisser, chose rare pour une console.","meilleur|nul|cher|prix"],
 ["La PlayStation est née d'une trahison : Sony devait fabriquer un lecteur CD pour Nintendo, qui a annulé le partenariat en 1991. Sony a alors créé sa propre console.",""]]},
{n:"xbox|game pass|microsoft",y:"jeu",f:[
 ["En 2025, Microsoft a sorti plusieurs de ses jeux Xbox sur PlayStation et Switch, et a fortement augmenté le prix du Game Pass Ultimate. Même Xbox ne croit plus vraiment à l'exclusivité Xbox.","meilleur|nul|cher"]]},
{n:"steam|valve",y:"jeu",f:[
 ["Steam a dépassé les 40 millions de joueurs connectés en même temps en 2025. Et Valve a annoncé en novembre 2025 la Steam Machine, sa propre console-PC.","meilleur|nul"]]},
{n:"monster hunter",y:"jeu",f:[
 ["Monster Hunter Wilds s'est vendu à 8 millions d'exemplaires en trois jours en février 2025, le meilleur lancement de l'histoire de Capcom… avant que les ventes ne ralentissent fortement, en partie à cause de ses problèmes de performances sur PC.","meilleur|nul"]]},
{n:"assassin'?s creed",y:"jeu",f:[
 ["Assassin's Creed Shadows, sorti en mars 2025 après plusieurs reports, se déroule dans le Japon féodal et met en scène Yasuke, un samouraï africain qui a réellement existé.","meilleur|nul"]]},
{n:"ghost of (yotei|tsushima)",y:"jeu",f:[
 ["Ghost of Yōtei, sorti en octobre 2025, se passe à Hokkaido en 1603 avec une héroïne, Atsu, et non plus Jin Sakai, le héros de Ghost of Tsushima.","meilleur|nul"]]},
{n:"death stranding|kojima",y:"jeu",f:[
 ["Death Stranding 2, sorti en juin 2025, est signé Hideo Kojima, le créateur de Metal Gear Solid, qui a quitté Konami en 2015 après un conflit retentissant.","meilleur|nul"]]},
{n:"hades",y:"jeu",f:[
 ["Hades II est resté plus d'un an en accès anticipé avant sa sortie complète en septembre 2025. Le premier Hades a été le premier jeu vidéo à remporter un prix Hugo, une récompense de littérature de science-fiction.","meilleur|nul"]]},
{n:"resident evil",y:"jeu",f:[
 ["Resident Evil Requiem, neuvième épisode principal de la série, est sorti le 27 février 2026, près de trente ans après le premier Resident Evil.","meilleur|nul|peur"]]},
{n:"tetris",y:"jeu",f:[
 ["Tetris a été inventé en 1984 par Alexeï Pajitnov, un ingénieur soviétique, qui n'a touché aucun droit pendant plus de dix ans. Et fin 2023, un Américain de 13 ans a été le premier humain à « finir » Tetris en faisant planter le jeu.","meilleur|nul|vieux"]]},
{n:"pac.?man",y:"jeu",f:[
 ["Pac-Man devait s'appeler Puck-Man, mais le nom a été changé aux États-Unis de peur que des petits malins grattent le P sur les bornes d'arcade.",""]]},
{n:"clash of clans|clash royale|brawl stars|supercell",y:"jeu",f:[
 ["Supercell, le studio finlandais de Clash of Clans et Brawl Stars, est contrôlé par le chinois Tencent depuis 2016. Et il annule la grande majorité des jeux qu'il teste.","meilleur|nul"]]},
{n:"subway surfers",y:"jeu",f:[
 ["Subway Surfers a été le premier jeu à dépasser le milliard de téléchargements sur le Google Play Store.","meilleur|nul"]]},
{n:"genshin",y:"jeu",f:[
 ["Genshin Impact est gratuit, et pourtant il a rapporté plus d'un milliard de dollars sur mobile en moins de six mois. Gratuit, vraiment ?","gratuit|meilleur|nul"]]},
{n:"rocket league",y:"jeu",f:[
 ["Rocket League est la suite d'un jeu de 2008 au nom imprononçable : Supersonic Acrobatic Rocket-Powered Battle-Cars.","meilleur|nul"]]},
{n:"stardew",y:"jeu",f:[
 ["Stardew Valley a été développé entièrement par une seule personne, Eric Barone, pendant plus de quatre ans.","meilleur|nul"]]},
{n:"\\bdoom\\b",y:"jeu",f:[
 ["Doom a tourné sur des calculatrices, des frigos connectés et même l'écran d'un test de grossesse. Doom: The Dark Ages, sorti en mai 2025, est un préquel de la série.","meilleur|nul"]]},
{n:"among us",y:"jeu",f:[
 ["Among Us est sorti en 2018 dans l'indifférence totale. Il a fallu attendre 2020 et les streamers pour qu'il explose.","meilleur|nul"]]},
{n:"jeux? video|gamer|gaming|manette",y:"jeu",f:[
 ["Le jeu vidéo rapporte plus d'argent chaque année que le cinéma et la musique enregistrée réunis.","nul|inutile","p"],
 ["L'Organisation mondiale de la santé reconnaît le « trouble du jeu vidéo » comme une maladie depuis 2019.","meilleur|bien","m"]]},

/* ===================== SPORT ===================== */
{n:"\\bpsg\\b|paris saint.germain|paris sg",y:"sport",f:[
 ["Le PSG appartient depuis 2011 à un fonds du Qatar, qui a dépensé plus d'un milliard et demi d'euros en transferts. Avant ce rachat, le club n'avait gagné que deux championnats de France.","meilleur|riche|champion","m"],
 ["Le PSG a gagné plus de dix championnats de France depuis 2013. Difficile de le traiter de nul.","nul","p"],
 ["Le PSG a remporté sa première Ligue des champions en mai 2025 en écrasant l'Inter Milan 5-0 en finale, le plus gros écart de l'histoire pour une finale de C1. Mais il avait attendu 55 ans depuis sa création.","meilleur|nul|gagn|champion"]]},
{n:"\\bom\\b|olympique de marseille",y:"sport",f:[
 ["L'OM a été le seul club français vainqueur de la Ligue des champions de 1993 à 2025, jusqu'à ce que le PSG le rejoigne. « À jamais les premiers », mais plus les seuls.","meilleur|nul|champion|premier"]]},
{n:"real madrid",y:"sport",f:[
 ["Le Real Madrid a gagné la Ligue des champions 15 fois entre 1956 et 2024, un record. Mais en 2025, il a été éliminé en quart de finale par Arsenal.","meilleur|nul"]]},
{n:"barca|barcelone|fc barcelona",y:"sport",f:[
 ["Le FC Barcelone appartient à ses socios, ses supporters membres, et non à un milliardaire. Mais il a dû vendre une partie de ses futurs droits télé pour éponger ses dettes.","meilleur|nul|riche"]]},
{n:"coupe du monde|mondial",y:"sport",f:[
 ["La Coupe du monde 2026, organisée par les États-Unis, le Canada et le Mexique, est la première à 48 équipes et 104 matches. La toute première, en 1930, ne comptait que 13 équipes.","E|meilleur|2026"],
 ["La Coupe du monde 2034 aura lieu en Arabie saoudite, et celle de 2030 sur trois continents à la fois.",""]]},
{n:"jeux olympiques|\\bjo\\b|olympique",y:"sport",f:[
 ["Aux JO de Paris 2024, les États-Unis et la Chine ont fini à égalité avec 40 médailles d'or ; la France a terminé 5e avec 16 titres, son meilleur résultat depuis 1900.","meilleur|france|gagn"],
 ["Aux Jeux olympiques antiques, les athlètes concouraient nus, et les femmes mariées n'avaient pas le droit de regarder.",""]]},
{n:"ballon d'or",y:"sport",f:[
 ["Le Ballon d'or 2025 a été remporté par Ousmane Dembélé, celui de 2024 par Rodri. Lionel Messi détient le record avec 8 trophées.","meilleur"]]},
{n:"formule 1|\\bf1\\b",y:"sport",f:[
 ["En 2025, Lando Norris a été sacré champion du monde de F1 avec McLaren, mettant fin à quatre titres consécutifs de Max Verstappen.","meilleur|nul"]]},
{n:"nba|basket",y:"sport",f:[
 ["Le basket a été inventé en 1891 par James Naismith… avec des paniers à pêches : il fallait récupérer le ballon à l'échelle après chaque panier.","meilleur|nul"]]},
{n:"tour de france|velo|cyclisme",y:"sport",f:[
 ["Lors du deuxième Tour de France, en 1904, plusieurs coureurs ont été disqualifiés, notamment pour avoir pris le train.","meilleur|nul"]]},

/* ===================== CULTURE ET TECHNOLOGIE ===================== */
{n:"stranger things",y:"cult",f:[
 ["Stranger Things s'est achevée le 31 décembre 2025, avec un dernier épisode diffusé aussi au cinéma. Les « enfants » de la série avaient presque tous plus de 20 ans à la fin.","meilleur|nul"]]},
{n:"squid game",y:"cult",f:[
 ["Squid Game est la série Netflix la plus regardée de l'histoire. Son créateur avait écrit le scénario en 2008 et l'a vu refusé pendant dix ans.","meilleur|nul"]]},
{n:"kpop demon hunters|golden|k.?pop",y:"cult",f:[
 ["KPop Demon Hunters est devenu en 2025 le film le plus regardé de l'histoire de Netflix, et sa chanson « Golden » a été numéro un aux États-Unis.","meilleur|nul"]]},
{n:"one piece",y:"cult",f:[
 ["One Piece est le manga le plus vendu de l'histoire, plus de 500 millions d'exemplaires, et Eiichirō Oda le dessine depuis 1997 sans l'avoir terminé.","meilleur|nul|fin"]]},
{n:"avatar",y:"cult",f:[
 ["Avatar, de James Cameron, reste le film le plus rentable de l'histoire, plus de 2,9 milliards de dollars, devant Avengers: Endgame.","meilleur|nul"]]},
{n:"marvel|avengers",y:"cult",f:[
 ["Avengers: Endgame a été le plus gros succès de l'histoire du cinéma en 2019… avant qu'Avatar reprenne la première place en 2021, grâce à une ressortie en Chine.","meilleur|nul"]]},
{n:"harry potter",y:"cult",f:[
 ["Le premier Harry Potter a été refusé par une douzaine d'éditeurs avant d'être publié en 1997, à seulement 500 exemplaires.","meilleur|nul"]]},
{n:"chatgpt|openai|intelligence artificielle|\\bia\\b",y:"cult",f:[
 ["ChatGPT a atteint 100 millions d'utilisateurs deux mois après sa sortie, en novembre 2022. Mais une IA peut inventer des faits avec un aplomb parfait : on appelle ça des hallucinations.","meilleur|intelligent|nul"]]},
{n:"iphone|apple",y:"cult",f:[
 ["Le premier iPhone, en 2007, n'avait ni App Store, ni caméra frontale, ni copier-coller.","meilleur|nul"]]},
{n:"tiktok",y:"cult",f:[
 ["TikTok est interdit en Inde depuis 2020, et une loi américaine votée en 2024 exigeait que son propriétaire chinois cède ses activités aux États-Unis.","meilleur|nul|interdit"]]},
{n:"youtube|youtubeur",y:"cult",f:[
 ["La première vidéo YouTube, « Me at the zoo », dure 19 secondes et a été publiée en avril 2005 par l'un des fondateurs du site.","meilleur|nul"]]},
{n:"netflix",y:"cult",f:[
 ["Netflix a commencé en 1997 en louant des DVD par la poste. En 2000, ses fondateurs ont proposé de vendre l'entreprise à Blockbuster pour 50 millions de dollars ; Blockbuster a refusé, puis a fait faillite.","meilleur|nul"]]},

/* ===================== ÉLECTIONS EN GÉNÉRAL ===================== */
{n:"election|elections|presidentielle|vote|voter|democratie|president|presidente",y:"gen",f:[
 ["La Nouvelle-Zélande a été le premier pays à donner le droit de vote aux femmes, en 1893. La France ne l'a fait qu'en 1944, et la Suisse en 1971 au niveau fédéral.","femme|vote|democratie"],
 ["Le vote est obligatoire dans une vingtaine de pays, dont la Belgique, l'Australie et le Brésil. Ailleurs, l'abstention peut décider d'une élection.","vote|obligatoire|abstention"],
 ["En 2024, près de la moitié de l'humanité a été appelée aux urnes : plus de 70 pays ont voté, un record historique. Et pourtant, beaucoup de ces scrutins n'étaient ni libres ni équitables.","E"],
 ["Dans beaucoup de pays, comme l'Allemagne, l'Italie ou l'Inde, le président n'est pas élu par le peuple et a surtout un rôle symbolique : le vrai pouvoir est au chef du gouvernement.","presiden"]]}
]};
