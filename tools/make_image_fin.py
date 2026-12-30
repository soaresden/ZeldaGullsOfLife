"""La dernière image du jeu, après le générique :
le miroir du film d'ouverture. Link n'est plus seul sur sa planche : Marine et lui,
assis au bord de l'îlot de la Mouette, de dos, regardent le soleil se coucher ; le Poisson-Rêve
passe, en nuage. Une image de 160 x 144 aux vraies limites de la Game Boy Color :
- le décor : huit palettes de quatre couleurs, une par tuile de 8 x 8 (choisie toute seule ; une
  tuile qui demande trop de couleurs prend les plus proches, et le script le dit) ;
- Link, Marine (deux poses : droite, puis la tête sur l'épaule de Link), les mouettes, « FIN? » :
  des sprites de 8 x 16 (art/image_fin.txt), trois couleurs chacun, dix par ligne au plus.

(Le second générique a la sienne : tools/make_image_merci.py, qui se sert de ce fichier.)

Écrit dans oracles-disasm/code/ages : balladeImageFin.s (les tuiles, la carte), balladeImageFinData.s
(les palettes et les listes de sprites).

Usage : python tools/make_image_fin.py [APERCU.png]   (lancé par build.sh)
"""
import math
import os
import random
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import langue  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISASM = os.path.join(ROOT, 'oracles-disasm')
GFX = os.path.join(DISASM, 'gfx_compressible', 'ages')
W, H = 160, 144
HORIZON = 80
SUN_X, SUN_R = 80, 23
ZELDA_X, LINK_X, MARINE_X, LINK_Y = 40, 68, 96, 84

RGB = {
    'ink': (18, 12, 40), 'navy': (28, 26, 84), 'indigo': (56, 40, 120), 'violet': (104, 56, 152),
    'mauve': (168, 72, 160), 'rose': (232, 104, 136), 'orange': (252, 152, 88), 'yellow': (255, 212, 104),
    'pale': (255, 246, 196), 'sea': (32, 36, 108), 'swell': (72, 64, 160),
    'grass': (64, 136, 72), 'gold': (240, 192, 88),
}
PALETTES = [
    ('ink', 'navy', 'indigo', 'violet'),        # le haut du ciel
    ('ink', 'violet', 'mauve', 'rose'),         # le milieu
    ('ink', 'rose', 'orange', 'yellow'),        # l'horizon
    ('rose', 'orange', 'yellow', 'pale'),       # le soleil
    ('violet', 'mauve', 'rose', 'pale'),        # le Poisson-Rêve, les nuages
    ('ink', 'sea', 'swell', 'rose'),            # la mer (et la robe de Marine)
    ('sea', 'rose', 'orange', 'pale'),          # le reflet du soleil
    ('ink', 'sea', 'grass', 'gold'),            # l'îlot (et la tunique de Link)
]
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
canvas = [['ink'] * W for _ in range(H)]


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        canvas[y][x] = c


def dither(x, y, t):
    """True pour une part t des pixels, en trame de Bayer."""
    return (BAYER[y % 4][x % 4] + 0.5) / 16 < t


def sky():
    # Les couleurs, de haut en bas : (y, couleur) ; entre deux, une trame. Un changement de palette
    # tombe entre deux rangées de tuiles, sur une couleur commune aux deux
    stops = [(0, 'navy'), (4, 'navy'), (13, 'indigo'), (22, 'violet'), (34, 'violet'), (46, 'mauve'),
             (54, 'rose'), (57, 'rose'), (68, 'orange'), (79, 'yellow'), (HORIZON, 'yellow')]
    for y in range(HORIZON):
        for (y0, c0), (y1, c1) in zip(stops, stops[1:]):
            if y0 <= y < y1:
                break
        for x in range(W):
            put(x, y, c1 if dither(x, y, (y - y0) / (y1 - y0)) else c0)
    rnd = random.Random(8)
    for _ in range(26):
        x, y = rnd.randrange(W), rnd.randrange(14)
        put(x, y, 'violet')


def sun():
    for y in range(HORIZON - SUN_R, HORIZON):
        for x in range(SUN_X - SUN_R - 2, SUN_X + SUN_R + 3):
            d = math.hypot(x + 0.5 - SUN_X, y + 0.5 - HORIZON)
            if d < SUN_R - 2:
                put(x, y, 'pale' if d < SUN_R - 7 or dither(x, y, (SUN_R - 2 - d) / 5) else 'yellow')
            elif d < SUN_R:
                put(x, y, 'yellow')


