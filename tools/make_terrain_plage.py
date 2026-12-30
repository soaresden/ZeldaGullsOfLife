"""Le terrain de volley de la plage de Marine (1:5c), vu d'en haut : des lignes blanches sur le sable, un filet au
milieu, deux poteaux (art/terrain_plage.txt). La partie, elle, a son écran à elle : 3:2c, tools/make_terrain_volley.py.

L'île (1:5b, 5c, 6b, 6c) a son décor : le $74, une copie de la plage ($18, maison de tools/make_maison_ile.py
comprise) avec le terrain en plus, et le $75 pour son Songe (copie du $7e). Les quatre écrans ont donc la même
planche de tuiles et les mêmes couleurs : rien ne bouge quand l'écran défile de l'un à l'autre.

- les briques du terrain (COURT) : celles de l'écran de la partie, dont l'île ne se sert pas ;
- ses tuiles : aux places que l'île n'utilise pas, dans $80-$ff (les images des objets ne vont jamais dessus) ;
- ses couleurs : la palette 5, dont l'île ne se sert pas : les deux sables, le blanc, le noir (PALH_BALLADE_ILE et
  PALH_SONGE_ILE, data/ages/paletteHeaders.s).

On marche sur les lignes, pas à travers le filet ; derrière lui, le filet cache les pieds de Link. L'outil donne les rangées de la salle (story/salles/ile_marine.txt)
et les vérifie.

Usage : python tools/make_terrain_plage.py [APERÇU.png]   (après tools/make_songe.py, avant tools/make_rooms.py)
"""
import os
import re
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_maison_ile import COURT, DECOR, DISASM, ILE, PISCINE, ROOT, SONGE, SONGE_ILE  # noqa: E402

ROOMS, BEACH = ('5b', '5c', '6b', '6c'), '5c'
SAND, PALETTE = 0xbf, 5
WHITE = 2
# Le terrain, en pixels dans la salle : les lignes (2 de large), le filet d'un poteau à l'autre
LEFT, TOP, RIGHT, BOTTOM = 34, 48, 109, 123
NET, POST = (40, 72, 104), 8        # où le filet commence (x, y), où il finit ; la largeur d'un poteau
FRONT = range(72, 88)               # ce qui passe devant Link, derrière le filet (attribut $80)
SOLID = 5                           # la rangée où l'on ne passe pas : le bas du filet
BRICKS = (2, 3, 7, 8)               # les briques peintes : colonnes 2 à 6, rangées 3 à 7
# Ce que l'animation de la mer réécrit sans cesse (data/ages/animationGfxHeaders.s)
MOVING = set(range(0x04, 0x14)) | set(range(0xe8, 0xf0))


def read_art():
    text = open(os.path.join(ROOT, 'art', 'terrain_plage.txt'), encoding='utf-8').read()
    art = {}
    for part in text.split('\n= ')[1:]:
        name, *rows = [l for l in part.split('\n') if l and l[0] != '#']
        assert len(rows) == 24 and all(re.fullmatch('[.0-3]{8}', r) for r in rows), name
        art[name] = rows
    return art


def read_rooms():
    """Les briques des quatre écrans (story/salles/ile_marine.txt)."""
    text = open(os.path.join(ROOT, 'story', 'salles', 'ile_marine.txt'), encoding='utf-8').read()
    return {name: re.search(r'^salle %s decor %02x\n((?:(?:[0-9a-f]{2} ?)+\n){8})' % (name, ILE), text, re.M)
            .group(1).strip().split('\n') for name in ROOMS}


def paint(sand):
    """Le terrain par-dessus le sable : {(x, y): couleur}."""
    px = {}
    for x in range(LEFT, RIGHT + 1):
        for y in range(TOP, BOTTOM + 1):
            if x < LEFT + 2 or x > RIGHT - 2 or y < TOP + 2 or y > BOTTOM - 2:
                px[x, y] = WHITE
    art = read_art()
    assert '.' not in ''.join(row for part in art.values() for row in part[:len(FRONT)]), 'du sable devant Link'
    x0, y0, x1 = NET
    for y in range(24):
        for x in range(x0, x1):
            px[x, y0 + y] = art['filet'][y][(x - x0) % 8]
        for x in range(POST):
            px[x0 - POST + x, y0 + y] = px[x1 + POST - 1 - x, y0 + y] = art['poteau'][y][x]
    return {(x, y): sand[y % 16][x % 16] if c == '.' else int(c) for (x, y), c in px.items()}


