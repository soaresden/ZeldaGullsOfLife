"""L'écran du volley contre Marine (3:2c), vu de côté comme Blobby Volley :
le ciel, la mer, le sable, un
palmier de chaque côté, un poteau au milieu. Le ballon, les chiffres du score : art/volley.txt ; le jeu :
code/ages/balladeFin.s.

L'écran est peint en entier (160 x 128), puis découpé en briques (celles de POOL, libres dans le décor
$18), que story/salles/ile_marine.txt pose. Ses couleurs : PALETTES (PALH_BALLADE_VOLLEY, paletteData.s,
dans cette salle seulement : code/ages/loadTilesetData.s) ; chaque tuile prend la palette qui a ses
couleurs.

Comme tools/make_maison_ile.py : les tuiles prennent les places que les briques des salles du décor
n'utilisent pas. Lancé juste après lui, et avant tools/make_songe.py. Relancer redonne la même chose.

Usage : python tools/make_terrain_volley.py [APERÇU.png]
"""
import math
import os
import re
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_maison_ile import DECOR, DISASM, ROOT, used_bricks  # noqa: E402

# S le ciel, W le blanc, B la mer, L ses vagues, s le sable, d le sable foncé, G g la palme claire et
# foncée, b le tronc, K le contour
RGB = {'S': (15, 24, 31), 'W': (31, 31, 31), 'B': (3, 11, 25), 'L': (11, 21, 31), 's': (31, 27, 17),
       'd': (26, 20, 11), 'G': (8, 23, 6), 'g': (1, 12, 5), 'b': (15, 8, 3), 'K': (5, 3, 4)}
# Les palettes 2 à 7 du décor (0 et 1 : la barre du haut)
PALETTES = {2: 'SWGg', 3: 'sWdK', 4: 'SGgb', 5: 'SBLb', 6: 'BLWb', 7: 'sbdW'}
SKY, SEA, SAND = 0, 48, 64     # où commencent le ciel, la mer, le sable
GROUND = 112                   # les pieds des joueurs (VOLLEY_Y + 8)
NET, TALL = 80, 48             # le poteau (VOLLEY_NET) : jusqu'au milieu de l'écran, comme Blobby
CHAIR = 88                     # la chaise de l'arbitre, 16 pixels de large (VOLLEY_UMPIRE_X au milieu)
SEAT = 62                      # Zelda y est assise (VOLLEY_UMPIRE_Y + 8)
ROOM = (3, 0x2c)
# Les briques libres du décor (pas $4e : le buisson épais au bord des plages), sans effet dans les règles des îles (tile_properties, « overworld »)
POOL = [0xb0, 0xb1, 0xb2, 0xb3, 0xb4, 0xb5, 0xb6, 0xb7, 0xb8, 0xb9, 0xba, 0xbb, 0xbc, 0xbd, 0xbe,
        0x8b, 0x8c, 0x8d, 0x8e, 0x9b, 0x9c, 0x9d, 0x9e, 0x9f, 0xab, 0xac, 0xad, 0xae,
        0x70, 0x71, 0x74, 0x76, 0x77, 0x79, 0x7a, 0x7b, 0x7d, 0x7e, 0x7f,
        0x46, 0x47, 0x48, 0x49, 0x4a, 0x4b, 0x4c, 0x4d, 0x4f, 0x51, 0x52, 0x53, 0x54]