def puffs(circles, light=0.35):
    """Un nuage : des ronds ; le soleil est dessous : le bas clair, le haut mauve."""
    for y in range(H):
        for x in range(W):
            inside = [(cx, cy, r) for cx, cy, r in circles if math.hypot(x - cx, y - cy) <= r]
            if not inside:
                continue
            # la lumière du rond le plus « devant » (le plus bas)
            cx, cy, r = max(inside, key=lambda c: c[1] + c[2] * 0.4)
            v = (y - cy) / r * 0.62 + (1 - abs(x - SUN_X) / 110) * light
            if v > 0.52 or (v > 0.36 and dither(x, y, (v - 0.36) / 0.16)):
                c = 'pale'
            elif v > 0.05 or (v > -0.16 and dither(x, y, (v + 0.16) / 0.21)):
                c = 'rose'
            else:
                c = 'mauve'
            put(x, y, c)


def read_art():
    blocks, name = {}, None
    for line in open(os.path.join(ROOT, 'art', 'image_fin.txt'), encoding='utf-8').read().split('\n'):
        if line.startswith('@'):
            name = line[1:].split()[0]
            blocks[name] = []
        elif not line.startswith('#') and line.strip() and name:
            blocks[name].append(line)
    return blocks


def stamp(rows, ox, oy, colors):
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != '.':
                put(ox + x, oy + y, colors[c])


def sea():
    for y in range(HORIZON, H):
        d = y - HORIZON
        for x in range(W):
            # des vagues : des traits de plus en plus longs et espacés
            step = 2 + d // 9
            row, inside = divmod(d, step)
            length = 5 + d // 3
            phase = (x + row * 37 + (row * row * 13) % 29) % (length * 3)
            c = 'swell' if inside == 0 and phase < length else 'sea'
            if d < 3:
                c = 'rose' if dither(x, y, 0.5 - d * 0.18) else 'swell'
            elif inside == 0 and phase < length // 3 and d < 26:
                c = 'rose'
            put(x, y, c)
        # le reflet : une colonne qui s'élargit, coupée par les vagues
        half = 15 + d * 0.30 + 4 * math.sin(d * 1.9) + 3 * math.sin(d * 0.7)
        for x in range(int(SUN_X - half), int(SUN_X + half) + 1):
            e = abs(x - SUN_X) / half
            gap = (d % 3 == 2) and ((x + d * 5) % 11 > 3)
            if e > 1 or gap:
                continue
            c = 'pale' if e < 0.34 else 'orange' if e < 0.72 else 'rose'
            if e > 0.8 and not dither(x, y, 0.6):
                continue
            put(x, y, c)


def island():
    """L'îlot : un sol d'herbe qui descend vers la droite, son bord doré par le soleil."""
    for x in range(W):
        top = 119 + 3 * math.sin((x + 20) / 38) + max(0, (x - 118) / 5) ** 1.35 + 0
        blade = (x * 7 + x // 3) % 5
        t = int(top) - (blade == 0) * 2 - (blade == 3)
        if ZELDA_X <= x < MARINE_X + 24:
            t = max(t, 120)      # (sous eux : la robe et la tunique finissent juste au-dessus)
        for y in range(t, H):
            d = y - t
            if d == 0:
                c = 'gold'
            elif d < 3:
                c = 'grass'
            elif d < 9:
                c = 'grass' if dither(x, y, 0.7 - (d - 3) * 0.11) else 'sea'
            elif d < 16:
                c = 'sea' if dither(x, y, 1 - (d - 9) / 7) else 'ink'
            else:
                c = 'ink'
            put(x, y, c)
    rnd = random.Random(4)
    for _ in range(40):          # des brins d'herbe
        x, y = rnd.randrange(W), rnd.randrange(124, 136)
        if canvas[y][x] in ('sea', 'grass'):
            put(x, y, 'grass'); put(x, y - 1, 'grass'); put(x + 1, y - 2, 'grass')


def line(x0, y0, x1, y1, c):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n + 1):
        put(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), c)


