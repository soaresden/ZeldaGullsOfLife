#!/bin/bash
# Compile The Legend of Zelda: Gulls of Life (base : Oracle of Ages, hack-base).
# À lancer depuis Git Bash. Requiert MSYS2 (make), Python 3 + pyyaml/pillow,
# et WLA-DX v10.6 (voir setup.sh). Régénère d'abord les textes et les sprites.
# L2=es ./build.sh : l'espagnol à la place du français, à côté de l'anglais (de : allemand, pt : portugais du
# Brésil ; tools/langue.py) -> out/gulls_of_life_es.gbc
set -e
PYTHON="${PYTHON:-$(command -v python)}"
ROOT="$(cd "$(dirname "$0")" && pwd)"
WLA="${WLA:-$ROOT/tools-build/wla-dx/build/binaries}"
export PATH="$WLA:/c/msys64/usr/bin:$PATH"
# Les outils Python lisent les .yaml sans préciser l'encodage : forcer l'UTF-8 (accents)
export PYTHONUTF8=1
"$PYTHON" -W ignore "$ROOT/tools/langue.py"
"$PYTHON" "$ROOT/tools/make_text.py"
"$PYTHON" "$ROOT/tools/make_miroir.py"
"$PYTHON" "$ROOT/tools/make_tarkin.py"
"$PYTHON" "$ROOT/tools/make_sprites.py"
"$PYTHON" "$ROOT/tools/make_marine_dx.py"
"$PYTHON" "$ROOT/tools/make_pnj_dx.py"
"$PYTHON" -W ignore "$ROOT/tools/make_film.py"
"$PYTHON" "$ROOT/tools/make_photos.py"
"$PYTHON" "$ROOT/tools/make_credits.py"
"$PYTHON" "$ROOT/tools/make_image_fin.py"
"$PYTHON" "$ROOT/tools/make_image_merci.py"
"$PYTHON" "$ROOT/tools/make_voyage.py"
"$PYTHON" "$ROOT/tools/make_musiques.py"
"$PYTHON" "$ROOT/tools/make_picross.py"
"$PYTHON" "$ROOT/tools/make_lecon.py"

# La salle secrète et sa foule (art/foule.png) -> le décor 7a
"$PYTHON" "$ROOT/tools/make_foule.py"
"$PYTHON" "$ROOT/tools/make_title.py"
"$PYTHON" "$ROOT/tools/make_menus_fr.py"
"$PYTHON" "$ROOT/tools/make_blurbs.py"
"$PYTHON" -W ignore "$ROOT/tools/make_coffres.py"
"$PYTHON" -W ignore "$ROOT/tools/make_maison_ile.py"
"$PYTHON" -W ignore "$ROOT/tools/make_terrain_volley.py"
"$PYTHON" "$ROOT/tools/make_songe.py"
"$PYTHON" "$ROOT/tools/make_mamono.py"
"$PYTHON" "$ROOT/tools/make_phare.py"
"$PYTHON" "$ROOT/tools/make_rex.py"
"$PYTHON" -W ignore "$ROOT/tools/make_maison_dx.py"
"$PYTHON" "$ROOT/tools/make_pacman.py"
"$PYTHON" "$ROOT/tools/make_rooms.py"
"$PYTHON" "$ROOT/tools/check_ages.py"
"$PYTHON" "$ROOT/tools/check_flags.py"
# Les petites clés, dans le pire ordre : jamais bloqué dans un donjon
"$PYTHON" "$ROOT/tools/check_keys.py"
# Aucune porte de nos salles ne mène dans une salle d'Ages
"$PYTHON" "$ROOT/tools/check_warps.py"
"$PYTHON" "$ROOT/tools/make_minimap.py"
"$PYTHON" "$ROOT/tools/make_music.py"
"$PYTHON" "$ROOT/tools/make_tracker.py"
"$PYTHON" "$ROOT/tools/make_islands.py"
"$PYTHON" "$ROOT/tools/make_map_marks.py"
cd "$ROOT/oracles-disasm"
make -j8 PYTHON="$PYTHON" ages
NAME=gulls_of_life
[ "${L2:-fr}" = fr ] || NAME="gulls_of_life_$L2"
cp -f ages.gbc "$ROOT/out/$NAME.gbc"
echo "-> out/$NAME.gbc"