def main():
    lay = os.path.join(DISASM, 'tileset_layouts_expanded', 'ages', 'tileset%s%02x.bin')
    picture = os.path.join(DISASM, 'gfx', 'ages', 'gfx_tileset%02x.png')
    source = Image.open(picture % DECOR)
    gfx = source.convert('L')
    maps = bytearray(open(lay % ('Mappings', DECOR), 'rb').read())
    cols = bytearray(open(lay % ('Collisions', DECOR), 'rb').read())
    for path, same in ((picture, None), (lay, 'Mappings'), (lay, 'Collisions')):
        a, b = [open(path % ((same, d) if same else d), 'rb').read() for d in (DECOR, SONGE)]
        assert a == b, 'le décor %02x n\'est plus la copie du %02x (tools/make_songe.py)' % (SONGE, DECOR)

    def pixel(brick, x, y):
        q = y // 8 * 2 + x // 8
        n, flags = maps[brick * 8 + q] ^ 0x80, maps[brick * 8 + 4 + q]
        x, y = x % 8 ^ (7 if flags & 0x20 else 0), y % 8 ^ (7 if flags & 0x40 else 0)
        return (255 - gfx.getpixel((n % 16 * 8 + x, n // 16 * 8 + y))) // 85

    sand = [[pixel(SAND, x, y) for x in range(16)] for y in range(16)]
    assert {c for row in sand for c in row} == {0, 1}, 'le sable a d\'autres couleurs que les deux siennes'
    px = paint(sand)
    rooms = read_rooms()
    used = {int(b, 16) for rows in rooms.values() for row in rows for b in row.split()} - set(COURT) - set(PISCINE)
    # (ce qui reste quand la plante est coupée, quand on creuse, le sable mouillé... : comme tools/make_village.py)
    from make_village import changed_bricks
    keep = {maps[b * 8 + q] ^ 0x80 for b in used | changed_bricks() for q in range(4) if maps[b * 8 + 4 + q] & 0x08}
    assert not {maps[b * 8 + 4 + q] & 7 for b in used for q in range(4)} & {PALETTE}, 'la palette du terrain est prise'
    free = [n for n in range(0x80, 0x100) if n not in keep | MOVING]

    placed, bricks, pool = {}, {}, list(COURT)

    def tile(cells, front):
        """La tuile et ses drapeaux ; les reflets se partagent."""
        for flag, same in ((front, cells), (front | 0x20, tuple(r[::-1] for r in cells))):
            if same in placed:
                return placed[same] ^ 0x80, 0x08 | flag | PALETTE
        n = placed[cells] = free.pop(0)
        for y in range(8):
            for x in range(8):
                gfx.putpixel((n % 16 * 8 + x, n // 16 * 8 + y), 255 - 85 * cells[y][x])
        return n ^ 0x80, 0x08 | front | PALETTE

    rows = [row.split() for row in rooms[BEACH]]
    for r in range(BRICKS[1], BRICKS[2] + 1):
        for c in range(BRICKS[0], BRICKS[0] + 5):
            quad = []
            for q in range(4):
                x0, y0 = c * 16 + q % 2 * 8, r * 16 + q // 2 * 8
                cells = tuple(tuple(px.get((x, y), sand[y % 16][x % 16]) for x in range(x0, x0 + 8))
                              for y in range(y0, y0 + 8))
                # (devant Link : seulement les tuiles du filet et des poteaux, pas les lignes)
                front = 0x80 if y0 in FRONT and NET[0] - POST <= x0 < NET[2] + POST else 0
                quad.append((cells, front))
            if not any((x, y) in px for x in range(c * 16, c * 16 + 16) for y in range(r * 16, r * 16 + 16)):
                rows[r][c] = '%02x' % SAND
                continue
            quad = [tile(*part) for part in quad]
            solid = 0x0f if r == SOLID else 0x00
            look = bytes([t for t, _ in quad] + [f for _, f in quad]), solid
            if look not in bricks:
                b = bricks[look] = pool.pop(0)
                maps[b * 8:b * 8 + 8] = look[0]
                cols[b] = solid
            rows[r][c] = '%02x' % bricks[look]
    rows = [' '.join(row) for row in rows]

    if len(sys.argv) > 1:
        im = Image.new('RGB', (160, 128))
        colours = ((29, 16, 11), (24, 11, 7), (31, 31, 24), (0, 0, 0))
        for y in range(128):
            for x in range(160):
                im.putpixel((x, y), tuple(v * 255 // 31 for v in colours[px.get((x, y), sand[y % 16][x % 16])]))
        im.resize((640, 512), 0).save(sys.argv[1])
        print('\n'.join(rows))
        print(len(bricks), 'briques,', len(placed), 'tuiles,', len(free), 'libres')
        return
    if rooms[BEACH] != rows:
        sys.exit('terrain de la plage : la salle %s (story/salles/ile_marine.txt) doit être\n%s' % (BEACH, '\n'.join(rows)))
    out = gfx.convert('P')
    out.putpalette(source.getpalette())
    out.putdata([(255 - v) // 85 for v in gfx.getdata()])
    for decor in (ILE, SONGE_ILE):
        out.save(picture % decor)
        open(lay % ('Mappings', decor), 'wb').write(maps)
        open(lay % ('Collisions', decor), 'wb').write(cols)
    print('terrain de la plage : %d briques, %d tuiles (décors $%02x, $%02x)' % (len(bricks), len(placed), ILE, SONGE_ILE))


if __name__ == '__main__':
    main()
