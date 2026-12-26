# The Legend of Zelda: Gulls of Life — notes de travail

Suite de Link's Awakening (Marine revenue en mouette) sur le moteur d'Oracle of Ages.
Ne pas dévoiler le twist de l'histoire à Denis : il veut le découvrir en jouant.

## Dépôts
- Ce dépôt : textes (`story/`), dessins (`art/`), outils (`tools/`), scripts de build.
- `oracles-disasm/` : fork soaresden/oracles-disasm, branche `hack/gulls-of-life`, partie de
  `upstream/hack-base` (Stewmath). Nos ajouts sont marqués `BALLADE` dans le code.
- `tools-build/wla-dx` : WLA-DX v10.6 (ici une jonction vers ZeldaOracleCombinedFR).

## Compiler et tester
- `./build.sh` (Git Bash) régénère textes + sprites puis compile -> `out/gulls_of_life.gbc`.
  La 1re compilation prend ~25 min (compression de toutes les salles), ensuite quelques secondes.
- `python tools/check_text.py` avant de compiler : 16 caractères par ligne au maximum.
- `python tools/play.py "SCENARIO" DOSSIER` : PyBoy avec `sound_emulated=True` (obligatoire).
  Nouvelle partie depuis le boot : `w900 start w120 start w60 a w60 a w80 a w10 start w20 a w60 a w60 a`
  (titre, fichier 1, NEW GAME, nom « A », OK, vitesse du texte).
- Adresses RAM : `oracles-disasm/ages.sym` (ex. w1Link=$d000, wcc50=$cc50, wDisabledObjects=$cc8a).
- La Retroid de Denis (Batocera) : `python tools/retroid.py` copie sa sauvegarde (.srm), ses save
  states et leurs images dans retroid/ à la racine (dernier/ + une copie datée ; pas dans git) et fait
  retroid/planche.png (où il en est) ; `--zip` envoie le zip du jeu dans roms/gbc/ (l'ancien
  est gardé dans retroid/zips/). Par le partage `\\BATOCERA\share` (sans mot de passe ; le SSH
  refuse les clés : /userdata est en exFAT). **Seulement quand Denis le demande** (« va piocher »,
  « envoie le zip ») : pas de tâche automatique, il l'a refusé.

## Menu de test caché (pour tester les niveaux sans tout rejouer)
- Dans le jeu : à l'écran titre, **TENIR HAUT 5 secondes** (petit son de secret), puis Start et un
  fichier (ou NEW GAME). La partie commence dans une pièce vide (3:9f, copie de l'auberge :
  story/salles/debug.txt) : la langue, l'île (1-8), puis Plage / Ville / Donjon / Fin, et pour
  Donjon : Entrée / M-boss / Boss. Link part avec les objets et les drapeaux de l'histoire, comme
  s'il avait tout joué avant. Une étape pas encore construite : son d'erreur, retour à l'île.
- Invisible pour un joueur : le code est en SRAM $bff2 (BALLADE_DEBUG_CODE), effacé à chaque écran
  titre et à chaque début de partie ; HAUT tenu moins de 5 s ne fait rien.
- Code : code/ages/balladeDebug.s (INTERAC_BALLADE_DEBUG $ec ; textes TX_5af0-f3, les mêmes dans
  les deux langues). Les boîtes d'Ages n'affichent que 2 lignes : 8 choix au plus, et le premier
  choix d'une ligne doit avoir un espace devant. **Pour chaque nouvelle île** : remplir sa ligne de
  `debugEntries` (6 moments : nombre d'étapes, groupe, salle, case, liste en plus) et ajouter ses
  étapes à `debugMilestones` (objets, essence, réceptacle, drapeaux), dans l'ordre du jeu.
- Une boîte de texte demandée pendant l'arrivée dans une salle est refusée : attendre que
  wScrollMode ait le bit 0 (textThreadStart).
- PyBoy : `tools/debug_menu.py` (classe Game : `g.level(île, 'Boss', 'fr')`, `g.choose`,
  `g.where()`...) ; `python tools/test_niveaux.py DOSSIER [ÎLE...]` teste chaque niveau construit
  (arrivée, objets, drapeaux, un petit bout de jeu) + que le menu reste caché, et fait une planche
  DOSSIER/planche.png. Un choix ne se valide qu'une fois le curseur prêt (w7SelectedTextPosition,
  banque 7 de la WRAM, non nul).
- Dernière planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/niveaux.png

