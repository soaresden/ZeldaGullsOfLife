"""Le Palais Givré vu de dehors (1:b2 et 0:b2, décors 0d et 0e) : un vrai palais de glace, pas une maison.

Une façade de 7 x 3 briques (112 x 48 pixels, colonnes 2-8, lignes 0-2 de l'écran) : cinq tours aux toits
pointus, des murs crénelés, des fenêtres allumées, une rosace et une grande porte voûtée au milieu (la brique
dd, qui fait entrer comme de). La porte a deux autres images : prise dans la glace (ICE_GATE, le Réel tant que
l'énigme n'est pas résolue) et fermée (SHUT_GATE, le Songe). Dans le Songe : le cristal (9e éteint, 9f allumé :
le même dessin, aux couleurs de l'or) et le buisson de droite (ce : le dessin du
buisson ordinaire, c5, mais seul le feu l'enlève).

Trois palettes du décor sont à lui (PALETTE_OVERRIDES de tools/make_songe.py), la couleur 0 est toujours la
neige : 3 la glace (1 clair, 2 bleu, 3 contour), 5 les toits (1 mauve, 2 violet, 3 contour), 7 la lumière
(1 or, 2 bleu, 3 contour).

Usage : python tools/make_palais.py [APERÇU.png]   (après tools/make_songe.py, avant tools/make_rooms.py)
"""
import os
import sys

from PIL import Image

from make_phare import LEVEL, path

DECORS = (0x0d, 0x0e)
COLS, ROWS, DOOR = 7, 3, (2, 3)          # la porte : ligne 2, colonne 3 de la façade
BRICKS = [0xa1 + i for i in range(13)] + [0xb4 + i for i in range(9)]    # (sans rôle dans les tables du jeu)
OPEN_GATE = 0xdd
ICE_GATE, SHUT_GATE = BRICKS[20], BRICKS[21]
CRYSTAL, LIT, BUSH, FIRE_BUSH = 0x9e, 0x9f, 0xc5, 0xce
SNOW, ICE, ROOF, GOLD = 4, 3, 5, 7
# Les briques des écrans de ce décor (story/salles : ile_sommeil, songe), avec le coffre ouvert, le trou de la
# pelle, le sol sous un buisson
USED = [int(x, 16) for x in '08 09 0c 0e 1c 27 28 29 2b 2c 3a 3b 3c 4e 81 82 8a 90 91 92 c5 cd de ea f0 f1 f3 f4 f6 fa fc'.split()]
W, H = COLS * 16, ROWS * 16


