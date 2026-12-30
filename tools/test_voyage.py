"""Test du menu de voyage (MENU_BALLADE_VOYAGE, code/ages/balladeVoyage.s) : le Bateau-Rondin et les
Arbres-Passages ouvrent un plein écran, une ligne par île.

- 3 îles repérées : la flèche fait le tour des trois, les autres restent « ? » ;
- B : on reste, Link bouge, la musique et la salle sont les mêmes ; « on y est déjà » ;
- A : on arrive ; après la fin, la 9e île : la liste monte, et redescend pour la 1re ;
- la ligne choisie, les îles repérées et les autres ont chacune leur palette ; dans chaque langue.

Usage : python tools/test_voyage.py DOSSIER   (ROM=chemin pour une autre ROM)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import langue  # noqa: E402
from debug_menu import (GLOBAL_FLAGS, MENU_ACTIVE_STATE, MENU_TYPE, MENU_VOYAGE, PALETTE_THREAD, TEXT_ACTIVE,
                        VOYAGE_CURSOR, Game, sheet)

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
SCROLL, MUSIC, DISABLED = 0xcbb6, 0xcc35, 0xcc8a
errors, shots = [], []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)


def shoot(g, name, label):
    path = os.path.join(OUT, name + '.png')
    g.shot(path)
    shots.append((path, label))


def opened(g):
    g.face('up')
    g.press('a', 10)
    ok = g.wait_until(lambda: g.m[MENU_TYPE] == MENU_VOYAGE and g.m[MENU_ACTIVE_STATE] == 1 and not g.m[PALETTE_THREAD], 200)
    g.w(5)
    return ok


def palettes(g):
    """La palette de chaque ligne (la carte de l'écran, banque 1) ; 8 : la banque des tuiles."""
    rows = [{g.m[1, 0x9800 + 32 * y + x] for x in range(20)} for y in range(18)]
    return [(rows[2 * k] | rows[2 * k + 1]) for k in range(9)]


def expected(cursor, known, scroll):
    return [{8}] + [{10 if k + scroll == cursor else 9 if k + scroll <= known else 11} for k in range(1, 9)]


def look(g, cursor, known, scroll, what):
    g.w(4)
    check(g.m[VOYAGE_CURSOR] == cursor and g.m[SCROLL] == scroll and palettes(g) == expected(cursor, known, scroll),
          '%s : l\'île %d choisie sur %d' % (what, cursor, known))


for lang in langue.CODES:
    g = Game()
    g.level(3, 'Ville', lang)
    g.text_through()
    g.warp(1, 0x07, 0x52)       # sous l'arbre de la Lagune
    g.w(40)
    g.text_through()
    music, tile = g.m[MUSIC], [g.tile(p) for p in range(0x80)]
    check(opened(g), '%s : A devant l\'arbre, le menu s\'ouvre' % lang)
    look(g, 3, 3, 0, 'là où l\'on est')
    shoot(g, lang + '1_trois', '%s : trois îles' % lang)
    for key, cursor in (('down', 1), ('down', 2), ('up', 1), ('up', 3), ('up', 2)):
        g.press(key, 8)
        look(g, cursor, 3, 0, key)
    g.press('b', 10)
    g.wait_until(lambda: not g.m[MENU_TYPE], 200)
    g.w(30)
    y, x = g.link()
    check(g.where() == (1, 0x07) and not g.m[DISABLED] and not g.m[TEXT_ACTIVE], 'B : on reste')
    check(g.m[MUSIC] == music and tile == [g.tile(p) for p in range(0x80)], '  la musique et la salle sont les mêmes')
    g.hold('down', 20)
    check(g.link() != (y, x), '  Link marche')
    g.hold('up', 40)
    g.press('a', 10)
    g.travel_menu(3)
    check(g.wait_text(60), '« on y est déjà »')
    g.text_through()
    check(g.where() == (1, 0x07) and not g.m[DISABLED], '  on reste')
    # Après la fin : neuf îles
    for f in list(range(0x51, 0x58)) + [0x5d]:
        g.m[GLOBAL_FLAGS + f // 8] |= 1 << (f % 8)
    known = 9
    check(opened(g), 'après la fin')
    look(g, 3, known, 0, 'là où l\'on est')
    shoot(g, lang + '2_neuf', '%s : après la fin' % lang)
    for key, cursor, scroll in (('up', 2, 0), ('up', 1, 0), ('up', 9, 1), ('up', 8, 1), ('down', 9, 1), ('down', 1, 0)):
        g.press(key, 8)
        look(g, cursor, known, scroll, key)
        if cursor == 9:
            shoot(g, lang + '3_mouette', '%s : la 9e' % lang)
    g.press('b', 10)
    g.wait_until(lambda: not g.m[MENU_TYPE], 200)
    g.w(20)
    g.face('up')
    g.press('a', 10)
    g.travel_menu(9)
    g.wait_until(lambda: g.where() == (1, 0x6c), 300)
    check(g.wait_text(200) and g.where() == (1, 0x6c), 'A : l\'arbre de la Mouette (1:6c), son nom')
    g.w(60)
    shoot(g, lang + '4_arrivee', '%s : arrivée' % lang)
    g.pb.stop(save=False)

sheet(shots, os.path.join(OUT, 'planche.png'))
print('\nTout est bon.' if not errors else '\n%d problème(s)' % len(errors))