def palm(bx, by, tx, ty, bend, size, seed):
    """Un palmier en ombre chinoise : le tronc courbé, les palmes en arc avec leurs folioles."""
    n = 240
    for i in range(n + 1):
        t = i / n
        x = bx + (tx - bx) * t + math.sin(t * math.pi) * bend
        y = by + (ty - by) * t
        w = 3.2 - 1.6 * t
        for k in range(int(-w), int(w) + 1):
            put(round(x + k), round(y), 'ink')
        if i % 18 == 0:
            put(round(x + w + 1), round(y), 'ink')
    rnd = random.Random(seed)
    for a, length, droop in ((-172, 1.0, 1.05), (-150, 1.02, .75), (-122, .9, .5), (-92, .78, .42), (-62, .9, .5),
                             (-32, 1.02, .75), (-8, 1.0, 1.05), (14, .74, .95), (166, .74, .95)):
        a = math.radians(a + rnd.uniform(-4, 4))
        length *= size
        pts = []
        for i in range(41):
            t = i / 40
            x = tx + math.cos(a) * length * t
            y = ty + math.sin(a) * length * t + droop * length * t * t
            pts.append((x, y))
        for i, (x, y) in enumerate(pts):
            t = i / 40
            put(round(x), round(y), 'ink'); put(round(x), round(y) + 1, 'ink')
            if i % 2 == 0 and i > 3:
                leaf = size * 0.30 * math.sin(min(1, t * 1.25 + 0.12) * math.pi * 0.86 + 0.2)
                nx = 0.35 * (1 if math.cos(a) > 0 else -1)
                line(x, y, x + nx * leaf, y + leaf, 'ink')
                if i % 4 == 0:
                    line(x, y, x + nx * leaf * 1.2, y - leaf * 0.35, 'ink')
    for dx, dy in ((-3, 2), (1, 3), (4, 1)):     # les noix de coco
        for y in range(4):
            for x in range(4):
                if (x in (0, 3)) + (y in (0, 3)) < 2:
                    put(tx + dx + x - 1, ty + dy + y, 'ink')


# --- Les sprites (art/image_fin.txt) : une lettre = une couleur ; chaque case de 8 x 16 prend une
# palette (deux sprites l'un sur l'autre si elle en demande plus)
SPR = {
    'k': (18, 12, 40), 'G': (64, 136, 72), 'L': (160, 208, 96), 'y': (232, 176, 72), 's': (255, 208, 152),
    'r': (184, 64, 40), 'R': (248, 136, 64), 'b': (56, 88, 192), 'B': (136, 176, 248), 'f': (232, 40, 88),
    'w': (255, 250, 236), 'g': (184, 176, 208), 'd': (248, 192, 72), 'D': (255, 240, 176),
}
SPR_PALETTES = ['kGL', 'kys', 'krR', 'kfw', 'kwg', 'kdD']


def split(cells):
    """Le plus petit groupe de palettes qui couvre les couleurs d'une case."""
    from itertools import combinations
    need = set(cells) - {'.'}
    for n in (1, 2, 3):
        for combo in combinations(range(len(SPR_PALETTES)), n):
            if need <= set(''.join(SPR_PALETTES[i] for i in combo)):
                return combo
    raise AssertionError('couleurs : %s' % need)


class Sprites:
    def __init__(self):
        self.tiles, self.index = [], {}

    def add(self, pixels):
        if pixels not in self.index:
            self.index[pixels] = len(self.tiles)
            self.tiles.append(pixels)
        return self.index[pixels] * 2

    def layout(self, rows, ox, oy):
        """[(y, x, tuile, palette)] ; les cases commencent au premier pixel du dessin."""
        width, out = max(len(r) for r in rows), []
        rows = [r.ljust(width, '.') for r in rows]
        for cy in range(0, len(rows), 16):
            for cx in range(0, width, 8):
                cell = [[rows[cy + y][cx + x] if cy + y < len(rows) and cx + x < width else '.' for x in range(8)]
                        for y in range(16)]
                flat = ''.join(''.join(r) for r in cell)
                if not flat.strip('.'):
                    continue
                left = set(flat) - {'.'}
                for p in split(flat):
                    letters = SPR_PALETTES[p]
                    part = tuple(letters.index(c) + 1 if c in letters and c in left else 0 for c in flat)
                    left -= set(letters)
                    if any(part):
                        out.append((oy + cy, ox + cx, self.add(part), p))
        return out


