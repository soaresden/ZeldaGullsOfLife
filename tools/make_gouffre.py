"""Les gouffres de la Tour Sans-Nuit (décor 39) : un bord de pierre, puis le noir, où brillent quelques éclats. Sans le
bord, au 4F (dans le noir), on les prenait pour du sol.

Briques (toutes des trous) : f3 un trou d'une case, f4 le fond, f5 sous le bord du haut, f6 contre le bord de gauche, f7
contre le bord de droite.

Usage : python tools/make_gouffre.py   (après tools/make_songe.py, avant tools/make_rooms.py)
"""

from PIL import Image

from make_phare import LEVEL, path

DECOR, HOLE = 0x39, 0x10
RIM, DEEP = 4, 3            # palettes du décor : le sol ; le fond
# Des briques d'Ages qu'aucune salle de ce décor n'utilise : leurs tuiles sont libres
UNUSED = [0x59, 0x5a, 0x5b, 0x5c, *range(0x80, 0x88), *range(0xc3, 0xcf), 0x3c, 0x3d]
# (0 clair, 1 moyen, 2 sombre, 3 noir)
TILES = {
    'haut1': (RIM, '01101001 11011101 12122121 21221222 22322232 23233233 33233323 33333333'),
    'haut2': (RIM, '10110110 11011011 21121122 22122122 32232223 23323323 33323333 33333333'),
    'coin': (RIM, '01101001 11011101 01122121 12122222 11232232 12323323 12333323 11233333'),
    'cote': (RIM, '12333333 11233333 01233333 11223333 12333333 01233333 11233333 12233333'),
    'fond': (DEEP, '33333333 33233333 33333333 33333333 33333323 33333333 32333333 33333333'),
    'fond2': (DEEP, '33333333 33333333 33333233 33333333 33333333 33323333 33333333 33333333'),
}
X, Y = 0x20, 0x40           # miroirs
BRICKS = {
    0xf3: (('coin', 0), ('coin', X), ('cote', 0), ('cote', X)),
    0xf4: (('fond', 0), ('fond2', 0), ('fond2', X), ('fond', X)),
    0xf5: (('haut1', 0), ('haut2', 0), ('fond2', 0), ('fond', X)),
    0xf6: (('cote', 0), ('fond2', 0), ('cote', Y), ('fond', X)),
    0xf7: (('fond', 0), ('cote', X), ('fond2', X), ('cote', X | Y)),
}


def main():
    original = Image.open(path('gfx', DECOR))
    palette, im = original.getpalette(), original.convert('L')
    maps = bytearray(open(path('map', DECOR), 'rb').read())
    cols = bytearray(open(path('col', DECOR), 'rb').read())
    keep = {maps[b * 8 + q] for b in range(256) if b not in UNUSED and b not in BRICKS for q in range(4)}
    free = sorted({maps[b * 8 + q] for b in UNUSED for q in range(4)} - keep)
    number = {}
    for name, (_, rows) in TILES.items():
        n = number[name] = free.pop(0)
        for y, row in enumerate(rows.split()):
            for x, c in enumerate(row):
                im.putpixel((((n ^ 0x80) % 16) * 8 + x, ((n ^ 0x80) // 16) * 8 + y), LEVEL[int(c)])
    for b, four in BRICKS.items():
        maps[b * 8:b * 8 + 8] = bytes([number[name] for name, _ in four] + [0x08 | TILES[name][0] | flip for name, flip in four])
        cols[b] = HOLE
    index = {palette[3 * i]: i for i in range(4)}
    out = Image.new('P', im.size)
    out.putpalette(palette)
    out.putdata([index[v] for v in im.getdata()])
    out.save(path('gfx', DECOR))
    open(path('map', DECOR), 'wb').write(maps)
    open(path('col', DECOR), 'wb').write(cols)
    print('les gouffres de la Tour : %d tuiles dessinées (%d libres encore)' % (len(number), len(free)))


if __name__ == '__main__':
    main()
