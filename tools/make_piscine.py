"""La piscine de la plage aux palmiers (1:6c), son parasol et son transat, et les deux petits palmiers où pend le hamac
de Zelda (1:5c) : art/piscine.txt, dans les décors de l'île de Marine ($74, et $75 pour son Songe).

- les briques (PISCINE, tools/make_maison_ile.py) : des numéros sans rien de spécial (pas des portes, ni des falaises) ;
- l'eau du bassin est une vraie eau (data/ages/tile_properties/tileTypeMappings.s) : $fa partout, $fe sous l'échelle ;
  ses tuiles sont celles de l'eau douce, que le jeu anime ;
- ses tuiles : aux places que l'île n'utilise pas, dans $80-$ff (les images des objets ne vont jamais dessus) ;
- ses couleurs : la palette 7 (le bassin : le blanc, deux bleus clairs, le bleu nuit) et la 3 (le parasol : le sable, le
  rouge, le blanc, le noir), dont l'île ne se servait pas ou presque (trois tuiles du grand palmier passent sur la 2) :
  paletteDataPiscine, paletteDataParasol (data/ages/paletteData.s).

Le côté droit, le bas et les côtés du bassin sont des murs : on y entre et on en sort par la margelle du haut. L'outil
donne les rangées des salles (story/salles/ile_marine.txt) et les vérifie.

Usage : python tools/make_piscine.py [APERÇU.png]   (après tools/make_terrain_plage.py, avant tools/make_rooms.py)
"""
import os
import re
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_maison_ile import COURT, DISASM, ILE, PISCINE, ROOT, SONGE_ILE  # noqa: E402
from make_terrain_plage import MOVING, read_rooms  # noqa: E402

SAND, SHORE, SEA, WATER, LADDER = 0xbf, 0x21, 0xfc, 0xfa, 0xfe
WALL = 0x0f
# Les lettres de chaque palette du décor, dans l'ordre des couleurs ; la première qui va est prise
PALETTES = {4: 'sdpk', 5: 'sdwk', 3: 'sRwk', 2: 'sgbk', 7: 'watn', 6: 'wBDk'}
OURS = (3, 7)                                   # celles qu'on donne à la piscine
WATER_TILE = 0x88                               # l'eau douce, animée (data/ages/animationGfxHeaders.s)
# Ce qu'on pose : salle, dessin, colonne, rangée, retourné ; et les cases où l'on ne passe pas
POOL = (2, 4, 8, 7)                             # ses quatre bords : colonnes, rangées
PIECES = [('6c', 'coin', 2, 4, False), ('6c', 'coin', 8, 4, True), ('6c', 'coinbas', 2, 7, False), ('6c', 'coinbas', 8, 7, True)]
PIECES += [('6c', 'haut', c, 4, False) for c in (3, 4, 5, 7)] + [('6c', 'echelle', 6, 4, False), ('6c', 'barreaux', 6, 5, False)]
PIECES += [('6c', 'cote', c, r, c == 8) for c in (2, 8) for r in (5, 6)] + [('6c', 'bas', c, 7, False) for c in range(3, 8)]
PIECES += [('6c', 'parasol', 5, 1, False), ('5c', 'palmier', 2, 1, False), ('5c', 'palmier', 5, 1, False)]
FLOOR = {'coin', 'haut', 'echelle'}             # on marche dessus
# Le sol, sous les dessins (les numéros : les briques de la plage)
GROUND = {'5c': ['fc ' * 10, '21 ' * 8 + '22 fc'] + ['bf ' * 8 + '27 fc'] * 6,
          '6c': ['bf ' * 8 + '27 fc'] * 5 + ['fc ' * 10] * 3}


def read_art():
    text = open(os.path.join(ROOT, 'art', 'piscine.txt'), encoding='utf-8').read()
    art = {}
    for part in text.split('\n= ')[1:]:
        name, *rows = [l for l in part.split('\n') if l and l[0] != '#']
        assert len(rows) % 8 == 0 and len({len(r) for r in rows}) == 1 and len(rows[0]) % 16 == 0, name
        assert re.fullmatch('[.kwsdRgbatnBD]+', ''.join(rows)), name
        art[name] = rows
    return art


