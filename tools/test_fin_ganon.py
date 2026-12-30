"""Test de la fin, Ganon battu dans la même visite (tools/test_epilogue.py arrive dans la salle après) : il
finit de mourir avant la scène (ni lui ni son explosion ne restent à l'écran), et Marine humaine et Zelda ont
leurs images (huit planches au plus : Ganon les prenait toutes, Marine était brouillée). La musique du combat ($34) ;
et de la mort de Ganon à la plage, Link est figé, quoi qu'on presse, et le menu ne s'ouvre pas.

Usage : python tools/test_fin_ganon.py DOSSIER   (ROM=chemin pour une autre ROM)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import MENU_TYPE, TEXT_ACTIVE, Game

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
GANON, EXPLOSION, FIN, MARINE_GFX, ZELDA_GFX = 0x04, 0x04, 0xeb, 0xe2, 0x11
FLAGS, EPILOGUE, SWORD_LEVEL = 0xca00, 0xc5ab, 0xc6b2
bad = 0
g = Game()
m = g.m
LOADED, MUSIC = g.symbol('wLoadedObjectGfx')[1], g.symbol('wActiveMusic')[1]


def check(ok, what):
    global bad
    bad += not ok
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)


def alive(offset, ident, sub=None):
    return any(m[p + offset] and m[p + offset + 1] == ident and sub in (None, m[p + offset + 2]) for p in range(0xd000, 0xe000, 0x100))


def play(until, limit, places=None):
    """Lire les textes (A), sauf pendant le duo (il va tout seul), jusqu'à until ; avec places, tout presser et
    noter où est Link."""
    for n in range(limit):
        if until():
            return True
        m[0xc6aa] = m[0xc6ab]
        if places is not None and g.where()[0] == 5 and m[0xd000]:
            places.add((m[0xd00b], m[0xd00d], m[MENU_TYPE]))
            if n % 12 == 0 and not m[TEXT_ACTIVE]:
                g.pb.button(('up', 'left', 'down', 'right', 'b', 'start')[n // 12 % 6], 8)
        if n % 40 == 39 and m[TEXT_ACTIVE] and m[EPILOGUE] not in (4, 5, 6, 7):
            g.pb.button('a', 3)
        g.w(1)
    return False


g.level(8, 'Boss')
m[FLAGS + 0xcc] |= 0x80
m[FLAGS + 0xc7] = 0
m[SWORD_LEVEL] = 3
g.warp(5, 0xcc, 0x57)
g.text_through()
g.route((5, 7), (5, 1))
check(g.go('left', (5, 0xc7)), 'chez Ganon (5:c7)')
arrival = m[MUSIC]
check(play(lambda: any(m[b + 4] >= 8 for b in g.enemies(GANON)), 3000), 'Ganon se bat')
g.w(2)
check(m[MUSIC] == 0x2e, 'la musique de Ganon (%02x, puis %02x)' % (arrival, m[MUSIC]))
# un vrai combat : on le laisse montrer ses attaques, pour que ses images prennent toute la place
full = lambda: all(m[LOADED + i] and m[LOADED + i + 1] for i in range(0, 16, 2))
play(full, 6000)
print('     les huit planches : %s' % ' '.join('%02x/%d' % (m[LOADED + i], m[LOADED + i + 1]) for i in range(0, 16, 2)))
for b in g.enemies(GANON):
    m[b + 0x29] = 0                 # (le coup final)
check(play(lambda: m[FLAGS + 0xc7] & 0x80, 1500), 'Ganon est vaincu')
check(play(lambda: alive(0xc0, EXPLOSION), 1500), 'il explose')
check(play(lambda: alive(0x40, FIN, 0x11), 3000), 'Zelda apparaît')
check(not alive(0x80, GANON) and not alive(0xc0, EXPLOSION), "Ganon et son explosion ont disparu avant")
g.w(60)
g.shot(os.path.join(OUT, 'g1_zelda.png'))
places = set()
check(play(lambda: alive(0x40, FIN, 0x13), 12000, places), 'le duo : Marine redevient humaine')
g.w(40)
loaded = [m[LOADED + i] for i in range(0, 16, 2)]
g.shot(os.path.join(OUT, 'g2_marine.png'))
check(MARINE_GFX in loaded and ZELDA_GFX in loaded, 'leurs images sont chargées (%s)' % ' '.join('%02x' % i for i in loaded))
check(play(lambda: g.where()[0] != 5, 6000, places), 'le fondu : la plage du réveil')
check(len(places) == 1, 'Link est resté figé, sans menu (y, x, menu : %s)' % sorted(places)[:4])
g.settled()
check(g.where() == (1, 0xaa), 'la plage (1:aa)')
g.w(150)
g.shot(os.path.join(OUT, 'g3_plage.png'))
check(not g.no_room, 'jamais de planche sans place')
print('\nTout est bon.' if not bad else '\n%d raté(s)' % bad)
sys.stdout.flush()
os._exit(bool(bad))
