🇬🇧 [English version](README.en.md)

**▶ [La page du jeu](https://soaresden.github.io/ZeldaGullsOfLife/)**

# The Legend of Zelda: Gulls of Life

*La Ballade de la Mouette* : la suite de **Link's Awakening**, en ROM hack
Game Boy Color.

Le Poisson-Rêve s'est réveillé et l'île Cocolint a disparu… mais pas tout à
fait. Marine a fait un vœu : avoir des ailes pour partir au-delà de la mer. Elle
revient en **mouette**, et elle accompagne Link dans un archipel où plus
personne ne rêve.

*Gulls of Life* : *gulls* (les mouettes) sonne comme *goals* (les buts). C'est
la morale du jeu : on réalise ses rêves, on n'y reste pas, et on avance malgré
les obstacles.

<p align="center"><img src="docs/shots/titre_v1.png" width="480" alt="Écran titre de Gulls of Life"></p>

![Carte de l'archipel des Sans-Sommeil](docs/carte_archipel.png)

![Le film d'ouverture](docs/film_ouverture.png)

Pourquoi les rêves se sont-ils éteints ? Et que reste-t-il de Cocolint… quand
on ferme les yeux ? Le reste, c'est à vous de le découvrir.

## Ce qui vous attend

Un vrai Zelda, fait pour la Game Boy Color : de nouvelles îles, de nouveaux
donjons, de nouvelles musiques. Et une mouette qui a son mot à dire.

- ♪ **Des musiques originales**, composées note à note pour le jeu : une ballade
  tendre à l'écran titre, l'air des îles, la chaleur de l'auberge, le vent
  autour du phare…
- ★ **Une musique épique** : quand le combat commence, l'orchestre se déchaîne,
  tenu dans les quatre voix de la Game Boy.
- ♫ **Un nouveau thème** : la *Ballade de la Mouette*, douce puis furieuse, que
  vous entendrez sous bien des formes.
- ☾ **De nouvelles mécaniques** : le rêve et l'éveil ne jouent pas selon les
  mêmes règles. Apprenez les deux… et servez-vous de l'un contre l'autre.
- ◆ **De nouveaux mini-jeux** : une île sans jeux, ce n'est pas une île de Zelda.
  Les deux démineurs du forain, un labyrinthe à la Pac-Man avec des Lynels aux
  trousses, la plongée en apnée, le cache-cache, le tir aux toupies, la danse de
  la fanfare, le chant, un boss à battre en rythme façon Dance Dance
  Revolution… et un étage entier plongé dans le noir.
- ⚔ **De vrais temples** : un objet clé, des énigmes taillées pour lui, et des
  boss qui ont la langue bien pendue. Courts, denses, à finir d'une traite.
- ? **Un rebondissement** : on ne vous dira rien. Vous verrez.
- \+ **Après la fin** : il reste des secrets, et la carte montre où chercher.

## Jouer

**[▶ Jouer : version 1.0.5, le jeu complet](https://github.com/soaresden/ZeldaGullsOfLife/releases/latest)**
(huit îles, huit temples, deux donjons cachés) : un patch à appliquer sur sa propre
ROM *The Legend of Zelda: Oracle of Ages* (USA). Aucune ROM n'est fournie.

En **français ou en anglais**, menus compris : on choisit en se réveillant sur
la plage, et la sauvegarde s'en souvient (seul le tout premier démarrage est en
anglais).

| Touche | |
| --- | --- |
| **Select** | la carte |
| **Select** maintenu | Marine a son mot à dire |
| **A** devant un lit | dormir |

### Sur un téléphone Android

![L'appli Android, en portrait et en paysage](docs/shots/appli_android.png)

**[▶ Télécharger l'appli Android](https://github.com/soaresden/ZeldaGullsOfLife/releases/download/v1.0.5/GullsOfLife-v1.0.5-android.apk)** (Android 8 ou plus récent, sans la ROM)

1. Installer l'appli. Android demande d'autoriser l'installation, comme pour toute appli hors du Play Store.
2. Choisir sa propre ROM *Oracle of Ages* version **USA**, en `.gbc` ou en `.zip` : l'appli applique le patch toute seule, et s'en souvient.
3. Jouer ! La partie reprend là où on s'est arrêté, et la mouette ouvre le menu : quatre places pour sauver n'importe où.

L'appli n'envoie rien sur vous. Elle ne va sur Internet que pour demander à GitHub s'il y a une nouvelle version du
jeu ; elle la propose alors dans son menu, et la télécharge si vous le voulez. L'émulateur est
[binjgb](https://github.com/binji/binjgb), de Ben Smith (licence MIT) ; le code et le [guide de fabrication](android/README.md) (en anglais) sont dans [`android/`](android).

### Sur ordinateur ou sur console

<details>
<summary><b>Comment appliquer le patch</b></summary>

1. Télécharger **un** des deux patchs de la [version 1.0.5](https://github.com/soaresden/ZeldaGullsOfLife/releases/latest) :
   `gulls_of_life.bps` (les cœurs en haut, comme dans *Ages*) ou
   `gulls_of_life_bottom_bar.bps` (les cœurs en bas, comme dans *Link's Awakening*).
2. Avoir sa propre ROM *Oracle of Ages* version **USA** (CRC32 `3800a387`).
3. Appliquer le patch avec un outil BPS, par exemple [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/) en ligne.
4. Jouer le fichier obtenu (CRC32 `661c49d8`, ou `d6aa9d7d` avec la barre en bas) dans n'importe quel émulateur Game Boy Color.

Vous aviez la démo ? Commencez une nouvelle partie : une ancienne sauvegarde peut rester bloquée.

</details>

<details>
<summary><b>Quoi de neuf depuis la démo</b></summary>

- Sept nouvelles îles, chacune avec son temple, son objet et son boss
- Deux donjons cachés
- Toute l'histoire de Marine et Link, jusqu'à la fin
- Tous les mini-jeux, dont un boss à battre en dansant
- Un étage entier dans le noir, avec juste une petite lumière
- Une musique pour chaque île
- Les cœurs en haut ou en bas de l'écran, au choix
- Un menu de voyage en plein écran, avec un dessin par île (nouveau en 1.0.3)
- Les noms des lieux se lisent sur la carte, et la barre en bas ne brouille plus l'inventaire (corrigé en 1.0.3)
- Encore plus à faire après la fin, et une appli Android qui se met à jour toute seule (nouveau en 1.0.4)
- Du nouveau après la fin, et on nage sans marteler la direction (nouveau en 1.0.5)

</details>

## Où on en est

Le jeu complet est sorti. Un bug, une idée ? Dites-le dans les
[issues](https://github.com/soaresden/ZeldaGullsOfLife/issues).

- ✅ Le film d'ouverture
- ✅ Chapitre 1 : l'île de la Brume
- ✅ Le premier donjon : un vrai temple, son objet et son boss
- ✅ L'écran titre *Gulls of Life*
- ✅ Français et anglais, menus compris
- ✅ Le jeu complet, version 1.0.5
- ✅ Les huit îles de l'archipel, leurs donjons et leurs boss
- ✅ Des musiques originales : l'écran titre, l'île de la Brume, l'auberge, le Phare Éteint, le miniboss et le boss
- ✅ Un premier mini-jeu : le Creuse-Rubis du forain
- ✅ Les autres mini-jeux, et un étage entier dans le noir
- ✅ Les objets à collectionner : secrets et quarts de cœur
- ✅ Les musiques des autres îles
- ✅ La suite de l'histoire, jusqu'à la fin… et un rebondissement
- ✅ Corrections et équilibrage
- ✅ Retouches des donjons et des dialogues
- ⬜ New Game+

## Crédits

- Moteur et désassemblage : [oracles-disasm](https://github.com/Stewmath/oracles-disasm) de Stewmath et ses contributeurs.
- Sprites de Marine : branche `sprites/marin` d'oracles-disasm.
- Cri de la mouette et notes de la Ballade du Poisson-Rêve : ceux de *Link's Awakening DX*, retrouvés grâce au désassemblage [LADX-Disassembly](https://github.com/zladx/LADX-Disassembly).
- Lettres resserrées des dialogues : une idée des versions *Redux* de ShadowOne333.
- *The Legend of Zelda* appartient à Nintendo ; ce projet est un hack fait par des fans, sans ROM.