def main():
    lay = os.path.join(DISASM, 'tileset_layouts_expanded', 'ages', 'tileset%s%02x.bin')
    picture = os.path.join(DISASM, 'gfx', 'ages', 'gfx_tileset%02x.png')
    source = Image.open(picture % ILE)
    gfx = source.convert('L')
    maps = bytearray(open(lay % ('Mappings', ILE), 'rb').read())
    cols = bytearray(open(lay % ('Collisions', ILE), 'rb').read())
    rooms = {name: [[int(b, 16) for b in row.split()] for row in rows] for name, rows in read_rooms().items()}
    from make_village import changed_bricks
    used = ({b for rows in rooms.values() for row in rows for b in row} | changed_bricks()) - set(PISCINE) - {WATER, LADDER}
    # Trois tuiles du grand palmier : la palette 2, sa voisine (le vert, le brun) ; la 3 est au parasol
    for b in (0x80, 0x81):
        for q in range(4):
            if maps[b * 8 + 4 + q] & 7 == 3:
                maps[b * 8 + 4 + q] -= 1
    taken = {maps[b * 8 + 4 + q] & 7 for b in used for q in range(4)}
    assert not taken & set(OURS), 'une palette de la piscine est prise : %s' % sorted(taken)
    keep = {maps[b * 8 + q] ^ 0x80 for b in used for q in range(4) if maps[b * 8 + 4 + q] & 0x08}
    free = [n for n in range(0x80, 0x100) if n not in keep | MOVING]
    room_for = len(free)

    def ground(room, x, y):
        """La lettre du sol à cet endroit, et la tuile entière (numéro, drapeaux)."""
        b = int(GROUND[room][y // 16].split()[x // 16], 16)
        q = y % 16 // 8 * 2 + x % 16 // 8
        n, flags = maps[b * 8 + q], maps[b * 8 + 4 + q]
        tx, ty = x % 8 ^ (7 if flags & 0x20 else 0), y % 8 ^ (7 if flags & 0x40 else 0)
        n8 = n ^ 0x80
        v = (255 - gfx.getpixel((n8 % 16 * 8 + tx, n8 // 16 * 8 + ty))) // 85
        return PALETTES[flags & 7][v], (n, flags)

    # Tous les dessins, pixel par pixel : {salle: {(x, y): lettre}}
    art, paint, blocks = read_art(), {'5c': {}, '6c': {}}, {'5c': {}, '6c': {}}
    for room, name, c0, r0, mirror in PIECES:
        for y, row in enumerate(art[name]):
            for x, v in enumerate(row[::-1] if mirror else row):
                if v != '.':
                    paint[room][c0 * 16 + x, r0 * 16 + y] = v
                blocks[room][c0 + x // 16, r0 + y // 16] = 0x10 if name == 'barreaux' else 0 if name in FLOOR else WALL

    placed, bricks, pool = {}, {}, list(PISCINE)

    def tile(cells, palette):
        """La tuile et ses drapeaux ; les reflets se partagent."""
        for flag in (0, 0x20, 0x40, 0x60):
            same = tuple(r[::-1] if flag & 0x20 else r for r in (cells[::-1] if flag & 0x40 else cells))
            if same in placed:
                return placed[same] ^ 0x80, 0x08 | flag | palette
        if not free:
            sys.exit('piscine : plus de tuile libre')
        n = placed[cells] = free.pop(0)
        for y in range(8):
            for x in range(8):
                gfx.putpixel((n % 16 * 8 + x, n // 16 * 8 + y), 255 - 85 * cells[y][x])
        return n ^ 0x80, 0x08 | palette

    out_rows = {name: [row[:] for row in rows] for name, rows in rooms.items()}
    for b in (WATER, LADDER):
        maps[b * 8:b * 8 + 8] = bytes([WATER_TILE] * 4 + [0x08 | 7] * 4)
        cols[b] = 0x10
    for room in ('6c', '5c'):
        for (c, r), solid in sorted(blocks[room].items(), key=lambda k: (k[0][1], k[0][0])):
            quad = []
            for q in range(4):
                x0, y0 = c * 16 + q % 2 * 8, r * 16 + q // 2 * 8
                inside = [(x, y) for y in range(y0, y0 + 8) for x in range(x0, x0 + 8)]
                if not any(p in paint[room] for p in inside):
                    quad.append((WATER_TILE, 0x08 | 7) if solid == 0x10 else ground(room, x0, y0)[1])
                    continue
                letters = [paint[room].get(p) or ground(room, *p)[0] for p in inside]
                mine = {paint[room][p] for p in inside if p in paint[room]}
                for palette, order in PALETTES.items():
                    # (le sable foncé et les points du rivage : au plus proche, quand la palette ne les a pas)
                    near = {'d': 's', 'p': 'k'} if 's' in order else {}
                    look = [v if v in order else near.get(v, v) for v in letters]
                    if mine <= set(order) and set(look) <= set(order):
                        break
                else:
                    sys.exit('piscine : %s, tuile %d,%d : pas de palette pour %s' % (room, x0, y0, ''.join(sorted(set(letters)))))
                index = [order.index(v) for v in look]
                quad.append(tile(tuple(tuple(index[i:i + 8]) for i in range(0, 64, 8)), palette))
            look = bytes([t for t, _ in quad] + [f for _, f in quad]), solid
            if solid == 0x10:
                b = bricks[look] = LADDER
                maps[b * 8:b * 8 + 8] = look[0]
            elif all(quad[q] == ground(room, c * 16 + q % 2 * 8, r * 16 + q // 2 * 8)[1] for q in range(4)):
                continue                                        # rien de dessiné : ce que dit le plan
            elif look in bricks:
                b = bricks[look]
            else:
                b = bricks[look] = pool.pop(0)
                maps[b * 8:b * 8 + 8] = look[0]
                cols[b] = solid
            out_rows[room][r][c] = b
    for r in range(POOL[1] + 1, POOL[3]):
        for c in range(POOL[0] + 1, POOL[2]):
            if out_rows['6c'][r][c] != LADDER:
                out_rows['6c'][r][c] = WATER

    text = {name: '\n'.join(' '.join('%02x' % b for b in row) for row in rows) for name, rows in out_rows.items()}
    print('piscine : %d briques, %d tuiles sur %d (décors $%02x, $%02x)' % (len(bricks), len(placed), room_for, ILE, SONGE_ILE))
    if len(sys.argv) > 1:
        preview(sys.argv[1], gfx, maps, out_rows)
        print('5c\n' + text['5c'] + '\n6c\n' + text['6c'])
        return
    for name in ('5c', '6c'):
        if out_rows[name] != rooms[name]:
            sys.exit('piscine : la salle %s (story/salles/ile_marine.txt) doit être\n%s' % (name, text[name]))
    out = gfx.convert('P')
    out.putpalette(source.getpalette())
    out.putdata([(255 - v) // 85 for v in gfx.tobytes()])
    for decor in (ILE, SONGE_ILE):
        out.save(picture % decor)
        open(lay % ('Mappings', decor), 'wb').write(maps)
        open(lay % ('Collisions', decor), 'wb').write(cols)


def preview(path, gfx, maps, rooms):
    """Les deux salles, le Réel puis le Songe."""
    text = open(os.path.join(DISASM, 'data', 'ages', 'paletteData.s'), encoding='utf-8').read()

    def colours(name, first=0, count=1):
        rgb = re.findall(r'm_RGB16 \$(\w\w) \$(\w\w) \$(\w\w)', text.split('\n' + name + ':')[1])[:4 * (first + count)]
        flat = [tuple(int(v, 16) * 255 // 31 for v in c) for c in rgb]
        return [flat[i * 4:i * 4 + 4] for i in range(first, first + count)]

    im = Image.new('RGB', (320, 256))
    for k, (beach, court, pool, shade) in enumerate((('paletteData4c40', 'paletteDataIle', 'paletteDataPiscine', 'paletteDataParasol'),
                                                     ('paletteDataSongePlage', 'paletteDataSongeIle', 'paletteDataSongePiscine', 'paletteDataSongeParasol'))):
        pal = colours('paletteData48e0', 0, 2) + colours(beach, 0, 6)
        pal[5], pal[7], pal[3] = colours(court)[0], colours(pool)[0], colours(shade)[0]
        for j, name in enumerate(('5c', '6c')):
            for y in range(128):
                for x in range(160):
                    b, q = rooms[name][y // 16][x // 16], y % 16 // 8 * 2 + x % 16 // 8
                    n, flags = maps[b * 8 + q] ^ 0x80, maps[b * 8 + 4 + q]
                    tx, ty = x % 8 ^ (7 if flags & 0x20 else 0), y % 8 ^ (7 if flags & 0x40 else 0)
                    v = (255 - gfx.getpixel((n % 16 * 8 + tx, n // 16 * 8 + ty))) // 85
                    im.putpixel((k * 160 + x, j * 128 + y), pal[flags & 7][v])
    im.resize((1280, 1024), 0).save(path)


if __name__ == '__main__':
    main()
