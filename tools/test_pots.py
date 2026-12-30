"""Les pots de secours : dans chaque salle dont l'énigme demande une bombe ou une graine, casser un pot
(ou un buisson) en donne toujours, même à court ; et encore après être sorti et revenu.

Pour chaque salle : Link n'a plus ni bombe ni graine de feu ; il casse la brique (le Bracelet la
soulève, ou l'épée la coupe) et ramasse ce qui tombe ; deux fois de suite.

Usage : python tools/test_pots.py DOSSIER   (ROM=chemin)
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import Game, sheet, BOMBS, HEALTH, MAX_HEALTH, INV_A, INV_B

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMBERS = 0xc6b9          # wNumEmberSeeds
NOCTAMBULE = 0xcde6      # wBalladeNoctambule
ISLAND = {'4:34': 2, '4:41': 6, '4:44': 6, '4:4c': 6, '4:4d': 6, '4:5b': 7, '4:60': 7, '4:5f': 7,
          '0:b2': 7, '5:c8': 8}
errors, shots = [], []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)


pots = {}
room = None
for line in open(os.path.join(ROOT, 'story/salles/objets.txt'), encoding='utf-8'):
    m = re.match(r'salle (\S+)', line)
    if m:
        room = m.group(1)
    m = re.search(r'BALLADE_CREUSE \$(2b|2c) \$(.)8 \$(.)8', line)
    if m:
        pots.setdefault(room, []).append((m.group(1), int(m.group(2), 16), int(m.group(3), 16)))
check(set(pots) == set(ISLAND), 'les salles attendues (%s)' % sorted(set(pots) ^ set(ISLAND)))

SIDES = (('left', 0, 1), ('right', 0, -1), ('up', 1, 0), ('down', -1, 0))
g = None
for island in sorted(set(ISLAND.values())):
    g = Game()
    g.level(island, 'Boss' if island in (6, 7) else 'Donjon')
    g.text_through()
    for name in [r for r in pots if ISLAND.get(r) == island]:
        group, r = int(name[0]), int(name[2:], 16)
        for turn in (1, 2):
            kind, row, col = pots[name][(turn - 1) % len(pots[name])]
            addr = BOMBS if kind == '2b' else EMBERS
            # la case voisine libre d'où casser la brique
            g.warp(group, r, row * 16 + col)
            g.warp(group, r, 0x55 if group else 0x34)
            old = g.tile(row * 16 + col)
            for key, dy, dx in SIDES:
                y, x = row + dy, col + dx
                if 0 <= y <= 9 and 0 <= x <= 13 and not g.m[0xce00 + y * 16 + x] and g.tile(y * 16 + x) not in (0xf4, 0xf5, 0x8a, 0xdd, 0xde, 0xdf, 0xfb, 0xfa):
                    break
            else:
                check(False, '%s : aucune case libre à côté' % name)
                continue
            g.warp(group, r, y * 16 + x)
            g.w(120)         # (le fondu)
            g.m[Game.symbol('wBalladeChante')[1]] = 5   # (au Palais Givré, Marine ne chante pas pendant le test)
            g.text_through()
            if group:         # (dans le Songe, pas le temps : le noctambule)
                g.clear_enemies()
            if not group:
                g.m[NOCTAMBULE], g.m[NOCTAMBULE + 1] = 0xa0, 0x01   # (pas de réveil pendant le test)
            g.stand(y, x)
            g.m[addr] = 0
            g.m[HEALTH] = g.m[MAX_HEALTH]
            g.m[INV_B] = 0x05
            g.hold(key, 10)
            g.press('b', 30)
            if g.tile(row * 16 + col) == old:        # l'épée ne casse pas le pot : le Bracelet
                g.m[INV_B] = 0x16
                g.pb.button_press('b')
                g.w(6)
                back = {'left': 'right', 'right': 'left', 'up': 'down', 'down': 'up'}[key]
                g.pb.button_press(back)
                g.w(30)
                g.pb.button_release(back)
                g.pb.button_release('b')
                g.w(20)
                g.press('b', 30)
            broken = g.tile(row * 16 + col) != old
            if turn == 1:
                path = os.path.join(OUT, name.replace(':', '_') + '.png')
                g.shot(path)
                shots.append((path, name))
            g.stand(row, col)
            g.w(30)
            check(broken and g.m[addr] > 0, '%s, fois %d : %s (cassé %s, %d)' % (
                name, turn, 'des bombes' if kind == '2b' else 'des graines', broken, g.m[addr]))
    g.stop()
sheet(shots, os.path.join(OUT, 'planche.png'), 4)
print('\n%d problème(s)' % len(errors) if errors else '\nTout est bon.')
sys.exit(1 if errors else 0)