LETTERS = {     # la signature (l'écriture : 8 lignes de haut, posée sur la dernière)
    'M': ['w.....w', 'ww...ww', 'w.w.w.w', 'w..w..w', 'w.....w', 'w.....w', 'w.....w', 'w.....w'],
    'a': ['....', '....', '....', '.ww.', '...w', '.www', 'w..w', '.www'],
    'r': ['...', '...', '...', 'w.w', 'ww.', 'w..', 'w..', 'w..'],
    'i': ['.', 'w', '.', 'w', 'w', 'w', 'w', 'w'],
    'n': ['....', '....', '....', 'www.', 'w..w', 'w..w', 'w..w', 'w..w'],
    'e': ['....', '....', '....', '.ww.', 'w..w', 'wwww', 'w...', '.www'],
    's': ['...', '...', '...', '.ww', 'w..', '.w.', '..w', 'ww.'],
    'w': ['.....', '.....', '.....', 'w...w', 'w...w', 'w.w.w', 'w.w.w', '.w.w.'],
    'u': ['....', '....', '....', 'w..w', 'w..w', 'w..w', 'w..w', '.www'],
    'j': ['..', '.w', '..', '.w', '.w', '.w', '.w', 'w.'],
    'J': ['...w', '...w', '...w', '...w', '...w', '...w', 'w..w', '.ww.'],
    'I': ['www', '.w.', '.w.', '.w.', '.w.', '.w.', '.w.', 'www'],
    '(': ['.w', 'w.', 'w.', 'w.', 'w.', 'w.', 'w.', '.w'], ')': ['w.', '.w', '.w', '.w', '.w', '.w', '.w', 'w.'],
    ' ': ['..'] * 8,
    '♥': ['.......', '.ff.ff.', 'fwfffff', 'fffffff', 'fffffff', '.fffff.', '..fff..', '...f...'],
}


def handwriting(text):
    return outline(['.'.join(LETTERS[c][y] for c in text) for y in range(len(LETTERS['M']))])


