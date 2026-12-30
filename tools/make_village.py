"""L'île de la Brume sans tuiles abîmées quand l'écran défile.

La console ne garde qu'une planche de tuiles à la fois : entre deux écrans de décors différents (le village, la
plage, le cap du Phare), le nouvel écran défilait avec les tuiles de l'ancien. Ici, les écrans de l'île
partagent une seule planche : celle du village, avec les tuiles des autres décors aux places que le village
n'utilise pas ; les briques de ces décors suivent leurs tuiles. Pareil pour le Songe.

Lit les décors déjà faits (il passe après tous les outils qui les dessinent) et écrit :
- gfx_tileset65.png, tilesetMappings65.bin, tilesetCollisions65.bin : la planche commune, et la plage (le
  décor $18, pour cette île seulement : les autres salles du $18 gardent le leur) ;
- gfx_tileset66.png... : la même chose dans le Songe (d'après le $7e) ;
- tilesetMappings6c_ile.bin, 68_ile, 6d_ile : le cap, la plage du forain, le cap du Songe.
data/ages/expandedTilesets.s s'en sert. Lancé par build.sh. Usage : python tools/make_village.py
"""
import os
import re
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_atteint import plans  # noqa: E402

DISASM = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'oracles-disasm')

# la planche commune, le village (elle en part), puis (décor de la salle, d'où viennent ses briques, fichier écrit)
SHEETS = [(0x65, 0x10, [(0x65, 0x18, '65'), (0x6c, 0x6c, '6c_ile'), (0x68, 0x68, '68_ile')]),
          (0x66, 0x7d, [(0x66, 0x7e, '66'), (0x6d, 0x6d, '6d_ile')])]
# Les tuiles que les animations (la mer, les fleurs) réécrivent sans cesse : les mêmes places partout
MOVING = set(range(0x04, 0x14)) | set(range(0xe8, 0xf0))
LAY = os.path.join(DISASM, 'tileset_layouts_expanded', 'ages', 'tileset%s%s.bin')
GFX = os.path.join(DISASM, 'gfx', 'ages', 'gfx_tileset%02x.png')


def changed_bricks():
    """Les briques qui apparaissent en jeu, dehors : ce qui reste quand on coupe, creuse, soulève, casse."""
    text = open(os.path.join(DISASM, 'data', 'ages', 'tile_properties', 'breakableTiles.s'), encoding='utf-8').read()
    left = {int(m, 16) for m in re.findall(r'm_BreakableTileData .*\$([0-9a-f]{2})\s*(?:;.*)?$', text, re.M)}
    assert len(left) > 5, 'breakableTiles.s : format inattendu'
    return left | {0xf0, 0xf1, 0xf2, 0xf3, 0xfa, 0xfc, 0xe6, 0xe7, 0xdc, 0xdd, 0xd7}


def tiles_of(image):
    im = image.convert('L')
    return [im.crop((n % 16 * 8, n // 16 * 8, n % 16 * 8 + 8, n // 16 * 8 + 8)).tobytes() for n in range(256)]


def bricks_of(rooms, decor):
    return {t for p in rooms.values() if p['tileset'] == decor for row in p['rows'] for t in row}


def check_passages(rooms):
    """Aucun passage entre deux écrans qui n'ont pas la même planche de tuiles."""
    text = open(os.path.join(DISASM, 'data', 'ages', 'expandedTilesets.s'), encoding='utf-8').read()
    sheets = re.findall(r'm_TilesetGfxPointer (gfx_\w+)', text)
    for (g, r), p in sorted(rooms.items()):
        for step, edge in ((1, [((n, 9), (n, 0)) for n in range(8)]), (16, [((7, n), (0, n)) for n in range(10)])):
            q = rooms.get((g, r + step))
            if not q or sheets[p['tileset']] == sheets[q['tileset']]:
                continue
            solid = [open(LAY % ('Collisions', '%02x' % t), 'rb').read() for t in (p['tileset'], q['tileset'])]
            for a, b in edge:
                bricks = p['rows'][a[0]][a[1]], q['rows'][b[0]][b[1]]
                if all(c[t] < 0x0f and t != 0xfc for c, t in zip(solid, bricks)):
                    sys.exit("%d:%02x et %d:%02x : deux planches de tuiles, l'écran s'abîmerait en défilant" % (
                        g, r, g, r + step))


def main():
    rooms, extra = plans(), changed_bricks()
    check_passages(rooms)
    for sheet, base, members in SHEETS:
        original = Image.open(GFX % base)
        gfx, maps = tiles_of(original), open(LAY % ('Mappings', '%02x' % base), 'rb').read()
        used = {maps[b * 8 + q] ^ 0x80 for b in bricks_of(rooms, base) | extra for q in range(4) if maps[b * 8 + 4 + q] & 8}
        named = {maps[b * 8 + q] ^ 0x80 for b in range(256) for q in range(4) if maps[b * 8 + 4 + q] & 8}
        free = [n for n in range(256) if n not in named | MOVING] + [n for n in range(256) if n in named - used - MOVING]
        where = {}
        for n in sorted(used - MOVING):
            where.setdefault(gfx[n], n)
        kept, out = len(where), list(gfx)
        for decor, source, name in members:
            look = tiles_of(Image.open(GFX % source))
            layout = bytearray(open(LAY % ('Mappings', '%02x' % source), 'rb').read())
            shown = bricks_of(rooms, decor)
            assert shown, 'aucune salle ne prend le décor %02x' % decor
            for b in sorted(shown | extra):
                for q in range(4):
                    n = layout[b * 8 + q] ^ 0x80
                    if not layout[b * 8 + 4 + q] & 8 or n in MOVING:
                        continue
                    if look[n] not in where:
                        assert free, 'la planche %02x est pleine' % sheet
                        where[look[n]] = free.pop(0)
                        out[where[look[n]]] = look[n]
                    layout[b * 8 + q] = where[look[n]] ^ 0x80
            open(LAY % ('Mappings', name), 'wb').write(layout)
            if name == '%02x' % decor:
                open(LAY % ('Collisions', name), 'wb').write(open(LAY % ('Collisions', '%02x' % source), 'rb').read())
        im = Image.new('L', original.size)
        for n, tile in enumerate(out):
            im.paste(Image.frombytes('L', (8, 8), tile), (n % 16 * 8, n // 16 * 8))
        same = im.convert('P')
        same.putpalette(original.convert('P').getpalette())
        same.putdata([{255: 0, 170: 1, 85: 2, 0: 3}[v] for v in im.tobytes()])
        path = GFX % sheet
        if not os.path.exists(path) or tiles_of(Image.open(path)) != out:
            same.save(path)
        print('île 1 : la planche %02x : %d tuiles du village, %d de plus, %d places libres' % (
            sheet, kept, len(where) - kept, len(free)))


if __name__ == '__main__':
    main()
