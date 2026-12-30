"""Le sol gelé du Palais Givré (art/neige.txt) : du verglas et de la neige, cinq briques du décor $38 où l'on glisse
(TILETYPE_ICE, data/ages/tile_properties/tileTypeMappings.s). Les salles : story/salles/palais.txt.

Leurs tuiles vont dans la fin de la planche, que ce décor n'utilise pas ; palette claire (5).

Usage : python tools/make_neige.py   (après tools/make_songe.py, qui remet le décor)
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISASM = os.path.join(ROOT, 'oracles-disasm')
DECOR, PALETTE = 0x38, 5
TILES = [n for n in range(0x64, 0x7f) if n != 0x6f]
LAYOUT = os.path.join(DISASM, 'tileset_layouts_expanded', 'ages', 'tileset%s%02x.bin')
PICTURE = os.path.join(DISASM, 'gfx', 'ages', 'gfx_tileset%02x.png' % DECOR)


def read_art():
    art = {}
    for part in open(os.path.join(ROOT, 'art', 'neige.txt'), encoding='utf-8').read().split('\n= ')[1:]:
        name, *rows = [row for row in part.split('\n') if row and row[0] != '#']
        assert len(rows) == 16 and all(len(row) == 16 for row in rows), name
        art[int(name, 16)] = rows
    return art


def main():
    art = read_art()
    maps = bytearray(open(LAYOUT % ('Mappings', DECOR), 'rb').read())
    solid = bytearray(open(LAYOUT % ('Collisions', DECOR), 'rb').read())
    for brick in set(range(256)) - set(art):
        used = {maps[brick * 8 + q] for q in range(4) if maps[brick * 8 + 4 + q] & 0x08}
        assert not used & set(TILES), 'la brique %02x se sert de ces tuiles' % brick
    gfx = Image.open(PICTURE)
    colours = gfx.getpalette()
    shade = {colours[i * 3]: i for i in range(4)}       # le gris d'une couleur -> son numéro
    placed = {}
    for brick, rows in art.items():
        for q in range(4):
            tile = tuple(row[q % 2 * 8:q % 2 * 8 + 8] for row in rows[q // 2 * 8:q // 2 * 8 + 8])
            if tile not in placed:
                placed[tile] = TILES[len(placed)]
                n = placed[tile] ^ 0x80
                for y, row in enumerate(tile):
                    for x, c in enumerate(row):
                        gfx.putpixel((n % 16 * 8 + x, n // 16 * 8 + y), shade[{'.': 255, '0': 255, '1': 170}[c]])
            maps[brick * 8 + q], maps[brick * 8 + 4 + q] = placed[tile], 0x08 | PALETTE
        solid[brick] = 0
    gfx.save(PICTURE)
    open(LAYOUT % ('Mappings', DECOR), 'wb').write(maps)
    open(LAYOUT % ('Collisions', DECOR), 'wb').write(solid)
    print('le verglas du Palais Givré : %d tuiles (décor $%02x)' % (len(placed), DECOR))


if __name__ == '__main__':
    main()
