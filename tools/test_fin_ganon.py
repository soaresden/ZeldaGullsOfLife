"""Test de la fin, Ganon battu dans la même visite (tools/test_epilogue.py arrive dans la salle après) : il
finit de mourir avant la scène (ni lui ni son explosion ne restent à l'écran), et Marine humaine et Zelda ont
leurs images (huit planches au plus : Ganon les prenait toutes, Marine était brouillée).

Usage : python tools/test_fin_ganon.py DOSSIER   (ROM=chemin pour une autre ROM)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import TEXT_ACTIVE, Game

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
GANON, EXPLOSION, FIN, MARINE_GFX, ZELDA_GFX = 0x04, 0x04, 0xeb, 0xe2, 0x11
FLAGS, EPILOGUE, SWORD_LEVEL = 0xca00, 0xc5ab, 0xc6b2
bad = 0
g = Game()
m = g.m
LOADED = g.symbol('wLoadedObjectGfx')[1]


def check(ok, what):
    global bad
    bad += not ok
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)


def alive(offset, ident, sub=None):
    return any(m[p + offset] and m[p + offset + 1] == ident and sub in (None, m[p + offset + 2]) for p in range(0xd000, 0xe000, 0x100))


def play(until, limit):
    """Lire les textes (A), sauf pendant le duo (il va tout seul), jusqu'à until."""
    for n in range(limit):
        if until():
            return True
        m[0xc6aa] = m[0xc6ab]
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
check(play(lambda: any(m[b + 4] >= 7 for b in g.enemies(GANON)), 3000), 'Ganon se bat')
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
check(play(lambda: alive(0x40, FIN, 0x13), 12000), 'le duo : Marine redevient humaine')
g.w(40)
loaded = [m[LOADED + i] for i in range(0, 16, 2)]
g.shot(os.path.join(OUT, 'g2_marine.png'))
check(MARINE_GFX in loaded and ZELDA_GFX in loaded, 'leurs images sont chargées (%s)' % ' '.join('%02x' % i for i in loaded))
check(play(lambda: g.where()[0] != 5, 6000), 'le fondu : la plage du réveil')
g.settled()
check(g.where() == (1, 0xaa), 'la plage (1:aa)')
g.w(150)
g.shot(os.path.join(OUT, 'g3_plage.png'))
check(not g.no_room, 'jamais de planche sans place')
print('\nTout est bon.' if not bad else '\n%d raté(s)' % bad)
sys.stdout.flush()
os._exit(bool(bad))