class Canvas:
    def __init__(self, w, h, pal=ICE):
        self.w, self.h = w, h
        self.px = [[0] * w for _ in range(h)]
        self.pal = [[pal] * (w // 8) for _ in range(h // 8)]

    def put(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y][x] = c

    def box(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, c)

    def colours(self, x0, y0, x1, y1, pal):
        """La palette des tuiles de ces pixels"""
        for ty in range(y0 // 8, y1 // 8 + 1):
            for tx in range(x0 // 8, x1 // 8 + 1):
                self.pal[ty][tx] = pal


def body(c, x0, x1, y0, y1):
    """Une tour de glace : un reflet à gauche, l'ombre à droite, des joints en biais"""
    w = x1 - x0 + 1
    c.box(x0, y0, x1, y1, 1)
    c.box(x0 + 1, y0, x0 + 2, y1, 0)
    c.box(x1 - max(2, w // 4), y0, x1 - 1, y1, 2)
    for y in range(y0, y1 + 1):
        c.put(x0, y, 3)
        c.put(x1, y, 3)
        if (y - y0) % 8 == 7:
            for x in range(x0 + 1, x1):
                c.put(x, y - (1 if (x - x0) % 8 < 4 else 0), 2)


def spire(c, x0, x1, y0, y1):
    """Un toit pointu (la moitié gauche claire, la droite sombre), une boule au bout"""
    c.colours(x0, y0, x1, y1, ROOF)
    n, mid = y1 - y0, (x0 + x1 + 1) / 2
    for y in range(y0, y1 + 1):
        half = max(1, round((y - y0) / n * (mid - x0) ** 1.0))
        a, b = int(mid - half), int(mid + half - 1)
        for x in range(a, b + 1):
            c.put(x, y, 1 if x < mid - half * 0.2 else 2)
        if half > 3:
            c.put(a + 1, y, 0)
        c.put(a, y, 3)
        c.put(b, y, 3)
        if half > 2 and (y - y0) % 5 == 4:
            for x in range(int(mid), b):
                c.put(x, y, 3 if (x + y) % 3 == 0 else 2)
    c.box(x0, y1 - 1, x1, y1, 3)
    c.box(x0 + 1, y1 - 1, x1 - 1, y1 - 1, 2)


def wall(c, x0, x1, y0, y1):
    """Un mur crénelé"""
    c.box(x0, y0 + 3, x1, y1, 1)
    for x in range(x0, x1 + 1):
        if (x - x0) % 4 < 2 or x == x1:
            c.box(x, y0 + 1, x, y0 + 3, 1)
            c.put(x, y0, 3)
        else:
            c.put(x, y0 + 2, 3)
        c.put(x, y0 + 5, 2)
    for y in range(y0 + 9, y1 + 1, 4):
        for x in range(x0, x1 + 1):
            c.put(x, y, 2)
        for x in range(x0 + (y // 4 % 2) * 4 + 1, x1 + 1, 8):
            c.box(x, y - 3, x, y - 1, 2)


def window(c, x, y, h=6):
    """Une fenêtre voûtée allumée, à cheval sur deux tuiles (x : son milieu)"""
    c.box(x - 2, y + 1, x + 1, y + h, 3)
    c.box(x - 1, y, x, y, 3)
    c.box(x - 1, y + 1, x, y + h - 1, 1)


def light(c, x0, y0, x1, y1):
    """Ces tuiles passent aux couleurs de la lumière : le clair de la glace y devient la neige"""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if c.px[y][x] == 1:
                c.px[y][x] = 0
    c.colours(x0, y0, x1, y1, GOLD)


def arch(kind):
    """La grande porte (16 x 16) : ouverte, prise dans la glace, fermée"""
    c = Canvas(16, 16, {'open': GOLD, 'ice': ICE, 'shut': ROOF}[kind])
    inner = [0, 0, 4, 6, 8, 10, 10, 12, 12, 12, 12, 12, 12, 12, 12, 12]
    for y in range(16):
        c.box(0, y, 15, y, 2)
        c.box(1, y, 14, y, 0 if kind != 'ice' else 1)
        if inner[y]:
            h = inner[y] // 2
            c.box(8 - h - 1, y, 7 + h + 1, y, 3)
            c.box(8 - h, y, 7 + h, y, {'open': 3, 'ice': 1, 'shut': 1}[kind])
    c.box(3, 1, 12, 1, 3 if kind != 'ice' else 2)
    c.box(5, 1, 10, 1, 3)
    if kind == 'open':
        # le palais est éclairé : la salle dorée, les battants poussés contre les murs, un tapis de lumière
        for y in range(3, 16):
            h = inner[y] // 2
            c.box(8 - h, y, 7 + h, y, 1)
            if y > 4:
                c.box(8 - h, y, 9 - h, y, 2)
                c.box(6 + h, y, 7 + h, y, 2)
        for y in range(8, 16):
            h = 1 + (y - 7) // 4
            c.box(8 - h, y, 7 + h, y, 0)
        c.box(7, 7, 8, 7, 0)
    elif kind == 'ice':
        # des facettes de glace en travers
        for x0, y0, n, col in ((3, 13, 9, 0), (5, 15, 9, 0), (2, 9, 5, 0), (8, 14, 6, 2), (11, 15, 4, 2), (6, 7, 4, 2)):
            for i in range(n):
                c.put(x0 + i, y0 - i, col)
        for x, y in ((2, 15), (3, 14), (13, 15), (12, 14), (7, 3), (8, 4), (4, 15), (10, 15)):
            c.put(x, y, 0)
        for x in (3, 6, 9, 12):
            c.box(x, 2 + abs(x - 7) // 2, x, 5 + (x * 5) % 4, 0)
    else:
        c.box(8, 2, 13, 15, 2)
        c.box(7, 2, 8, 15, 3)
        for y in (6, 11):
            c.box(2, y, 13, y, 3)
        for y in range(16):
            h = inner[y] // 2
            c.put(8 - h - 1, y, 3)
            c.put(7 + h + 1, y, 3)
            if h:
                c.box(1, y, 8 - h - 2, y, 0)
                c.box(7 + h + 2, y, 14, y, 0)
        c.put(6, 9, 0)
        c.put(9, 9, 0)
    return c


def facade():
    c = Canvas(W, H, ICE)
    # Au fond, des éclats de glace entre les tours
    for x, y0 in ((19, 14), (92, 14)):
        for y in range(y0, 25):
            h = min(3, (y - y0) // 3)
            c.box(x - h, y, x + h, y, 1)
            c.box(x + 1, y, x + h, y, 2)
            c.put(x - h, y, 3)
            c.put(x + h, y, 3)
    # Les murs
    for x0, x1 in ((16, 23), (88, 95)):
        wall(c, x0, x1, 24, 47)
    # Les tours du bord, puis celles d'à côté, plus hautes
    for x0, x1, top in ((0, 15, 8), (96, 111, 8), (24, 39, 0), (72, 87, 0)):
        body(c, x0, x1, top + 16, 47)
        spire(c, x0, x1, top, top + 15)
    # Le donjon, au milieu
    body(c, 40, 71, 24, 47)
    spire(c, 40, 71, 0, 23)
    # Les fenêtres
    for x, y in ((8, 32), (104, 32), (32, 24), (80, 24)):
        light(c, x - 8, y // 8 * 8, x + 7, y // 8 * 8 + 7)
        window(c, x, y + 1)
    # La rosace, au-dessus de la porte
    light(c, 48, 24, 63, 31)
    c.box(48, 24, 63, 31, 0)
    for y, a in enumerate((2, 4, 4, 4, 4, 4, 4, 2)):
        c.box(56 - a, 24 + y, 55 + a, 24 + y, 1)
        c.put(56 - a - 1, 24 + y, 3)
        c.put(55 + a + 1, 24 + y, 3)
    c.box(54, 24, 57, 24, 3)
    c.box(54, 31, 57, 31, 3)
    for i in range(1, 7):
        c.put(52 + i, 24 + i, 2)
        c.put(59 - i, 24 + i, 2)
    c.box(52, 27, 59, 28, 1)
    c.box(55, 25, 56, 30, 0)
    c.box(52, 27, 59, 27, 0)
    # Les deux piliers de la porte
    for x0 in (40, 64):
        c.box(x0, 32, x0 + 7, 47, 1)
        c.box(x0 + 1, 32, x0 + 1, 47, 0)
        c.box(x0 + 5, 32, x0 + 6, 47, 2)
        c.box(x0, 32, x0, 47, 3)
        c.box(x0 + 7, 32, x0 + 7, 47, 3)
        c.box(x0, 32, x0 + 7, 32, 3)
        c.box(x0, 45, x0 + 7, 45, 2)
    # Le pied des murs
    for x in range(W):
        if not 48 <= x <= 63:
            c.put(x, 47, 3)
    return c


# (. la neige, o clair, b bleu, # le contour)
CRYSTAL_ART = """
.......##.......
......#.o#......
.....#..ob#.....
....#..oobb#....
...#...oobbb#...
...##..oobb##...
...#o##oo##b#...
...#.o#oo#bb#...
...#.o#oo#bb#...
...#.o#oo#bb#...
...#.o#oo#bb#...
...#.o#oo#bb#...
....#o#oo#b#....
.....##oo##.....
......####......
....bbbbbbbb....
"""


def drawing(text, pal):
    c = Canvas(16, 16, pal)
    for y, row in enumerate(text.split()):
        for x, ch in enumerate(row):
            c.put(x, y, '.ob#'.index(ch))
    return c


def crystal():
    return drawing(CRYSTAL_ART, ICE)


def decor(ts):
    original = Image.open(path('gfx', ts))
    palette, im = original.getpalette(), original.convert('L')
    maps = bytearray(open(path('map', ts), 'rb').read())
    cols = bytearray(open(path('col', ts), 'rb').read())
    keep = {maps[mt * 8 + q] ^ 0x80 for mt in USED for q in range(4)}
    # (ni les tuiles que l'animation de l'eau réécrit : voir make_phare.py)
    free = [n for n in range(32, 224) if n not in keep]
    known = {}

    def tile(c, tx, ty):
        """Le numéro et l'attribut (palette, miroir) d'une tuile ; deux tuiles pareilles n'en font qu'une"""
        t = tuple(tuple(c.px[ty * 8 + y][tx * 8 + x] for x in range(8)) for y in range(8))
        for flip, k in ((0, t), (0x20, tuple(r[::-1] for r in t)), (0x40, t[::-1])):
            if k in known:
                return known[k] ^ 0x80, 0x08 | c.pal[ty][tx] | flip
        n = known[t] = free.pop(0)
        for y in range(8):
            for x in range(8):
                im.putpixel(((n % 16) * 8 + x, (n // 16) * 8 + y), LEVEL[t[y][x]])
        return n ^ 0x80, 0x08 | c.pal[ty][tx]

    def brick(mt, c, bx, by, pal=None, wall=0x0f):
        four = [tile(c, bx * 2 + q % 2, by * 2 + q // 2) for q in range(4)]
        maps[mt * 8:mt * 8 + 8] = bytes([n for n, _ in four] + [a if pal is None else a & ~7 | pal for _, a in four])
        cols[mt] = wall

    front = facade()
    for (r, col), mt in layout().items():
        if (r, col) != DOOR:
            brick(mt, front, col, r)
    brick(OPEN_GATE, arch('open'), 0, 0, wall=0x0c)
    brick(ICE_GATE, arch('ice'), 0, 0)
    brick(SHUT_GATE, arch('shut'), 0, 0)
    brick(CRYSTAL, crystal(), 0, 0)
    brick(LIT, crystal(), 0, 0, GOLD)
    maps[FIRE_BUSH * 8:FIRE_BUSH * 8 + 8] = maps[BUSH * 8:BUSH * 8 + 8]
    cols[FIRE_BUSH] = cols[BUSH]
    index = {palette[3 * i]: i for i in range(4)}
    out = Image.new('P', im.size)
    out.putpalette(palette)
    out.putdata([index[v] for v in im.getdata()])
    out.save(path('gfx', ts))
    open(path('map', ts), 'wb').write(maps)
    open(path('col', ts), 'wb').write(cols)
    return len(known), len(free)


def layout():
    """(ligne, colonne) de la façade -> brique"""
    where = [(r, c) for r in range(ROWS) for c in range(COLS) if (r, c) != DOOR]
    return dict(zip(where, BRICKS), **{}) | {DOOR: OPEN_GATE}


def preview(out, k=4):
    from make_songe import PALETTE_OVERRIDES
    import itertools
    big = Image.new('RGB', (W * k + 80 * k, 2 * (H + 8) * k), 'black')
    for i, ts in enumerate(DECORS):
        def paint(c, X, Y, pal=None):
            for y, x in itertools.product(range(c.h), range(c.w)):
                p = PALETTE_OVERRIDES[ts, pal or c.pal[y // 8][x // 8]][c.px[y][x]]
                big.paste(tuple(v * 255 // 31 for v in p), ((X + x) * k, (Y + y) * k, (X + x + 1) * k, (Y + y + 1) * k))
        Y = i * (H + 8)
        paint(facade(), 0, Y)
        paint(arch(('ice', 'shut')[i]), 48, Y + 32)
        for n, (c, p) in enumerate(((arch('open'), None), (crystal(), None), (crystal(), GOLD))):
            paint(c, W + 4 + n * 19, Y + 16, p)
    big.save(out)


if __name__ == '__main__':
    if len(sys.argv) > 1:
        preview(sys.argv[1])
    else:
        for ts in DECORS:
            print('palais givré : %d tuiles (décor %02x), %d libres' % (decor(ts)[0], ts, 0))
