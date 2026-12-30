"""Cherche, dehors, les endroits qu'on ne peut pas atteindre à pied (un arbre devant une grotte...).

Tous les écrans de story/salles (le Réel et le Songe) sont mis bout à bout, île par île. Ce qui se
coupe, se soulève, se creuse, et l'eau où l'on nage, laissent passer ; la lave et les murs non. Les
îlots connus (on y vient par le Songe, ou il n'y a rien) sont dans CONNUS.

Et les écrans redessinés pour le Songe : un bord fermé dans le Réel, ouvert dans le Songe, alors qu'en face c'est
plein (on croirait pouvoir passer).

Usage : python tools/check_atteint.py
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from check_edges import SWORD_CUTTABLE, edges  # noqa: E402

SEA, LAVA, WATER = 0xfc, 0xe4, (0xfa, 0xfc, 0xfe, 0xff)
CONNUS = {(1, 0x2c), (1, 0x0a), (0, 0x0a), (1, 0xc9), (0, 0xc9)}

# Le Palais Givré, dans le Songe : une des places d'où viser le cristal
BORDS_CONNUS = {(0xb2, 7, 6)}


def plans():
    """Les salles de make_rooms.py, sans rien écrire."""
    path = os.path.join(ROOT, 'tools', 'make_rooms.py')
    src = re.sub(r'\nmain\(\)\s*$', '\n', open(path, encoding='utf-8').read())
    ns = {'__file__': path, '__name__': 'make_rooms'}
    exec(compile(src, path, 'exec'), ns)
    return {p['key']: p for p in ns['read_plans']()[0] if p['key'][0] in (0, 1)}


def main():
    rooms, solid = plans(), {}

    def free(key, y, x):
        t, tileset = rooms[key]['rows'][y][x], rooms[key]['tileset']
        if tileset not in solid:
            path = os.path.join(ROOT, 'oracles-disasm', 'tileset_layouts_expanded', 'ages', 'tilesetCollisions%02x.bin')
            solid[tileset] = open(path % tileset, 'rb').read()
        c = solid[tileset][t]
        return t != LAVA and (t in SWORD_CUTTABLE or t in WATER or c < 0x0f or c == 0x10)

    def near(cell):
        (g, r), y, x = cell
        for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            key = (g, r + 16 * (yy // 8) + xx // 10)
            if key not in rooms:
                continue
            yy, xx = yy % 8, xx % 10
            # on ne change pas d'écran par la mer profonde
            if key != (g, r) and SEA in (rooms[(g, r)]['rows'][y][x], rooms[key]['rows'][yy][xx]):
                continue
            if free(key, yy, xx):
                yield key, yy, xx

    seen, parts = set(), []
    for cell in [(k, y, x) for k in rooms for y in range(8) for x in range(10) if free(k, y, x)]:
        if cell in seen:
            continue
        seen.add(cell)
        part = [cell]
        for c in part:
            for n in near(c):
                if n not in seen:
                    seen.add(n)
                    part.append(n)
        parts.append(part)
    # Un écran partagé avec un morceau plus grand : le petit est coupé du reste
    bad, reached = 0, set()
    for part in sorted(parts, key=len, reverse=True):
        keys = {k for k, _, _ in part}
        cut = keys & reached
        reached |= keys
        if not cut or keys <= CONNUS or all(rooms[k]['rows'][y][x] == SEA for k, y, x in part):
            continue
        bad += 1
        print('%d:%02x : %d cases coupées du reste, dont %s' % (min(keys) + (len(part), ' '.join('%d,%d' % c[1:] for c in part[:6]))))
    empty = lambda key, y, x: free(key, y, x) and solid[rooms[key]['tileset']][rooms[key]['rows'][y][x]] == 0
    for g, r in sorted(rooms):
        if g or (1, r) not in rooms:
            continue
        for other, mine, theirs in edges(r):
            holes = [c for c, d in zip(mine, theirs) if (r,) + c not in BORDS_CONNUS and empty((0, r), *c)
                     and not free((1, r), *c) and not ((0, other) in rooms and free((0, other), *d))]
            if holes:
                bad += 1
                print('0:%02x : un bord ouvert sur un mur, fermé dans le Réel : %s' % (r, ' '.join('%d,%d' % c for c in holes)))
    print('%d écrans, %d cases' % (len(rooms), len(seen)))
    print('ok' if not bad else '%d endroit(s) à revoir' % bad)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
