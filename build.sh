#!/bin/bash
# Compile The Legend of Zelda: Gulls of Life (base : Oracle of Ages, hack-base).
# À lancer depuis Git Bash. Requiert MSYS2 (make), Python 3 + pyyaml/pillow,
# et WLA-DX v10.6 (voir setup.sh). Régénère d'abord les textes et les sprites.
# Une seule ROM, out/gulls_of_life.gbc, avec les cinq langues (tools/langue.py).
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
"$PYTHON" "$ROOT/tools/make_reglages.py"
"$PYTHON" "$ROOT/tools/make_musiques.py"
"$PYTHON" "$ROOT/tools/make_sons.py"
"$PYTHON" "$ROOT/tools/make_picross.py"
"$PYTHON" "$ROOT/tools/make_lecon.py"

# La salle secrète et sa foule (art/foule.png) -> le décor 7a
"$PYTHON" "$ROOT/tools/make_foule.py"
# Le casse-pierres des Gorons, son écran et ses tableaux -> le décor 64
"$PYTHON" -W ignore "$ROOT/tools/make_briques.py"
"$PYTHON" "$ROOT/tools/make_title.py"
"$PYTHON" "$ROOT/tools/make_menus_fr.py"
"$PYTHON" "$ROOT/tools/make_blurbs.py"
"$PYTHON" "$ROOT/tools/make_entetes.py"
"$PYTHON" "$ROOT/tools/make_drapeaux.py"
"$PYTHON" -W ignore "$ROOT/tools/make_coffres.py"
"$PYTHON" -W ignore "$ROOT/tools/make_maison_ile.py"
"$PYTHON" -W ignore "$ROOT/tools/make_terrain_volley.py"
"$PYTHON" "$ROOT/tools/make_songe.py"
# Le verglas et la neige du Palais Givré -> le décor 38
"$PYTHON" "$ROOT/tools/make_neige.py"
# L'île de Marine : la plage et son terrain de volley (après le Songe, dont elle copie aussi le décor) -> les décors 74, 75
"$PYTHON" -W ignore "$ROOT/tools/make_terrain_plage.py"
# Sa piscine, et les palmiers du hamac de Zelda (dans les mêmes décors)
"$PYTHON" -W ignore "$ROOT/tools/make_piscine.py"
"$PYTHON" "$ROOT/tools/make_mamono.py"
"$PYTHON" "$ROOT/tools/make_tuto.py"
"$PYTHON" "$ROOT/tools/make_phare.py"
"$PYTHON" "$ROOT/tools/make_palais.py"
"$PYTHON" "$ROOT/tools/make_gouffre.py"
"$PYTHON" "$ROOT/tools/make_rex.py"
"$PYTHON" -W ignore "$ROOT/tools/make_maison_dx.py"
# La maison de l'île de Marine, dedans : le décor des maisons et sa chambre rose -> le décor 79
"$PYTHON" -W ignore "$ROOT/tools/make_chambre.py"
# La salle d'entraînement de Bulle : les flèches du mur -> le décor 69
"$PYTHON" -W ignore "$ROOT/tools/make_fleches.py"
"$PYTHON" -W ignore "$ROOT/tools/make_chariot.py"
"$PYTHON" -W ignore "$ROOT/tools/make_pacman.py"
"$PYTHON" "$ROOT/tools/make_rooms.py"
# L'île 1 : une seule planche de tuiles pour ses écrans (après tous les outils qui dessinent les décors)
"$PYTHON" "$ROOT/tools/make_village.py"
# Dehors : pas d'endroit coupé du reste, pas de bord du Songe ouvert sur un mur
"$PYTHON" "$ROOT/tools/check_atteint.py"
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
cp -f ages.gbc "$ROOT/out/gulls_of_life.gbc"
echo "-> out/gulls_of_life.gbc"
