"""Marine à pied suit Link (après la fin, wBalladeMarineFollow) : elle n'est jamais dans l'eau, un trou ou un mur.

Au bord de la mer et des trous, sur chaque case libre et dans les quatre directions, elle est mise loin de Link, entre des
murs posés pour l'essai (dans l'eau, elle nagerait jusqu'à lui), et réapparaît derrière lui (balladeFin.followTeleport) :
sa place doit être une case où l'on marche.

Usage : python tools/test_suivre.py [G:SS...]   (ROM=chemin, SYM=chemin)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from debug_menu import GLOBAL_FLAGS, Game

ROOMS = [(1, 0x5b), (1, 0x5c), (1, 0x6b), (1, 0x6c), (1, 0x7b), (1, 0x8a), (1, 0xd9)]
OBJECTS, COLLISIONS, LAYOUT = range(0xd000, 0xe000, 0x100), 0xce00, 0xcf00
WATER = range(0xfa, 0x100)
FIN = 0x5d
NAGE = 0x3f                                 # son numéro quand elle nage
STUCK = 0x7c                                # var3c : les images passées loin de Link


def main():
    rooms = [tuple(int(v, 16) for v in a.split(':')) for a in sys.argv[1:] if len(a) == 4] or ROOMS
    g = Game()
    m = g.m
    g.level(1, 'Ville')
    g.text_through()
    m[GLOBAL_FLAGS + FIN // 8] |= 1 << FIN % 8
    bad = tries = 0
    for group, room in rooms:
        m[Game.symbol('wBalladeMarineFollow')[1]] = 1
        g.warp(group, room, 0x45)
        g.settled()
        g.w(30)
        g.text_through()
        marine = next((o for o in OBJECTS if m[o + 0x40] and m[o + 0x41] == 0xeb and m[o + 0x42] in (0x19, NAGE)), None)
        if marine is None:
            print('RATÉ %d:%02x : Marine ne suit pas' % (group, room))
            bad += 1
            continue
        tile = lambda y, x: (m[LAYOUT + (y & 0xf0) + (x >> 4)], m[COLLISIONS + (y & 0xf0) + (x >> 4)])
        for row in range(8):
            for col in range(10):
                t, wall = tile(row * 16, col * 16)
                if t in WATER or wall:
                    continue
                for facing in range(4):
                    y, x = row * 16 + 8, col * 16 + 8
                    m[0xd00b], m[0xd00d], m[0xd008] = y, x, facing
                    top, left = 6 if row < 4 else 0, 8 if col < 5 else 0
                    # (au bord de sa case, du côté de Link ; les trois cases autour sont des murs, la sienne non)
                    m[marine + 0x4b], m[marine + 0x4d] = 0x6c if top else 0x0b, 0x90 if left else 0x0f
                    walls = [COLLISIONS + (top + i) * 16 + left + j for i in range(2) for j in range(2)]
                    saved = [m[a] for a in walls]
                    for a in walls:
                        m[a] = 0x0f
                    m[COLLISIONS + ((m[marine + 0x4b] + 4) & 0xf0) + (m[marine + 0x4d] >> 4)] = 0
                    m[marine + STUCK] = 89
                    g.w(2)
                    for a, v in zip(walls, saved):
                        m[a] = v
                    if g.where() != (group, room):
                        break
                    my, mx = m[marine + 0x4b], m[marine + 0x4d]
                    if abs(my - y) + abs(mx - x) > 40:
                        continue                # (elle marche encore : elle n'est pas passée par le nuage)
                    tries += 1
                    t2, wall2 = tile(my + 4, mx)
                    if (my, mx) != (y, x) and (t2 in WATER or wall2 == 0x0f):
                        bad += 1
                        print('RATÉ %d:%02x Link en %02x %02x : Marine en %02x %02x, brique %02x' % (group, room, y, x, my, mx, t2))
    g.stop()
    print('%d places essayées, %d ratée(s)' % (tries, bad))
    sys.exit(bool(bad or not tries))


if __name__ == '__main__':
    main()