def signature(text):
    """« ♥Marine », comme la photo dédicacée de Peach dans Link's Awakening DX, soulignée, avec
    un contour sombre."""
    rows = ['.'.join(LETTERS[c][y] for c in text) for y in range(8)]
    width = len(rows[0])
    rows += ['.' * width, '.' * 9 + 'w' * (width - 9)]
    rows = ['.' + r + '.' for r in ['.' * width] + rows + ['.' * width]]
    near = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
    ink = {(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c != '.'}
    return [''.join(c if c != '.' else 'k' if any((x + dx, y + dy) in ink for dx, dy in near) else '.'
                    for x, c in enumerate(r)) for y, r in enumerate(rows)]


# Les mots de la fin, en or, en haut de l'image : « FIN? » après le boss ; et, après le
# second générique, « FIN! », avec « (Je jure) » dessous, à la main (tools/make_image_merci.py)
CAPITALS = {
    'F': ['######', '######', '##....', '##....', '#####.', '#####.', '##....', '##....', '##....'],
    'I': ['##'] * 9,
    'N': ['##..##', '###.##', '###.##', '######', '######', '##.###', '##.###', '##..##', '##..##'],
    'T': ['######', '######'] + ['..##..'] * 7,
    'H': ['##..##'] * 3 + ['######'] * 2 + ['##..##'] * 4,
    'E': ['######', '######', '##....', '#####.', '#####.', '##....', '##....', '######', '######'],
    'D': ['#####.', '######'] + ['##..##'] * 5 + ['######', '#####.'],
    'M': ['##...##', '###.###', '#######', '#######', '##.#.##', '##.#.##', '##...##', '##...##', '##...##'],
    '?': ['.####.', '######', '##..##', '....##', '...##.', '..##..', '..##..', '......', '..##..'],
    '¿': ['..##..', '......', '..##..', '..##..', '.##...', '##....', '##..##', '######', '.####.'],
    '¡': ['##', '##', '..'] + ['##'] * 6,
    '!': ['##'] * 6 + ['..', '##', '##'], ' ': ['...'] * 9,
}


def outline(rows):
    """Le même dessin, avec un contour sombre tout autour."""
    rows = ['.' + r + '.' for r in ['.' * len(rows[0])] + rows + ['.' * len(rows[0])]]
    ink = {(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c != '.'}
    return [''.join(c if c != '.' else 'k' if any((x + dx, y + dy) in ink for dx in (-1, 0, 1) for dy in (-1, 0, 1))
                    else '.' for x, c in enumerate(r)) for y, r in enumerate(rows)]


def capitals(text):
    # (en bas de ses sprites, hauts de 16 : ceux de la ligne d'en dessous commencent juste après)
    return ['.'] * 5 + outline([' '.join(CAPITALS[c][y] for c in text).replace(' ', '.').replace('#', 'D' if y < 4 else 'd')
                    for y in range(9)])


def main():
    art = read_art()
    sky()
    sun()
    puffs([(127, 50, 3), (133, 48, 5), (141, 46, 7), (150, 48, 6), (158, 50, 4)])
    stamp(art['whale'], 56, 24, {'v': 'violet', 'm': 'mauve', 'r': 'rose', 'p': 'pale'})
    sea()
    palm(15, 126, 27, 36, -7, 34, 3)
    island()
    # Dans les tuiles du bord de l'îlot et des deux dos : la mer unie (quatre couleurs par tuile)
    bodies = [(LINK_X, LINK_Y + 20, art['link_dos']), (MARINE_X, LINK_Y + 28, art['marine_robe'])]
    for ox, oy, rows in bodies:
        stamp(rows, ox, oy, {'k': 'ink', 'G': 'grass', 'd': 'gold', 'S': 'sea', 'b': 'swell', 'p': 'rose'})
    stamp(art['marine_robe'], ZELDA_X, LINK_Y + 28, {'k': 'ink', 'b': 'rose', 'p': 'rose'})
    # Le bonnet de Link et ses cheveux : dans le décor aussi (dix sprites par ligne au plus, pour trois),
    # sauf le haut du bonnet, sur le ciel et l'horizon, et les oreilles
    stamp(art['link_cheveux'], LINK_X, LINK_Y + 11, {'k': 'ink', 'y': 'gold', 's': 'gold'})
    stamp(art['link_bonnet'][4:], LINK_X, LINK_Y + 4, {'k': 'ink', 'G': 'grass', 'L': 'grass'})
    for ty in range(10, 18):
        for tx in range(20):
            cells = [(tx * 8 + x, ty * 8 + y) for y in range(8) for x in range(8)]
            if any(canvas[y][x] in ('grass', 'gold') for x, y in cells):
                for x, y in cells:
                    c = canvas[y][x]
                    if c in ('swell', 'rose'):
                        put(x, y, 'sea')
                    elif c in ('orange', 'pale'):
                        put(x, y, 'gold')
            elif any(ZELDA_X <= x < MARINE_X + 24 and y >= LINK_Y + 28 for x, y in cells):
                for x, y in cells:
                    if canvas[y][x] in ('orange', 'pale'):
                        put(x, y, 'rose')

    # Les tuiles du décor
    tiles, index, tilemap, attrs, wrong = [], {}, [], [], []
    for ty in range(18):
        for tx in range(20):
            cells = [canvas[ty * 8 + y][tx * 8 + x] for y in range(8) for x in range(8)]
            used = set(cells)

            def cost(p):
                return sum(min(sum((a - b) ** 2 for a, b in zip(RGB[c], RGB[q])) for q in PALETTES[p]) for c in cells)
            p = min(range(8), key=cost)
            if cost(p):
                wrong.append((tx, ty, sorted(used - set(PALETTES[p]))))
            near = {c: min(range(4), key=lambda i: sum((a - b) ** 2 for a, b in zip(RGB[c], RGB[PALETTES[p][i]])))
                    for c in used}
            t = tuple(near[c] for c in cells)
            if t not in index:
                index[t] = len(tiles)
                tiles.append(t)
            tilemap.append(index[t])
            attrs.append(p)

    spr = Sprites()
    # Marine droite, puis la tête posée sur l'épaule de Link : la
    # tête glisse d'un bloc (most pixels à gauche, drop plus bas), les cheveux suivent en biais
    def leaning(most, drop, head=art['marine'][:16]):
        tail = art['marine'][16:]
        tail = [r for y, r in enumerate(tail) if y not in range(2, 2 + 3 * drop, 3)]
        out = spr.layout(head, MARINE_X - most, LINK_Y + drop)
        shift = [round(max(0, len(tail) - 3 - y) / (len(tail) - 3) * most) for y in range(len(tail))]
        return out + spr.layout(['.' * (most - k) + r for k, r in zip(shift, tail)], MARINE_X - most, LINK_Y + drop + 16)
    ears = [''.join(c if c == 's' and not 4 <= x < 20 else '.' for x, c in enumerate(r)) for r in art['link_cheveux']]
    link = (spr.layout(['.' * 24] * 8 + art['link_bonnet'][:8], LINK_X, LINK_Y - 8)
            + spr.layout(ears, LINK_X, LINK_Y + 11)
            + spr.layout(['.' * 10] * 10 + art['zelda_couronne'], ZELDA_X + 7, LINK_Y - 16)
            + spr.layout(art['zelda_cheveux'], ZELDA_X, LINK_Y))
    fx, fy = MARINE_X + 15, LINK_Y + 3
    lists = {'couple': link + spr.layout(art['fleur'], fx, fy) + leaning(0, 0),
             # (penchée, elle passe devant Link)
             'penche1': spr.layout(art['fleur'], fx - 4, fy + 2) + leaning(4, 2) + link,
             'penche2': spr.layout(art['fleur'], fx - 9, fy + 4) + leaning(9, 4) + link,
             # ... puis un bisou
             'bisou': spr.layout(art['fleur'], fx - 6, fy + 5) + leaning(5, 3, art['marine_bisou']) + link,
             'coeur': spr.layout(art['coeur'], 0, 0), 'note': spr.layout(art['note'], 0, 0),
             'gull1': spr.layout(art['gull1'], 0, 0), 'gull2': spr.layout(art['gull2'], 0, 0)}
    # Les mots de la fin : leurs tuiles à part, dans l'autre banque de la VRAM (attribut bit 3)
    letters = Sprites()

    def words(rows, y):
        return [(sy, sx, t, p | 8) for sy, sx, t, p in letters.layout(rows, (W - max(map(len, rows))) // 2, y)]
    lists.update({'fin' + lang.capitalize(): words(capitals(end[0]), -2)
                  for lang, end in langue.each('fin', ['THE END?'], ['FIN?']).items()})
    # La signature, qui s'écrit : un sprite de plus à chaque fois
    for lang, name in langue.each('signature', 'Marin', 'Marine').items():
        lang, rows = lang.capitalize(), signature('♥' + name)
        cells = spr.layout(rows, W - 3 - len(rows[0]), 130)
        for n in range(1, len(cells) + 1):
            lists['signe%s%d' % (lang, n)] = cells[:n]
    print('image de fin : %d tuiles, %d sprites différents ; tuiles approchées : %d %s' % (
        len(tiles), len(spr.tiles), len(wrong), wrong[:12]))
    for name, l in lists.items():
        most = max(sum(1 for s in l if s[0] <= y < s[0] + 16) for y in range(-16, 160))
        assert most <= 10, '%s : %d sprites sur une ligne' % (name, most)
        if 'signe' not in name:
            print('  %s : %d sprites, %d par ligne au plus' % (name, len(l), most))

    def preview(*what):
        im = Image.new('RGB', (W, H))
        for n, (t, p) in enumerate(zip(tilemap, attrs)):
            for i, c in enumerate(tiles[t]):
                im.putpixel((n % 20 * 8 + i % 8, n // 20 * 8 + i // 8), RGB[PALETTES[p][c]])
        for name, dx, dy in what:
            for y, x, t, p in reversed(lists[name]):
                for i, c in enumerate((letters if p & 8 else spr).tiles[t // 2]):
                    X, Y = x + i % 8 + dx, y + i // 8 + dy
                    if c and 0 <= X < W and 0 <= Y < H:
                        im.putpixel((X, Y), SPR[SPR_PALETTES[p & 7][c - 1]])
        return im
    # Pour le jeu (code/ages/cutscenes/generique.s) : les tuiles, la carte, les attributs, alignés sur
    # 16 octets (copie DMA) ; les couleurs ; les sprites
    def rows2bpp(t):
        for y in range(len(t) // 8):
            row = t[y * 8:y * 8 + 8]
            yield sum((c & 1) << (7 - x) for x, c in enumerate(row))
            yield sum((c >> 1) << (7 - x) for x, c in enumerate(row))

    def db(data, per=16):
        data = list(data)
        return ['\t.db ' + ' '.join('$%02x' % b for b in data[i:i + per]) for i in range(0, len(data), per)]

    def rgb15(c):
        return '$%04x' % (c[0] >> 3 | c[1] >> 3 << 5 | c[2] >> 3 << 10)
    # (les tuiles en $8800 de la VRAM 1, celles du décor des salles, que le jeu recharge en revenant : la
    # 1re a le numéro $80 ; attribut bit 3 : la banque)
    grid = [[(tilemap[y * 20 + x] ^ 0x80 if k == 0 else attrs[y * 20 + x] | 8) if x < 20 else 8 * k
             for y in range(18) for x in range(32)] for k in (0, 1)]
    assert len(tiles) <= 256 and len(spr.tiles) <= 64 and len(letters.tiles) <= 64 and max(attrs) < 8
    L = ['; Généré par tools/make_image_fin.py (ne pas modifier à la main) : la dernière image du jeu, dans une',
         '; section alignée sur 16 octets (copiée par DMA)', '', 'imageFinTiles:']
    for t in tiles:
        L += db(rows2bpp(t))
    L += ['\t.dsb %d $00' % ((256 - len(tiles)) * 16)] * (len(tiles) < 256)
    L += ['imageFinSprites:']
    for t in spr.tiles:
        L += db(rows2bpp(t), 32)
    L += ['imageFinLetters:']
    for t in letters.tiles:
        L += db(rows2bpp(t), 32)
    L += ['imageFinMap:'] + db(grid[0], 32) + ['imageFinAttributes:'] + db(grid[1], 32)
    L += ['imageFinBlank: ; les attributs d\'un écran uni (generique.s, @white)', '\t.dsb %d $0a' % (18 * 32)]
    dest = os.path.join(ROOT, 'oracles-disasm', 'code', 'ages')
    open(os.path.join(dest, 'balladeImageFin.s'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
    L = ['; Généré par tools/make_image_fin.py (ne pas modifier à la main) : les couleurs et les sprites de la',
         '; dernière image (inclus par code/ages/cutscenes/generique.s)',
         '.define IMAGE_FIN_SPRITE_BLOCKS %d ; les tuiles des sprites (blocs de 16 octets)' % (len(spr.tiles) * 2),
         '.define IMAGE_FIN_LETTER_BLOCKS %d ; celles des mots de la fin' % (len(letters.tiles) * 2),
         '', '; Les 8 palettes du décor, puis celles des sprites (la couleur 0 : transparente)', 'imageFinPalettes:']
    L += ['\t.dw ' + ' '.join(rgb15(RGB[c]) for c in p) for p in PALETTES]
    L += ['\t.dw $0000 ' + ' '.join(rgb15(SPR[c]) for c in p) for p in SPR_PALETTES]
    L += ['imageFinPalettesEnd:']
    for name, l in lists.items():
        L += ['', 'imageFin_%s:' % name, '\t.db %d' % len(l)]
        L += ['\t.db $%02x $%02x $%02x $%02x' % (y + 16, x + 8, t, p) for y, x, t, p in l]
    open(os.path.join(dest, 'balladeImageFinData.s'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')

    if len(sys.argv) > 1:
        a = preview(('couple', 0, 0), ('note', 62, 62), ('gull1', 124, 30), ('gull2', 138, 20))
        b = preview(('bisou', 0, 0), ('coeur', 88, 62), ('coeur', 82, 48), ('gull2', 112, 26), ('gull1', 130, 12))
        signs = ['signe%s%d' % (l, max(int(k[7:]) for k in lists if k.startswith('signe' + l))) for l in ('Fr', 'En')]
        c = preview(('penche2', 0, 0), ('finFr', 0, 0), (signs[0], 0, 0), ('gull2', 60, 10))
        d = preview(('penche2', 0, 0), ('finEn', 0, 0), (signs[1], 0, 0), ('gull1', 30, 20))
        out = Image.new('RGB', (W * 4 * 2 + 8, H * 4 * 2 + 8))
        for n, im in enumerate((a, b, c, d)):
            out.paste(im.resize((W * 4, H * 4), 0), (n % 2 * (W * 4 + 8), n // 2 * (H * 4 + 8)))
        out.save(sys.argv[1])


if __name__ == '__main__':
    main()