## Chapitre 2 : Hameau-Grelot (île 2)
- Fin du chapitre 1 (au port, après « À l'abordaaaage ! ») : Marine lit le vent (TX_5a54) ;
  GLOBALFLAG_BALLADE_RAFT ($50) et GLOBALFLAG_BALLADE_ISLAND2 ($51). Drapeaux globaux à nous :
  $50-$7f (Ages s'arrête à $4f), constants/common/globalFlags.s. Parties de la v1.0/1.1 déjà
  finies : INTERAC_BALLADE_OBJECT $02 (1:ab, 9b, 99) rattrape la scène.
- INTERAC_BALLADE_OBJECT ($ed, code/ages/balladeObjects.s, une section à part) : tous nos objets
  ASM, un sous-type par objet ; images dans art/objets.txt -> spr_ballade_objects (gfx $e3, image n
  = tuiles 4n à 4n+3, tools/make_sprites.py) ; animations des villageois (image fixe).
  $00 le Bateau-Rondin, $01 Marine parle en entrant (@arrivalTexts : groupe, salle, texte,
  drapeau global appris), $02 rattrapage, $03 le grelot de la grotte.
  Piège : objectAddToAButtonSensitiveObjectList prend `de` = Interaction.pressedAButton.
- Le Bateau-Rondin (1:99 la Brume, 1:31 Grelot) : A -> Marine propose les îles repérées
  (TX_5a50-52 selon leur nombre), fondu vers la jetée (table `jetties`). Boîte de collision large
  (il flotte à coté du ponton).
- L'île : story/salles/ile_grelot.txt, écrans 1:00-33, décor 7b = copie du décor 00 (Lynna du
  présent) marquée « passé » (TILESETFLAG_PAST : symbole de l'époque, carte), son Songe 7c
  (tools/make_songe.py, REEL et SONGE ; en-tête de palette $d0, PALH_TITLE reste $cf).
  Les groupes 0 et 2, 1 et 3 partagent leurs drapeaux de salle (wPresentRoomFlags / wPastRoomFlags).
- Intérieurs (story/salles/grelot_interieurs.txt) : boutique de Pépin 3:20 (copie de 3:5e ;
  roomGfxChanges.s `$20 $04` pour les prix), maison de Lila 3:21, école 3:22, Lila du Songe 2:21,
  la grotte de la Boîte 5:b0 (décor 58). Portes : warpSources.s / warpDestinations.s (BALLADE).
- Bombes : la boutique de Pépin vend les premières (shopItem.s : plus besoin d'en avoir déjà).
  Dans Oracles, le bouton des bombes en fait tenir une au-dessus de la tête ; un 2e appui la lance.
- Pouvoir de Marine (GLOBALFLAG_BALLADE_MARINE_BOMB $58, appris dans la grotte) : Link tient une
  bombe, Select -> balladeMarine.checkBombPower (appelé par bank2.s à la 1re image de l'appui) ->
  INTERAC_MARINE $06 (bombCarrier) emporte la bombe BALLADE_CARRY_FRAMES images droit devant, la
  lâche, revient. Le grelot ($03) sonne si une bombe explose à moins de 24 pixels : drapeau $40
  de la salle, cases du pont (@bridges) avec setTile.
- Test : python tools/test_grelot.py DOSSIER (radeau aller-retour, bombes, falaise, grotte,
  Marine, grelot, pont). Planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/grelot.png
- tools/check_edges.py [--fix] PLAN vérifie les bords de n'importe quel plan (piquets f7 pour 7b).
- Lila (INTERAC_BALLADE_OBJECT $04, 3:21) : Sire Bouchon = l'objet d'échange 0 d'Ages (la pendule ;
  icône art/sire_bouchon.txt dans spr_quest_items_1, TX_005a / TX_0909), dans le coffre de la grotte
  (TREASURE_OBJECT_TRADEITEM_0c, apparition $38). Rendu -> GLOBALFLAG_BALLADE_LILA_ASLEEP ($59) ; le
  lit de sa maison (link.s, comme l'auberge) mène à son rêve 2:21 : Lila ($05) et le Coffre à Jouets
  ($06, « Entrer ? » -> l'entrée du donjon 2, @dungeonEntrance). Habitants en ASM : npcInit,
  npcCheckTalk, npcSay, npcWaitText (balladeObjects.s).
- Le Carnet des Rêves = l'objet $12 d'Ages (inutilisé) : itemUsageTables.s, parentItemUsage.s ->
  parentItemCode_carnet (harpFluteParent.s) -> balladeObjects.readCarnet (une page par nombre d'îles
  sauvées : TX_5a60, 5a61...) ; icône art/carnet.txt (à la place de l'air des Échos, $a3-$a4),
  nom TX_0942, reçu TX_0072. Donné par l'aubergiste pendant le tour du village ; parties anciennes :
  INTERAC_BALLADE_OBJECT $07 dans l'auberge. La banque des scripts ($0c) est pleine : les nouveaux
  habitants sont en ASM.
- Le Songe de l'île 2 (story/iles.md ; balladeObjects.s twins / hidingTwin / kite / dreamComment) :
  Tic $3c et Tac $3d (1:20) ; leur parler -> GLOBALFLAG_BALLADE_CACHE ($63). Un jumeau caché $3e
  (spr_ballade_grelot $e8, art/grelot.txt) dans 0:10, 0:02, 0:23, 0:01, 0:13 (twinRooms) : A ->
  drapeau $40 de la salle du Songe (groupe 0) ; les cinq : Tic donne le quart de cœur (ROOMFLAG_ITEM
  de 1:20). Le cerf-volant $3f (1:01 muet, 0:01 parle et donne les cachettes). Marine $40 (drapeau
  $80) : le jeu de l'oie (0:11, songe.txt), le pont-levis (0:13). 1:13 : le château sur un îlot,
  la douve sans pont ; 0:13 : le ponton 1d/1e ; la Lanterne sur l'îlot -> le Réel : le coffre (3,6),
  chestGroup1Data. Piège : roomGfxChanges.s chargeait l'arbre à voyager d'Ages en 0:13 (et 0:c1,
  1:c1 : le lac de glace) : ses tuiles dessinent un rond par-dessus le décor ; retirés.
- Test : python tools/test_songe_grelot.py DOSSIER (Tic et Tac, le cerf-volant, les cinq cachettes,
  le pont-levis et le coffre, le jeu de l'oie, le quart de cœur).
  Planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/songe_grelot.png

## Le Coffre à Jouets (donjon 2)
- story/salles/coffre.txt : les salles du 2e donjon d'Ages (groupe 4, $2b-$3b), décor 37 (le Donjon
  des Ailes), dungeon02LayoutCoffre (dungeonData02, un étage). Entrée 4:39 depuis le Coffre à
  Jouets du rêve de Lila (INTERAC_BALLADE_OBJECT $06, warp direct) ; sortie -> 2:21.
  INTERAC_DUNGEON_STUFF $00 (nom du donjon, remise à zéro des cristaux) ne marche qu'au chargement
  d'une partie : nos entrées utilisent INTERAC_BALLADE_OBJECT $09 (même rôle, TX_0200 + donjon).
- Chemin : Zols (clé 1 qui tombe, $12 $01) ; porte à clé -> hall ; soldats (volet $1e $09) ->
  coffre du Boomerang-Toupie ($12 $02, TREASURE_OBJECT_BOOMERANG_04) ; grelot de 4:34 (Marine,
  pont @bridges, clé 2) ; cristal 4:2d (PART_SWITCH $01 -> $24 $01 -> volet $1e $07), le boomerang
  L1 porte à ~4 cases (65 pixels) ; Soldat de Plomb = l'Armos Warrior (objets de la salle 4:80,
  TX_2f01-02 traduits) -> clé du boss ; porte du boss -> antichambre 4:2e ; l'échelle (colonne 4)
  monte dans 4:2b (défilement latéral) : Pantin-Sans-Fil = la Head Thwomp d'Ages (ses objets
  d'origine gardés dans objets.txt) + Marine ($01, TX_5a63).
- Pantin-Sans-Fil : une bombe entrée dans sa bouche (y $50, x $78, à 12 pixels près) quand son
  visage est rouge (ou passe au rouge) lui coûte un cœur (4 cœurs) ; il tourne plus vite à chaque
  coup (visage 26/23/20/17 images, transition 11/10/8/7). En défilement latéral, Marine monte
  (3 pixels par image) : la lancer 1 à 16 images après le passage au violet marche à tous les
  niveaux (« la bombe prête, lance-moi dès qu'il devient violet »). Après sa mort : cœur, échelles ;
  l'essence apparaît dans l'antichambre (INTERAC_BALLADE_OBJECT $08) -> réveil chez Lila (3:21).
- Test : python tools/test_coffre.py DOSSIER (tout le donjon, ennemis retirés sauf le boss).
  Planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/coffre.png

## Chapitre 3 : la Lagune des Serments (île 3)
- story/salles/ile_lagune.txt (1:04-37, décor 18 ; Songe 7e) : un fer à cheval de sable autour
  d'une lagune ; lagune = $fa (TILETYPE_WATER : on y nage avec les Palmes), mer = $fc (SEAWATER :
  on s'y noie sans le costume de sirène, et on ne peut pas y changer d'écran) ; un récif de rochers
  $f4 (solides) sépare les deux ; l'îlot du sud (1:35-36) ne s'atteint qu'à la nage. Briques de
  rivage du décor 18 : convexes 20 21 22 26 27 28 24 2a, coins rentrants 29 (eau en bas à droite)
  et 2b (en bas à gauche) ; il n'en existe PAS pour l'eau en haut à gauche / à droite : éviter ces
  formes. Le plan a été tracé d'une grande carte 40 x 32 avec rivages automatiques (script jetable).
- Portes (tuiles $dc-$df, $ed-$ef dehors) : maison 1:06 -> 3:23, club 1:17 -> 3:24, grotte des
  amoureux 1:27 -> 5:b1 (coffre de 50 rubis). Les warps / roomGfxChanges / roomTileChanger d'Ages
  sur 0:/1:04-37 sont commentés (« la Lagune des Serments »). Dans le Songe, portes fermées.
- L'énigme du Songe : Gaspard (INTERAC_BALLADE_OBJECT $11) a jeté une bouteille, restée sur l'îlot
  de 1:15 ; dans le Songe (0:14-0:15, story/salles/songe.txt) la lagune s'ouvre en deux (fe/ff,
  fond 1a/1b) jusqu'à elle ($12 : l'objet d'échange 1, le papier à lettres d'Ages renommé
  « Bouteille », TX_005b / TX_090a). Gaspard la reprend et donne les Palmes de Zora (TX_0031,
  TX_0918). Héloïse $0e, Bulle $0f (une Zora), le facteur $10 : habitants à deux répliques
  (masque d'essence $04). Le Récif Murmurant (1:36) : un totem dont la bouche (dd) sera l'entrée
  du donjon 3 ; Marine ne suit pas sous l'eau (TX_5a7b).
- Le noctambule se recharge dans une maison du Songe (groupe 2 : objectLoading.s le remet à zéro au
  chargement de la salle ; dehors, INTERAC_BALLADE_DREAM_FX repart de 7 s). L'auberge du Songe
  (2:9e, DREAM_FX $01) compte quand même : on y arrive en dormant (Denis, 23 octobre 2026).
- Le noctambule (7 s dans le Songe) : Link ne se réveille pas sur le fond de la mer ouverte, ni
  pendant un défilement d'écran (sinon : réveil dans l'eau profonde du Réel, noyades jusqu'au
  game over) ; la Lanterne refuse de marcher sur ce fond (harpFluteParent.s).
- Musique : $25 (music/lagune.txt) ; le Récif : $18 (music/recif.txt).
- Test : python tools/test_lagune.py DOSSIER (tout le chapitre jusqu'aux Palmes, la nage, les
  habitants ; un saut g.warp depuis un intérieur rend la Lanterne muette : sortir par la porte).
  Planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/lagune.png

## Le Récif Murmurant (donjon 3)
- story/salles/recif.txt (plans tirés d'un script jetable) : groupe 5, les salles de la Grotte des
  Sirènes d'Ages côté passé ; décors 3c (sec) et 3d (sous l'eau) passés à l'index de donjon 3
  (tilesets.s, b0 $2c -> $23). dungeon03LayoutRecif, deux étages : B1 2d / 30 2e 35 ; 1F 37 36 39 /
  3a 3b 38 3c 3d / 3e 3f 40 / 44. Entrée : la bouche du visage de corail (1:36, dd) -> 5:44 $97 ;
  sortie -> 1:36 $44. Link est seul : Select ne fait rien (marineTalk, checkBombPower : donjon 3).
- Plonger : B en nageant sur fc (il faut les Écailles de Sirène = TREASURE_MERMAID_SUIT) ->
  l'étage du dessous, même case ; remonter : B sur une case autorisée par underwaterSurfaceData.s
  (salles 5:30 lignes 8-9 colonnes 1-6, 5:35 lignes 1-4 colonnes 12-13, 5:2d : bitmaps d'Ages
  gardés, nos plans les respectent). Ailleurs dans un donjon, on ne remonte pas. Sous l'eau, les
  passages ouest / est font trois cases (Link glisse).
- Vire = le mini-boss (la Baudroie d'iles.md, l'Angler Fish, demande les graines odorantes et une
  salle à défilement latéral à sec : abandonnée). Il apparaît quand Link s'avance au milieu.
  Textes TX_2f12-2f18 réécrits (plus de Veran). Son coffre : les Écailles ($12 $02).
- La Murène du Silence = Octogon d'Ages, dans ses salles d'origine (5:36 surface, 5:2d dessous ;
  porte de droite de 5:36 murée), préparé par $90 $0f dans l'antichambre 5:38 ; script de mort
  $20 $01 (dungeonScript_bossDeath du donjon 3) ; l'essence apparaît dans sa salle (objet $08,
  drapeau $80 de 5:36) ; elle ramène sur la plage des bouteilles (1:35) : fin du chapitre 3
  (@endings : 1:35 puis 3:23), Mont-Braise repéré (GLOBALFLAG_BALLADE_ISLAND4).
- Une seule petite clé (les serpents de 5:3e) : la porte de Vire. La porte nord du hall (vers
  l'antichambre) est une porte du boss (74) : en porte à clé, on pouvait y dépenser la clé 1 et
  rester bloqué sans les Écailles (Denis, 23 octobre 2026) ; l'ancien coffre de la clé 2 (5:3d)
  donne des rubis. La première fois en 5:39, un texte explique les coquillages (TX_5b65).
- Les coquillages-échos (5:39, INTERAC_BALLADE_OBJECT $13) : briques $11 ; A (ou B) face au grand
  (ligne 2, colonne 7) : il chante l'ordre (flûtes de Ricky, Dimitri, Moosh) ; toucher les petits
  dans cet ordre -> setTile du coffre de la clé du boss ($8b), drapeau $40 de la salle.
- Pièges : objets.txt ne doit avoir qu'UNE liste par salle (la 2e remplaçait la 1re : make_rooms
  refuse maintenant) ; arrivalTalk et la fin de chapitre (étape 0) utilisent tous deux le drapeau
  $40 de la salle : ne pas les mettre dans la même salle.
- Test : python tools/test_recif.py DOSSIER (tout le donjon, ennemis et boss retirés ; sous l'eau,
  swim_to : petits coups de bouton, Link glisse).
  Planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/recif.png

## Chapitre 4 : Mont-Braise (île 4)
- story/salles/ile_braise.txt (1:08-3c, 5 x 4 ; tracé par un script jetable) : décor 1e (la Crête
  Roulante d'Ages, passé) ; son Songe = le décor 06 (à la place de la ville de Symétrie en ruine :
  make_songe.py, l'entrée 0x06 de tilesets.s est sur une ligne avec « ; Tileset 0x06 »).
- Les couleurs du volcan (Denis : « pas de rouge, orange, jaune ») : le Réel a son en-tête de
  palette PALH_BRAISE ($e1, make_songe.py : volcano() ; l'entrée 0x1e de tilesets.s est sur une
  ligne) ; le Songe = dream(volcano()) un peu moins bleuté. Presque tout le décor est en palette 4 ;
  l'eau (palette 6) reste de l'eau. La palette 5 (inutilisée) = la lave (PALETTE_OVERRIDES).
- La lave : brique 9f (libre ; PAS e0-e8, qui sont les courants et la lave d'Ages dans
  tileTypeMappings.s) : dans le Réel, l'eau aux couleurs de la palette 5, solide ; dans le Songe
  ($06), de la pierre froide où l'on marche. Le noctambule ne réveille pas Link dessus
  (balladeDreamFx.s) ; la Lanterne y renvoie Link (la case d'arrivée est bloquée).
  Passages : nord / sud colonnes 4-5, est / ouest lignes 3-4. Rochers c0 : Bracelet de force
  (garder le bouton face au rocher et tirer) -> sol 3a. La mine (1:28, dd) -> 5:b2 (un coffre).
- La quête (Denis : « beaucoup trop simple ») : Pinceau (1:19, balladeObjects.painter, $15) ne
  peint que le volcan, ses couleurs ont séché : il lui en faut trois (drapeaux de 1:19 : $02 jaune,
  $04 orange, $80 rouge ; jamais $01 = ROOMFLAG_LAYOUTSWAP ni $08 dehors). Le jaune : le cristal de
  soufre au milieu de la source chaude (1:1b, $45 : à la nage, les Palmes). L'orange : le foyer de
  la forge de Brasia (1:2a, $46 : trop chaud pour les mains ; le Boomerang qui passe dedans rapporte
  une braise, findItemNear). Le rouge : la pierre de lave sur l'îlot de la coulée du belvédère
  (1:2c, $47) : la lave est solide dans le Réel ; dans le Songe elle dort, on marche jusqu'à l'îlot,
  puis la Lanterne. Images : spr_ballade_braise (art/braise.txt, en-tête $e9) ; glowImage anime en
  relatif (+4 / -4, var32 ; var31 = pressedAButton !). Pancartes : TX_2e03 (le belvédère) et
  TX_2e04 (la source), à la place de deux pancartes d'Ages mortes (signText.s). Avec les trois,
  dans le Songe (0:19, $16), Pinceau voit la mer au soleil couchant et peint le tableau (l'objet
  d'échange 2 : le sac puant d'Ages redessiné, art/tableau.txt, palette 5) ; Brasia (1:2a, $14) a
  une idée : le Bracelet de force (TX_0026, TX_092b) ; les rochers du nord du village s'ouvrent sur
  les lacets (1:1a) et le cratère (1:0a : la porte de la Forge Endormie, donjon 4, une façade au
  bout d'une chaussée entre deux bras de lave ; c'était un grand visage de pierre). Les Cuivres ($17), le marchand de copies ($18) : villager (la table
  @texts est maintenant cherchée par sous-type).
- Piège : $1a / $1b sont du sol à Mont-Braise : la Lanterne et le noctambule ne regardent le « fond
  de la mer ouverte » que dans les décors $7d et $7e (wTilesetIndex).
- Test : python tools/test_braise.py DOSSIER (arrivée, radeau, Pinceau dans les deux mondes, les
  trois couleurs, le tableau, Brasia, les rochers, le cratère, la porte, la mine, le marché). Dans le Songe, attendre la fin du
  rayon de lumière (~160 images) avant d'agir.
  Planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/braise.png

## La Forge Endormie (donjon 4)
- story/salles/forge.txt (tracé par un script jetable) : groupe 4, les salles du Donjon de la
  Couronne d'Ages (décor 3a passé à l'index de donjon 4 : tilesets.s $25 -> $24), un étage en
  enclume (dungeon04LayoutForge) : ae af b0 b1 b2 / be bf b6 / b9 ba bb bc bd. Entrée : la porte
  du cratère (1:0a, dd) -> 4:bb $97 ; sortie -> 1:0a $24.
- La Suie (mini-boss, 4:b1 ; Denis : « pas de miniboss ?! ») = l'Ombre-Sorcière d'Ages (Shadow Hag,
  la liste inutilisée group4Map4aBeforeEventObjectData, en obj_BeforeEvent) : elle surgit 4 cases
  derrière Link (seulement s'il y a la place), charge, s'enfuit s'il la regarde ; seules les graines
  de feu la blessent : la flamme de la Lanterne posée devant Link quand elle n'est plus qu'à trois
  cases, Link avance, elle passe dedans (la flamme ne dure qu'une demi-seconde). 8 points de vie
  (extraEnemyData $26), 4 flammes ; la musique du mini-boss (enemyBoss_beginMiniboss) ; TX_2f2b
  réécrit. Entrer en marchant (elle attend les volets). Volets $1e $08-$0b ; puis la Canne des
  Songes (la canne de Somaria, TX_0073 / TX_093c). Grisaille (c'était Copiator) = Smog d'Ages dans
  sa salle (4:bf, volet du haut muré) : la fumée du volcan qui rend tout gris et pareil ; TX_2f26
  réécrit (Marine : « On va y remettre de la couleur ! », elle chante), TX_5b37, TX_5a8c ; l'essence apparaît en (7, 3) (à l'écart
  des blocs du combat ; elle ne tombe que si Link arrive juste en dessous, centré).
- Boutons : PART_BUTTON avec le bit 7 du sous-type ($80, $81) ne reste pressé que sous un poids
  (Link, bloc poussé, bloc de la Canne) ; sans le bit 7, un seul pas le bloque pour de bon. Le
  coffre qui apparaît selon wActiveTriggers : INTERAC_DUNGEON_EVENTS $21 $17 Y=position X=valeur.
  Un bloc de la Canne se pose une case devant Link (appui bref pour se tourner, sinon Link avance
  sur le bouton).
- Fin du chapitre 4 (@endings : 1:2a) : le village fête la Forge, Marine lit le vent (l'île des
  Échos, GLOBALFLAG_BALLADE_ISLAND5).
- Musiques : $26 (music/braise.txt, Mont-Braise, au lieu de la maison des Tokays), $17
  (music/forge.txt, au lieu du Donjon de la Couronne).
- Musiques de l'île 5 et du donjon 5 : $13 (music/echos.txt, l'île des Échos et la cabane, au
  lieu du Tombeau des Esprits), $1a (music/cathedrale.txt, la Nuit Blanche, au lieu du Tombeau
  Ancien), $19 (music/tarkin.txt, la maison de Tarkin : le village des Mouettes de LADX recopié de
  MusicMabeVillage, ralenti ; les notes de LADX sont une octave plus bas que les nôtres : C_1 = c2).
- Test : python tools/test_forge.py DOSSIER (tout le donjon, ennemis et boss retirés).
  Planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/forge.png

## Chapitre 5 : l'île des Échos (île 5)
- story/salles/ile_echos.txt (1:40-74, 5 x 4 ; tracé par un script jetable) : décor 13 (le cimetière
  de Yoll d'Ages, passé) ; son Songe = le décor 07 (copie sépia, make_songe.py). Passages : nord /
  sud colonnes 4-5, est / ouest lignes 3-4. La cabane du fossoyeur (1:61, dd) -> 3:25 (copie du
  décor 2b de 3:9e, story/salles/echos_interieurs.txt).
- La quête : Bêche ($19) prête la Pelle ; Noé ($1a, place du silence 1:62) ne se souvient plus de
  la voix de sa grand-mère ; dans le Songe (0:62), Mamie Rose ($1b) dit où est enterrée la clé
  (devant la tombe fleurie du cimetière de l'est, 1:64, case 5:5 : $1e, invisible) ; la Pelle la
  déterre (la clé du cimetière d'Ages, donnée tout de suite par giveTreasure : sinon Ages la pose
  par terre) ; Mamie Rose donne alors le quart de cœur (ROOMFLAG_ITEM de 0:62) ; la grille de la
  cathédrale (1:42, $1f) s'ouvre avec la clé (A face à elle) -> dd. Le sonneur ($1d), la veuve
  Marée ($1c) : villager.
- Menu de test : île 5 Plage (1:70) / Ville (1:62) ; jalon 19 = Pelle + clé + drapeaux de 1:64 et 1:42.
- Test : python tools/test_echos.py DOSSIER (arrivée, Bêche, Noé, Mamie Rose dans le Songe, la clé,
  le quart de cœur, la grille, la veuve Marée).
  Planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/echos.png

## La Cathédrale des Échos (donjon 5)
- story/salles/cathedrale.txt (tracé par un script jetable) : groupe 5, les salles du Tombeau Ancien
  d'Ages (décor 40 passé à l'index de donjon 5 : tilesets.s $28 -> $25), un étage en croix
  (dungeon05LayoutCathedrale) : 7b / 7c 7d 7f / 80 81 82 83 85 86 89 / 8b 8d 8e / 8f 90 91 /
  92 aa 93. Entrée : la grille de 1:42 (dd) -> 5:aa $97 ; sortie -> 1:42 $54.
- Nuit Blanche : les Veilleurs de l'Insomnis = ENEMY_AMBI_GUARD (les gardes du palais d'Ambi),
  sous-types $0d-$14, leurs rondes à la fin de ambiGuard.s (ms_* : une ronde part de la position
  de l'objet ; « ms_down $58 » sur place = se tourner). Ils voient en ligne droite devant eux (un
  rayon arrêté par les murs et les statues, pas par les trous) et à une case autour, devant. S'ils
  voient Link : dans le donjon 5, pas de CUTSCENE_BOOTED_FROM_PALACE mais un warp vers la même
  salle, à wLinkLocalRespawnY/X (là où Link est entré) : il se réveille à l'entrée de la salle.
  Toujours une statue devant les portes des salles gardées (sinon on se réveille sous leurs yeux).
- Banque 0e (code des ennemis) pleine : la résurrection de Ganon (enemyCode60, fin du jeu lié)
  n'est plus qu'un `jp enemyDelete` dans Ages.
- Le Grappin-Écho (le Switch Hook, TREASURE_OBJECT_SWITCH_HOOK_00, TX_0030 / TX_093d) : portée 5
  cases ; les diamants db (tile des donjons). Les diamants reviennent à leur place en rentrant
  dans la salle : jamais devant une porte, et un diamant de chaque coté de chaque gouffre. Viser
  avec une case libre devant soi : au bord d'un trou, Link glisse dedans et le grappin ne part pas.
  Les coffres ne s'ouvrent que par en dessous.
- Le Gardien des Cloches = le Stalfos bleu d'Ages (obj_BeforeEvent group5Map82BeforeEventObjectData),
  volets $1e $09-$0b, INTERAC_DUNGEON_SCRIPT $00 (sa mort : le portail). Pas de boss : la clé du
  chœur (la clé du boss, 5:89) ouvre le chœur (5:7b) ; l'escalier -> le souvenir (3:26, la maison
  de Marine à Mabe, décor 2b) : Tarkin ($20, le moustachu d'Ages) ; Marine lui chante le couplet
  (drapeau $80 de 3:26 = wPastRoomFlags+$26) ; au retour, l'essence tombe dans le chœur.
- Fin du chapitre 5 (@endings : 1:62) : les cloches chantent la chanson de Mamie Rose, Marine lit
  le vent (le Nid des Vents, GLOBALFLAG_BALLADE_ISLAND6 ; l'île 6 n'existe pas encore : le radeau
  y mène à la Brume).
- arrivalTalk attend 8 images et qu'aucun texte ne soit ouvert (le nom du donjon d'abord).
- Menu de test : île 5 Donjon (5:aa) / M-boss (5:83, le Grappin) / Boss (5:7d, la clé du chœur) /
  Fin (1:62, l'essence) ; jalons 20-22.
- Test : python tools/test_cathedrale.py DOSSIER (tout le donjon ; les Veilleurs lus dans la
  mémoire : on passe quand ils regardent ailleurs ; une fois exprès sous leurs yeux).
  Planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/cathedrale.png

## Chapitre 6 : le Nid des Vents (île 6)
- story/salles/ile_nid.txt (1:45-78, 4 x 4 ; tracé par un script jetable ; 1:4c-7f prévus dans
  iles.md touchaient la Brume en 7c) : décor 1a (les Pics de Talus d'Ages, passé) ; son Songe = le
  décor 08 (copie bleutée, make_songe.py ; l'entrée 0x08 de tilesets.s est sur une ligne). Une
  plume dans le ciel : 75 l'arrivée -> 76 prairie -> 66 moulins -> 67 village -> 57 pont de nuages
  -> 58 corniche -> 48 le Nid ; le reste = le ciel.
- Le ciel = la brique f3 (le seul trou des extérieurs, hazards.s) redessinée en bleu clair dans le
  décor 1a (tilesetMappings1a.bin : tuile unie $80, palette 7 ; paletteData4d00, palette 5 :
  couleur 0 = le bleu du ciel). On y tombe : retour au dernier sol.
- Ponts : 0e = pont vertical (on n'en sort pas sur le coté), 1f = pont horizontal (1d / 1e : les
  bouts) ; on ne descend pas d'un pont horizontal : une case de sol au bout.
- La quête : le Rito égaré ($21), les meuniers ($24), Zéphyr ($22 ; dans le Songe $23 : « les nuages
  tiennent ») : villager. Le pont de nuages (1:57) a deux trous ; dans le Songe (0:57, songe.txt)
  le pont est entier : on traverse avant le noctambule. Mère Plume ($25, 1:48) donne la Plume de
  Roc (TX_0027, TX_092c) ; avec elle on saute les trous ; l'entrée du Nid (dd, 1:48) est derrière
  un trou.
- Bug corrigé : la Lanterne et le réveil du noctambule remettent wcddf à zéro (sinon, après un
  « renvoyé par une force étrange », la salle suivante reprenait la disposition de la salle de
  départ : le Réel dans le Songe). Lanterne collé à un habitant qui est au même endroit dans
  l'autre monde : Link est renvoyé (comme dans Ages).
- Menu de test : île 6 Plage (1:75) / Ville (1:67) ; jalon 23 = la fin du chapitre 5 vue.
- Test : python tools/test_nid.py DOSSIER (arrivée, radeau à 6 îles, chute dans le ciel, Rito,
  meunier, Zéphyr dans les deux mondes, le pont par le Songe, Mère Plume, les sauts).
  Planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/nid.png

## La Spirale Céleste (donjon 6)
- story/salles/spirale.txt (tracé par un script jetable, avec un solveur pour le carrelage) :
  groupe 4, salles 4:3c-48 et 4:4b-54, décor 3b = le Donjon des Ailes (déjà pris par le Coffre à
  Jouets, index 2) recopié par make_songe.py à l'index de donjon 6, en bleuté ; l'entrée 0x3b de
  tilesets.s est sur une ligne (render_room.py ne sait pas la lire). Un étage en spirale
  (dungeon06LayoutSpirale). Entrée : le dd du Nid (1:48, derrière un trou : la Plume) -> 4:3c $97.
- Portées mesurées : la Plume saute ~2 cases (un gouffre de 2 avec de l'élan), la Cape ~4 (un
  gouffre de 3 ; le second appui ~20 images après le premier) ; le Grappin 5 cases. Donc : 1-2
  cases = Plume, 3 = Cape ou Grappin. Vers le bas, partir une case avant le trou (les pieds de Link
  y arrivent plus tôt : il glisse et ne saute pas). Deux lignes de sol entre deux tranchées.
- Les énigmes : 3e le bouton sur l'îlot (PART_BUTTON $80) : un bloc de la Canne dessus ouvre le
  volet (door controller $07, bit 0) ; 3f trois cases de gouffre : le Grappin et deux diamants ;
  42 le carrelage (INTERAC_TILE_FILLER $25 + INTERAC_DUNGEON_EVENTS $11 : tout peindre d'un seul
  trait, 16 solutions) ; 43 le cristal (PART_SWITCH $08) au Boomerang -> INTERAC_TRIGGER_TRANSLATOR
  $31 -> volet du nord ($1e $04, X = bit 3) ; 46 le Grappin puis un saut ; 4c -> 4d le cristal
  (bit 2 de wSwitchState) jette un pont dans la salle suivante (commonTileSubstitutions.s, appliqué
  au chargement) ; 3d le raccourci du cœur (4e -> 3d) n'est franchissable qu'à la Cape.
- Après un échange au Grappin, le diamant reprend sa place ~70 images plus tard (là où était Link).
- Les changements de cases d'Ages des salles reprises sont commentés (roomSpecificTileChanges.s :
  4c, 4e, 52 ; commonTileSubstitutions.s : 4c, 4e, 53).
- Le Fouisseur = le Subterror d'Ages (ses objets de 4:4d) ; l'Ombre de Marine = le Swoop (4:34,
  recoloré violet-noir : PALH_OMBRE $d5, palette 6 des sprites, enemyData $71 -> $60),
  INTERAC_DUNGEON_SCRIPT $01 ajouté au donjon 6 (dungeonScript_bossDeath : le cœur) ; l'essence
  (wGroup4RoomFlags+$54) ramène au village des plumes (1:67) : les moulins, Zéphyr, le Rito ;
  Marine lit le vent (l'île du Grand Sommeil, GLOBALFLAG_BALLADE_ISLAND7).
- Musiques : $15 le Nid des Vents (music/nid.txt), $14 la Spirale Céleste (music/spirale.txt) ; à la fin du
  chapitre 6, les moulins repartent sur le Chant des Tempêtes (music/tempetes.txt, $2b, MUS_BALLADE_TEMPETES).
- Menu de test : île 6 Donjon / M-boss (la Cape) / Boss (4:53, la clé du boss) / Fin ; jalons 24-27.
- Test : python tools/test_spirale.py DOSSIER (chaque énigme jouée comme un joueur).
  Planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/spirale.png

## Chapitre 7 : l'île du Grand Sommeil (île 7)
- story/salles/ile_sommeil.txt (1:a0-d4, 5 x 4 ; tracé par un script jetable). La carte d'Ages
  s'arrête à la ligne d (14 x 14 écrans) : on ne défile pas vers la ligne e (1:e? seulement par
  téléportation). Un flocon : ponton d1, branche sud d2, maison du veilleur c2, lacs de glace c1 /
  c3, village gelé b1 / b3, le Palais Givré b2, branches b0 / b4 / a1 / a3.
- Décor 0d = le village du passé (10) sous la neige (make_songe.py : ice(), à la place des Hautes
  Terres de Nuun) ; son Songe = le 0e (dream(ice())). La glace (TILETYPE_ICE, brique ea dehors, 8a
  dans les donjons) n'est dessinée par aucun décor : make_songe.py (PATCHES) lui donne des tuiles.
- Intérieurs 3:27 (le veilleur), 3:28 (la famille), 3:29 (la chanteuse) : copies de l'auberge. Les
  salles 3:XX partagent leurs drapeaux avec 1:XX : la chanteuse garde les siens dans 1:b3.
- La quête : le veilleur ($27) donne le Lance-Graines (TREASURE_SHOOTER, avec la sacoche et 20
  graines de feu ; il en remet si moins de 10). La porte du palais (1:b2, $2d) est un mur f6 tant
  que le drapeau $80 de 1:b2 n'est pas mis. Dans le Songe (0:b2, songe.txt), l'étang n'est pas
  gelé : le cristal (PART_SWITCH $40 = la brique 9e dehors, dessinée en losange par make_songe.py)
  sur l'îlot, des buissons en face : seulement en biais (le Lance-Graines tourne en tenant B, une
  pression vers la droite = un huitième de tour). $2e voit le bit 6 de wSwitchState et met le
  drapeau de 1:b2. Le roi d'une nuit dort (1:d2, $26) ; dans le Songe (0:d2, $2c) il est roi et
  dit de frapper en biais. Dormeurs ($26, $2a, $2b) : immobiles tant que l'essence 7 manque.
  La chanteuse ($29) : la Clochette d'Aube (la flûte, wLinkPlayingInstrument non nul) à moins de
  2 cases la réveille ; quart de cœur.
- Menu de test : île 7 Plage (1:d1) / Ville (1:b1) ; jalon 28 = la fin du chapitre 6 vue.
- Test : python tools/test_sommeil.py DOSSIER (arrivée, le roi, le veilleur, la porte gelée, le
  cristal du Songe, la porte dégelée, le roi du Songe, la famille, l'entrée du palais).
  Planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/sommeil.png

## Le Palais Givré (donjon 7)
- story/salles/palais.txt (tracé par un script jetable) : groupe 4, salles 4:55-64, décor 38 = la
  Grotte Lunaire d'Ages passée à l'index de donjon 7 et en glace (make_songe.py, sans copie) ; la
  glace 8a dessinée par PATCHES. Un flocon (dungeon07LayoutPalais). Entrée : la porte dégelée (1:b2,
  de) -> 4:55 $97 ; sortie -> 1:b2 $35.
- Le donjon 7 d'Ages était Jabu-Jabu : son eau qui monte changeait le décor (+1) et les trous en eau
  (loadTilesetData.s @checkJabuFlooded, tileSubstitutions.s replaceJabuTilesIfUnderwater) :
  coupés (BALLADE).
- Les énigmes : 56 / 5c / 62 la glace (TILETYPE_ICE : on glisse ; des piliers 1d pour s'arrêter) ;
  58 trois cases de gouffre (la Cape) ; 5b deux torches au-delà d'un gouffre, des piliers en face :
  deux graines en biais (INTERAC_DUNGEON_SCRIPT $02 = moonlitGrottoScript_spawnChestWhen2TorchesLit,
  + objectData_makeAllTorchesLightable) ; 60 le cristal (PART_SWITCH $01, translator $01, script
  $03 = spawnChestOnTriggerBit0) en biais ; 61 le Grappin-Écho (diamant à 5 cases, une case de sol
  devant soi) ; 5f deux torches entourées de trous (la clé du boss) ; 57 / 5d des gardes endormis
  debout ($2f, la Clochette d'Aube les réveille : drapeau $40 de la salle).
- Le Lance-Graines tourne d'un huitième de tour quand on presse une direction en tenant B ; les
  graines volent au-dessus des trous ; une diagonale qui frôle le coin de deux blocs rebondit.
- La Clochette d'Aube = la flûte étrange (wFluteIcon 0 : TX_092e, TX_003b), coffre
  TREASURE_OBJECT_FLUTE_03 (mode $38) ; elle fait wLinkPlayingInstrument non nul pendant l'air.
- Le Chevalier Gelé = le Smasher d'Ages (obj_BeforeEvent group4Mapb4BeforeEventObjectData) ; script
  $00 (le portail) ; puis INTERAC_DUNGEON_STUFF $02 : le coffre de la Clochette (3,7).
- Givrolin = le Ramrock d'Ages (group5Map78BeforeEventObjectData), en glace (PALH_GIVROLIN $d9) ;
  sa vie ne compte pas (quatre formes) : le test le met à la fin de la dernière (état $0c,
  sous-état 4, var35 = 3) et retire ses mains (wNumEnemies). Script $01 (le cœur), l'essence (salle
  4:64) ramène au village gelé (1:b1) : fin du chapitre 7 (tout le monde se réveille ; Marine lit
  le vent : l'Œil de l'Insomnis, GLOBALFLAG_BALLADE_ISLAND8).
- Musiques : $1c l'île du Grand Sommeil (music/sommeil.txt, berceuse glacée), $16 le Palais Givré
  (music/palais.txt, clin d'œil à la Reine des Neiges, validé par Denis).
- Menu de test : île 7 Donjon (4:55) / M-boss (4:59, à coté du Chevalier) / Boss (4:63, la clé du
  boss) / Fin (1:b1) ; jalons 29-32.
- Test : python tools/test_palais.py DOSSIER (chaque énigme jouée comme un joueur).
  Planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/palais.png

## Chapitre 8 : l'Œil de l'Insomnis (île 8) et la Tour Sans-Nuit (donjon 8)
- story/salles/ile_oeil.txt (1:b8-da, 3 x 3) : décor 0f = la Tour Noire d'Ages dehors, côté
  présent (02), recopiée en décor du Réel (make_songe.py, REEL) ; son Songe = le 0c. La tour (c9) :
  sa porte (df + ed, deux téléportations) est un mur (82) tant que Marine n'a pas chanté ; la base
  de la tour (81 83 9a) est solide, ouverte devant la porte. INTERAC_BALLADE_OBJECT $30 : avec les
  sept essences, quand Link s'approche (moins de 3 cases), Marine chante les sept couplets, la
  porte s'ouvre (drapeau $80 de 1:c9) ; sans elles : A devant, « sept marques ».
- L'énigme Réel/Songe de l'île (« le soleil et la lune dans le ciel en même temps ») : deux vasques
  (balladeObjects.brazier, spr_ballade_grelot images 2-5) : le soleil $41 (paupière ouest, 1:c8 et
  0:c8) ne s'allume que dans le Réel, la lune $42 (paupière est, 1:ca et 0:ca) que dans le Songe ;
  une graine de feu tout près (un Item ITEM_EMBER_SEED : le Lance-Graines) ; ailleurs, la flamme
  s'éteint et Marine le dit (TX_5b62 / 5b63). Drapeaux : $40 de 1:c8 (soleil), $40 de 0:ca (lune).
  La porte ($30) attend les deux (checkSunAndMoon) : sinon Marine le dit une fois (drapeau $40 de
  1:c9, TX_5b64), puis A devant la porte. Jalon 34 du menu de test : les deux allumées.
  Piège : pas de miroir (oamFlags bit 5) pour faire danser une flamme : les deux moitiés du sprite
  s'inversent. Test : python tools/test_oeil.py DOSSIER.
- story/salles/tour.txt : groupe 5, salles 5:a0-a5 et 5:c0-cc, décor 39 = le Donjon du Crâne d'Ages
  à l'index de donjon 8, de nuit (make_songe.py : night()). Sept étages, B1-6F (dungeon08LayoutTour ;
  w2DungeonLayout n'a que $100 octets, mais clearDungeonLayout en vide $200 : 8 étages tiennent) ; on monte par
  des escaliers (brique 45, une téléportation : warpSources groupe 5 -> l'arrivée (8,7) de l'étage
  suivant), qui apparaissent quand l'étage est vaincu : $31 (1F, la Lune qui tombe : quatre torches
  PART_LIGHTABLE_TORCH $01 de 300 images autour de (5,7), les quatre ensemble) et $32 (plus
  d'ennemis, une seconde après l'arrivée) ; drapeau $80 de la salle.
- Link prisonnier (Denis, 01/11/2026 ; code/ages/balladePrison.s, sa propre section) : passé l'arche,
  BONK ($62 dans 5:c0 : LINK_STATE_08 + wcc50 = LINK_ANIM_MODE_COLLAPSED ; surtout pas DISABLE_LINK
  dans wDisabledObjects, sinon Link ne tombe pas), Marine crie son nom (TX_5c35), écran noir
  (fadeoutToBlack, téléportation instantanée), ses objets confisqués (B, A et la réserve, 18
  octets, dans les drapeaux des salles 5:d7-e8 : dans la sauvegarde). Réveil au cachot 5:a0 ($63 :
  fadeinFromBlack, Link couché, TX_5c36) ; la statue 2a du mur se pousse deux fois (un bloc 1c,
  poussé, devient 1d fixe et boucherait la sortie ; dans ce décor 1c se pousse, 1d est fixe). Six
  coffres vides ($64 + chestData $0000 ; ouvert = ROOMFLAG_ITEM) rendent les objets par groupes
  (itemGroup : 1 bouclier a1, 2 graines c0, 3 Boomerang/bombes/Cape c2 (la lave de c3 se saute),
  4 Canne/Grappin/Bracelet/Pelle/Lanterne a2, 5 le reste a5, 6 l'épée ca) ; le coffre du bout d'un
  étage fait apparaître l'escalier. Les gardes (ENEMY_AMBI_GUARD rondes $18-$24, avec $38 et
  CREUSE $05 dans chaque salle) n'existent que si GLOBALFLAG_BALLADE_PRISON ($6a) ; vu : « AU
  CACHOT ! » (TX_5c37), retour au cachot (balladePrison.caught) ; l'étage est retenu (5:a9) et un
  passage (17, en (1,1)) ramène à son arrivée. Point de retour (mort, Sauvegarder et Quitter) :
  le cachot, puis l'entrée une fois Marine libre. La herse (1d) sous l'arche tant que prisonnier.
  5F (5:c4) : Marine en cage (INTERAC_MARINE $0a, cagedMarine) encourage Link ; Dark Link battu,
  la cage s'ouvre, PRISON effacé, la 8e essence (INTERAC_ESSENCE var03 = 7, en (7,7) : pas sur
  l'escalier (5,7) ; essence.s état 7 -> balladePrison.essenceDone : pas de sortie du donjon, la
  salle se rallume) ; si Link monte sans elle, elle l'attend. 6F : l'Insomnis (5:cc ; $65 mure la
  porte de l'ouest jusqu'au rythme gagné), puis Ganon (5:c7) : sans la Master Sword, TX_5ae5 (le
  4e mur : « je ferais Sauvegarder et Quitter... va trouver la Master Sword, le Zora ») et rien d'autre ;
  bit 5 de 5:c7 : un escalier direct (5,7) dans l'entrée monte au 6F. Ganon battu : la scène de
  Zelda (balladeFin.towerEnding dans 5:c7 crée Marine $09 avec var03 = 1 : posée tout de suite).
  GLOBALFLAG_BALLADE_PRISON / ASSOMME = $6a / $6b, dans la liste BALLADE : les drapeaux après
  « LINKED SECRETS » dépassent $80 (la zone de 16 octets) et écraseraient wChildStage, wc6e2...
  La banque $0e (ennemis) était pleine : les rondes d'Ages $00-$0c et $80-$8c pointent sur une seule.
  Piège des tests : retirer un ennemi en mettant seulement son octet enabled à 0 laisse son état ;
  un Keese créé à sa place hérite de l'état $0b et le jeu plante (40 octets à 0, comme le jeu).
- Avant le 01/11 (l'ancien plan, une salle par étage ; les mécaniques restent) : 1F la Lune (le Lance-Graines dans les quatre directions) ; 2F le cristal de
  l'autre coté de la lave (61) et un saut, puis Dark Link (un ENEMY_LINK_MIMIC, un vrai duel :
  code/ages/balladeDarkLink.s ; Denis, 28/10 : « il m'envoie même pas de coup d'épée... des
  bombes, des flèches ! » : sa fente montre l'épée (le coup d'épée de Marine, CREUSE $1b, qui suit
  sa fente et ne touche pas les ennemis : var31-32 = $ff) ; en garde, toutes les 1,3-1,8 s, une
  flèche (PART_ENEMY_ARROW) s'il est aligné à plus de 32 pixels, sinon une fois sur deux une bombe
  (PART_BOMB, lancée vers Link l'image suivante ; elle explose en tombant)) ; 3F le bouton de
  l'îlot (Grappin-Écho + bloc de la Canne), puis Ganon (ENEMY_GANON d'Ages, voulu par Denis) : en
  entrant il pose son arène à la place de la salle (wActiveRoom 5:c7 -> 5:f5 : warpSources a un
  escalier pour 5:f5, floorStairs retient sa victoire dans 5:c7) ; sa résurrection (le jeu lié)
  n'existe plus : ganon_state1 donne le signal tout de suite ; liste balladeTourGanonBeforeEvent
  (enemyData.s) ; textes TX_2f0d / TX_2f0e réécrits ; 4F la Cape, un garde endormi (la
  Clochette), puis le Cauchemar de Cocolint (l'Eyesoar d'Ages, « TU ME RECONNAIS ? ») ; 5F
  l'Insomnis : INTERAC_BALLADE_RHYTHM (le boss en rythme). Denis (28/10 : « y'a même pas de boss...
  un sprite de cauchemar par terre agonisant » ; « quand elle dit "je vais me le faire", il faut
  qu'elle sorte de la tunique ») : l'Insomnis à terre (INTERAC_BALLADE_OBJECT $57, 5:cc $70 $78 ;
  art/braise.txt images 5-6, 32 x 16, cadres interactionOamDataBalladeInsomnisA/B, il respire
  mal) ; startFinale crée INTERAC_MARINE $09 (balladeMarine.finale) : elle sort de la tunique (un
  nuage, son cri), plane au-dessus de lui pendant son chant, pique sur lui au « RETOURNE D'OÙ TU
  VIENS ! » (la 2e boîte), le picore ; au boss vaincu (wBalladeRhythmStage = 3), il explose
  (SND_BOSS_DEAD, tremblement, INTERAC_EXPLOSION : dans la tour, plus le son du prototype) ; puis
  Marine reste en mouette à côté de Link pendant la scène de Zelda (balladeFin.towerEnding).
- La scène de Zelda (Denis, 29/10 : « fais en sorte que ce soit les deux qui chantent qui fait que
  Marine redevient humaine ; tu la fais chanter en mouette puis en humaine, et les deux finissent
  par chanter ensemble ») : Zelda apparaît sur sa berceuse (MUS_BALLADE_BERCEUSE $38) ; TX_5b00-02
  (A) ; puis le duo (MUS_BALLADE_DUO $2a, music/duo.txt) : towerEnding suit la musique à l'image
  près (@duoMoments : l'image, la valeur de wBalladeEpilogue, le texte ; horloge var30-31, qui
  tourne pendant les textes grâce à interactionSetAlwaysUpdateBit, sinon elle prend du retard). Les
  répliques du duo (TX_5b03, TX_5c28-2e) se ferment seules (\wait(200)). wBalladeEpilogue : 5 la
  mouette chante (des notes s'envolent), 6 Zelda chante avec elle, 7 la mouette redevient Marine
  (balladeMarine.finale @becomeHuman : un nuage, CREUSE $13 à sa place, qui chante : 4), 0 à la
  fin ; puis « La Ballade est complète ! » (TX_5b04, le huitième couplet), Zelda s'endort.
  Test : tools/test_epilogue.py (il crée la mouette lui-même, comme startFinale).
- Musique : la tour gagne un instrument à chaque étage (les cinq niveaux du boss en rythme : $47,
  $49, $4b, $37, $3a) ; 5:cc silencieuse en entrant ; l'île : $28 (la Tour Noire d'Ages).
- La banque $12 (objets) était pleine : make_rooms.py retire maintenant aussi les listes d'objets
  d'Ages dont toutes les étiquettes sont parties (~900 lignes).
- Le Bateau-Rondin à huit îles : trois pages (Brume Grelot Lagune Suite / Braise Échos Nid Suite /
  Sommeil Œil : TX_5aa8, TX_5aac, TX_5ade ; états 4 à 7 de raft).
- arrivalTalk : sans texte pour la salle (ex. Ganon qui change wActiveRoom), il rend la main
  (wDisabledObjects à 0) avant de disparaître ; sinon tout restait gelé.
- Menu de test : île 8 Plage (1:d9) / Ville (le parvis, 1:c9) / Donjon (5:c0 : le coup sur la tête)
  / M-boss (5F, 5:cb, prisonnier : Dark Link et Marine en cage) / Boss (6F, 5:cc) ; jalons 33-36.
  Le prototype du boss en rythme (4:4a) garde son code secret.
- Tests : python tools/test_tour.py DOSSIER (le radeau à huit îles, sur trois pages ; l'île, la
  porte, l'entrée) ; python tools/test_prison.py DOSSIER (tout le donjon : le coup, le cachot, les
  gardes, le passage, les six coffres, Dark Link, la cage, l'essence, l'Insomnis, Ganon et le 4e
  mur, l'escalier direct, Ganon battu ; il sauve des états PyBoy par étage dans DOSSIER) ;
  tools/test_epilogue.py (la fin dans 5:c7).
  Planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/tour.png
- Compiler quand le Python du Store refuse (« Permission denied ») : PYTHON=/c/msys64/clang64/bin/python.exe
  et /c/msys64/clang64/bin en tête du PATH (Pillow y est installé : pacman,
  mingw-w64-clang-x86_64-python-pillow).

## La planche de surf (idée de Denis)
- Bulle (3:24, subid $0f, surfInstructor) : avec l'essence 3, elle donne sa planche
  (GLOBALFLAG_BALLADE_SURF $5a, TX_5adf / TX_5ae0) ; link.s : la nage aux Écailles de Sirène
  (@mermaidSuit) passe à SPEED_200, la nage aux palmes (linkGetSwimmingSpeed) à SPEED_120. On nage
  en tapotant la direction (un coup = SND_SPLASH). Pas encore de sprite de Link sur la planche.
- Test : python tools/test_surf.py DOSSIER (huit coups de nage dans la lagune, avant / après).

## La Fosse de Bulle et la Master Sword (idée de Denis, plongeur)
- Bulle (3:24, surfInstructor) : après le Récif, la 1re fois la planche de surf, ensuite « On
  plonge ? » (TX_5ae1 ; TX_5be5 tant que le quart de cœur de 3 m est là : Marine le signale ;
  TX_5ae6 une fois l'épée trouvée ; Non : TX_5ae3) -> 5:d0 $17, les cœurs pleins.
- Le bassin (Denis, 28/10 : « un carré d'eau dans la maison du Zora ») : 3:24 a sa propre
  disposition (celle de l'auberge + 2 x 2 cases d'eau fa, lignes 3-4, colonnes 5-6) ; une fois la
  planche donnée, Link y saute (wActiveTileType = TILETYPE_WATER) : la plongée (INTERAC_BALLADE_OBJECT
  $56, fossePool -> fosseDive, la même que « Oui »). Bulle en parle (TX_5ae1, 5be5, 5ae3).
- Bulle = la Zora d'Ages, 3 sprites de large : avec les cadres à 2 sprites des villageois, il lui
  manquait le bout de la tête. INTERAC_BALLADE_OBJECT a ses propres listes (interactionedAnimations
  / interactionedOamDataPointers = celles des villageois + l'animation $0e de la Zora).
- Vue de côté, comme les salles sous l'eau de Link's Awakening DX (Denis, 25 octobre 2026) :
  story/salles/fosse.txt, 5:d0-d6 l'une sous l'autre (dungeon09Layout), une salle par mètre (1 m à
  7 m) ; décor 67 = copie du 51 (la Grotte des Sirènes du passé en défilement latéral : eau 1b, surface
  1c, algues 1d-1f, roche flottante 3d, bords 40-5a), à l'index de donjon 9 (make_songe.py : COPIES
  et REEL). Les plans sont tirés d'un script jetable (les bords de roche choisis selon l'eau autour ;
  le croquis de chaque salle est en commentaire). Le moteur d'Ages nage déjà de côté
  (linkUpdateSwimming_sidescroll, il faut les Palmes) ; Link flotte (il remonte doucement) ; le
  passage vers la salle du dessous marche tout seul (dernière ligne d'eau). Marine reste dehors
  (balladeMarine.s : donjons 3 et 9 ; pas de bisou non plus, kissCheck : il remplirait le souffle).
- La profondeur : la barre d'état montre « 3m » à la place de la petite clé (Denis y lisait « A x0 »),
  balladeMarine.drawNoctambuleTimer ; le « m » = la tuile $1e de gfx_hud (make_sprites.py). Link
  descend aussi bas qu'il a de couplets de Marine (essences, 7 m au plus : fosseMaxDepth). Un
  mètre plus bas (Denis, 28/10 : « le screen blackout si on n'a pas le niveau ») : TX_5ae7 (« l'eau
  est noire... Tout devient noir »), fadeoutToBlack, puis GLOBALFLAG_BALLADE_SYNCOPE ($65) et
  fosseSurface d'un coup (wWarpTransition2 = 1 : le fondu au blanc rallumait l'écran) ; au club,
  fossePool rallume l'écran (fadeinFromBlack) et Bulle se moque (« T'es pas un vrai Bubulle...
  une syncope... la narcose ! », TX_5be6), une fois. On remonte par la surface de 1 m (en poussant
  vers le haut ; sinon y >= $0c).
- Bulle accueille Link (Denis) : « Salut \Link ! Tu veux faire partie de la Bubulle Team ? »
  (TX_5ae1 / 5be5, « Mais tu seras un vrai Bubulle ! »).
- Le souffle (INTERAC_BALLADE_OBJECT $34, dans chaque salle) : un quart de cœur toutes les
  FOSSE_FRAMES (90) images ; à une demi-coeur, TX_5ae2 puis fosseSurface : retour devant Bulle
  (3:24 $53), les cœurs pleins (wDisableScreenTransitions remis à 0).
- Plus de coffres (on ne les ouvre pas de côté) : des trésors flottants ($55, fosseTreasure :
  INTERAC_TREASURE posé dans l'eau, drapeau $20 de la salle comme les anciens coffres ; dans
  chestData.s, ces lignes sont en commentaire « trésor flottant », que make_tracker.py compte : un
  vrai coffre faisait poser un coffre ouvert, une case marron, une fois l'objet pris) : 20 rubis (5:d1), le quart de cœur dans un trou à
  gauche (5:d2, il scintille), 30 rubis (5:d3).
- La Master Sword ($35, art/objets.txt image 4, 5:d6 (9,8)) : la toucher (ou A) ->
  TREASURE_SWORD sous-ligne 2 (niveau 3, TX_001e réécrit en FR), puis TX_5ae4 et retour au club.
  Piège : en vue de côté, l'objet ne tourne pas pendant le texte du trésor (attendre le début du
  texte ne marche pas : un délai de 30 images, puis la fin du texte).
- Ganon (5:c7 -> 5:f5) ne craint qu'elle : ganonGuard ($36) remet sa vie (SND_CLINK) tant que
  wSwordLevel < 3, et Marine parle de la Fosse (TX_5ae5) ; le Sablier ne l'entame pas non plus.
- Test : python tools/test_fosse.py DOSSIER (trois couplets : la surface, 2 m, les rubis, 3 m, le quart
  de cœur, l'eau noire, plus d'air, le contre parfait ; sept couplets : jusqu'à 7 m, l'épée) ;
  test_tour.py vérifie Ganon sans puis avec l'épée. Piège des tests : wTextIndex ($cba2) change
  pendant l'affichage d'un long texte (le lire à l'ouverture de la boîte, ou ne pas s'y fier).
  Planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/fosse.png

## Le quiz de Marine sur Cocolint (idée de Denis)
- INTERAC_BALLADE_OBJECT $39 (marineQuiz, l'auberge 3:9e, à côté de photoScene) : juste après les
  photos (au retour de la cinématique), puis à chaque visite tant qu'il n'est pas réussi
  (GLOBALFLAG_BALLADE_QUIZ $5c). Six questions à choix (TX_5aef, 5af4-5af7, 5af9 : la question,
  \stop, les choix sur une boîte à part, comme TX_0c00 d'Ages) ; @questions : la bonne réponse ($ff
  = sa mère, pas notée : TX_5af8). Réactions TX_5afc / 5afd ; Tarkin = Mario : TX_5afa ; la
  tirade TX_5afb ; 5 sur 5 : TX_5afe puis le bisou (TX_5aff, SND_FAIRYCUTSCENE, les cœurs pleins) ;
  sinon TX_5a49 (« On recommencera ! »).
- Le texte français a dépassé 2 x 64 Ko : tools/build/parseText.py fait un 3e découpage
  (TEXT_OFFSET_3, TEXT_OFFSET_SPLIT_INDEX2, et _FR par parseTextLang.py), textbox.s le lit
  (textOffset3Table). Le groupe 0x5a est presque plein (plus que ~15 numéros libres).
- Musique : music/quiz.txt (MUS_BALLADE_QUIZ $0a, au lieu de la ville de Lynna), la musique des
  questions de « Qui veut gagner des millions » relevée dans le mp3 de Denis : 120 à la noire, le
  motif do - mi bémol - ré - mi bémol (une note par temps), des arpèges de do mineur, le cœur qui
  bat (le triangle sur l'onde + n24 sur le bruit). Validée (v3 : une octave plus bas, « trop
  strident » sinon). Elle part sur « QUESTION ! » (le début de la 1re question ; l'intro « On va
  voir si tu te souviens de Cocolint... » est sans musique), puis celle de l'auberge revient.
- Test : python tools/test_quiz.py DOSSIER (une erreur, puis tout juste : le bisou).

## Le 4F de la Tour : l'étage dans le noir (idée de Denis, 26/12/2026)
- « Annuler le passage Metal Gear et penser à quelque chose de plus original : un étage complet dans
  le noir, juste une petite lumière qui n'éclaire que 2 cases autour de nous ». 5:c8, c9, ca
  (story/salles/tour.txt) ; code/ages/balladeDark.s (sa section), INTERAC_BALLADE_CREUSE $29.
- Le noir : rien ne change dans wRoomLayout ni les collisions. roomDrawn (appelé par
  roomGfxChanges.s juste après la génération de w3VramTiles) peint la salle en noir sauf autour de
  l'arrivée ; le contrôleur compare chaque case à ce que montre w3VramTiles et redessine les
  différences (tilesets.balladeDrawCell, 4 cases par image) : il se répare tout seul (coffre ouvert,
  volet, texte). La tuile noire $02 a la priorité sur les objets ($85) : ce qui est dans le noir est
  caché au pixel près. Vitesse : ne vérifier les cases autour de Link que quand il change de case,
  2 cases du reste par image (tout vérifier à chaque image perdait 40 % des images).
- Les ennemis dans le noir : deux yeux (darkEyesGfx, tuile $39 banque 1, libre dans ce décor), qui
  clignotent ; le menu efface leur tuile : bank2.s la remet en se refermant (balladeDark.eyesOnExitMenu).
- 5:c8 : un labyrinthe, trois torches (elles éclairent leur coin) ; la 3e derrière deux trous (une
  graine de feu, un saut ou le tour par le nord) ; les trois : la porte de l'est, pour de bon
  (drapeau $80, singleTileChanges.s) ; un coffre de rubis. 5:c9 : une graine de feu tirée ligne 2
  montre l'autre bord du gouffre. 5:ca : le coffre de l'épée ; elle reprise (ROOMFLAG_ITEM), la
  lumière grandit, les ennemis se dissipent, tout l'étage reste éclairé (isDark).
- Les gouffres de la Tour ($f4 du décor 39) sont violet sombre (make_songe.py, PATCHES) : noirs, on
  ne les distinguait pas de l'ombre.
- Tests : tools/test_noir.py (en détail), tools/etage_noir.py (le parcours, partagé avec
  test_prison.py).

## Les gardes et la boîte en carton (Ghost Babel ; Link prisonnier dans la Tour)
- Il n'y en a plus au 4F. La boîte (CREUSE $04) reste au cachot (5:a0) et au 2F (5:c2) ; le regard
  des gardes : CREUSE $05-$07 (code/ages/balladeGhost.s) ; leurs rondes : ambiGuard.s ; palette 6 des
  sprites = PALH_FANTOME ($dd), ils scintillent, et vu, Marine crie (INTERAC_BALLADE_OBJECT $38).
- Plus de « NO ITEM » ni de radar (Denis) : noItem / radar / radarDot et wBalladeGhostHud restent dans
  le code, inutilisés.
- Vu par deux gardes à la fois : le 1er débloque tout, le 2e a rebloqué wMenuDisabled ($80) juste avant
  le rechargement de la salle. Le contrôleur ($05) remet wMenuDisabled, wDisabledObjects et
  wDisableScreenTransitions à 0 en arrivant.
- Tests : tools/test_ghost.py (la boîte, au 2F), tools/test_gardes.py (chaque ronde est passable).

## Les photos de Cocolint (idée de Denis : le flashback des photos de LADX avec Marine)
- Les VRAIES photos de l'album de Link's Awakening DX où il y a Marine : la chute sur Link, Tarkin
  et Bow Wow, la falaise (Marine montre la mer ; on y a ajouté des mouettes pour « qui a pris
  cette photo ? »). Capturées en sépia dans l'album, en faisant tourner la ROM LADX de Denis
  (la ROM : Documents/a-Emulation/Batocera/Windows Tools/Zelda Rando, PyBoy : wPhotos1/2
  $dc0c-0d à $ff, wGameplayType $db95 = $0d l'album) : art/photos/N-nom.png (160 x 144, 4 nuances).
- tools/make_photos.py (build.sh) -> gfx_photo_N(.png, b.png), map/flg_photo_N.bin ; GFXH_PHOTO_1-3
  ($d1-$d3), PALH_PHOTO ($dc, BG palette 2 : la 0 reste celle de la boîte de texte). Tuiles
  $8800 et $9100 seulement : $9000-$90ff (la tuile $02 = le fond noir de la boîte) et
  $9400-$97ff (les lettres) restent au jeu, d'où 176 tuiles au plus (les plus ressemblantes sont
  fusionnées : la chute en avait 240).
- CUTSCENE_BALLADE_PHOTOS ($22, cutscene22 dans cutscenes.s -> code/ages/cutscenes/photos.s) :
  fondu, la photo (et sa copie dans w3VramTiles / w3VramAttributes : la boîte de texte dessine
  et efface là), wScreenOffsetX/Y à 0, la réplique (TX_5ae9-5aeb), puis une téléportation sur
  place (wWarpTransition2 = 3) recharge l'auberge. Musique : MUS_TITLESCREEN (la Ballade).
- Lancée par INTERAC_BALLADE_OBJECT $37 (photoScene, l'auberge 3:9e) : essence 5, une fois
  (GLOBALFLAG_BALLADE_PHOTOS $5b) ; TX_5ae8 (« Oh ! Nos photos ! »).
- Test : python tools/test_photos.py DOSSIER.
  Planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/photos.png

## Le Sablier (idée de Denis : le temps ralenti, les dégâts en crescendo)
- ITEM_14 / TREASURE_14 (libres dans Ages) : itemUsageTables.s, parentItemUsage.s
  (parentItemCode_sablier, harpFluteParent.s -> balladeObjects.useSablier), treasureDisplayData.s
  (demi-tuiles $a7-$a8, TX_0943), treasureObjectData.s ($0a, $00, TX_0067, image $6a) ; l'icône
  art/sablier.txt, dessinée par make_sprites.py à la place de l'air des Courants (x = 56).
- La Lune qui tombe (moonTorches, 5:c1) : TX_5add puis giveTreasureAboveLink, puis l'escalier.
- Retourné : INTERAC_BALLADE_OBJECT $33 (sablier). 300 images (5 s, Denis ; deux fois 150 :
  counter1 et counter2) : wDisabledObjects |= $0c (ennemis et
  tirs), wDisableScreenTransitions, darkenRoomLightly (pas dans une salle déjà sombre) ; chaque
  image (sablierHold) : stunCounter à 1 (un ennemi ou tir figé ne blesse pas Link), var2a et
  invincibilityCounter comme updateEnemies (arrêté), un coup qui porte = la vie qui baisse
  (var30-3f : coups par ennemi ; $0a-$19 : leur vie). Puis min(coups, 12) coups de tonnerre
  (SND_STRIKE, l'écran tremble de plus en plus), SND_BIG_EXPLOSION_2, INTERAC_EXPLOSION sur chaque
  ennemi touché, vie -= 1 + ... + (n-1) ; recharge 8 s (un 2e retournement : SND_ERROR).
- Test : python tools/test_sablier.py DOSSIER (la Lune le donne ; Dark Link figé, 3 coups, +3).
  Planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/sablier.png

## Le contre parfait (idée de Denis, comme dans Onimusha)
- code/ages/balladeParry.s (section à part) : swordParent.s note l'image où l'épée sort (wcde3 ;
  wcde3+1 = 1 : armé) ; collisionEffects.s (les coups qui touchent Link) : un ennemi (pas un
  projectile) qui touche Link moins de BALLADE_PARRY_WINDOW (6, difficile comme l'Issen) images
  après -> pas de dégâts,
  SND_BIG_EXPLOSION, l'écran tremble, Link invincible 60 images et posé de l'autre côté de
  l'ennemi (si la case est libre), l'ennemi à 0 point de vie ; un boss ou mini-boss (identifiant
  $70 et plus, Ramrock) perd BALLADE_PARRY_BOSS_DAMAGE (8) points sans mourir de ce coup. wcde3 ne
  sert à Ages que pendant le générique.
- Seulement une fois appris (GLOBALFLAG_BALLADE_CONTRE $61, testé dans collisionEffects.s) : à la 3e
  profondeur de la Fosse (5:d2 et plus bas), fosseAir pose GLOBALFLAG_BALLADE_CONTRE_PRET ($62) ;
  en remontant, Bulle (surfInstructor) le lui apprend tout de suite (TX_5b34). test_fosse.py le
  vérifie ; test_contre.py : pas appris = touché ; 8 images avant = trop tôt (pas de contre).
- Test : python tools/test_contre.py DOSSIER (la même scène rejouée : sans rien faire Link est
  touché ; l'épée sortie 3 images avant, dos au Stalfos : le contre).

## Pièges déjà rencontrés
- La brique 64 (bord de roche) est une FALAISE dans tous les décors d'extérieur (cliffTiles.s,
  ANGLE_DOWN) : Link saute par-dessus en marchant vers le bas et tombe dans l'écran du dessous.
  Pour un mur de roche, prendre 60 (Mont-Braise, île des Échos).
- Salle de boss / mini-boss d'Ages : les portes doivent être OUVERTES dans le plan (a0) et fermées par
  INTERAC_DOOR_CONTROLLER $08-0b. Un volet déjà fermé dans le plan ne compte pas dans wcc93 : le
  boss (Fouisseur, Swoop…) attend indéfiniment que wcc93 retombe et Link reste gelé.
- Les heredocs Bash de l'outil réduisent `\\` en `\` : écrire les fichiers avec des `\` via Write/Edit.
- `parseText.py` lisait le texte avec l'encodage Windows : corrigé (UTF-8) dans le fork.
- Textes : style YAML `|-` avec retours à la ligne choisis à la main ; `\stop` en fin de ligne.
- Coucher Link (LINK_ANIM_MODE_COLLAPSED) : `writememory wDisabledObjects, $04` (pas $91, qui gèle
  Link et l'empêche de changer d'état), `asm15 setLinkForceStateToState08`, attendre
  `checkmemoryeq w1Link.state, LINK_STATE_08`, puis écrire wcc50 (son 1er passage l'efface).
  Pour le relever : `enableallobjects`, `wait 1`, puis `setdisabledobjectsto91`.
- Sprites `spr_*` : couleurs inversées (noir = transparent, gris foncé = couleur 1, gris clair = 2,
  blanc = 3). Marine = palette 2 (noir / rouge / crème), animations du perroquet (INTERAC_KNOW_IT_ALL_BIRD).

- Banque 3 (cinématiques) pleine : le film est dans sa propre section superfree (`balladeFilm`),
  appelée par `jpab` depuis `introCinematic_filmCaller` ; n'y utiliser que des fonctions de la banque 0.
- `jr` limité à ±127 octets : utiliser `jp` vers les fonctions communes d'un fichier long.
- Sprites OAM : le premier écrit passe devant (dessiner du premier plan vers le fond).
- WLA-DX : `.db $aa <TX_xxxx` est lu comme une comparaison (`$aa < TX`) : séparer par des virgules.
- Select : appui court = la carte ; maintenu BALLADE_SELECT_HOLD_FRAMES images = Marine parle
  (`code/ages/balladeMarine.s`, table groupe/salle/texte, sinon TX_5a10-13 au hasard) (bank2.s,
  b2_updateMenus ; compteur wBalladeSelectTimer en $cde5).
- Film : `tools/play.py "w560 ..."` arrive vers l'arrivée de la mouette (le film dure ~1100 images).

## Salles
- Plans : `story/salles/*.txt` (salle XX decor YY + 8 lignes de 10 briques), objets dans
  `story/salles/objets.txt` ; `tools/make_rooms.py` (appelé par build.sh) écrit roomGGSS.bin et
  group1Tilesets.bin, et redéfinit les objets de nos salles à la fin de objects/ages/mainData.s
  (régénéré depuis upstream/hack-base : ne pas éditer ce fichier à la main pour nos salles).
- Le dossier out/ (pas dans git ; plan dans out/LISEZMOI.txt) : la ROM (gulls_of_life.gbc), le
  patch (.bps), base.gbc ; les zips à donner dans out/livraisons/ (tools/make_zip.py) ; les aperçus
  à écouter dans out/apercus/, numérotés par niveau (« 7-palais_apercu.wav » ; 0 = partout ;
  tools/record_music.py, tools/test_rythme.py) ; les sorties des tests dans out/tests/ (lancer
  python tools/test_X.py out/tests/t_X) ; les vieux essais dans out/archives/ (anciens_tests,
  captures, images, logs, roms, scripts). Rien en vrac à la racine du dépôt ni de out/.
- Fichier de disposition = selon le GROUPE de la salle (hack-base, @getLayoutGroup) : groupe 0 ->
  room00SS, 1 -> room02SS, 2 -> room01SS, 3 -> room03SS (l'octet 6 du décor est ignoré).
- hack-base : chaque décor a ses propres images (gfx/ages/gfx_tilesetXX.png), briques
  (tileset_layouts_expanded/ages/tilesetMappingsXX.bin) et collisions : un nouveau décor doit les
  avoir (tools/make_songe.py les copie pour $7d-$7f).
- `python tools/catalog.py 10 18` : planche numérotée des briques ; `--salles 9a 9b` : photos de
  salles avec les numéros. Décor 10 = village du passé (maisons 8a 81 82 / 90 91 92 / f6 de f6,
  toit long 8f + f6 a3 de, arbres 08 09 / 2c 3c, buisson cd, sol 3b, pavés 0c, eau fa/fc, pont 1d/1e,
  colonnes 99) ; décor 18 = plage (sable bf, rivages 21/24/26/27, coins 22/28/2a, buisson c5,
  planches 0e, palmier 80 81 / 90 91).
- Téléporter Link dans PyBoy : écrire $81, salle, $00, position, $03 en wWarpDestVariables ($cc47).

## Le Songe
- Réel = groupes 1 (dehors) et 3 (dedans) ; Songe = groupes 0 et 2, mêmes numéros de salles.
  Décors du Songe $7d (village), $7e (plage), $7f (auberge), palettes bleutées (tools/make_songe.py).
  Les salles du Songe sont des copies automatiques (tools/make_rooms.py) sauf story/salles/songe.txt.
- Passage : balladeMarine.switchDream (groupe xor 1, même salle, case de Link). Le lit de l'auberge
  (3:9e, case $17 vers la droite, LINK_STATE_SLEEPING) envoie dans le Songe (2:9e) ; Select dans le
  Songe crée INTERAC_MARINE $01 qui propose le réveil.
- Ondulation : INTERAC_BALLADE_DREAM_FX ($e9), ajoutée d'office à chaque salle du Songe. Elle écrit
  wBigBuffer à chaque image : PAS de « loadscript » dans le Songe (ces scripts tournent depuis
  wBigBuffer) ; et elle se met en pause pendant les textes (le mode « vague » cache les boîtes).
- Tests : BALLADE_SANS_ONDULATION=1 ./build.sh compile sans l'ondulation.
- Marine humaine : art/marine_humaine.txt (4 poses de villageoise d'après la branche sprites/marin, robe
  redessinée : orange, ceinture et ourlet clairs ; palette 3 = cheveux orange), gfx $e2.

## Le Phare Éteint (donjon 1)
- Emplacement du 1er donjon d'Ages (index 1, groupe 4, décor 36), un seul étage tout en hauteur
  comme un phare (dungeon01LayoutPhare : pied 1b-14-15, tour 16-18-17, galerie 19-12-1a, Jack 13,
  la lumière/essence 11). Dans un donjon, la salle voisine vient du plan (wDungeonMapPosition ±1/±8),
  pas du numéro de salle. Salles : story/salles/phare.txt (« sombre », « boss » après le décor) ;
  make_rooms.py écrit aussi group4DungeonProperties.bin (mini-carte, bit $80 = salle sombre).
- Le temple : la Lanterne, dans un donjon, crée une graine de feu (ITEM_EMBER_SEED sous-type 0,
  comme la sacoche) : elle allume les torches (tuile 08 -> 09 ; PART_LIGHTABLE_TORCH). Salle sombre
  = bit $80 + obj_Part $08 $00 $00 (s'éclaire torche après torche, rend les torches allumables).
  Volet ouvert par N torches : INTERAC_DOOR_CONTROLLER $1e $14 (2 torches, haut) ; coffre :
  INTERAC_TRIGGER_TRANSLATOR $24 $02 N $01 + INTERAC_DUNGEON_SCRIPT $20 $00 Y X.
- Jack (Pumpkin Head, boss 4:13) : la citrouille tombe (épée sur le corps) ; la flamme de la
  Lanterne la brûle (pumpkinHead_head_checkBurned : var2a = $9b, état $17 pendant 240 images) et le
  fantôme sort, touchable. Plus besoin du bracelet. Banque 15 (Enemy_Code_Bank0f) pleine à
  quelques octets près. En entrant, INTERAC_MARINE $04 : Jack menace (TX_5a34), Marine réplique
  (TX_5a35), une fois (ROOMFLAG $40). Le boss attend que les volets se ferment derrière Link
  (wcc93) : un test doit entrer en marchant, pas par téléportation.
- Mini-boss : le Ghini géant d'Ages (salle 4:18, ses objets d'origine).
- Briques du décor 36 : tools/render_room.py SORTIE --decor 36 (portes à clé 70-73, du boss 74-77,
  coffre f1, escaliers 44/45 ; f4-f7 sont des trous). Coffres : data/ages/chestData.s (groupe 4).
- Objet de coffre : mode d'apparition $38 (TREASURE_OBJECT_HARP_02 = la Lanterne ; les harpes
  d'origine, mode $0a, ne sortent pas d'un coffre).
- Entrée : porte 1:7b -> destination 4:$02 ; sortie 4:24 -> 1:$4a.
- Après l'essence : essence.s (@essenceWarps, ligne du donjon 1) ramène sur le cap 1:7b, où
  INTERAC_MARINE $02 (objets.txt) joue la fin si l'essence 1 est là, une seule fois (ROOMFLAG $40).
- Lanterne des Songes = la harpe d'Ages : harpFluteParent.s saute directement au voyage dans le
  temps (groupe xor 1, même salle), dehors seulement ; le coffre donne l'air des Âges (paramètre $03).
  L'eau de nos îles ($fa) est dans timewarpInvalidTiles.s (sinon Link se noie à l'arrivée).
  La table « renvoyé par une force étrange » (miscCutscenes.s) est vidée.
- Tests : tools/test_temple.py (torches, Jack, essence), tools/test_lanterne.py, tools/test_fin.py
  (DOSSIER_CAPTURES).
- Patch : python tools/make_patch.py "chemin/ROM Ages (USA).gbc" -> out/gulls_of_life.bps.
- Le zip du jeu complet (privé) : python tools/make_zip.py [ROM] [hud=bas|haut] ->
  out/livraisons/GullsOfLife-v1.0-8-complet[-barre-en-bas].zip (le patch BPS + LISEZMOI / README ;
  la barre en bas par défaut). Jamais de ROM dans un zip à donner.
- Le zip de Denis, pour lui seul : python tools/make_zip.py perso -> « Legend of Zelda, The - Gulls
  of Life.zip » à la racine du dépôt (ignoré par git), avec la ROM prête à jouer, le patch, le
  LISEZMOI. À refaire après chaque changement qu'il veut essayer.
  La ROM Ages (USA) est dans D:\DOCS\Documents\GitHub\ZeldaOracleCombinedFR\. Versions : v1.0/N
  (tag v1.0-N) = N donjons jouables ; v1.0-2 = chapitres 1-2 (ROM obtenue CRC32 6f5d4e60).
- Nom des donjons sur la carte : tools/make_blurbs.py (NAMES ; lettres manquantes dessinées dans
  DRAWN) ; la version française a son gfx header (GFXH_DUNGEON_N_BLURB_FR) et une ligne dans
  balladeLangGfxHeaders (data/ages/gfxHeaders.s).
- tools/render_room.py dessine n'importe quelle salle sans lancer le jeu (adresse des tuiles = idx ^ $80).

## Pièges (suite)
- wTextboxFlags (ex. TEXTBOXFLAG_ALTPALETTE1 sur fond noir) est remis à zéro après chaque texte :
  le réécrire avant chaque showtext.
- Un PNJ posé sur les planches du ponton (0e) ne réagit pas au bouton A : le mettre sur le sable.
- Superposer un PNJ et Link (câlin) : `writememory wLinkCanPassNpcs, $01` sinon le PNJ solide
  pousse Link ; le jeu dessine Link DEVANT tout objet moins de 11 pixels plus bas que lui
  (objectSetPriorityRelativeToLink) : pour un vrai câlin, Marine passe derrière (au-dessus de
  Link, son visage par-dessus son épaule). Remettre $00 après.
- Le Songe ouvre la mer en deux là où était le pont du sentier (0:8a : murs de vagues fe/ff, fond
  de la mer 1a/1b) ; dans le Réel (1:8a) l'île est coupée en deux, sans ouvriers pour réparer.
- Banque des scripts (mainScripts, banque $0c) presque pleine : les longs scripts vont dans
  scripts/ages/balladeLong.s (loadscript), sauf dans les salles du Songe avec ondulation.
- Ne plus réécrire l'historique (amend / force) : une autre session travaille dans ce dépôt
  (index.html, page du jeu).

- Songe : la vague (INTERAC_BALLADE_DREAM_FX) remplace le défilement horizontal ligne par ligne ;
  elle y ajoute wGfxRegs2.SCX en une seule passe (sinon écran figé ou déchiré entre deux salles).
  L'objet est invisible (sinon une image au hasard en haut à gauche).
- Ages modifie des cases de certaines salles au chargement (code/ages/roomSpecificTileChanges.s,
  data/ages/singleTileChanges.s) : désactivé pour les salles qu'on réutilise. À vérifier pour
  toute nouvelle salle.
- tools/check_edges.py [--fix] : bords entre salles (pas de buisson coupable face à un mur).
- Un script chargé par loadscript ne peut pas afficher de texte avant la fin de l'arrivée dans la
  salle (la boîte est effacée aussitôt) : attendre (ex. que Link soit allongé).
- Case B/A : la harpe (Lanterne) prend la « petite version » de l'icône (demi-tuiles $ad-$ae de
  spr_item_icons_3.png, x = 104), 8 pixels de large ; l'inventaire et le coffre prennent $ab-$ac.

## Deux langues (une seule ROM)
- Langue 0 = anglais (story/textes.en.yaml), 1 = français (story/textes.yaml), choisie au réveil sur
  la plage (TX_5a17), gardée dans la sauvegarde (wActiveLanguage, $c62a).
- tools/make_text.py écrit text/ages/text.yaml et text_fr.yaml ; le français est compilé à part
  (tools/build/parseTextLang.py, banques $71+) ; code/textbox.s choisit la table.
- Les textes d'Ages non remplacés restent en anglais ; on traduit nous-mêmes ceux que la démo
  montre (pas de copie de la VF de Nintendo dans le patch).
- Menus graphiques en français : tools/make_menus_fr.py (lancé par build.sh) écrit les gfx_*_fr.png
  (gfx_compressible/common) en recomposant les mots avec les lettres des menus anglais (lettres
  manquantes et accents dessinés dans le script, fond rayé recousu avec les vraies rayures) ;
  aperçu out/menus_fr.png. Headers $bd-$c8 (data/ages/gfxHeaders.s) + table
  balladeLangGfxHeaders : loadGfxHeader (bank0.s, balladeLangGfxHeader) prend la variante
  française si wActiveLanguage = 1. Ne JAMAIS importer les images de la ROM européenne.
- Choix du fichier (langue pas encore connue) : saveFile écrit wActiveLanguage en SRAM $bff0
  (libre, après les 6 copies de fichiers) ; fileSelectMode0 (bank2.s, balladeMenuLanguage) la
  relit. Premier démarrage = anglais. « Sauver et quitter » relance le jeu (logo, film, titre).
- Test : python tools/test_menus.py DOSSIER [fr|en] [ROM] (nom, sauvegarde, retour au choix du
  fichier, inventaire, Game Over).
- tools/check_text.py vérifie les deux fichiers (16 caractères, mêmes noms, police).
- Police : seulement les accents de la version US (pas de « ô » : écrire « coté »), vérifié par
  tools/check_text.py.

## La barre d'état en bas (option, comme Link's Awakening)
- Reprise telle quelle de « Zelda Oracles combined » (branche hack/hud-bottom de son dossier
  oracles-hud, fr/port_hud_bottom.py) : ne pas la réinventer, ce projet-là l'a testée en détail.
- Option = un octet en ROM : table « GULLSOPT » en $3fe0 de la banque 0
  (code/ages/balladeOptions.s, FORCE), BALLADE_OPT_HUD_BAS = $3ff0 (0 en haut, défaut ; 1 en bas).
  `python tools/options.py ROM [hud=bas|haut] [SORTIE]` la lit / la change sans recompiler (somme
  globale recalculée) ; patch : make_patch.py sur la ROM obtenue.
- Principe : quand l'écran a la barre en haut (wGfxRegsFinal.LYC < $18, interruption en mode 2, 3
  ou 5), vblankInterrupt -> balladeHudBasVblank (banque 0) -> balladeHudBas.vblankBody (section à
  part) : tout est fait 16 lignes plus haut (SCY + $10), la barre prend les lignes $80-$8f
  (wBalladeHudPhase : les événements de l'interruption, BALLADE_HUD_PHASE_*). lcdInterrupt saute à
  balladeHudBasLcd si wBalladeHudBas (1 en jeu, 2 dans un menu). Les objets : balladeHudCameraY /
  balladeHudLdiY (_getObjectPositionOnScreen) ; les sprites des menus : balladeHudMenuSpriteY ;
  les icônes A/B : balladeHudItemsY / balladeHudFixItemsY (updateStatusBar_body, banque 2).
- La banque 0 semble pleine dans la ROM, mais c'est l'éditeur de liens qui y range des sections
  superfree (titleGull...) : du code ajouté dans la section Bank_0 les pousse ailleurs.
- Un objet placé « fixe à l'écran » d'après hCameraY (radar de Ghost Babel, jarre du Terrier)
  remonte avec le reste : rien à faire.
- Test : python tools/test_hud.py DOSSIER (village, Marine qui parle, défilement, inventaire, carte,
  Songe, auberge, Phare ; en haut | en bas). Les autres tests prennent ROM=DOSSIER/gulls_hud_bas.gbc.
  Planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/hud.png

## Écran titre
- Après le film, plus de montée de l'arbre : introCinematic_gotoTitle -> écran titre.
- tools/make_title.py : image en bandes (ciel, logo, aube, mer), 6 palettes, GFXH_TITLE /
  PALH_TITLE ; lettres du logo dans art/titre_logo.txt (tools/draw_title_logo.py, une fois).
- Logo rose corail en Palatino gras italique (Denis : pas de jaune, féminin, c'est Marine).
- Marine en mouette est un sprite animé (code/ages/cutscenes/titleGull.s, spr_title_gull) : elle
  arrive, se pose sur le « s », sautille, clin d'œil + cœur, repart. Point de pose : LAND_X/Y
  (make_title.py) = TITLE_GULL_LAND_X/Y (titleGull.s).

## Choix de conception (Denis)
- Marine ne suit PAS Link à l'écran (trop de sprites, ça bloquerait des choses) : elle voyage au chaud
  dans sa tunique. Elle parle depuis la tunique ; pour ses pouvoirs (planer, repérer, porter une bombe)
  elle en sort le temps de l'action, puis y retourne.

## Repères dans Ages
- Groupes : 0 présent, 1 passé (extérieurs), 2/3 intérieurs. Plage du réveil = salle 1:aa.
- Lit qui fait dormir Link : `checkLinkPushingAgainstBed` (link.s), LINK_STATE_SLEEPING -> futur passage au Songe.
- Intro : runIntroCinematic (bank3Cutscenes.s) : 0 = notre film (à la place de la chevauchée), 1 = temple
  (sauté), 2 = montée de l'arbre puis écran titre.
- Film : visage de Marine dans les nuages (art/film_sprites.txt @face, palette 5, scintillement
  pour l'effet de vision ; minuteur en $cbc0). Références de Denis : portrait pixel de Hyrule
  Warriors, fin du remake Switch.

## Musique et bruitages
- Partitions lisibles dans `music/*.txt` (notation en tête de music/phare.txt : `d5:2` = note + durée
  en croches, `-:3` silence, `4f` = images, `2/3` = triolet, `[v6] [duty 1] [onde 0e] [vib e1]
  [gate .8] [detune 1]`, `( ... )x8`, `<melodie+3>` = écho d'une autre voix, `mouette:3` = cri de
  mouette, `[chant mouette]` = notes chantées comme un cri). `tools/make_music.py` (build.sh) vérifie
  mesures et durées des 4 voix, écrit `audio/ages/mus/ballade.s` (une section superfree par morceau),
  `audio/ages/balladeChannelPointers.s` (tables des canaux, incluses par soundChannelPointers.s) et
  la musique des salles (`audio/ages/groupNIDs.bin`, un octet par salle ; liste ROOM_MUSIC).
- Moteur d'Ages : canaux 0/1 = carrés (accordéon / mélodie), 4 = onde (basse ; `duty` = n° de forme
  d'onde, le volume y est ignoré), 6 = bruit (`note $2a` charleston, `$2e` caisse claire ; types dans
  audio/common/noise.s). Un silence NE coupe PAS le bruit : prendre un bruit qui s'éteint seul
  (pas $22/$28/$30). Durées en images (60/s) ; les carrés jouent à partir de c2 ; `cmdfd` décale la
  hauteur (en unités du registre de fréquence). Bruitages : canaux 2/3/5/7 ; `cmdf0 $X0` passe en
  fréquences brutes (`.db poids_fort poids_faible durée`).
- La table des canaux est dans la banque du code audio, les données dans n'importe quelle banque
  (m_soundPointer stocke un écart de banque).
- Les morceaux (tous validés par Denis à l'écoute) :
  - $01 MUS_TITLESCREEN : music/titre.txt, la Ballade du Poisson-Rêve chantée par Marine en mouette
    (notes de LADX, MusicMarinSing), rythme 3+3+2, vrais cris de mouette dans les silences.
  - $2e MUS_BOSS : music/theme.txt (= MUS_BALLADE_THEME $44), la Ballade en version énervée façon
    Ninja Gaiden, puis « Marine est déterminée ». Tous les boss la jouent (commonBossCode).
  - $2d MUS_MINIBOSS : music/miniboss.txt, façon Hyrule Warriors. Tout miniboss d'Ages la joue
    (le Ghini géant du temple compris) ; sinon `setmusic MUS_MINIBOSS`.
  - $41 MUS_BALLADE_PHARE : music/phare.txt, chant de marins en 6/8 avec « HEY ! » (forme d'onde
    « voix » $2e de audio/common/waveforms.s, d'après l'enregistrement de Denis).
  - $42 MUS_BALLADE_ILE : music/ile.txt, l'île de la Brume (1:79-ac et 0:79-ac), brume et écho.
  - $43 MUS_BALLADE_AUBERGE : music/auberge.txt, swing jazzy et chaleureux (3:9e et 2:9e).
  - $45 MUS_BALLADE_VEILLEUR : music/boss.txt, combat façon Zelda, en réserve pour un autre boss.
  - $3d MUS_BALLADE_GRELOT : music/grelot.txt, Hameau-Grelot (1:00-33, 0:00-33, 3:21-22, 2:21),
    boîte à musique + fanfare de jouets en 6/8, un peu de travers (hémiole dans le pont).
  - $3b MUS_BALLADE_COFFRE : music/coffre.txt, le Coffre à Jouets (4:2b-3b), xylophone, tambour,
    contrebasse ; refrain en sol, marche des soldats de bois.
  - $25 MUS_BALLADE_LAGUNE : music/lagune.txt, la Lagune (valse lente, guitare de plage) ; au
    lieu de MUS_SYMMETRY_PAST. $18 MUS_BALLADE_RECIF : music/recif.txt, le Récif Murmurant
    (nappes, écho, gouttes) ; au lieu de MUS_MERMAIDS_CAVE.
  - $0b MUS_BALLADE_GERUDO : music/gerudo.txt, la Vallée Gerudo d'Ocarina of Time dans la version
    violon de Taylor Davis (la plage du forain, 1:ac et 0:ac ; au lieu du village de Lynna).
  - $3c MUS_BALLADE_DEESSE : music/deesse.txt, la Ballade de la Déesse (Skyward Sword) = la berceuse
    de Denis jouée à l'envers ; au lieu de MUS_SYRUP. $33 MUS_BALLADE_LORULE : music/lorule.txt, le
    Château de Lorule relevé dans la partition de Denis (Partoche\MSCZ) ; au lieu de MUS_TWINROVA (plus
    de combat contre Twinrova). Les deux : le boss dansant du Terrier ; à faire valider à l'oreille.
    Relevée dans son mp3 (hauteur dominante toutes les 23 ms, grille de doubles-croches à 120 à la
    noire ; accords fa#m ré mi do#, confirmés par Chordify). Le violon = l'onde avec sa forme
    d'onde WF_BALLADE_VIOLON ($2f, une dent de scie adoucie) et du vibrato : sur un carré, Denis
    n'entendait « pas un seul violon » ; pas de basse continue (« trop de basse »). Validée (v2).
  - $2c MUS_BALLADE_ZELDA2 : music/zelda2.txt, le thème du Temple de Zelda II, pour le duel contre
    Dark Link (5:c4 ; 5:c2-c3 gardent $49). Relevé par un script dans la partition MuseScore de
    Denis (« Zelda 2_ Temple Theme.mscz ») ; au lieu de MUS_MAPLE_GAME. Validé (« excellent »).
  - $38 MUS_BALLADE_BERCEUSE : music/berceuse.txt, la berceuse de Zelda, relevée dans la
    partition de Denis (« a-Violon\Zelda's Lullaby.mscz », clarinette + harpe : la bonne ; l'autre
    « Partoche\MSCZ\Zelda's Lullaby.mscz », un trio de flûtes, a le pont une octave trop haut) ;
    au lieu de MUS_ZELDA_SAVED (« Zelda sauvée » d'Ages, que Denis ne reconnaît pas comme la
    berceuse). Zelda à la tour, Zelda au téléphone.
  - $2a MUS_BALLADE_DUO : music/duo.txt, le duo Marine / Zelda en haut de la tour (au lieu de
    MUS_CREDITS_2) : la Ballade chantée par la mouette, la berceuse avec Marine une sixte au-dessus
    (en mouette, puis sa vraie voix), le pont de la berceuse à l'unisson, la harpe pour finir.
  - $1d MUS_BALLADE_GENERIQUE : music/generique.txt, le générique : la Ballade, un pont, la
    berceuse (la même partition), le matin, la Ballade ; en douceur (Denis : « un générique de
    fin, moins violent et plus doux » : charleston seul, volumes bas). Denis : « ça va faire
    pleurer ».
  - Une section peut avoir sa propre ligne `mesure` (3/4 au milieu d'un 4/4).
  - Les partitions MuseScore (.mscz = un zip avec un .mscx) : un script lit chaque portée (voix 1,
    la note du haut ou du bas des accords, liaisons fusionnées, reprises dépliées d'après la
    1re portée) ; les durées de plus de 255 images sont à couper.
  - Plus AUCUN numéro vide : $24 n'est PAS libre (MUS_SYMMETRY_PRESENT, avec un cas spécial dans
    bank1.s). Pour une nouvelle île, réutiliser un morceau d'Ages qu'on n'entend plus (comme $25
    et $18 : vérifier qu'aucun code ne le teste, grep MUS_xxx).
- SND_BALLADE_GULL = $d6 : cri de mouette de LADX (JINGLE_SEAGULL) porté image par image ; joué au
  clin d'œil de Marine dans le film. Le même cri existe dans la musique (`mouette:3`).
- Denis accepte qu'on reprenne sons, musiques et objets de Link's Awakening DX
  (https://github.com/zladx/LADX-Disassembly) ; pas la VF de Nintendo pour les textes.
- Le désassemblage de LADX est sur la machine : D:\DOCS\Documents\GitHub\ZeldaOracleCombinedFR\LADX-Disassembly-main
  (sons : src/code/audio/, musiques, sprites : src/gfx/...). Le lire là plutôt que sur GitHub.
- Aperçus à écouter : `python tools/record_music.py [film titre phare ile auberge boss veilleur
  miniboss theme grelot coffre lagune recif braise forge echos cathedrale tarkin ... generique
  zelda2 berceuse duo]` -> out/apercus/NOM_apercu.wav ; `ROM=chemin` pour une autre ROM ; les morceaux sans
  salle sont lancés en détournant playSound (crochet PyBoy). Denis veut ÉCOUTER une musique avant
  qu'on la pousse ; ses références : Wind Waker / Linebeck (marin), Resident Evil (salle de
  sauvegarde), Hyrule Warriors, Ninja Gaiden NES.

## Boss de fin en rythme (boss du donjon 8, prototype)
- Idée de Denis (story/idees.md) : la musique se tait, il reste un métronome ; A en rythme de la
  Ballade fait revenir la chanson note à note ; Marine chante la suite et donne le coup de grâce.
- INTERAC_BALLADE_RHYTHM ($ea) : code/ages/balladeRhythm.s (section à part ; banque $10 = 6 octets).
  Salle de test 4:4a (arène de l'ancien donjon 3), silencieuse en entrant (musique de salle $f0 =
  SNDCTRL_STOPMUSIC) : Marine parle (« Allez, donne-moi le 'La' ! »), puis le morceau commence.
- 5 niveaux, comme les 5 étapes de Lorule Castle (A Link Between Worlds, la référence de Denis ;
  analyse : étape 1 sans basse, 2 + basse, 3 + percussions, 4 + aigus/cuivres, 5 tout) : un bon tour
  de la phrase = un niveau de plus = un autre morceau (même phrase, un instrument de plus), lancé au
  début du tour suivant. MUS $47 (music/rythme.txt, avec 2 mesures de décompte), $49 (rythme2),
  $4b (rythme3), $37 (rythme4), $3a (rythme5) ; puis $48 (rythme_fin.txt : Marine chante la 2e
  moitié de la Ballade). make_music.py vérifie que les 5 niveaux ont exactement les mêmes notes à
  frapper. Numéros pris parmi les musiques vides d'Ages ($3b et $3d sont depuis pris par l'île 2).
- Technique : le morceau joue en entier, le jeu coupe les voix avec NR51 ($ff25 ; le moteur d'Ages
  ne l'écrit qu'au démarrage, et code/audio.s le remet à $ff à chaque nouvelle musique : sortir de
  la salle rend le son). Bruit (métronome / batterie) toujours ; mélodie ouverte jusqu'à la fin de
  la note après un coup juste ; harpe puis basse à 6 / 12 coups justes d'affilée.
- Réglé tolérant (Denis : « c'est pas un jeu de rythme ») : fenêtre ±12 images ; un coup en retard
  mais plus près de la note suivante compte pour la suivante ; note ratée = enchaînement / 2 ; coup
  dans le vide = -2. Bon tour = notes justes - coups dans le vide >= 14 sur 18 (taper sans arrêt ne
  marche pas). Constantes BALLADE_RHYTHM_* (constants/common/version.s).
- Marine (TX_5a36-3d, 2 lignes seulement : une 3e attendrait A ; \wait(120) = bulle de ~3 s qui se
  ferme seule, demandé par Denis) : en arrivant ; après chaque bon tour (« Ouais... Je
  reconnais !... », « C'est ça ! Plus fort ! », « Je reprends mon souffle... », « Ma voix... Elle
  revient ! », « Tu as retenu ♥ ! ») ; « Je vais me le faire ! » quand elle chante ; à la fin de son
  chant, le coup de grâce « RETOURNE D'OÙ TU VIENS ! », puis le boss meurt. Pendant une bulle Link
  ne bouge pas : pas de jugement (les bulles tombent dans les mesures sans note). \heart = cœur
  (tools/check_text.py le compte pour 1 caractère).
- Le temps : wBalladeRhythmClock ($cde9), compté dans updateSound (le son tourne sur
  l'interruption du minuteur, pas sur les images) et remis à zéro quand le boss lance un morceau.
  make_music.py écrit la table des notes à frapper (data/ages/balladeRhythmNotes.s, depuis la
  mélodie de la boucle de music/rythme.txt) : changer la partition change le jeu.
- Rien n'y mène dans le jeu normal. Accès secret pour le tester : à l'écran titre, TENIR SELECT et
  appuyer sur START (petit son de secret), puis choisir un fichier : la partie commence dans 4:4a.
  Après le boss, le jeu revient au début (logos, titre). Le code est en SRAM $bff1 (effacé à chaque
  écran titre et à chaque début de partie) ; balladeRhythm.checkTestStart (appelé par
  initializeGame, bank1.s) remplace le point de départ, et le vrai est rendu en arrivant dans la
  salle (wBalladeRhythmSpawn) : sauvegarder pendant le test ne change pas le départ du fichier.
- Test + aperçu : python tools/test_rythme.py [DOSSIER] (ROM=...) -> out/apercus/8-rythme_apercu.wav (un
  joueur qui rate le 1er tour puis réussit les 5 niveaux, Marine, le coup de grâce) ; il rejoue
  aussi les vrais coups de Denis et le code secret. Étape en $cdec, coups en $cdeb.
- tools/rythme.html (navigateur) : la partition de la phrase avec un curseur ; Denis tape à la
  barre d'espace (tenue = épée maintenue), mêmes règles que le jeu ; le texte du résultat (écart de
  chaque note en images) se colle à Claude.
- À faire pour le vrai boss : le boss lui-même (ici : tremblement + SND_BOSS_DEAD), un repère visuel
  du rythme, qui donne l'épée (ici la salle de test la met sur A). Idée de Denis : le donjon final
  en 5 étages aussi, comme Lorule Castle.

## Les Songes des Héros et le Sifflet de Marine (idée de Denis, île 6)
- Au Nid des Vents, dans le Songe (0:48) : INTERAC_BALLADE_CREUSE $1c (Marine explique, TX_5b26,
  tant que le 1er rêve n'est pas vu) crée la bulle $1d (y $48, x $68) ; Link la touche : le
  prochain rêve (balladeSonges.nextDream). Trois rêves en groupe 5 (story/salles/songes.txt) :
  5:eb la forêt (décor 7d ; la fée $1f l'interrompt toutes les 100 images, TX_5b27-2a ; en haut,
  y < $1c : TX_5b2b), 5:ec la clairière des masques (décor 7d ; $20 crée trois masques $21, var03
  = 0 la Pousse, 1 le Roc, 2 les Eaux ; A : le masque sur la tête de Link, TX_5b2d-2f ; les trois :
  TX_5b30), 5:ed Célesbourg (décor 08 ; la princesse = $11, blonde ; $22 : TX_5b31, elle pousse
  Link à droite dans le vide, Marine le rattrape, TX_5b32-33). Drapeaux GLOBALFLAG_BALLADE_SONGE1
  ($5f), SONGE2 ($60), SIFFLET ($5e). backToNest : retour à 0:48 (le noctambule repart de zéro).
- INTERAC_BALLADE_DREAM_FX $02 : l'ondulation sans le noctambule (les salles des rêves).
- La Lanterne ne marche pas dans les groupes 4 et 5 (harpFluteParent.s : sinon, du groupe 5 au 4).
- Musiques des rêves (audio/ages/group5IDs.bin) : 5:eb $0f (la fontaine des fées), 5:ec $1f, 5:ed
  $15 (le Nid des Vents) ; pas de nouvelle musique.
- Le Sifflet (link.s, linkState02) : la chute finie (pas TILETYPE_WARPHOLE) appelle
  balladeMarine.checkSifflet (le drapeau, ou la salle 5:ed) -> wBalladeCatch = 1 ; Link attend
  invisible à son point de retour ; siffletUpdate crée INTERAC_MARINE $07 (catcher) qui plonge du
  haut de l'écran (3 px par image), puis wBalladeCatch = 3 : Link réapparaît sous elle sans dégâts
  ni clignotement ; elle repart vers le ciel. La noyade (@substate5) n'est pas concernée.
- Mémoire : wBalladeCatch $c595, wBalladeSongesMasks $c596, wBalladeSongesWorn $c597. Piège :
  Interaction.var31 = pressedAButton (ne pas s'en servir pour un objet qu'on peut « parler » à A).
- Dessins : art/ile_marine.txt, images 2 (la bulle), 3-4 (la fée), 5-7 (les masques).
- Test : python tools/test_songes.py DOSSIER (une chute avant le Sifflet coûte de la vie ; les
  trois rêves ; après, une chute au courant ascendant 1:75 : Marine le rattrape, pas de vie en
  moins). Planche : https://raw.githubusercontent.com/soaresden/ZeldaGullsOfLife/main/docs/tests/songes.png

## Retours de Denis en jouant (23 octobre 2026)
- La carte (Select) : tools/make_minimap.py (dans build.sh, après make_rooms) dessine nos îles d'après
  les salles (tools/render_room.py), 5 palettes calculées, la mer autour ; les noms sous le curseur
  (TX_0302-030a + la Brume $36-$38 ; tables pastMapTextIndices / presentMapTextIndices) ; plus les
  images ni les changements de la carte d'Ages (bank2.s, mapMenu_state0 : @noSubstitutions).
- Boussole et carte d'office dans chaque donjon (balladeFin.resetDungeon, en entrant) ; leurs
  coffres donnent 10 rubis (postGameChest).
- Après une essence : wActiveMusic = $ff (pas 0 : « pas de musique » jusqu'à une scène d'Ages).
- Le Phare : ses salles 4:1d-1f avaient la musique d'Ages ($13) ; la Lanterne sort entière du coffre
  (interaction60 $68 : animation 3) ; Ghini géant et Jack à 24 points de vie.
- Marine félicite après chaque boss : INTERAC_MARINE $08 (balladeMarine.praise) dans 4:13, 4:2b,
  4:bf, 4:54, 4:64, 5:c4, 5:c7, 5:ca, 4:d7 ; quand le drapeau $80 de la salle est mis (le Terrier :
  le Bracelet), 45 images après le dernier texte ; TX_5b35-5b3d.
- Boutiques (Port-Veille 3:5e, Pépin 3:20) : Link arrive face à la sortie (m_WarpDest $65 $0 $1 :
  entrer « par le bas » le mettait en x $50, à cheval sur la sortie en x $58).
- Pontons : 0e (pont vertical) ne se prend pas par le côté ; les pontons horizontaux (Brume 1:99,
  1:ab, Lagune) = 1d / 1e. Bords qui menaient dans une salle de mer (noyade sans fin : on réapparaît
  dans l'eau) : 1:99 (bas), 1:20 (bas) : une rangée de mer sous le rivage.
- L'épée de Marine vers la gauche (balladeFin.marineSword) : l'animation 5 d'INTERAC_BALLADE_CREUSE
  (les deux moitiés échangées) ; le seul miroir (oamFlags bit 5) retournait chaque moitié sur place
  (Denis : « le sprite n'est pas dans le bon sens »).
- L'écran de progression : le 8e couplet compte après la fin (GLOBALFLAG_BALLADE_FIN : Marine le
  chante à Zelda ; « 7/8 » faisait croire à Denis que le jeu était infinissable).
- Les cœurs (28/10) : 3 + 6 réceptacles (Jack 4:13, Pantin 4:2b, la Murène 5:36, Grisaille 4:bf,
  l'Ombre de Marine 4:54, Givrolin 4:64 ; pas la Cathédrale, la Tour, le Terrier) + 9 quarts
  (Creuse-Rubis 1:ac, Mamono 5:ea, Lynels 5:ee, la carte au trésor 1:74, la grand-mère de Noé 0:62,
  la chanteuse 3:29, la Fosse 5:d2, Tic et Tac 1:20, Pépin 3:20) = 11 cœurs et un quart ; le
  compteur dit /11 et compte 33 quarts. Il en manque 3 pour un compte rond (idée : en cacher un
  sous le motif de 1:89, que Denis voulait creuser). Les salles de boss de la Forge, de la Spirale
  et du Récif n'avaient pas « boss » dans leur plan : après la fin (resetDungeon), leurs boss
  revenaient et redonnaient un réceptacle (Denis avait 15 cœurs : « Cœurs 15/12 »).
- Le Carnet et le Sablier sur B/A : loadItemIconGfx prend la « petite version » des airs de la harpe
  (index + 2 à partir de $a3) : make_sprites.py les dessine aussi 16 pixels plus loin.
- Les jeux du forain : deux niveaux (Facile, Difficile ; TX_5a4b). (Avant le 29/10, le Creuse-Rubis
  se jouait sur la plage : le chiffre sous le rubis, briques $41-$48 du décor $68.)
  Mamono : les cases sans rien autour découvrent leurs voisines (@flood, 4 par image), les monstres
  vaincus gardent leur niveau dans un cadre (briques $69-$6d), « L-n » dans la barre (le niveau de
  Link, drawNoctambuleTimer), l'épée du Darknut retirée à chaque image ; le gros lot = Dur sans être
  blessé (wBalladeMamonoHurt) : quart de cœur la 1re fois ($80), 30 rubis ensuite (TX_5b3e-3f).
  Lynels : attrapé = il ne reste qu'un cœur ; le 1er labyrinthe gagné, le 2e (5:ee,
  art/labyrinthe2.txt, plus dur) ; le 2e gagné : 20 rubis, un quart de cœur la 1re fois ($80 de 5:ee).
  (Les quarts du forain : 3 au lieu de 4.)
- Le forain, depuis le 29/10 (Denis) : le démineur (le Creuse-Rubis) se joue dans l'arène du Mamono,
  à sa taille (13 x 8 ; balladeMamono.s, wBalladeCreuseMode 0) : des bombes de niveau 1 (14 en
  Facile, 20 en Difficile : @mineCounts), le chiffre = les bombes autour ; une case sûre : des
  rubis (1-2 bombes 1, 3-4 : 5, plus : 20 ; @mineSafe) ; toutes : gagné (@mineWin, l'Anneau
  Caméléon) ; une bombe : BOUM (@boom). Le champ de la plage n'existe plus : à sa place, les trois
  coffres du forain (balladeObjects.forainChest, INTERAC_BALLADE_OBJECT $5f la bombe, $60 le monstre,
  $61 le Lynel ; art/forain.txt, en-tête $f1, l'icône au-dessus du coffre) : le forain ne donne plus
  les quarts, il permet d'ouvrir le coffre quand son jeu est gagné en Dur
  (GLOBALFLAG_BALLADE_FORAIN_CREUSE / _MAMONO / _LYNELS, $67-$69 ; TX_5c31-33) ; fermé : TX_5c34.
  Le quart du coffre garde son ancien drapeau (1:ac, 5:ea, 5:ee, bit 7 : la progression, la carte).
  Les coffres sont les vrais coffres d'Ages (briques $41 fermé / $42 ouvert du décor $68 : copies de
  $f1 / $f0 par make_mamono.py, qui ne s'ouvrent pas tout seuls) ; les icônes : la bombe dessinée,
  le vrai Moblin masqué et le vrai Lynel (Denis : « dessine pas, mets son sprite » ; palette 2).
  Au démineur, B pose une croix (brique $6e du décor $6a) ; au Mamono, un monstre vaincu laisse son
  image (briques $6f-$73, ses vrais sprites aux couleurs du sable : la moitié gauche et son miroir,
  comme le jeu les dessine ; sinon « un gribouillis ») qui alterne avec son chiffre, une seconde
  chacun (@blinkDead). Les monstres modèles de l'arène perdent leur collision et sont rangés hors de
  l'écran à chaque image ; leurs parties (l'épée du Darknut, PART_ENEMY_SWORD) sont effacées ET
  perdent leur collision (Part.collisionType : effacée, l'épée touchait encore Link en longeant le
  haut de l'arène ; trouvé en piégeant collisionEffect02 dans PyBoy). Link sort la Pelle (parentItemUsage.s ne la bloque
  plus) mais elle ne creuse rien dans l'arène (shovel.s : wBalladeMamonoState) ; l'icône de B
  pendant une partie : le drapeau (démineur) ou « 1-5 » (Mamono) : balladeMamono.drawBIcon, comme
  « NO ITEM » de Ghost Babel.
  Pendant une partie, le forain dit TX_5c30 au lieu de relancer ses jeux (balladeNpc.s change son
  textID ; on repayait). Mamono : une case notée se creuse ; « Dommage... » (TX_5c2f) à la 1re
  blessure en Dur. Tests : tools/test_creuse.py (le démineur, les coffres), test_mamono.py,
  test_lynels.py.
- La progression (29/10, Denis : « l'écran comme les secrets d'Ages ») : menu, 3e page, B ->
  MENU_BALLADE_PROGRESS ($0b, un vrai menu : cutscenes/generique.s, progress) : un écran noir, le titre
  en or, six lignes (le nombre / son maximum) et le total ; A, B ou Start : retour au jeu, comme de
  l'inventaire. **Jamais une téléportation sur place pour refermer un écran** : elle recharge la salle ;
  pendant un mini-boss, les portes sont déjà fermées, le combat attend qu'elles se ferment et Link reste
  figé pour toujours. balladeTracker.s compte et garde les nombres dans son objet (var30-36, adresse : wcbaa+1) ;
  les libellés : tools/make_credits.py (PROGRESS, progressMapFr / En ; les mêmes tuiles que le
  générique) ; drawNumber écrit les chiffres (l'écran éteint). Pendant une cinématique, lire
  wKeysJustPressed (wGameKeysJustPressed ne bouge pas). Test : tools/test_progression.py.
- Les anneaux gagnés (balladeRingReward) : un donneur (CREUSE $26, balladeFin.ringGiver) attend la
  fin du texte et du trésor d'avant, puis Link brandit l'anneau, avec son texte (Denis : pas
  d'annonce ; chez Tic et Tac, il brandissait le quart donné en même temps).
- Les bords d'écran (29/10, Denis : « on peut finir dans l'eau ou bloqué ») :
  balladeIslands.blockedCrossing refuse aussi d'arriver dans un mur ($0f) ou dans l'eau profonde
  ($10) sans les Palmes, d'après les tables edgeBlocked / edgeWater (tools/make_islands.py, lues dans
  les salles compilées, le Songe et le Réel).
- Le cap 1:7b : un vrai phare (tools/make_phare.py, briques $c0-$ca des décors $6c / $6d, copies
  du $10 ; pas les tuiles 4-19 et 232-239 que l'animation de la mer réécrit).
- Pendant les jeux du forain, Link n'a que la Pelle (Creuse-Rubis, Mamono : sur A, elle ne sert pas,
  A creuse) ou que son épée (Lynels : sur B, à son niveau) : balladeCreuse.setShovelLoadout /
  setSwordLoadout à chaque image du jeu ; ses objets A / B gardés dans wBalladeLoadoutA/B ($c5bb,
  dans la sauvegarde : $c5ba-$c5bf étaient libres) et rendus la partie finie ou en changeant de
  salle (objectLoading.s, donc aussi au chargement d'une partie) ; pas d'inventaire (bank2.s
  @openMenu : SND_ERROR), la Pelle ne sert pas (parentItemUsage.s).
- Lynels : une gemme -> ils ont peur et Link brille (sa palette et la 3, l'orange : balladePac @glow,
  w1Link.oamFlags, plus lentement les 2 dernières secondes) ; un coup d'épée en terrasse un
  (@checkSword : l'objet ITEM_SWORD des emplacements d'objets $d6-$df à moins de 14 pixels) ; le
  toucher ne fait rien. Combos 1, 2, 5, 10 rubis.
- Les Arbres-Passages (INTERAC_BALLADE_OBJECT $3a, art/objets.txt image 5, palette 0) : au cœur de
  chaque île (table `trees` de balladeObjects.s : 1:9b, 11, 07, 2a, 52, 67, b1, d9, 6c) ; le même
  menu que le Bateau-Rondin (le premier texte : TX_5b4a-5b4d), on arrive sous l'arbre de l'île
  choisie ; wBalladeTreeArrival ($c59d) : l'arbre d'arrivée dit « Île N » et son nom (TX_5b41+île).
  findCurrentIsland cherche la salle dans `jetties` puis `trees`. Test : tools/test_arbres.py.
- L'argent (Denis : « on gagne plein d'argent ») : coffres à rubis divisés par 2 à 4 (chestData.s),
  boussole / carte 10, Creuse-Rubis vert (0-1 bombe), bleu (2), rouge (3+ ; TX_5a46 : le chiffre),
  Mamono 30 après le quart, Lynels 20 et combos 1-10. À dépenser : Port-Veille (3:5e) le bouclier
  (Link a déjà le bouclier de bois : le bouclier de fer 150, puis le miroir 300 ;
  shopItemReplacementTable $03 / $11 / $12), la fée 60, 3 cœurs 10 ; Pépin (3:20) un quart de
  cœur 300 (une fois), 10 bombes 20, 3 cœurs 10. Le prix s'écrit sous l'objet, où qu'il soit
  (shopItemGetTilesForRupeeDisplay : d'après Interaction.xh). Textes FR des boutiques : TX_0e01,
  0e03, 0e04, 0e29, 0e2a, TX_001f-0021 (ils étaient restés en anglais). Pas d'arc dans Ages : le
  Lance-Graines (le veilleur).
- Marine et le bip (balladeMarine.kissCheck, appelé par bank2.s playHeartBeepAtInterval) : ça bippe
  et Link ne touche à rien 14 bips (~15 s) : TX_5b4e, vie = quart du max arrondi + 1 (plus de bip).
  Pas pendant un texte, un menu, une scène, un jeu du forain. Test : tools/test_bisou.py.
- Jeux du forain : on ne peut plus s'en aller pendant la partie (setLoadout met
  wDisableScreenTransitions et wWarpsDisabled ; le Mamono : pas de sortie par le haut tant que
  wBalladeMamonoState = 1). Creuse-Rubis : les bombes se placent au 1er coup (@placeMines : ni cette
  case ni ses voisines, ni les 4 coins), une case sans bombe autour ouvre ses voisines (@flood, 4 par
  image, wBalladeMamonoFlood / Budget réutilisés ; leurs rubis vont dans la bourse). Mamono : coins
  jamais minés ; plus le bruit d'épée quand Link bat un monstre (SND_KILLENEMY).
- make_mamono.py : pas les tuiles 4-19 / 232-239 (l'animation de la mer : le « 3 » du Creuse-Rubis
  devenait un trou).
- Lynels : le quart de cœur du 2e labyrinthe est ramassé (et son texte lu) avant de partir (@ending,
  var31). Lila endormie : 3:21 a deux lits (story/salles/grelot_interieurs.txt) ; elle dort dans celui
  de gauche (INTERAC_BALLADE_OBJECT $3b, art/objets.txt image 6 : sa tête sur l'oreiller), Link prend
  celui de droite ; on rejoint son rêve aussi en poussant contre le lit une demi-seconde (link.s,
  l'épée sur A gênait). La maison de Lila : plus le logo des
  anneaux (a2 -> 97). La boutique de Pépin : la musique des boutiques ($3e). Textes FR du groupe 00
  qui restaient en anglais : 4 quarts de cœur (TX_0049), bombes, graines, sacoche.
- Les anneaux (Denis, 24/10) : pas de Vasu. treasureAndDrops.s @mode9 -> balladeGiveRing : un anneau
  trouvé est identifié (wRingsObtained) et rangé dans la boîte ; la boîte de 5 d'office
  (objectLoading.s) ; seulement nos cinq anneaux : Force (POWER_RING_L1, le 1er labyrinthe des
  Lynels), Armure (ARMOR_RING_L1, Tic et Tac), Tornade (CHARGE_RING, le Mamono), Caméléon
  (BALLADE_CAMELEON_RING = HUNDREDTH_RING, le Creuse-Rubis), la bague Easter Egg
  (BALLADE_EASTER_RING = GBA_NATURE_RING, Marine sur son île quand les quatre autres sont là) ;
  bank0.balladeRingReward les fait apparaître sur Link (TREASURE_OBJECT_RING_29-2d, textes TX_0055-0059).
  Maple et les vieux coffres d'Ages donnent des rubis. Caméléon : A sur lui dans le menu (bank2.s
  balladeTunicEditor) : le réglage RVB (wBalladeTunicRGB, $c5fd-$c5ff, la fin de l'ancienne liste
  wUnappraisedRings), la tunique = couleur 2 de la palette 0 des sprites (bank0.balladeTunicPalette, à
  la fin de loadPaletteHeader et en sortant du menu). Tests : test_anneaux (+ test_lynels,
  test_songe_grelot, test_mamono, test_creuse).
- Le boss du Terrier (24/10, Denis : « comme dans Ghost Babel ») : la machine en grand dans le décor
  (tools/make_rex.py : 7 x 5 briques $c0-$e2 du décor $6b, palettes BG 5 et 1 : PALH_REX, _STUN, _HIT).
  Depuis le 03/11 elle DANSE (Denis : « le Metal Gear pas animé, laid, je sais pas le tuer, plus de
  bombes » -> « un jeu de rythme genre Dance Dance Revolution, 5 manches, des musiques Zelda ») :
  Link figé (wDisabledObjects DISABLE_LINK, wMenuDisabled) face à elle ; quatre cibles grises ($28,
  fixes en haut de l'écran, palette 6) ; des flèches ($27, image 7 de art/rex.txt : haut et gauche,
  les autres retournées ; leur direction d'après leur x, un objet tout neuf est vidé avant sa
  première image : var03 / var3e posés à la création sont perdus). Cinq manches, de la plus facile à
  la plus dure : la Berceuse ($38), la Ballade de la Déesse ($3c, music/deesse.txt : la berceuse à
  l'envers), le Chant des Tempêtes ($2b), la Vallée Gerudo ($0b, la basse = le violon), le Château
  de Lorule ($33, music/lorule.txt, la partition de Denis). Les flèches : tools/make_music.py
  DANCE_ROUNDS -> data/ages/balladeDanseCharts.s (temps = l'horloge wBalladeRhythmClock, la
  direction d'après la hauteur de la note, la voix ouverte jusqu'à la flèche suivante) ; coup juste
  à 10 images près = la voix du thème s'entend (NR51), sinon coupée. 2/3 de coups justes : elle a
  mal ; sinon un cœur de moins (jamais le dernier quart), la manche recommence. Cinq : elle explose,
  le Bracelet des Âmes, retour à l'entrée (4:d0). Les projectiles ($0f) ne servent plus.
  Tests : tools/test_danse.py (les cinq manches, ratée, mauvaise direction, une sur trois ratée ; le
  robot danseur tools/danse_bot.py) ; tools/test_terrier.py (le donjon + la dernière manche).
  Piège des tests : $d000-$dfff est la WRAM banque 1 ; pendant un texte le jeu en affiche une autre :
  lire g.m[1, adresse].
- L'Easter Egg (24/10) : la bague portée, on pousse vers le haut contre le miroir de Marine
  (INTERAC_BALLADE_OBJECT $48, 3:2a) : la salle secrète 5:ef (décor 2b) : remerciements $49, sound test
  $4a et music test $4b (un choix +1, -1, Jouer, Fin ; A devant eux : objectAddToAButtonSensitive-
  ObjectList, sinon A sert l'objet de Link), bestiaire $4c (wDisabledObjects bit 2 + collisions des
  ennemis coupées). Test : test_easter.
- LA ROM EST PLEINE (2 Mo) : deux musiques de plus ne rentraient pas (« No room for section ... in
  ROM bank 119 »). Pour les aperçus d'Encounter et des Corons (music/encounter.txt, corons.txt, pas
  encore dans make_music.SONGS : Denis doit d'abord écouter out/apercus/0-encounter_apercu.wav et
  0-corons_apercu.wav), j'ai retiré musRosaDate et musSyrup d'Ages (soundChannelData.s,
  soundChannelPointers.s) et pris leurs numéros ($27, $3c), puis tout remis. À refaire pour de bon,
  ou passer la ROM à 4 Mo (include/rominfo.s ; attention aux banques des graphismes, sur 6 bits).

## Retours de Denis (28-29 octobre 2026) : « fais tout »
- Les îles sont voisines sur la carte d'Ages : par un bord, on passait dans l'île d'à côté (et le
  Songe gardait les dessins de l'île d'avant : 0:17, 0:27, 0:35, 0:36 « buggés » : la vraie cause est plus bas, « Repasse complète »). bank1.s refuse
  le changement d'écran vers une autre île (balladeIslands.blockedCrossing ; la table « salle -> île »
  : tools/make_islands.py, d'après story/salles/ile_*.txt).
- tools/check_edges.py compte aussi les rochers qu'on soulève (c0-c4), la terre qu'on creuse (cb cc
  cd : Denis a creusé le bord de 1:9b et s'est retrouvé dans le buisson de 1:9c) et les rochers qu'on
  fait sauter ; --fix met un buisson épais (4e) ; la Brume et le Grand Sommeil corrigés.
- tools/make_rooms.py n'écrit plus que les salles qui changent (sinon make recompressait tout).
- 1:89 : un quart de cœur enterré au milieu du motif (un tas de terre cd ; INTERAC_BALLADE_OBJECT
  $58, drapeau $40) ; 0:c1 : le coffre du Songe a un contenu (chestGroup0Data) ; la statue d3 poussée
  reste une statue (pushableTiles.s : $02 est une tombe chez nous).
- La boutique : un bouclier se vend si Link en a un de niveau plus bas (shopkeeper.s) ; plus
  d'arrière-boutique (3:5e, 3:20 : le mur du fond d'un seul tenant).
- Plus de Carnet des Rêves : l'aubergiste ne le donne plus, objectLoading.s le retire (loseTreasure),
  la progression compte 18 objets.
- Marine qui suit (balladeFin.follower) : derrière Link (la case dans son dos), un pixel par image,
  jamais sur l'eau, un trou ou un mur (@walkable) ; coincée loin de lui 1,5 s : un nuage, elle
  revient ; elle frappe seule un ennemi à moins de 28 pixels (@nearEnemy) ; la bombe : elle
  redevient mouette (un nuage) le temps que la mouette emporte la bombe (@bombCheck).
- L'auberge du Songe : Marine à une place au hasard à chaque visite (balladeNpc.s, @marinePlaces).
- L'île de Marine : une vraie maison (tools/make_maison_ile.py, art/maison_marine.txt : les briques
  a6-aa et la porte de du décor 18, lancé avant make_songe) ; le téléphone (art/braise.txt image 7)
  appelle Zelda : six répliques (TX_5c01-06), puis « je peux venir ? » -> GLOBALFLAG_BALLADE_ZELDA
  ($66), Zelda sur l'île (INTERAC_BALLADE_CREUSE $24, TX_5c0b-0e). Sa maison : le miroir au mur,
  quatre clins d'œil ($59-$5c, TX_5be7-5bea), une ouverture à droite vers la maison de Tarkin (3:2b ;
  Tarkin le voisin, CREUSE $25, TX_5c0f-13). Marine solide sur son île.
- Les moulins du Nid des Vents dessinés (art/moulin.txt, spr_ballade_moulin $f0, 32 x 32 ;
  INTERAC_BALLADE_OBJECT $5d dans 1:66 et 0:66) : ils tournent après le chapitre 6. Piège : une
  durée d'animation de $ff est lue comme la fin de la boucle.
- Marine (Select) : une vanne au hasard (TX_5beb-5bf4), puis « Bon, sérieux... » et l'indice du
  chapitre (TX_5bf5-5bfd ; balladeObjects.marineChat, $5e).
- Le générique (Denis : « le générique, il fallait reprendre celui de Link's Awakening ! pas de
  barre de texte ! ») : CUTSCENE_BALLADE_GENERIQUE ($23, code/ages/cutscenes/generique.s, sur le
  modèle des photos) : un écran noir, les crédits montent (titres en or, noms en blanc) sur la
  musique de fin, « FIN » s'arrête au milieu, fondu au blanc et retour sur la plage (1:aa). Les
  crédits : story/generique.txt (FR/EN) ; tools/make_credits.py (build.sh) en fait les tuiles
  (gfx_font.png, une lettre 8 x 16 par colonne) et la carte (32 tuiles par rangée), copiées en
  VRAM par queueDmaTransfer (la carte de l'écran tourne : rangée L -> L & 31). Les données copiées
  par DMA doivent être alignées sur 16 octets (le GBC ignore les 4 bits bas de la source : sinon
  le texte est décalé et des pointillés apparaissent) : sections `ALIGN $10`. Les anciens cartons
  TX_5c14-5c27 ne sont plus affichés. Le matin de l'épilogue : MUS_TITLESCREEN (la Ballade avec
  les mouettes) ; Marine (TX_5b08) rentre voir son père, Tarkin, et choisit l'îlot où elle se
  posait, mouette (le Nid de la Mouette).
- Après la fin, sur la carte, ce qui reste clignote : des étincelles (quarts), un anneau, un
  petit coffre (coffres ; ceux d'un donjon sur son entrée ; pas de cœur dans les sprites de la carte) : code/ages/balladeMapMarks.s, la table de
  tools/make_map_marks.py (une marque par sorte et par case).
- Nouveau groupe de textes 0x5c (tools/make_text.py, OUR_GROUPS) : Zelda, Tarkin, le générique.
- Les cœurs : 10 quarts maintenant (le 10e enterré en 1:89) : la progression compte 34 quarts.
- Le huitième couplet (Denis : « je vais finir par avoir la 8e dans mon inventaire ? ») : à « La
  Ballade de la Mouette est complète ! » (balladeFin.towerEnding), le bit 7 de wEssencesObtained (la
  8e essence d'Ages, TX_0908) ; objectLoading.s le donne aux parties déjà finies. Ce qui vérifie les
  sept couplets masque avec $7f (la porte de la tour) ou plafonne à 7 (la Fosse).

## Repasse complète (22 décembre 2026)
- Toutes les salles photographiées dans le jeu et comparées : presque toutes les anomalies venaient de
  tables d'Ages rangées par numéro de salle, encore actives sur les nôtres (roomSpecificTileChanges.s,
  singleTileChanges.s, roomSpecificCode.s, mapTransitionGroupNData dans bank1.s). tools/check_ages.py
  les croise avec story/salles/*.txt (lancé par build.sh, qui s'arrête s'il en trouve) ; --fix les met
  en commentaire. Réutiliser un numéro de salle : le lancer.
- Le Songe de la Lagune (0:16-0:37) : loadTilesetData.s chargeait la disposition des Hauteurs de Nuun
  (wRoomPack $7f, sans compagnon) ; court-circuité. Le Songe des Échos (0:70-72) : la forêt embrouillée
  d'Ages (ForestScrambler) envoyait Link ailleurs. Le bateau pirate d'Ages (updatePirateShip) est coupé.
- Pancarte sans texte : le jeu affichait TX_0901, devenu le nom du premier couplet ; maintenant TX_2e08
  (« Le sel a effacé les lettres. »). Une pancarte (brique f2) = une ligne dans signText.s, groupe 1 ET
  groupe 0 (le Songe la recopie). Textes : reprendre un TX_2eXX d'Ages inutilisé (make_text n'en crée pas).
- Un texte recharge la palette 1 du décor (PALH_0e) et fige les objets : la visière du REX était verte
  et bleue à la manche 1. balladeTerrier.s @showDanseText la remet après chaque annonce.
- Dix sprites par ligne : deux moulins (1:66) et deux villageois à la même hauteur effaçaient la moitié
  d'un moulin ; les villageois sont dessous (lignes 4).
- Tester AUSSI avec la barre en bas (la version de Denis) : python tools/options.py ROM hud=bas SORTIE, puis
  ROM=SORTIE. Le jeu ne ralentit pas et ne perd pas d'appui, mais PyBoy s'arrête à un autre moment de
  l'image : debug_menu.Memory lit toujours $d000-$dfff dans la banque 1, et les gestes du robot gardent
  quelques images de marge (appui de 4 images, saut avant le bord, un cran de Lance-Graines = 11 images).
  test_hud compare les deux barres lui-même : il lui faut la ROM barre en haut.
- La danse, barre en bas : une flèche naît derrière la barre et n'est montrée qu'au-dessus (danseArrow).

## L'aventure d'une traite (22 décembre 2026)
- python tools/aventure.py DOSSIER [ETAPE] (ROM=...) : les tests des îles et des donjons à la suite, dans UNE
  SEULE partie commencée à l'écran titre (~2 min). Rien n'est donné par le menu de test : à chaque étape,
  les objets et les drapeaux de la partie sont comparés à ceux du menu (« manque » = l'histoire ne le donne
  pas). À lancer après tout changement de l'histoire, des objets ou des drapeaux. Les ennemis et les boss
  sont toujours battus par triche, Link est téléporté entre les îles, la Master Sword est écrite à la fin.
- Trouvé grâce à elle (les tests seuls passaient, le menu de test donnait tout) :
  - le Sablier n'était plus donné par la Lune depuis le 24/10 : bossSupplies inséré au milieu de
    giveTreasureAboveLink, qui tombait dans la fonction d'après. Ne jamais insérer de code entre une fonction
    sans ret et la suivante ;
  - une partie où la salle de la Lune est déjà faite sans Sablier le reçoit en revenant en 5:c1 ;
  - 5:c1 : prisonnier avec moins de 4 graines de feu, partie perdue ; la sacoche se remplit à zéro ;
  - le cache-cache de Tic et Tac : var31 = pressedAButton, les jumeaux se trouvaient tout seuls (var34).
- tools/test_gardes.py : les étages gardés de la Tour avec leurs VRAIS gardes ; il cherche un chemin dans le
  jeu, et mesure pour chaque arrivée le temps avant d'être vu sans bouger (une seconde au moins). Au 1F,
  le garde voyait Link dès son arrivée par l'escalier ; les rondes de 5:c0, c5, c8 et ca commencent de dos.
- Les jarres des maisons de Mabe prennent la palette 2 du décor telle quelle : le plancher autour d'elles.

## Retours de josephanimate2021 (25 décembre 2026)
- Le drapeau $01 d'une salle dehors (ROOMFLAG_LAYOUTSWAP) la remplaçait par celle deux groupes plus loin : la
  chanteuse s'en servait (1:b3 -> 3:b3, coincé sous l'eau). Elle utilise $04 ; l'échange est retiré
  (loadTilesetData.s, roomInitialization.s) : les groupes 2 et 3 sont nos maisons.
- La tuile $04 de la barre d'état est le RUBIS, pas une case vide (c'est $00) : on voyait trois rubis.
- drawHeartDisplay : 16 cœurs dessinés au plus (à 21, il effaçait w4PaletteData : cœurs noirs).
- Test : tools/test_retours.py.

## L'Insomnis effaçait un objet (26/12/2026, dans la v1.0)
- balladeRhythm.giveSword met l'épée sur A : l'objet de A prend maintenant la place de l'épée (il était
  effacé). returnLostItems (état 0, en 5:cc, boss battu ou non) rend un objet obtenu qui n'est plus nulle part.
- Pourquoi les tests ne l'avaient pas vu : test_prison entrait l'épée sur A et écrivait « battu » ; test_rythme
  joue dans la salle de test. Un combat se teste aussi dans SA salle, avec d'autres objets en main.
- tools/test_insomnis.py : le vrai combat en 5:cc, cinq rangements, vieilles parties. tools/aventure.py vérifie
  après chaque étape qu'aucun objet obtenu ne manque.
- Ne jamais écrire wInventoryA / wInventoryB sans ranger ce qui y était (ou setLoadout / restoreLoadout).

## Le réveil du noctambule : jamais dans un mur (26/12/2026)
- Le Songe et le Réel n'ont pas les mêmes murs : dans 33 cases (0:0a, 0:28, 0:42, 0:60, 0:8a, 0:b2)
  Link se réveillait dans un rocher, coincé pour de bon. switchDream met wBalladeWake ($c5bd) ;
  objectLoading.s appelle balladeMarine.wakeSpot (Link est déjà posé) : la case libre la plus proche.
- Test : tools/test_reveil.py (toutes les cases du Songe qui sont un mur ou de l'eau dans le Réel).

## Énigmes et ennemis ajoutés (26/12/2026)
- Le reflet (5:3a), code/ages/balladePuzzles.s `pattern` (INTERAC_BALLADE_CREUSE $2a : Y = la case
  courte du coffre, X = le numéro dans @patterns) : le coffre apparaît quand chaque bloc est à sa place.
- Des objets d'Ages réemployés : le cube qui roule (4:3b, INTERAC $19 + $21 $03/$12), les dalles d'un
  seul trait (4:b2, $25 + $21 $11), le bouton et le diamant du Grappin-Écho (5:7c, $21 $17).
- Un bloc ou un cube ne se pousse pas dans l'ouverture d'une porte (interactableTiles.s
  checkTileAfterNext, coloredCube.s) : il bouchait la sortie.
- Pots de secours : $2b (bombes) et $2c (graines de feu), posés sur un pot ou un buisson, en donnent
  TOUJOURS quand on le casse. **Toute salle dont l'énigme exige une bombe ou une graine en a deux.**
- La phrase d'arrivée de Marine (balladeObjects arrivalTalk) : valeur $fe = un texte du groupe $5b.
  Son drapeau de salle est $80 dans les salles de @otherFlagRooms. tools/check_flags.py (à chaque
  construction) refuse que deux objets d'une salle se partagent un drapeau.
- La Cape : le bouton gardé appuyé la déclenche au bon moment (marge de 16 images) ; rappuyer n'en
  laisse que 10. Les textes disent donc de garder le bouton.
- Tests : tools/test_enigmes.py, test_pots.py, test_drapeaux.py.
- Un robot qui efface un ennemi doit vider ses 64 octets (sinon l'ennemi suivant hérite de ses restes) ;
  un saut se règle sur la position lue en mémoire, pas sur un nombre d'images.
- **Petites clés** : `tools/check_keys.py` (lancé par build.sh) essaie tous les ordres d'ouverture des portes dans chaque donjon ; il échoue si un ordre bloque ou si une clé ne sert à rien. Un bloc à serrure (`$1e`) compte comme une porte : l'ajouter à `LOCKS`. Seuls les coffres **commentés** de chestData.s sont les nôtres.
- **Carte des donjons** : la boussole montre aussi les coffres qui n'apparaissent qu'après une énigme (make_rooms.py, `our_chests`) ; la tête du boss est à son vrai étage (bank2.s, `dungeonMapSymbolPositions`) ; la Fosse de Bulle a son nom (make_blurbs.py). Ajouter un header graphique = agrandir aussi `NUM_GFX_HEADERS`.

## Sauver, portes oubliées et le singe (26/12/2026)
- **Portes d'Ages oubliées** : `tools/check_warps.py` (lancé par build.sh) refuse une ligne de
  warpSources.s qui mène d'une de nos salles vers une salle qui n'est pas à nous (0:5b -> 5:be) ;
  `--fix` les met en commentaire, `--liste` les montre.
- Le point de retour (sauver, mourir) : la correction d'Ages pour sa boutique (bank1.s) déplaçait
  Link en 1:58 et 3:fe ; retirée. Tests : tools/test_sauver.py (tous les points de retour),
  tools/aventure.py --sauver (après chaque étape : sauver, quitter, reprendre, mourir).
- L'auberge du Songe : si Link entre par la porte, Marine attend qu'il lui parle (tools/test_auberge.py).
- **Le singe**, `tools/singe.py DOSSIER [graines] [images]` : il joue au hasard depuis les 48 moments du
  menu de test et note les gels, les salles étrangères, les textes et les salles sans issue, avec une
  capture et un état PyBoy. C'est lui qui a trouvé le blocage de l'écran de progression.
- Une boîte de texte a 8 choix au plus et **pas de zéro après le 8e** : textbox.s s'arrête maintenant au 8e.
- Un mini-boss d'Ages attend que la porte par où Link entre se referme : ne jamais téléporter Link dans
  sa salle (menu de test : on part de la salle d'avant). Île 8, Fin : la fin du jeu (5:c7).
- La scène de Zelda (5:c7) : si les textes s'affichent en haut (Link en bas de l'écran), elle est à côté
  de Link, sinon devant ; Marine et elle ne sont jamais dans un mur.
- **Le bavard**, `tools/bavard.py DOSSIER` : à chaque moment de l'histoire, dans chaque salle, il parle à
  tout ce qui répond à A et essaie toutes les réponses (figé, sans fin, planté, muet) ; textes vus dans
  DOSSIER/textes.txt. ETATS=dossier de tools/aventure.py : depuis la vraie partie.
- Le sound test (5:ef) : les bruitages s'arrêtent à $d6 (SND_BALLADE_GULL) ; plus loin, soundPointers n'a
  plus rien et le jeu plante. Un bruitage de plus = changer @range (easterJukebox) et tools/test_sons.py.
- tools/test_ecran.py : ouvrir et fermer la carte et l'inventaire dans chaque salle, l'image doit revenir ;
  tools/test_mort_jeux.py : mourir ou sauvegarder en plein mini-jeu, Link retrouve ses objets.
- `LANGUE=en python tools/aventure.py DOSSIER` : toute l'histoire en anglais. Piège : pendant qu'un texte
  anglais s'écrit, wTextIndex est le numéro du mot du dictionnaire, pas celui du texte.
- Un test long s'arrête quand le PC se met en veille (nuit du 25 au 26/12 : de 3 h 05 à 9 h 20 environ).
- **Un état de mini-jeu en mémoire ($c5xx) survit à la salle** : wBalladeVolleyState restait à 2 quand Link
  s'endormait ou mourait en plein match ; au retour il était collé à la ligne, sans ballon. Remettre
  l'état à zéro à l'entrée de la salle (volley, balladeFin.s). `INTERROMPRE=1 python tools/bavard.py` :
  après chaque conversation, quitter la salle, revenir, et vérifier que Link bouge.