def paint():
    px = [[('S' if y < SEA else 'B' if y < SAND else 's') for _ in range(160)] for y in range(128)]
    # l'écume au bord du sable
    for x in range(160):
        px[SAND - 1 + (x // 4 % 4 == 1)][x] = 'W'
    # un peu de sable foncé, en vaguelettes
    for y, x0 in ((76, 34), (90, 106), (119, 18), (121, 90), (116, 130), (74, 124)):
        for x in range(x0, x0 + 12):
            px[y + (x - x0) // 4 % 2][x] = 'd'
    # le palmier de gauche ; celui de droite : son reflet
    top = (15, 33)
    for y in range(top[1], 88):
        t = (y - top[1]) / (88 - top[1])
        x = round(top[0] - 9 * t ** 1.6)
        w = 3 if y < 60 else 4
        for k in range(w):
            px[y][x + k] = 'b'
    fronds = ((-24, 9, 12), (-17, -5, 11), (-7, -13, 9), (9, -13, 9), (19, -6, 11), (25, 8, 12), (13, 15, 6), (-12, 15, 6))
    for dx, dy, up in fronds:
        for i in range(61):
            t = i / 60
            cx = top[0] + 1 + dx * t
            cy = top[1] + dy * t * t - up * math.sin(math.pi * t) * 0.55
            thick = 1.2 + 2.6 * math.sin(math.pi * min(1, t * 1.05)) ** 0.8
            for k in range(-1, int(thick) + 1):
                x, y = round(cx), round(cy + k)
                if 0 <= x < 160 and 0 <= y < SEA:
                    px[y][x] = 'G' if k < thick * 0.35 else 'g'
    for y in range(128):
        for x in range(48):
            if px[y][x] in 'Ggb':
                px[y][159 - x] = px[y][x]
    # quelques vagues
    for y, x0 in ((51, 30), (54, 58), (51, 72), (55, 112), (52, 128), (58, 44), (59, 122), (58, 66)):
        for x in range(x0, x0 + 8):
            px[y - (x - x0 in (2, 3, 4, 5))][x] = 'L'
    # la chaise haute de l'arbitre
    for y in range(SEAT - 12, SEAT):
        for x in (CHAIR + 1, CHAIR + 14):
            px[y][x] = 'b'
    for x in range(CHAIR + 1, CHAIR + 15):
        px[SEAT - 12][x] = 'b'
        px[SEAT][x] = 'W'
        px[SEAT + 1][x] = 'b'
    for y in range(SEAT + 2, 90):
        for x in (CHAIR + 2 - (y > 74), CHAIR + 13 + (y > 74)):
            px[y][x] = 'b'
        if y in (69, 76, 83):
            for x in range(CHAIR + 3, CHAIR + 13):
                px[y][x] = 'b'
    # le poteau
    for y in range(GROUND - TALL, GROUND):
        for x, c in zip(range(NET - 3, NET + 3), 'KWWddK' if y > GROUND - TALL else '.KKKK.'):
            if c != '.':
                px[y][x] = c
    for x in range(NET - 6, NET + 6):
        px[GROUND][x] = 'd'
    return px


def main():
    px = paint()
    lay = os.path.join(DISASM, 'tileset_layouts_expanded', 'ages', 'tileset%s%02x.bin')
    gfx_path = os.path.join(DISASM, 'gfx', 'ages', 'gfx_tileset%02x.png' % DECOR)
    original = Image.open(gfx_path)
    gfx = original.convert('L')
    maps = bytearray(open(lay % ('Mappings', DECOR), 'rb').read())
    cols = bytearray(open(lay % ('Collisions', DECOR), 'rb').read())

    others = used_bricks(but=(ROOM,))
    clash = others & set(POOL)
    assert not clash, 'volley : briques déjà prises par une autre salle : %s' % ' '.join('%02x' % b for b in sorted(clash))
    keep = set()
    for mt in others:
        for q in range(4):
            if maps[mt * 8 + 4 + q] & 0x08:
                keep.add(maps[mt * 8 + q] ^ 0x80)
    # (pas les tuiles que l'animation de la mer réécrit sans cesse : data/ages/animationGfxHeaders.s)
    keep |= set(range(0x04, 0x14)) | set(range(0xe8, 0xf0))
    free = [n for n in range(0x80, 256) if n not in keep] + [n for n in range(0x80) if n not in keep]

    placed = {}

    def tile(r, c):
        """La tuile et ses drapeaux ; les reflets se partagent."""
        cell = tuple(tuple(px[r * 8 + y][c * 8:c * 8 + 8]) for y in range(8))
        used = {v for line in cell for v in line}
        pal = next((p for p in PALETTES if used <= set(PALETTES[p])), None)
        assert pal, 'aucune palette pour %s (tuile %d, %d)' % (sorted(used), r, c)
        look = tuple(tuple(PALETTES[pal].index(v) for v in line) for line in cell)
        for flag, same in ((0, look), (0x20, tuple(l[::-1] for l in look))):
            if same in placed:
                return placed[same] ^ 0x80, 0x08 | flag | pal
        n = placed[look] = free.pop(0)
        for y in range(8):
            for x in range(8):
                gfx.putpixel(((n % 16) * 8 + x, (n // 16) * 8 + y), 255 - 85 * look[y][x])
        return n ^ 0x80, 0x08 | pal

    room, bricks, pool = [], {}, POOL[:]
    for r in range(8):
        room.append([])
        for c in range(10):
            quad = [tile(r * 2 + q // 2, c * 2 + q % 2) for q in range(4)]
            look = bytes([t for t, _ in quad] + [f for _, f in quad])
            if look not in bricks:
                mt = bricks[look] = pool.pop(0)
                maps[mt * 8:mt * 8 + 8] = look
                cols[mt] = 0x00
            room[r].append(bricks[look])

    rows = [' '.join('%02x' % b for b in row) for row in room]
    if len(sys.argv) > 1:
        im = Image.new('RGB', (160, 128))
        for y in range(128):
            for x in range(160):
                im.putpixel((x, y), tuple(v * 255 // 31 for v in RGB[px[y][x]]))
        im.resize((640, 512), 0).save(sys.argv[1])
        print('\n'.join(rows))
        print(len(bricks), 'briques,', len(placed), 'tuiles')
        print('\n'.join('\t; %d\n' % p + '\n'.join('\tm_RGB16 $%02x $%02x $%02x' % RGB[c] for c in PALETTES[p])
                        for p in sorted(PALETTES)))
        return
    # la salle, dans story/salles/ile_marine.txt, et ses couleurs, dans paletteData.s : les mêmes
    text = open(os.path.join(ROOT, 'story', 'salles', 'ile_marine.txt'), encoding='utf-8').read()
    if text.split('salle 3:2c decor 18\n')[1].split('\n')[:8] != rows:
        sys.exit('volley : la salle 3:2c (story/salles/ile_marine.txt) doit être\n' + '\n'.join(rows))
    data = open(os.path.join(DISASM, 'data', 'ages', 'paletteData.s'), encoding='utf-8').read()
    data = data.split('paletteDataVolley:')[1].split('paletteDataVolleyBall:')[0]
    written = [tuple(int(v, 16) for v in m) for m in re.findall(r'm_RGB16 \$(\w+) \$(\w+) \$(\w+)', data)]
    assert written == [RGB[c] for p in sorted(PALETTES) for c in PALETTES[p]], 'paletteDataVolley : autres couleurs'
    out = gfx.convert('P')
    out.putpalette(original.getpalette())
    out.putdata([{255: 0, 170: 1, 85: 2, 0: 3}[v] for v in gfx.getdata()])
    out.save(gfx_path)
    open(lay % ('Mappings', DECOR), 'wb').write(maps)
    open(lay % ('Collisions', DECOR), 'wb').write(cols)
    print('volley : %d briques, %d tuiles, dans le décor %02x' % (len(bricks), len(placed), DECOR))


if __name__ == '__main__':
    main()
