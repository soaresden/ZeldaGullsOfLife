"""La maison de l'île de Marine, dedans (3:2a, 3:2b) : le décor $79, une copie du décor des maisons ($2b, meubles
de tools/make_maison_dx.py compris) avec la chambre de Marine en plus.

- art/chambre_marine.txt : ses meubles, des briques de 16 x 16 dans la palette 6 ;
- les murs, la commode, le tabouret, la sortie : les mêmes dessins que ceux du décor, dans la palette rose des murs (5).

Une brique ou une tuile n'est prise que si aucune des deux salles ne s'en sert. Une tuile et son reflet n'en font
qu'une. Les palettes : PALH_BALLADE_CHAMBRE (data/ages/paletteHeaders.s).

Usage : python tools/make_chambre.py [APERÇU.png]   (après tools/make_maison_dx.py, avant tools/make_rooms.py)
"""
import os
import re
import sys

from PIL import Image

from make_maison_dx import DISASM, FURNITURE, CABINET, ROOT

SOURCE, DECOR = 0x2b, 0x79
ROOMS = ('3:2a', '3:2b')
WALLS, PINK = 5, 6
# le nom dans art/chambre_marine.txt -> (la brique, on marche dessus)
ART = {
    'lit (haut)': (0xce, False), 'lit (bas)': (0xcf, False), 'tapis': (0xd2, True), 'peluche': (0xd3, False),
    'fenêtre': (0xd6, False), 'fanions': (0xd7, False), 'table (gauche)': (0xe2, False), 'table (droite)': (0xe3, False),
}
# la brique du décor -> la même, en rose
COPIES = {0xb0: 0x91, 0xb3: 0x97, 0xb8: 0x99, 0xb9: 0x9a, 0xb1: 0x9b, 0xba: 0x9d, 0xbb: 0x9e, 0xb2: 0x8c, 0xe0: 0x9f,
          0xe1: 0xa1, 0xc4: 0xe4, 0xc7: 0xe5, 0xc9: 0xe6}


def read_rooms():
    """Les briques des deux salles (story/salles/ile_marine.txt)"""
    text = open(os.path.join(ROOT, 'story', 'salles', 'ile_marine.txt'), encoding='utf-8').read()
    rooms = {}
    for name in ROOMS:
        body = re.search(r'^salle %s decor %02x\n((?:(?:[0-9a-f]{2} ?)+\n)+)' % (name, DECOR), text, re.M).group(1)
        rooms[name] = [[int(b, 16) for b in row.split()] for row in body.strip().split('\n')]
    return rooms


def read_art():
    text = open(os.path.join(ROOT, 'art', 'chambre_marine.txt'), encoding='utf-8').read()
    art = {}
    for part in text.split('\n= ')[1:]:
        name, *rows = [l for l in part.split('\n') if l and l[0] != '#']
        assert len(rows) == 16 and all(re.fullmatch('[0-3]{16}', r) for r in rows), name
        art[name] = [[int(c) for c in r] for r in rows]
    assert set(art) == set(ART), set(art) ^ set(ART)
    return art


def main():
    layout = os.path.join(DISASM, 'tileset_layouts_expanded', 'ages', 'tileset%s%02x.bin')
    picture = os.path.join(DISASM, 'gfx', 'ages', 'gfx_tileset%02x.png')
    source = Image.open(picture % SOURCE)
    colours = source.getpalette()
    gfx = source.convert('L')
    maps = bytearray(open(layout % ('Mappings', SOURCE), 'rb').read())
    cols = bytearray(open(layout % ('Collisions', SOURCE), 'rb').read())
    rooms = read_rooms()
    used = {b for room in rooms.values() for row in room for b in row}
    ours = {b for b, _ in ART.values()} | set(COPIES.values())
    house = {b for b, *_ in FURNITURE.values()} | set(CABINET)
    assert not ours & house and ours <= used, 'briques : %s' % sorted(map(hex, ours & house | ours - used))
    keep = {maps[b * 8 + q] ^ 0x80 for b in used - ours for q in range(4) if maps[b * 8 + 4 + q] & 0x08}
    keep |= {maps[b * 8 + q] ^ 0x80 for b in COPIES for q in range(4) if maps[b * 8 + 4 + q] & 0x08}
    # (d'abord les tuiles $80-$ff : les images des objets ne vont jamais dessus)
    free = [n for n in range(0x80, 256) if n not in keep]
    placed = {}
    for name, cells in read_art().items():
        brick, walk = ART[name]
        entry, attributes = [], []
        for ty, tx in ((0, 0), (0, 8), (8, 0), (8, 8)):
            tile = tuple(tuple(cells[ty + y][tx + x] for x in range(8)) for y in range(8))
            mirror = tuple(row[::-1] for row in tile)
            if tile not in placed and mirror not in placed:
                n = placed[tile] = free.pop(0)
                for y in range(8):
                    for x in range(8):
                        gfx.putpixel((n % 16 * 8 + x, n // 16 * 8 + y), 255 - 85 * tile[y][x])
            entry.append((placed[tile] if tile in placed else placed[mirror]) ^ 0x80)
            attributes.append(0x08 | PINK | (0 if tile in placed else 0x20))
        maps[brick * 8:brick * 8 + 8] = bytes(entry + attributes)
        cols[brick] = 0x00 if walk else 0x0f
    for brick, copy in COPIES.items():
        maps[copy * 8:copy * 8 + 4] = maps[brick * 8:brick * 8 + 4]
        for q in range(4):
            a = maps[brick * 8 + 4 + q]
            # (l'ombre de la sortie, palette 4 : le plancher)
            maps[copy * 8 + 4 + q] = a if a & 0x07 == 4 else a & 0xf8 | WALLS
        cols[copy] = cols[brick]
    out = gfx.convert('P')
    out.putpalette(colours)
    out.putdata([(255 - v) // 85 for v in gfx.getdata()])
    out.save(picture % DECOR)
    open(layout % ('Mappings', DECOR), 'wb').write(maps)
    open(layout % ('Collisions', DECOR), 'wb').write(cols)
    print('maison de l\'île, dedans : %d briques, %d tuiles (décor $%02x)' % (len(ours), len(placed), DECOR))


if __name__ == '__main__':
    main()
