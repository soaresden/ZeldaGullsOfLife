🇬🇧 [English](README.md) · 🇫🇷 [Français](README.fr.md) · 🇧🇷 [Português](README.pt.md) · 🇩🇪 [Deutsch](README.de.md) · 🇪🇸 [Español](README.es.md)

**▶ [La página del juego](https://soaresden.github.io/ZeldaGullsOfLife/)**

# The Legend of Zelda: Gulls of Life

*La Balada de la Gaviota*: la continuación de **Link's Awakening**, en forma de
ROM hack para Game Boy Color.

El Pez del Viento despertó y la isla Koholint desapareció… pero no del todo.
Marin pidió un deseo: tener alas para volar más allá del mar. Vuelve convertida
en **gaviota** y acompaña a Link por un archipiélago donde ya nadie sueña.

*Gulls of Life*: en inglés, *gulls* (gaviotas) suena casi como *goals* (metas).
Esa es la moraleja del juego: los sueños se cumplen, no se vive dentro de ellos,
y se sigue adelante pase lo que pase.

<p align="center"><img src="docs/shots/titre.png" width="480" alt="Pantalla de título de Gulls of Life"></p>

![Mapa del Archipiélago Sin Sueño](docs/carte_archipel.png)

![La película de introducción](docs/film_ouverture.png)

¿Por qué se apagaron los sueños? ¿Y qué queda de Koholint… cuando cierras los
ojos? El resto te toca descubrirlo a ti.

## Lo que te espera

Un Zelda de verdad, hecho para la Game Boy Color: islas nuevas, mazmorras nuevas,
música nueva. Y una gaviota que siempre tiene algo que decir.

- ♪ **Música original**, compuesta nota a nota para el juego: una balada tierna en
  la pantalla de título, el aire de las islas, el calor de la posada, el viento
  alrededor del faro…
- ★ **Música épica**: cuando empieza el combate, la orquesta se desata, y todo
  cabe en los cuatro canales de la Game Boy.
- ♫ **Un tema nuevo**: la *Balada de la Gaviota*, primero dulce y luego furiosa,
  que oirás de muchas formas distintas.
- ☾ **Mecánicas nuevas**: el sueño y la vigilia no siguen las mismas reglas.
  Apréndete las dos… y usa la una contra la otra.
- ◆ **Minijuegos nuevos**: una isla sin juegos no es una isla de Zelda. Los dos
  buscaminas del Feriante, una montaña rusa con loopings y los Lynels pisándote
  los talones, un rompepiedras, buceo a pulmón, el escondite, el canto, un jefe
  al que se vence siguiendo el ritmo, al estilo de Dance Dance Revolution… y un
  piso entero a oscuras.
- ⚔ **Templos de verdad**: un objeto clave, enigmas hechos a su medida y jefes
  que no se callan ni debajo del agua. Cortos, densos, para acabarlos de un tirón.
- ? **Un giro**: no te vamos a decir nada. Ya lo verás.
- \+ **Después del final**: quedan secretos, y el mapa enseña dónde buscar.

## Jugar

**[▶ Jugar: versión 1.0.10, el juego completo](https://soaresden.github.io/ZeldaGullsOfLife/#atelier)**
(ocho islas, ocho templos, dos mazmorras ocultas). Necesitas tu propia ROM de *The
Legend of Zelda: Oracle of Ages* (USA): no se incluye ninguna ROM.

En **inglés, francés, portugués de Brasil, alemán o español**, menús incluidos. En
[la página del juego](https://soaresden.github.io/ZeldaGullsOfLife/#atelier) eliges
tu ROM y la página monta el juego, listo para jugar. Todo ocurre en tu navegador: la
ROM no se envía a ninguna parte. El juego te pregunta el idioma al empezar; puedes
cambiarlo, y poner los corazones arriba o abajo, en la página Opciones de su menú.

| Botón | |
| --- | --- |
| **Select** | el mapa |
| **Select** pulsado | Marin tiene algo que decirte |
| **A** delante de una cama | dormir |

**¿Atascado?** La página tiene
[una guía sin spoilers](https://soaresden.github.io/ZeldaGullsOfLife/#soluce): pistas
que se abren una a una, y casillas que marcar para completarlo todo.

### En un teléfono Android

![La app de Android, en vertical y en horizontal](docs/shots/appli_android.png)

**[▶ Descargar la app de Android](https://github.com/soaresden/ZeldaGullsOfLife/releases/download/v1.0.10/GullsOfLife-v1.0.10-android.apk)**
(Android 8 o posterior, sin la ROM)

1. Instala la app. Android te pide permiso para instalarla, como con cualquier app
   de fuera de Play Store.
2. Elige tu propia ROM de *Oracle of Ages*, versión **USA**, en `.gbc` o en `.zip`: la
   app aplica el parche ella sola, y se acuerda.
3. ¡A jugar! La partida sigue justo donde la dejaste, y la gaviota abre el menú: cuatro
   ranuras para guardar en cualquier sitio.

La app está en inglés y en francés. No envía nada sobre ti. Solo se conecta a Internet
para preguntarle a GitHub si hay una versión nueva del juego; si la hay, te la ofrece en
su menú y la descarga si quieres. El emulador es
[binjgb](https://github.com/binji/binjgb), de Ben Smith (licencia MIT); el código y la
[guía de compilación](android/README.md) (en inglés) están en [`android/`](android).

### En un ordenador o una consola

<details>
<summary><b>Aplicar el parche por tu cuenta</b></summary>

1. Descarga el parche de la
   [versión 1.0.10](https://github.com/soaresden/ZeldaGullsOfLife/releases/latest):
   `gulls_of_life.bps`. Incluye los cinco idiomas.
2. Ten a mano tu propia ROM de *Oracle of Ages*, versión **USA** (CRC32 `3800a387`).
3. Aplica el parche con una herramienta BPS, por ejemplo
   [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/), en línea.
4. Abre el archivo resultante (CRC32 `cc75916f`) en cualquier emulador de Game Boy Color.

¿Vienes de la demo? Empieza una partida nueva: una partida antigua puede quedarse
bloqueada.

</details>

<details>
<summary><b>Novedades desde la demo</b></summary>

- Siete islas nuevas, cada una con su templo, su objeto y su jefe
- Dos mazmorras ocultas
- Toda la historia de Marin y Link, hasta el final
- Todos los minijuegos, incluido un jefe al que se vence bailando
- Un piso entero a oscuras, con solo una lucecita
- Música para cada isla
- Los corazones arriba o abajo de la pantalla, como prefieras
- Un menú de viaje a pantalla completa, con un dibujo de cada isla (nuevo en la 1.0.3)
- Los nombres de los lugares se leen en el mapa, y la barra de abajo ya no emborrona el
  inventario (corregido en la 1.0.3)
- Aún más cosas que hacer después del final, y una app de Android que se actualiza sola
  (nuevo en la 1.0.4)
- Novedades después del final, y ahora se nada sin aporrear la cruceta (nuevo en la 1.0.5)
- Portugués de Brasil, alemán y español, y una página que monta el juego en tu idioma
  (nuevo en la 1.0.6)
- Por fin se puede llegar al 100 %, con dos cuartos de corazón más por encontrar (nuevo en
  la 1.0.7)
- Los cinco idiomas en un solo juego, una página de Opciones, un palacio de hielo nuevo y
  dos minijuegos más (nuevo en la 1.0.8)
- Después del final, se puede seguir una mazmorra o empezarla de cero; Marin salta y nada
  con Link; suelos helados en el palacio (nuevo en la 1.0.9)
- El Brazalete de Almas roba corazones, un duelo se gana con la parada perfecta y las
  lecciones se pueden repetir (nuevo en la 1.0.10)

</details>

## Estado del proyecto

El juego completo ya está disponible. ¿Un bug, una idea? Cuéntanoslo en las
[issues](https://github.com/soaresden/ZeldaGullsOfLife/issues).

- ✅ La película de introducción
- ✅ Capítulo 1: la Isla de la Bruma
- ✅ La primera mazmorra: un templo de verdad, su objeto clave y su jefe
- ✅ La pantalla de título de *Gulls of Life*
- ✅ Inglés, francés, portugués de Brasil, alemán y español, menús incluidos
- ✅ El juego completo, versión 1.0.10
- ✅ Las ocho islas del archipiélago, sus mazmorras y sus jefes
- ✅ Música original: la pantalla de título, la Isla de la Bruma, la posada, el Faro
  Apagado, el minijefe y el jefe
- ✅ Un primer minijuego: el juego de cavar del Feriante
- ✅ Los demás minijuegos, y un piso entero a oscuras
- ✅ Los coleccionables: secretos y cuartos de corazón
- ✅ La música de las demás islas
- ✅ El resto de la historia, hasta el final… y un giro
- ✅ Corrección de errores y equilibrado
- ✅ Retoques en las mazmorras y los diálogos
- ⬜ Nueva partida+

<details>
<summary><b>Código fuente</b></summary>

El juego es de código abierto: puedes copiarlo, modificarlo y traducirlo, siempre que
cites a Soaresden ([las licencias](docs/LICENCES.md)). Ojo: los textos y los planos de las salas
cuentan toda la historia, final incluido.

El juego funciona con el **motor de Oracle of Ages**, gracias a
[oracles-disasm](https://github.com/Stewmath/oracles-disasm), el desensamblado completo
de Stewmath (rama `hack-base`, pensada para hacks). El cambio entre presente y pasado de
*Ages* sirve aquí para pasar del Mundo Real al Sueño.

| Qué | Dónde |
| --- | --- |
| Código, scripts, datos | Rama [`hack/gulls-of-life`](https://github.com/soaresden/oracles-disasm/tree/hack/gulls-of-life) del fork (lo añadido lleva la marca `BALLADE`): `scripts/ages/ballade.s`, `object_code/ages/interactions/marine.s` |
| Diálogos | `story/textes.yaml` en francés normal, `story/textes.en.yaml` en inglés, los demás idiomas en [`story/langues/`](story/langues); `tools/make_text.py` los añade al juego, `tools/check_text.py` comprueba el ancho de las líneas (16 caracteres) |
| Sprites | Dibujos en texto en `art/`; `tools/make_sprites.py` los convierte |
| Película de introducción | `code/ages/cutscenes/film.s` (fork); fondo y sprites generados por `tools/make_film.py` (cielo y nubes, sol, mar, tronco, poses de Link sacadas del juego, cara de Marin); `tools/preview_film.py` muestra una vista previa sin compilar |
| Salas | Planos en texto en `story/salles/` (10 x 8 metatiles por pantalla) y sus objetos en `story/salles/objets.txt`; `tools/make_rooms.py` los mete en el juego; `tools/catalog.py` fotografía los metatiles de un tileset o las salas, con sus números |
| Pruebas | `tools/play.py` ejecuta la ROM en PyBoy y hace capturas; `tools/test_temple.py`, `tools/test_lanterne.py`, `tools/test_fin.py` |
| Música | Partituras en texto en `music/`; `tools/make_music.py` las convierte para el motor de *Ages*, `tools/record_music.py` graba una muestra en `.wav`, `tools/make_page_music_douce.py` genera la versión suave de la pantalla de título que suena en la página (`docs/titre.ogg`: flauta, arpa, el mar, sin batería) |
| Parche | `tools/make_patch.py` genera `out/gulls_of_life.bps` a partir de la ROM de *Ages* (USA) |

Aquí no se distribuye ninguna ROM: solo el parche, para aplicarlo a tu propia ROM de
*Oracle of Ages* (USA).

</details>

<details>
<summary><b>Compilar (Windows)</b></summary>

Requisitos: [MSYS2](https://www.msys2.org/) en `C:\msys64` (con `cmake`, `make`,
`mingw-w64-x86_64-gcc`) y Python 3 con `pip install pyyaml pillow pyboy`. Desde Git Bash:

```bash
./setup.sh
```

```bash
./build.sh
```

La ROM se genera en `out/gulls_of_life.gbc`.

</details>

## Créditos

- Motor y desensamblado: [oracles-disasm](https://github.com/Stewmath/oracles-disasm), de
  Stewmath y sus colaboradores.
- Sprites de Marin: rama `sprites/marin` de oracles-disasm.
- El grito de la gaviota y las notas de la Balada del Pez del Viento: los de *Link's
  Awakening DX*, encontrados gracias al proyecto
  [LADX-Disassembly](https://github.com/zladx/LADX-Disassembly).
- Las letras más juntas de los diálogos: una idea de las versiones *Redux* de ShadowOne333.
- *The Legend of Zelda* pertenece a Nintendo; esto es un hack hecho por fans, sin ROM.
- Licencias: [MIT y Creative Commons Attribution](docs/LICENCES.md), para lo que se ha
  creado para el juego.
