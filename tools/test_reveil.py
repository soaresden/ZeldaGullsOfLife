"""Test du réveil : partout où, dans le Songe, on marche sur une case qui est un mur ou de l'eau dans le
Réel, laisser finir le temps du noctambule. Link doit rester endormi (fond de la mer, lave froide) ou se
réveiller sur une case d'où il peut marcher (balladeMarine.wakeSpot).
Usage : python tools/test_reveil.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_rooms
from debug_menu import ROOT, Game

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
NOCTAMBULE, ACTIVE_TILE = 0xcde6, 0xcc99
# ce que Link coupe, soulève ou creuse : une case où il peut se tenir (comme tools/check_edges.py)
CLEARED = {0xc0, 0xc1, 0xc2, 0xc3, 0xc4, 0xc5, 0xc6, 0xc7, 0xc8, 0xc9, 0xca, 0xcb, 0xcc, 0xcd, 0xce, 0xcf,
           0xd1, 0xda, 0xdb}
COLLISIONS = os.path.join(ROOT, 'oracles-disasm', 'tileset_layouts_expanded', 'ages', 'tilesetCollisions%02x.bin')


def rooms():
    plans, decors = make_rooms.read_plans()
    out = {p['key']: (p['tileset'], p['rows']) for p in plans if p['key'][0] < 2}
    for key, (tileset, copy) in decors.items():
        if key in out:
            out[key] = (tileset, out[copy or key][1] if (copy or key) in out else out[key][1])
    return out


ROOMS = rooms()
TABLES = {}


def blocked(key, row, col):
    tileset, rows = ROOMS[key]
    if tileset not in TABLES:
        TABLES[tileset] = open(COLLISIONS % tileset, 'rb').read()
    tile = rows[row][col]
    return TABLES[tileset][tile] != 0 and tile not in CLEARED


g = Game()
g.level(8, 'Ville')
g.text_through()
errors, count, asleep, moved = [], 0, 0, 0
for key in sorted(ROOMS):
    real = (1, key[1])
    if key[0] != 0 or real not in ROOMS:
        continue
    for row in range(8):
        for col in range(10):
            if blocked(key, row, col) or not blocked(real, row, col):
                continue
            count += 1
            g.m[NOCTAMBULE], g.m[NOCTAMBULE + 1] = 400 & 0xff, 400 >> 8
            g.warp(0, key[1], row * 16 + col)
            g.w(20)
            g.text_through()
            g.m[NOCTAMBULE], g.m[NOCTAMBULE + 1] = 2, 0
            for _ in range(5):
                g.w(30)
                g.text_through()
            if g.where()[0] == 0:
                asleep += 1
                continue
            start, here = g.link(), g.where()
            free = False
            for direction in ('up', 'down', 'left', 'right'):
                y, x = g.link()
                g.hold(direction, 45)      # (la glace du Grand Sommeil : il démarre lentement)
                y2, x2 = g.link()
                if g.where() != here or abs(y2 - y) + abs(x2 - x) >= 8:
                    free = True
                    break
            moved += free
            if not free:
                errors.append('0:%02x (%d,%d)' % (key[1], row, col))
                print('RATÉ 0:%02x (%d,%d) : coincé en %s' % (key[1], row, col, start), flush=True)
                g.shot(os.path.join(OUT, 'coince_%02x_%d%d.png' % (key[1], row, col)))
print('%s %d cases : %d endormi, %d réveillé et libre, %d coincé'
      % ('RATÉ' if errors else 'ok  ', count, asleep, moved, len(errors)))
sys.exit(1 if errors else 0)
