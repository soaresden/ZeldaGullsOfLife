🇬🇧 [English](README.md) · 🇫🇷 [Français](README.fr.md) · 🇧🇷 [Português](README.pt.md) · 🇩🇪 [Deutsch](README.de.md) · 🇪🇸 [Español](README.es.md)

**▶ [A página do jogo](https://soaresden.github.io/ZeldaGullsOfLife/)**

# The Legend of Zelda: Gulls of Life

*A Balada da Gaivota*: a continuação de **Link's Awakening**, em forma de ROM hack para
Game Boy Color.

O Peixe do Vento acordou e a Ilha Koholint desapareceu… mas não por completo. A Marin fez um
pedido: ter asas para voar além do mar. Ela volta como **gaivota** e acompanha o Link por um
arquipélago onde ninguém mais sonha.

*Gulls of Life*: em inglês, *gulls* (gaivotas) soa como *goals* (objetivos). É a moral do jogo:
sonho é para realizar, não para morar dentro dele, e a gente segue em frente apesar dos
obstáculos.

<p align="center"><img src="docs/shots/titre.png" width="480" alt="Tela de título de Gulls of Life"></p>

![Mapa do Arquipélago dos Sem-Sono](docs/carte_archipel.png)

![O filme de abertura](docs/film_ouverture.png)

Por que os sonhos se apagaram? E o que sobrou de Koholint… quando a gente fecha os olhos? O resto,
quem descobre é você.

## O que espera por você

Um Zelda de verdade, feito para o Game Boy Color: novas ilhas, novas masmorras, novas músicas. E
uma gaivota que tem sempre algo a dizer.

- ♪ **Músicas originais**, compostas nota por nota para o jogo: uma balada terna na tela de título,
  a melodia das ilhas, o aconchego da pousada, o vento em volta do farol…
- ★ **Música épica**: quando a luta começa, a orquestra se solta, espremida nos quatro canais do
  Game Boy.
- ♫ **Um tema novinho**: a *Balada da Gaivota*, doce e depois furiosa, que você vai ouvir de muitas
  formas.
- ☾ **Novas mecânicas**: o mundo dos sonhos e o mundo real não seguem as mesmas regras. Aprenda as
  dos dois… e use um contra o outro.
- ◆ **Novos minijogos**: ilha sem jogos não é ilha de Zelda. Os dois campos minados do Feirante,
  uma montanha-russa com loopings e Lynels na sua cola, um quebra-pedras, mergulho livre,
  esconde-esconde, o canto, um chefe para vencer no ritmo, no estilo Dance Dance Revolution…
  e um andar inteiro no escuro.
- ⚔ **Templos de verdade**: um item principal, enigmas feitos sob medida para ele, e chefes que
  falam pelos cotovelos. Curtos, densos, para terminar de uma vez só.
- ? **Uma reviravolta**: não vamos dizer nada. Você vai ver.
- \+ **Depois do final**: ainda restam segredos, e o mapa mostra onde procurar.

## Jogar

**[▶ Jogar: versão 1.0.10, o jogo completo](https://soaresden.github.io/ZeldaGullsOfLife/#atelier)**
(oito ilhas, oito templos, duas masmorras escondidas). Você precisa da sua própria ROM de *The
Legend of Zelda: Oracle of Ages* (USA): nenhuma ROM é fornecida.

Em **inglês, francês, português do Brasil, alemão ou espanhol**, com os menus também. Na
[página do jogo](https://soaresden.github.io/ZeldaGullsOfLife/#atelier), você escolhe a sua ROM, e
a página monta o seu jogo, pronto para jogar. Tudo acontece no navegador: a sua ROM não é enviada
para lugar nenhum. O jogo pergunta o idioma no começo; dá para trocar depois, e pôr os corações em
cima ou embaixo da tela, na página Opções do menu.

| Botão | |
| --- | --- |
| **Select** | o mapa |
| Segurar **Select** | a Marin tem algo a dizer |
| **A** na frente de uma cama | dormir |

**Travou?** A página tem [um detonado sem spoilers](https://soaresden.github.io/ZeldaGullsOfLife/#soluce):
dicas que se abrem uma por uma, e caixinhas para marcar até completar tudo.

### No celular Android

![O app Android, na vertical e na horizontal](docs/shots/appli_android.png)

**[▶ Baixar o app Android](https://github.com/soaresden/ZeldaGullsOfLife/releases/download/v1.0.10/GullsOfLife-v1.0.10-android.apk)** (Android 8 ou mais recente, sem a ROM)

1. Instale o app. O Android pede para autorizar a instalação, como em todo app de fora da Play
   Store.
2. Escolha a sua própria ROM de *Oracle of Ages*, versão **USA**, em `.gbc` ou `.zip`: o app aplica
   o patch sozinho, e não esquece.
3. Jogue! A partida volta bem de onde você parou, e a gaivota abre o menu: quatro espaços para
   salvar em qualquer lugar.

O app está em inglês e em francês. Ele não envia nada sobre você. Só acessa a internet para
perguntar ao GitHub se existe uma versão nova do jogo; se existir, ele avisa no menu, e baixa se
você quiser. O emulador é o [binjgb](https://github.com/binji/binjgb), de Ben Smith (licença MIT);
o código e o [guia de compilação](android/README.md) (em inglês) estão em [`android/`](android).

### No computador ou no console

<details>
<summary><b>Aplicar o patch por conta própria</b></summary>

1. Baixe o patch da [versão 1.0.10](https://github.com/soaresden/ZeldaGullsOfLife/releases/latest):
   `gulls_of_life.bps`. Ele traz os cinco idiomas.
2. Tenha a sua própria ROM de *Oracle of Ages*, versão **USA** (CRC32 `3800a387`).
3. Aplique o patch com uma ferramenta BPS, por exemplo o
   [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/), online.
4. Jogue o arquivo gerado (CRC32 `cc75916f`) em qualquer emulador de Game Boy Color.

Você tinha a demo? Comece um jogo novo: um save antigo pode ficar travado.

</details>

<details>
<summary><b>O que mudou desde a demo</b></summary>

- Sete novas ilhas, cada uma com o seu templo, o seu item e o seu chefe
- Duas masmorras escondidas
- Toda a história da Marin e do Link, até o final
- Todos os minijogos, incluindo um chefe que se vence dançando
- Um andar inteiro no escuro, só com uma luzinha
- Uma música para cada ilha
- Os corações em cima ou embaixo da tela, você escolhe
- Um menu de viagem em tela cheia, com um desenho por ilha (novo na 1.0.3)
- Dá para ler o nome dos lugares no mapa, e a barra de baixo não embaralha mais o inventário
  (corrigido na 1.0.3)
- Ainda mais coisas para fazer depois do final, e um app Android que se atualiza sozinho (novo na
  1.0.4)
- Novidades depois do final, e dá para nadar sem martelar o direcional (novo na 1.0.5)
- O português do Brasil, o alemão e o espanhol, e uma página que monta o jogo no seu idioma (novo na
  1.0.6)
- Enfim dá para chegar aos 100%, com mais dois pedaços de coração para achar (novo na 1.0.7)
- Os cinco idiomas em um jogo só, uma página Opções, um novo palácio de gelo e mais dois minijogos
  (novo na 1.0.8)
- Depois do final, dá para continuar uma masmorra ou refazê-la do zero; a Marin pula e nada com o
  Link; gelo liso no palácio (novo na 1.0.9)
- O Bracelete das Almas rouba corações, um duelo se ganha com o contragolpe perfeito, e as
  lições podem ser repetidas (novo na 1.0.10)

</details>

## Em que pé está

O jogo completo já saiu. Um bug, uma ideia? Conte nas
[issues](https://github.com/soaresden/ZeldaGullsOfLife/issues).

- ✅ O filme de abertura
- ✅ Capítulo 1: a Ilha da Bruma
- ✅ A primeira masmorra: um templo de verdade, o seu item e o seu chefe
- ✅ A tela de título *Gulls of Life*
- ✅ Inglês, francês, português do Brasil, alemão e espanhol, com os menus também
- ✅ O jogo completo, versão 1.0.10
- ✅ As oito ilhas do arquipélago, com as suas masmorras e os seus chefes
- ✅ Músicas originais: a tela de título, a Ilha da Bruma, a pousada, o Farol Apagado, o subchefe e o
  chefe
- ✅ Um primeiro minijogo: o Caça-Rupias do Feirante
- ✅ Os outros minijogos, e um andar inteiro no escuro
- ✅ Os colecionáveis: segredos e pedaços de coração
- ✅ As músicas das outras ilhas
- ✅ O resto da história, até o final… e uma reviravolta
- ✅ Correções e balanceamento
- ✅ Retoques nas masmorras e nos diálogos
- ⬜ New Game+

<details>
<summary><b>Código-fonte</b></summary>

O jogo é aberto: você pode copiar, modificar, traduzir, desde que dê os créditos a Soaresden
([as licenças](docs/LICENCES.md)). Mas atenção: os textos e os mapas das salas contam a história
toda, até o final.

O jogo roda na **engine de Oracle of Ages**, graças ao disassembly completo
[oracles-disasm](https://github.com/Stewmath/oracles-disasm), de Stewmath (branch `hack-base`, feita
para hacks). A troca entre presente e passado de *Ages* virou a troca entre o Mundo Real e o Mundo
dos Sonhos.

| O quê | Onde |
| --- | --- |
| Código, scripts, dados | Branch [`hack/gulls-of-life`](https://github.com/soaresden/oracles-disasm/tree/hack/gulls-of-life) do fork (adições marcadas com `BALLADE`): `scripts/ages/ballade.s`, `object_code/ages/interactions/marine.s` |
| Diálogos | `story/textes.yaml` em francês comum, `story/textes.en.yaml` em inglês, os outros idiomas em [`story/langues/`](story/langues); `tools/make_text.py` coloca tudo no jogo, `tools/check_text.py` confere a largura das linhas (16 caracteres) |
| Sprites | Desenhos em texto em `art/`; `tools/make_sprites.py` faz a conversão |
| Filme de abertura | `code/ages/cutscenes/film.s` (fork); cenário e sprites gerados por `tools/make_film.py` (céu e nuvens, sol, mar, tronco, poses do Link tiradas do jogo, rosto da Marin); `tools/preview_film.py` mostra uma prévia sem compilar |
| Salas | Mapas em texto em `story/salles/` (10 x 8 metatiles por tela) e os seus objetos em `story/salles/objets.txt`; `tools/make_rooms.py` coloca tudo no jogo; `tools/catalog.py` fotografa os metatiles de um tileset ou as salas, com os seus números |
| Testes | `tools/play.py` joga a ROM no PyBoy e tira screenshots; `tools/test_temple.py`, `tools/test_lanterne.py`, `tools/test_fin.py` |
| Música | Partituras em texto em `music/`; `tools/make_music.py` converte para a engine de *Ages*, `tools/record_music.py` grava uma prévia em `.wav`, `tools/make_page_music_douce.py` gera a versão suave da tela de título que toca na página (`docs/titre.ogg`: flauta, harpa, o mar, sem bateria) |
| Patch | `tools/make_patch.py` gera `out/gulls_of_life.bps` a partir da ROM de *Ages* (USA) |

Nenhuma ROM é distribuída aqui: só o patch, para aplicar na sua própria ROM de *Oracle of Ages*
(USA).

</details>

<details>
<summary><b>Compilar (Windows)</b></summary>

Requisitos: [MSYS2](https://www.msys2.org/) em `C:\msys64` (com `cmake`, `make`,
`mingw-w64-x86_64-gcc`) e Python 3 com `pip install pyyaml pillow pyboy`. No Git Bash:

```bash
./setup.sh
```

```bash
./build.sh
```

A ROM sai em `out/gulls_of_life.gbc`.

</details>

## Créditos

- Engine e disassembly: [oracles-disasm](https://github.com/Stewmath/oracles-disasm), de Stewmath e
  colaboradores.
- Sprites da Marin: branch `sprites/marin` do oracles-disasm.
- O grito da gaivota e as notas da Balada do Peixe do Vento: os de *Link's Awakening DX*,
  encontrados graças ao projeto [LADX-Disassembly](https://github.com/zladx/LADX-Disassembly).
- Letras mais juntinhas nos diálogos: uma ideia das versões *Redux* de ShadowOne333.
- *The Legend of Zelda* pertence à Nintendo; este é um hack feito por fãs, sem ROM.
- Licenças: [MIT e Creative Commons Attribution](docs/LICENCES.md), para o que foi criado
  para o jogo.
