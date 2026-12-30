"""Les murs de Bulle. Dans sa salle d'entraînement (3:2e) : des hiéroglyphes, huit flèches et une épée, qui donnent le chemin de
la Fosse (code/ages/balladeObjects.s, FOSSE_WAY ; story/salles/fosse.txt). Bulle n'en parle pas ; Marine met sur la piste
(TX_5cf5).

Le décor $69 : une copie du décor des maisons ($2b), où huit briques (la rangée du haut, colonnes 1 à 8) deviennent la frise.
Les flèches sont gravées dans la palette du mur (3), deux par deux ; l'épée, au bout, dans la palette bleue (7).

Le même décor sert au club (3:24), pour ses deux vitrines, le gantelet et l'épée (art/vitrines.txt), sur leur socle.

Usage : python tools/make_fleches.py [APERÇU.png]   (après tools/make_maison_dx.py, avant tools/make_rooms.py)
"""
import os
import re
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISASM = os.path.join(ROOT, 'oracles-disasm')
SOURCE, DECOR = 0x2b, 0x69
WAY = 'GDDGGGDD'
BRICKS = list(range(0x00, 0x08))        # (des rideaux de ce décor : la salle ne s'en sert pas)
CASES = {0x09: ('gantelet', 0), 0x0a: ('lame', 7), 0x0b: ('socle', 2)}   # (brique : dessin, palette ; la $08 fait parler Link)
WALL, BLUE = 3, 7


def read_art(name):
    text = open(os.path.join(ROOT, 'art', name), encoding='utf-8').read()
    art = {}
    for part in text.split('\n= ')[1:]:
        name, *rows = [row for row in part.split('\n') if row and row[0] != '#']
        art[name] = [[int(c) for c in row] for row in rows]
    return art


def way_in_code():
    """Le chemin que suit le jeu, lu dans balladeObjects.s ; le dernier (au fond, à 8 m) : du côté de l'épée."""
    code = open(os.path.join(DISASM, 'code', 'ages', 'balladeObjects.s'), encoding='utf-8').read()
    bits = re.search(r'\.define FOSSE_WAY %([01]{8})', code).group(1)[::-1]
    sword = re.search(r'salle 5:d7\n(?:\t.*\n)*\tobj_Interaction INTERAC_BALLADE_OBJECT \$35 \$\w\w \$(\w\w)',
                      open(os.path.join(ROOT, 'story', 'salles', 'objets.txt'), encoding='utf-8').read()).group(1)
    return ''.join('GD'[int(b)] for b in bits[:7]) + 'GD'[int(sword, 16) >= 0x78]


def frieze(art, wall):
    """La frise, 128 x 16 (wall : la brique du mur, pour ses bords)."""
    rows = [[0] * 128 for _ in range(16)]
    for x in range(112):
        for y in (0, 1, 2):
            rows[y][x] = wall[y][x % 16]
        rows[14][x], rows[15][x] = 2, 3
    for k, side in enumerate(WAY):
        left = k // 2 * 28 + (1 if k % 2 == 0 else 14)
        for y, row in enumerate(art['fleche']):
            for x, c in enumerate(row if side == 'G' else row[::-1]):
                rows[4 + y][left + x] = c
        if k % 2:
            for y in range(3, 14):      # un trait entre deux paires
                rows[y][k // 2 * 28 + 27] = 1
    for y in range(16):
        rows[y][112:] = art['epee'][y]
    return rows


def main():
    assert way_in_code() == WAY, 'le mur montre %s, le jeu suit %s' % (WAY, way_in_code())
    layout = os.path.join(DISASM, 'tileset_layouts_expanded', 'ages', 'tileset%s%02x.bin')
    picture = os.path.join(DISASM, 'gfx', 'ages', 'gfx_tileset%02x.png')
    source = Image.open(picture % SOURCE)
    colours, gfx = source.getpalette(), source.convert('L')
    maps = bytearray(open(layout % ('Mappings', SOURCE), 'rb').read())
    cols = bytearray(open(layout % ('Collisions', SOURCE), 'rb').read())
    text = open(os.path.join(ROOT, 'story', 'salles', 'lagune_interieurs.txt'), encoding='utf-8').read()
    rooms = [re.search(r'^salle %s decor %02x\n((?:(?:[0-9a-f]{2} ?)+\n)+)' % (n, DECOR), text, re.M).group(1) for n in ('3:2e', '3:24')]
    room, club = [[[int(b, 16) for b in row.split()] for row in r.strip().split('\n')] for r in rooms]
    assert room[0][1:9] == BRICKS, 'la rangée du haut'
    assert set(CASES) <= {b for row in club for b in row}, 'les vitrines'
    keep = {maps[b * 8 + q] ^ 0x80 for row in room + club for b in row if b not in BRICKS and b not in CASES for q in range(4)}
    free = [n for n in range(0x80, 256) if n not in keep]

    def pixel(n, x, y):
        return (255 - gfx.getpixel((n % 16 * 8 + x, n // 16 * 8 + y))) // 85
    wall = [[pixel(maps[0xb0 * 8 + y // 8 * 2 + x // 8] ^ 0x80, x % 8, y % 8) for x in range(16)] for y in range(16)]
    rows, placed = frieze(read_art('fleches.txt'), wall), {}
    bricks = [(brick, [row[k * 16:k * 16 + 16] for row in rows], BLUE if k == 7 else WALL) for k, brick in enumerate(BRICKS)]
    bricks += [(brick, read_art('vitrines.txt')[name], palette) for brick, (name, palette) in CASES.items()]
    for brick, picture_rows, palette in bricks:
        entry, attributes = [], []
        for ty, tx in ((0, 0), (0, 8), (8, 0), (8, 8)):
            tile = tuple(tuple(picture_rows[ty + y][tx + x] for x in range(8)) for y in range(8))
            if tile not in placed:
                n = placed[tile] = free.pop(0)
                for y in range(8):
                    for x in range(8):
                        gfx.putpixel((n % 16 * 8 + x, n // 16 * 8 + y), 255 - 85 * tile[y][x])
            entry.append(placed[tile] ^ 0x80)
            attributes.append(0x08 | palette)
        maps[brick * 8:brick * 8 + 8] = bytes(entry + attributes)
        cols[brick] = 0x0f
    out = gfx.convert('P')
    out.putpalette(colours)
    out.putdata([(255 - v) // 85 for v in gfx.getdata()])
    out.save(picture % DECOR)
    open(layout % ('Mappings', DECOR), 'wb').write(maps)
    open(layout % ('Collisions', DECOR), 'wb').write(cols)
    if len(sys.argv) > 1:
        view = Image.new('L', (128, 16))
        view.putdata([255 - 85 * c for row in rows for c in row])
        view.resize((1024, 128), 0).save(sys.argv[1])
    print('les flèches et les vitrines de Bulle : %d tuiles (décor $%02x)' % (len(placed), DECOR))


if __name__ == '__main__':
    main()
