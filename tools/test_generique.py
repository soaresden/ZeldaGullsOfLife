"""Test des deux génériques qui défilent (code/ages/cutscenes/generique.s), image par image : chaque image du jeu est
comparée au texte dessiné par tools/make_credits.py, au pixel près. Une ligne coupée, une tuile qui traîne au bord, une ligne
qui arrive trop tard : l'image est différente. Il donne aussi les durées, et une planche : une image tous les 128 pixels, puis la
dernière image.

Usage : python tools/test_generique.py DOSSIER_CAPTURES [fr|en|de|es|pt] [1|2]   (2 : le second, la salle secrète ;
ROM=chemin SYM=chemin pour une autre ROM)
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_credits as C
import make_voyage as V
from debug_menu import Game

OUT = sys.argv[1]
LANG = sys.argv[2] if len(sys.argv) > 2 else 'fr'
SECOND = len(sys.argv) > 3 and sys.argv[3] == '2'
os.makedirs(OUT, exist_ok=True)
CUTSCENE, STATE, SCROLL, FRAMES, FADE = 0xc2ef, 0xcc03, 0xcbb6, 0xcbb3, 0xc4ab
ROLL, PICTURE = 2, 5
errors = []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)


glyphs, widths = V.font()
text = C.texts(widths)[SECOND][LANG + '2' * SECOND]
rows = C.draw(text + [[C.BLANK]] * 9, glyphs, widths)
end = (len(text) - 1) * 16 - 64

g = Game(lang=LANG)
g.level(6, 'Ville', LANG)
g.text_through()
g.warp(*((5, 0xef, 0x55) if SECOND else (1, 0xaa, 0x44)))
g.w(60)
g.text_through()
g.m[0xcbbf] = 0x55 if SECOND else 0x44                  # la case de Link, au retour
g.m[Game.symbol('wCutsceneTrigger')[1]] = 0x23          # CUTSCENE_BALLADE_GENERIQUE
check(g.wait_until(lambda: g.m[CUTSCENE] == 0x23 and g.m[STATE] == ROLL, 300), 'le générique commence')

seen, wrong, shots, frames, stopped = 0, [], [], 0, None
while g.m[STATE] == ROLL and frames < 6000:
    scroll = g.m[SCROLL] | g.m[SCROLL + 1] << 8
    image = g.pb.screen.image.convert('RGB')
    if scroll >= 128 * len(shots) and not g.m[FADE]:
        shots.append(image.copy())
    if stopped is None and scroll == end:
        stopped = frames
        shots.append(image.copy())
    if not g.m[FADE]:
        # Les couleurs de l'écran -> 0 le fond, 1 un nom (blanc), 2 un titre (or)
        data = [0 if max(p) < 60 else 2 if p[2] < 130 else 1 for p in image.getdata()]
        lines = [data[y * 160:y * 160 + 160] for y in range(144)]
        # (l'écran a une ou deux images de retard sur le défilement calculé : un pixel au plus)
        if not any(lines == rows[s:s + 144] for s in (scroll, max(scroll - 1, 0))):
            wrong.append((frames, scroll))
            if len(wrong) <= 5:
                image.save(os.path.join(OUT, 'rate_%d.png' % frames))
        seen += 1
    g.w(1)
    frames += 1
check(seen > 4000 and not wrong, '%d images comparées, %d différentes %s' % (seen, len(wrong), wrong[:8]))
check(stopped is not None, 'la dernière ligne au milieu (%d pixels) à l\'image %s' % (end, stopped))
check(abs(frames - C.PICTURE_FRAME) <= 2, 'le fondu vers la dernière image après %d images (%d attendues)' % (frames, C.PICTURE_FRAME))
check(g.wait_until(lambda: g.m[STATE] == PICTURE, 200), 'la dernière image')
for t in (100, 500, 900):
    g.wait_until(lambda: g.m[FRAMES] | g.m[FRAMES + 1] << 8 >= t, 900)
    shots.append(g.pb.screen.image.convert('RGB').copy())
g.press('a', 10)
check(g.wait_until(lambda: g.m[CUTSCENE] != 0x23, 900), 'un bouton : retour au jeu')
g.settled()
g.w(60)
check(g.where() == ((5, 0xef) if SECOND else (1, 0xaa)), 'dans la même salle (%d:%02x)' % g.where())
shots.append(g.pb.screen.image.convert('RGB').copy())
g.stop()

COLS = 8
sheet = Image.new('RGB', (COLS * 164, -(-len(shots) // COLS) * 148), (90, 0, 90))
for i, shot in enumerate(shots):
    sheet.paste(shot, (i % COLS * 164, i // COLS * 148))
sheet.save(os.path.join(OUT, 'planche_%s%s.png' % (LANG, '2' * SECOND)))
print('\nTout est bon.' if not errors else '\n%d problème(s) : %s' % (len(errors), ' ; '.join(errors)))
sys.exit(1 if errors else 0)
