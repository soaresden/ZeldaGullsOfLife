# Translations / Traductions

The game in other languages: Spanish (`es`), German (`de`), Brazilian Portuguese (`pt`). French is in
[`../textes.yaml`](../textes.yaml), English in [`../textes.en.yaml`](../textes.en.yaml).
*Une faute, une phrase maladroite ? Corrigez le fichier et proposez-le (une « pull request »), ou dites-le dans les
[issues](https://github.com/soaresden/ZeldaGullsOfLife/issues).*

A typo, an awkward sentence? Fix the file and send a pull request, or tell us in the
[issues](https://github.com/soaresden/ZeldaGullsOfLife/issues). No need to compile anything.

| File | What it holds |
| --- | --- |
| `textes.txt` | every dialogue: `=== TX_5a01`, then the text, as long as you like: lines are cut to fit the box by themselves |
| `mots.yaml` | names drawn on full-screen menus: islands, music, picross |
| `menus.yaml` | words drawn on the other menus: files, saving, dungeon names, last pictures |
| `generique.txt`, `generique2.txt` | the credits: 160 pixels per line (about 30 letters), always the same number of lines |

In `textes.txt`: `\stop` waits for the A button, then the box empties; `\col(1)…\col(0)` colours words; `\Link` is the
player's name; `\opt()` is a choice (16 letters per line); `~` centres a line. Keep the other commands as they are.

Check a language: `python tools/traduire.py verifier es`. Compile: `./build.sh` puts the five languages in one ROM,
`out/gulls_of_life.gbc`; the game asks for the language once, when it is switched on (hold Select during the logos to be
asked again).

A new language: make a folder, add it to `tools/langue.py` (its name; its letters must be in the game's font) and draw its
flag in `art/drapeaux.txt`; `python tools/traduire.py modele FILE` writes every text, in English and French, ready to
translate. The game's own lists (`wActiveLanguage`, in `oracles-disasm`) have one entry per language, in the same order.
