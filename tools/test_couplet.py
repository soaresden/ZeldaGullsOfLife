"""Test des étincelles autour d'un couplet qu'on prend (object_code/common/interactions/essence.s).

Le couplet apparaît souvent dans la salle du boss, où les huit planches d'images d'objets sont déjà prises. Ici, on les
remplit toutes juste avant les étincelles, avec des images que plus personne n'utilise : la leur doit quand même être chargée.

Usage : python tools/test_couplet.py DOSSIER [niveau]   (ROM=chemin pour une autre ROM)
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# niveau : groupe, salle du couplet
ROOMS = {1: (4, 0x11), 2: (4, 0x38), 3: (4, 0x69), 4: (4, 0xb8), 6: (5, 0x61), 7: (5, 0x77)}
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
if len(sys.argv) < 3:
    runs = [(n, subprocess.Popen([sys.executable, os.path.abspath(__file__), OUT, str(n)], stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, text=True, encoding='utf-8')) for n in ROOMS]
    bad = 0
    for n, p in runs:
        print('--- niveau', n)
        print(p.communicate()[0], end='')
        bad += p.returncode != 0
    print('\nTout est bon.' if not bad else '\nRATÉ : %d niveau(x)' % bad)
    sys.exit(bool(bad))

from debug_menu import Game, TEXT_ACTIVE
ESSENCE, BEAD, BEAD_GFX = 0x7f, 0x53, 0x87
level = int(sys.argv[2])
g = Game()
m = g.m
TABLE = g.symbol('wLoadedObjectGfx')[1]
fails = 0


def check(ok, what):
    global fails
    fails += not ok
    print(('ok   ' if ok else 'RATÉ ') + what)


def slots():
    return [(m[TABLE + 2 * i], m[TABLE + 2 * i + 1]) for i in range(8)]


def parts(ident):
    return [d for d in range(0xd0c0, 0xe0c0, 0x100) if m[d] & 1 and m[d + 1] == ident]


g.level(level, 'Donjon', 'fr')
g.w(60)
for _ in range(4):
    g.text_through()
    g.w(20)
g.warp(*ROOMS[level], 0x57)
g.w(30)
for _ in range(3):
    g.text_through()
    g.w(10)
essence = next((d for d in range(0xd040, 0xe040, 0x100) if m[d] & 1 and m[d + 1] == ESSENCE and m[d + 2] == 0), None)
check(essence, 'le couplet est là (%x:%02x)' % g.where())
if essence:
    m[0xd00b], m[0xd00d] = m[essence + 0x0b] + 0x20, m[essence + 0x0d]
    g.w(4)
    g.hold('up', 60)
    full = seen = None
    for k in range(3000):
        if m[essence + 4] == 5 and full is None:
            # (toutes les places prises ; ce qui était libre porte un numéro d'image que personne n'utilise)
            for i, (image, used) in enumerate(slots()):
                if not used:
                    m[TABLE + 2 * i], m[TABLE + 2 * i + 1] = 0x50 + i, 1
            full = slots()
        if parts(BEAD):
            seen = (seen or 0) + 1
            if seen == 30:
                break
        if m[TEXT_ACTIVE] and k % 25 == 0:
            g.pb.button('a', 2)
        g.w(1)
    check(full and all(used for _, used in full), 'huit planches prises avant les étincelles')
    check(seen == 30, 'les étincelles tournent autour de lui')
    g.shot(os.path.join(OUT, 'couplet_%d.png' % level))
    check(BEAD_GFX in [image for image, _ in slots()], 'leur image est chargée (%s)' % ' '.join('%02x%s' % (i, '*' if u else '') for i, u in slots()))
sys.stdout.flush()
os._exit(bool(fails))
