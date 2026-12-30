"""Le grand huit des Lynels (le 3e jeu du forain) : deux circuits vus de côté, trois rails qui montent, plongent et
font des loopings, la nuit, entre les étoiles. Le jeu : code/ages/balladeChariot.s ; les chariots : art/chariot.txt.

Un circuit (RIDES) est une suite de droites et de virages ; Link roule sur le rail du milieu, les deux autres sont à
RAIL points au-dessus et au-dessous. Le script en tire :
- le chemin, un point tous les STEP points de rail : où est le chariot, son angle, où est la caméra, la vitesse ;
- la carte (256 points de haut), en colonnes de 32 tuiles ; les colonnes et les tuiles pareilles ne sont écrites qu'une fois ;
- les chariots et Link, tournés dans 32 angles.
Lancé par build.sh.

Usage : python tools/make_chariot.py [DOSSIER]    (dans ce dossier : les circuits et des écrans, pour voir)
"""
import math
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISASM = os.path.join(ROOT, 'oracles-disasm')
RAIL, STEP, HEIGHT = 24, 2, 256
VIEW_W, VIEW_H = 160, 128           # l'écran, sans la barre du bas
LEAD, OVER = 84, 74                 # la place de Link dans l'écran, sur le plat
ANGLES = 32

# Les familles de couleurs du décor : la première est la nuit, partout
BG = [
    [(1, 0, 4), (12, 11, 20), (31, 26, 8), (31, 31, 31)],       # 0 la barre du bas
    [(4, 3, 13), (14, 2, 14), (31, 7, 21), (31, 23, 29)],        # 1 le rail du haut (rose)
    [(4, 3, 13), (14, 7, 2), (31, 20, 3), (31, 30, 18)],         # 2 le rail de Link (or)
    [(4, 3, 13), (1, 9, 16), (4, 22, 30), (23, 31, 31)],         # 3 le rail du bas (bleu)
    [(4, 3, 13), (8, 6, 18), (17, 17, 27), (31, 31, 31)],        # 4 les étoiles, le damier
    [(4, 3, 13), (7, 11, 21), (15, 23, 30), (31, 31, 31)],       # 5 les tours de miroirs, la station
    [(4, 3, 13), (31, 6, 22), (6, 27, 31), (31, 27, 6)],         # 6 les néons : leurs couleurs tournent
    [(4, 3, 13), (6, 16, 28), (29, 15, 3), (31, 26, 17)],        # 7 la planète
]
# Les sprites : 0 Link, 1 son chariot, 2 à 5 un Lynel (4, 3, 2, 1 coups à prendre), 6 touché, 7 les chocs (l'épée : 3)
OBJ = [
    [(31, 31, 31), (0, 0, 0), (2, 21, 8), (31, 26, 17)],
    [(31, 31, 31), (0, 0, 0), (28, 3, 4), (31, 27, 8)],
    [(31, 31, 31), (0, 0, 0), (4, 14, 31), (31, 26, 17)],
    [(31, 31, 31), (0, 0, 0), (9, 24, 6), (31, 26, 17)],
    [(31, 31, 31), (0, 0, 0), (31, 17, 0), (31, 26, 17)],
    [(31, 31, 31), (0, 0, 0), (31, 1, 5), (31, 26, 17)],
    [(31, 31, 31), (31, 10, 6), (31, 31, 31), (31, 31, 31)],
    [(31, 31, 31), (4, 5, 16), (18, 24, 31), (31, 31, 31)],
]

# --- Les pièces d'un circuit. L'angle : 0 à plat, positif : le nez en l'air
STEEP, GENTLE = math.radians(45), math.atan(.5)
R_STEEP = 32 / (math.sin(STEEP) - (1 - math.cos(STEEP)))                # (les pentes tombent juste sur les tuiles)
R_GENTLE = 16 / (math.sin(GENTLE) - 2 * (1 - math.cos(GENTLE)))
LOOP = 52


def flat(n):
    return [('line', n)]


def slope(h, angle, radius):
    """Monte de h points (descend : h < 0), le nez à angle"""
    sign = 1 if h > 0 else -1
    rest = (abs(h) - 2 * radius * (1 - math.cos(angle))) / math.sin(angle)
    assert rest >= 0, 'pente trop courte : %d' % h
    return [('arc', radius, sign * angle), ('line', rest), ('arc', radius, -sign * angle)]


def steep(h):
    assert h % 8 == 0
    return slope(h, STEEP, R_STEEP)


def gentle(h):
    assert h % 8 == 0
    return slope(h, GENTLE, R_GENTLE)


def loop(turns=1):
    return [('arc', LOOP, 2 * math.pi * turns)]


# Le départ : le rail du milieu à cette hauteur (y) ; les pièces ; T : une tour de miroirs, P : la planète, M : la station
RIDES = [
    (208, flat(448) + steep(136) + flat(96) + steep(-136) + flat(112) + loop() + flat(144) + gentle(72) + flat(32)
     + gentle(-72) + flat(112) + loop() + flat(144) + steep(96) + flat(48) + steep(-96) + flat(64) + steep(64) + flat(32)
     + steep(-64) + flat(112) + loop(2) + flat(144) + gentle(136) + flat(96) + steep(-136) + flat(112)
     + loop() + flat(144) + gentle(48) + flat(32) + gentle(-48) + flat(32) + gentle(48) + flat(32) + gentle(-48)
     + flat(144) + steep(120) + flat(64) + steep(-120) + flat(112) + loop(2) + flat(640)),
    (208, flat(448) + steep(144) + flat(64) + steep(-144) + flat(112) + loop(2) + flat(112) + steep(72)
     + flat(16) + steep(-72) + flat(32) + steep(72) + flat(16) + steep(-72) + flat(112) + loop() + flat(112)
     + gentle(144) + flat(64) + steep(-144) + flat(112) + loop(3) + flat(144)
     + gentle(56) + flat(16) + gentle(-56) + flat(16) + gentle(56) + flat(16) + gentle(-56) + flat(96) + steep(136)
     + flat(48) + steep(-64) + flat(48) + steep(64) + flat(48) + steep(-136) + flat(112) + loop() + flat(112) + steep(96)
     + flat(32) + steep(-96) + flat(112) + loop(2) + flat(120) + gentle(120) + flat(64) + steep(-120)
     + flat(112) + loop(2) + flat(640)),
]
START, FINISH = 304, 416            # Link part à START points ; l'arrivée est à FINISH points de la fin


class Track:
    def __init__(self, y, pieces):
        x, a, s = 0.0, 0.0, 0.0
        y = float(y)
        self.parts = []
        for piece in pieces:
            n = (-math.sin(a), -math.cos(a))
            if piece[0] == 'line':
                part = dict(kind='line', x=x, y=y, a=a, s=s, n=piece[1])
                x += piece[1] * math.cos(a)
                y -= piece[1] * math.sin(a)
                length = piece[1]
            else:
                _, r, turn = piece
                side = 1 if turn > 0 else -1
                cx, cy = x + n[0] * r * side, y + n[1] * r * side
                part = dict(kind='arc', x=x, y=y, a=a, s=s, r=r, turn=turn, cx=cx, cy=cy, side=side, n=abs(turn) * r)
                a += turn
                if abs(turn) > 6:
                    a -= turn
                n = (-math.sin(a), -math.cos(a))
                x, y = cx - n[0] * r * side, cy - n[1] * r * side
                length = part['n']
            x, y = (round(v * 4096) / 4096 for v in (x, y))
            self.parts.append(part)
            s += length
        self.length, self.width = s, int(math.ceil(x / 8)) * 8

    def at(self, s):
        for p in self.parts:
            if s < p['s'] + p['n']:
                break
        t = s - p['s']
        if p['kind'] == 'line':
            return p['x'] + t * math.cos(p['a']), p['y'] - t * math.sin(p['a']), p['a']
        a = p['a'] + t / p['r'] * p['side']
        return p['cx'] + math.sin(a) * p['r'] * p['side'], p['cy'] + math.cos(a) * p['r'] * p['side'], a % (2 * math.pi)


def smooth(values, sigma):
    k = np.arange(-int(sigma * 3), int(sigma * 3) + 1)
    w = np.exp(-(k / sigma) ** 2 / 2)
    v = np.concatenate([np.full(len(k) // 2, values[0]) - np.arange(len(k) // 2, 0, -1) * (values[1] - values[0]), values,
                        np.full(len(k) // 2, values[-1]) + np.arange(1, len(k) // 2 + 1) * (values[-1] - values[-2])])
    return np.convolve(v, w / w.sum(), 'valid')


def ride_path(track):
    """Par pas de STEP points : x, y, angle, la caméra, la vitesse (en 16es de point par image)"""
    n = int(track.length // STEP)
    pts = [track.at(k * STEP) for k in range(n)]
    xs, ys = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
    cam_x = np.maximum.accumulate(np.clip(np.round(smooth(xs, 50) - LEAD), 0, track.width - VIEW_W - 8))
    cam_y = np.clip(np.round(smooth(ys, 26) - OVER), 0, HEIGHT - VIEW_H)
    out, v = [], 2.6
    first_top = next(k for k in range(n) if ys[k] == ys.min() or ys[k] < ys[0] - 130)
    for k in range(n):
        s = k * STEP
        if s < 448:
            v = 2.4
        elif k < first_top:
            v = max(1.5, v - .02)               # la première montée : la chaîne, clac, clac
        else:
            goal = 2.2 + (ys[k] - 60) / 148 * 1.6
            v += (goal - v) * .02
        out.append((int(round(xs[k])), int(round(ys[k])), int(round(pts[k][2] / (2 * math.pi) * ANGLES)) % ANGLES,
                    int(cam_x[k]), int(cam_y[k]), int(round(v * 16))))
    return out


# --- Le décor
LETTERS = {'R': '####. #...# #...# ####. #.#.. #..#. #...#', 'U': '#...# #...# #...# #...# #...# #...# .###.',
           'B': '####. #...# #...# ####. #...# #...# ####.', 'I': '###.. .#... .#... .#... .#... .#... ###..',
           'M': '#...# ##.## #.#.# #.#.# #...# #...# #...#', '-': '..... ..... ..... .###. ..... ..... .....'}


def paint(track):
    w = track.width
    fam, idx = np.zeros((HEIGHT, w), np.uint8) + 4, np.zeros((HEIGHT, w), np.uint8)
    yy, xx = np.mgrid[0:HEIGHT, 0:w].astype(float)
    xx += .5
    yy += .5
    # les étoiles : quelques tuiles, semées
    dots = [[(2, 3, 3)], [(6, 1, 2), (1, 6, 2)], [(4, 5, 3), (4, 4, 2), (4, 6, 2), (3, 5, 2), (5, 5, 2)], [(1, 1, 2)], [(5, 6, 3), (2, 2, 1)]]
    for ty in range(HEIGHT // 8):
        for tx in range(w // 8):
            h = (tx * 7919 + ty * 104729 + tx * ty * 31) % 97
            if h < 26:
                for x, y, c in dots[h % 5]:
                    idx[ty * 8 + y, tx * 8 + x] = c

    def put(x, y, f, c):
        if 0 <= x < w and 0 <= y < HEIGHT:
            fam[y, x], idx[y, x] = f, c

    # la planète et la station, là où le circuit laisse le ciel libre
    def planet(x0, y0, r=22):
        for y in range(y0 - 24, y0 + 24):
            for x in range(x0 - 24, x0 + 24):
                d = math.hypot(x + .5 - x0, y + .5 - y0)
                if d < 24:
                    put(x, y, 7, 0)
                if d < r:
                    u, v = x - x0, y - y0
                    land = math.sin(u / 5 + v / 9) + math.sin(v / 4 - u / 11 + 1) + .5 * math.sin(u / 2.3 + v / 3) > .35
                    put(x, y, 7, 3 if d > r - 1.5 and u + v < 0 else 2 if land else 1)

    STATION = ('................##................', '.33.33.33......1331......33.33.33.', '.22.22.22......1221......22.22.22.',
               '.22.22.22......1221......22.22.22.', '.22.22.22....11111111....22.22.22.', '1111111111111123322111111111111111',
               '1111111111111122332111111111111111', '.22.22.22....11111111....22.22.22.', '.22.22.22......1221......22.22.22.',
               '.22.22.22...222222222222.22.22.22.', '.33.33.33...233223322332.33.33.33.', '............222222222222..........',
               '...............1331...............', '...............1221...............', '................11................', '..................................')

    def station(x0, y0):
        for y, line in enumerate(STATION):
            for x, c in enumerate(line.ljust(40, '.')):
                put(x0 + x, y0 + y, 5, 0 if c == '.' else 3 if c == '#' else int(c))

    # une tour de miroirs : des facettes, trois anneaux de néon
    def tower(x0, width, top):
        for y in range(top, HEIGHT):
            for k in range(width):
                u = (k + .5) / width
                c = 1 if u < .13 or u > .84 else 3 if .3 < u < .5 else 2
                if k % 8 == 7 or y % 8 == 7:
                    c = 1
                if y - top < 4 and abs(u - .5) > .5 - (4 - (y - top)) / width - .02:
                    c = 0
                put(x0 + k, y, 5, c)
        for band in range(top + 16, HEIGHT - 8, 48):
            for y in range(band, band + 8):
                for k in range(width):
                    put(x0 + k, y, 6, 0 if y in (band, band + 7) else 1 + (k + y) // 4 % 3)

    ys = np.array([track.at(s)[1] for s in range(0, int(track.length), 8)])
    xs = np.array([track.at(s)[0] for s in range(0, int(track.length), 8)])
    loops = [p['cx'] for p in track.parts if p['kind'] == 'arc' and abs(p['turn']) > 6]

    def room(x0, x1):
        near = ys[(xs >= x0 - 32) & (xs <= x1 + 32)]
        return near.min() if len(near) else HEIGHT
    # (à droite du départ, puis le long du circuit)
    k = 0
    x = 512
    while x < w - 700:
        free = room(x, x + 64)
        if free > 150 and all(abs(x + 32 - c) > 130 for c in loops):
            (planet(x + 32, int(free) - 104) if k % 2 else station(x // 8 * 8, int(free) // 8 * 8 - 112))
            k += 1
            x += 520
        x += 32
    for x in range(560, w - 700, 32):
        # (sous les hauteurs : les tours de miroirs)
        if room(x, x + 32) < 130 and room(x, x + 32) > 60 and x // 32 % 5 == 0 and all(abs(x + 16 - c) > 130 for c in loops):
            low = ys[(xs >= x - 32) & (xs <= x + 64)].max()
            if low < 175:
                tower(x, 32, int(low) // 8 * 8 + 48)

    # les piliers, sous le rail du bas
    for x in range(48, w, 96):
        if any(abs(x - c) < 100 for c in loops):
            continue
        low = ys[(xs >= x - 6) & (xs <= x + 6)]
        if len(low):
            for y in range(int(low.max()) + RAIL + 2, HEIGHT):
                for k in range(6):
                    put(x + 1 + k, y, 3, (1, 2, 1, 1, 1, 1)[k] if (y + k) % 8 else 0)

    # les rails : deux tubes et leur treillis ; les loopings d'abord, le reste par-dessus
    def profile(o, phase, rail, mask):
        """o : à combien de points au-dessus du rail ; phase : où l'on est dans le treillis (0 à 1)"""
        zig = np.abs(phase * 2 - 1) * 3
        colour = np.select([(o >= 0) & (o < 1), (o >= -1) & (o < 0), (o >= -5) & (o < -4), (o >= -4) & (o < -1) & (np.abs(-1 - o - zig) < .8)],
                           [3, 2, 2, 1], 0)
        inside = mask & (o >= -5) & (o < 1)
        put_at = inside & (colour > 0)
        fam[put_at], idx[put_at] = rail, colour[put_at]
        hole = inside & (colour == 0)
        idx[hole] = 0

    for loops_first in (True, False):
        for p in track.parts:
            is_loop = p['kind'] == 'arc' and abs(p['turn']) > 6
            if is_loop != loops_first:
                continue
            for rail, off in ((1, RAIL), (2, 0), (3, -RAIL)):
                if p['kind'] == 'line':
                    c, s = math.cos(p['a']), math.sin(p['a'])
                    x0, x1 = p['x'] - 40, p['x'] + p['n'] * c + 40
                    a, b = max(0, int(x0)), min(w, int(x1))
                    X, Y = xx[:, a:b], yy[:, a:b]
                    along = (X - p['x']) * c - (Y - p['y']) * s
                    o = -(X - p['x']) * s - (Y - p['y']) * c - off
                    mask = (along >= -1e-6) & (along < p['n'] + 1e-6)
                    phase = (X % 8) / 8
                else:
                    reach = p['r'] + 40
                    a, b = max(0, int(p['cx'] - reach)), min(w, int(p['cx'] + reach))
                    X, Y = xx[:, a:b], yy[:, a:b]
                    dx, dy = X - p['cx'], Y - p['cy']
                    r = np.hypot(dx, dy)
                    o = (p['r'] - r) * p['side'] - off
                    # l'angle du rail à cet endroit
                    ang = np.arctan2(dx * p['side'], dy * p['side'])
                    here = p['r'] - off * p['side']
                    if is_loop:
                        mask = np.ones_like(X, bool)
                        count = round(2 * math.pi * here / 8 / 4) * 4
                    else:
                        lo, hi = sorted((p['a'], p['a'] + p['turn']))
                        mask = (ang >= lo - 1e-6) & (ang <= hi + 1e-6) & (r < p['r'] + 40)
                        count = 2 * math.pi * here / 8
                    phase = np.abs(ang) / (2 * math.pi) * count % 1
                sub_f, sub_i = fam[:, a:b], idx[:, a:b]
                keep_f, keep_i = fam, idx
                fam, idx = sub_f, sub_i
                profile(o, phase, rail, mask)
                fam, idx = keep_f, keep_i

    # le quai du départ : « RUBI-MIR » en néons ; l'arrivée : un damier
    text, x0 = 'RUBI-MIR', 200
    for y in range(120, 144):
        for x in range(x0 - 8, x0 + 104):
            edge = y in (120, 143) or x in (x0 - 8, x0 + 103)
            put(x, y, 6, (1 + (x + y) // 4 % 3) if edge else 0)
    for i, ch in enumerate(text):
        for y, line in enumerate(LETTERS[ch].split()):
            for x, c in enumerate(line):
                if c == '#':
                    for q in range(4):
                        put(x0 + i * 12 + x * 2 + q % 2, 125 + y * 2 + q // 2, 6, 1 + i % 3)
    end = int(round(track.at(track.length - FINISH)[0])) // 8 * 8
    for y in range(128, HEIGHT):
        for x in range(16):
            if idx[y, end + x] == 0 or fam[y, end + x] == 4:
                put(end + x, y, 4, 3 if (x // 4 + y // 4) % 2 else 1)
    return fam, idx


class Tiles:
    """Les tuiles du décor : une seule fois chacune, tournées ou non"""
    def __init__(self):
        self.look, self.list = {}, []

    def add(self, cell):
        a = np.asarray(cell, np.uint8)
        for flag, same in ((0, a), (0x20, a[:, ::-1]), (0x40, a[::-1]), (0x60, a[::-1, ::-1])):
            if same.tobytes() in self.look:
                return self.look[same.tobytes()], flag
        n = self.look[a.tobytes()] = len(self.list)
        self.list.append(a)
        return n, 0


def columns(fam, idx, tiles):
    """Les colonnes de la carte : (tuiles, attributs) ; une tuile n'a qu'une famille : celle qu'on y voit le plus"""
    out = []
    for tx in range(fam.shape[1] // 8):
        col, att = [], []
        for ty in range(HEIGHT // 8):
            f, i = fam[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8], idx[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].copy()
            seen = np.bincount(f[i > 0].ravel(), minlength=8)
            rails = seen[1:4].sum()
            pal = int(1 + seen[1:4].argmax()) if rails else int(seen.argmax()) if seen.sum() else 4
            if rails:
                i[f == 4] = 0       # (pas d'étoile contre un rail)
            n, flag = tiles.add(i)
            col.append(n)
            att.append(flag | pal)
        out.append((tuple(col), tuple(att)))
    return out


# --- Les sprites
def cells(name):
    rows = [l.rstrip('\n') for l in open(os.path.join(ROOT, 'art', name), encoding='utf-8') if l.strip() and l[0] != '#']
    assert len(rows) % 16 == 0 and all(len(r) == 16 for r in rows), name
    return [np.array([['.krw'.index(c) for c in r] for r in rows[k:k + 16]], np.uint8) for k in range(0, len(rows), 16)]


def scale2(a):
    p = np.pad(a, 1, mode='edge')
    up, down, left, right, me = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:], p[1:-1, 1:-1]
    out = np.repeat(np.repeat(me, 2, 0), 2, 1)
    out[0::2, 0::2] = np.where((left == up) & (left != down) & (up != right), up, me)
    out[0::2, 1::2] = np.where((up == right) & (up != left) & (right != down), right, me)
    out[1::2, 0::2] = np.where((down == left) & (down != right) & (left != up), left, me)
    out[1::2, 1::2] = np.where((right == down) & (right != up) & (down != left), right, me)
    return out


def turned(cell, k):
    """L'image, tournée de k 32es de tour (le nez en l'air)"""
    k %= ANGLES
    if k % 8 == 0:
        return np.rot90(cell, k // 8)
    big = scale2(scale2(scale2(cell)))
    a = 2 * math.pi * k / ANGLES
    out = np.zeros((16, 16), np.uint8)
    for y in range(16):
        for x in range(16):
            votes = np.zeros(4)
            for sy in (-.25, .25):
                for sx in (-.25, .25):
                    dx, dy = x + sx - 7.5, y + sy - 7.5
                    u, v = dx * math.cos(a) - dy * math.sin(a) + 7.5, dx * math.sin(a) + dy * math.cos(a) + 7.5
                    iu, iv = int((u + .5) * 8), int((v + .5) * 8)
                    votes[big[iv, iu] if 0 <= iu < 128 and 0 <= iv < 128 else 0] += 1
            votes[1] += .1
            out[y, x] = votes.argmax()
    return out


def link_cells():
    """Link dans son chariot : devant, en haut, derrière, en bas ; puis le même coup d'épée"""
    im = np.array(Image.open(os.path.join(DISASM, 'gfx', 'common', 'spr_link.png')).convert('L')) // 85
    cell = lambda c, r: im[r * 16:r * 16 + 16, c * 16:c * 16 + 16].astype(np.uint8)
    left, up, down = cell(2, 0), cell(0, 0), cell(0, 1)
    return [left[:, ::-1], up, left, down, cell(5, 9)[:, ::-1], cell(1, 9), cell(5, 9), cell(3, 9)]


# L'épée (à plat, la pointe à droite), les chocs, la couronne, la tête de Link (la barre du bas)
SWORD = ('................', '................', '................', '................', '................', '..kkk...........',
         '.krrrkkkkkkkkk..', 'krrwrkwwwwwwwwk.', 'krwwwwwwwwwwwwwk', 'krrwrkwwwwwwwwk.', '.krrrkkkkkkkkk..', '..kkk...........',
         '................', '................', '................', '................')
CROWN = ('................', '................', '.......kk.......', '......krrk......', '.kk...krrk...kk.', 'krrk.krwwrk.krrk', 'krrrkkrwwrkkrrrk',
         '.krrrrwwwwrrrrk.', '.krwrrwwwwrrwrk.', '.krwwrwwwwrwwrk.', '.krwwwwwwwwwwrk.', '.krrrrrrrrrrrrk.', '.kkkkkkkkkkkkkk.', '.krwrkrwrkrwrrk.',
         '.kkkkkkkkkkkkkk.', '................')
HEAD = ('........', '........', '..kkkk..', '.krrrrk.', 'krrrrrrk', 'krwwwwrk', 'kwwwwwwk', 'kwkwwkwk', 'kwkwwkwk', 'kwwwwwwk', '.kwwwwk.', '..kkkk..',
        '........', '........', '........', '........')
LYNEL_FACE = ('................', '..k..........k..', '.kwk........kwk.', '.kwwk.kkkk.kwwk.', '..kwwkkkkkkwwk..', '...kkkkkkkkkk...', '..kkkrrrrrrkkk..',
              '..kkrkrrrrkrkk..', '..kkrwkrrkwrkk..', '..kkrrrrrrrrkk..', '..kkrrwwwwrrkk..', '...kkrwkkwrkk...', '....kkrwwrkk....', '.....kkkkkk.....',
              '................', '................')
DIGITS = ('.####. ##..## ##..## ##..## ##..## ##..## ##..## ##..## ##..## .####.', '..##.. .###.. ..##.. ..##.. ..##.. ..##.. ..##.. ..##.. ..##.. .####.',
          '.####. ##..## ....## ....## ...##. ..##.. .##... ##.... ##.... ######', '.####. ##..## ....## ....## ..###. ....## ....## ....## ##..## .####.',
          '....## ...### ..#### .##.## ##..## ##..## ###### ....## ....## ....##', '###### ##.... ##.... #####. ....## ....## ....## ....## ##..## .####.',
          '.####. ##..## ##.... ##.... #####. ##..## ##..## ##..## ##..## .####.', '###### ....## ....## ...##. ...##. ..##.. ..##.. .##... .##... .##...',
          '.####. ##..## ##..## ##..## .####. ##..## ##..## ##..## ##..## .####.', '.####. ##..## ##..## ##..## .##### ....## ....## ....## ##..## .####.')
HUD_TILE = 448                      # les tuiles de la barre du bas : les 64 dernières
OUT = os.path.join(DISASM, 'data', 'ages', 'chariot')


def art(lines, letters='.krw'):
    return np.array([[letters.index(c) for c in l] for l in lines], np.uint8)


def digit(n, light=2):
    """8 x 16 : un chiffre, son bord"""
    a = np.zeros((16, 8), np.uint8)
    for y, line in enumerate(DIGITS[n].split()):
        for x, c in enumerate(line):
            if c == '#':
                a[3 + y, 1 + x] = light
    return a


def big_digit(n):
    """16 x 16, en sprite : le chiffre deux fois plus large, un contour noir"""
    a = np.zeros((18, 18), np.uint8)
    for y, line in enumerate(DIGITS[n].split()):
        for x, c in enumerate(line):
            if c == '#':
                a[4 + y, 3 + 2 * x:5 + 2 * x] = 3
    edge = np.zeros_like(a, bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            edge |= np.roll(np.roll(a, dy, 0), dx, 1) > 0
    a[edge & (a == 0)] = 1
    return a[1:17, 1:17]


def tile_bytes(a):
    """Une image (de 8 en 8) : ses tuiles, de haut en bas puis de gauche à droite (l'ordre des sprites 8 x 16)"""
    out = bytearray()
    for tx in range(a.shape[1] // 8):
        for y in range(a.shape[0]):
            row = a[y, tx * 8:tx * 8 + 8]
            out.append(sum(int(v & 1) << (7 - k) for k, v in enumerate(row)))
            out.append(sum(int(v >> 1) << (7 - k) for k, v in enumerate(row)))
    return bytes(out)


def rgb16(colours):
    return '\t.dw ' + ' '.join('$%04x' % (r | g << 5 | b << 10) for r, g, b in colours)


def signed(v):
    v = int(round(v))
    assert -128 <= v < 128
    return v & 255


def write_game(rides):
    os.makedirs(OUT, exist_ok=True)
    text, chunks = [], []

    def save(name, data):
        path = os.path.join(OUT, name + '.bin')
        if not os.path.exists(path) or open(path, 'rb').read() != data:
            open(path, 'wb').write(data)

    def cut(name, data):
        """En morceaux de 8 Ko, chacun dans sa section ; et la table de leurs places"""
        save(name, data)
        names = []
        for k in range(0, len(data), 0x2000):
            label = 'chariot_%s_%d' % (name, k // 0x2000)
            chunks.append('\t m_section_superfree Ballade_Chariot_%s_%d ALIGN $10\n%s:\n\t\t.incbin "data/ages/chariot/%s.bin" SKIP $%x READ $%x\n\t.ends'
                          % (name, k // 0x2000, label, name, k, min(0x2000, len(data) - k)))
            names.append(label)
        text.append('chariot_%s:' % name)
        text.extend('\t.db :%s\n\t.dw %s' % (n, n) for n in names)

    # la barre du bas
    hud = [np.zeros((16, 8), np.uint8)] + [digit(n) for n in range(10)]
    crown = np.array([0, 1, 2, 3], np.uint8)[art(CROWN)]
    face = art(LYNEL_FACE)
    line = np.zeros((16, 8), np.uint8)
    line[8, :], line[9, :] = 2, 1
    flag = line.copy()
    flag[2:12, 1] = 3
    for y in range(2, 7):
        for x in range(2, 8):
            flag[y, x] = 3 if (x // 2 + y // 2) % 2 else 1
    hud_places = {'BLANK': 0, 'DIGITS': 2, 'CROWN': 22, 'FACE': 26, 'LINE': 30, 'FLAG': 32}
    hud_bytes = b''.join(tile_bytes(a) for a in hud + [crown, face, line, flag])
    assert len(hud_bytes) // 16 == 34

    finishes = []
    for n, (track, path, fam, idx, cols, tiles) in enumerate(rides):
        assert len(tiles.list) <= HUD_TILE, 'chariot : trop de tuiles'
        data = b''.join(tile_bytes(t) for t in tiles.list).ljust(HUD_TILE * 16, b'\0') + hud_bytes.ljust(64 * 16, b'\0')
        cut('tiles%d' % (n + 1), data)
        cut('path%d' % (n + 1), b''.join(bytes([x & 255, x >> 8, y, a, cx & 255, cx >> 8, cy, v]) for x, y, a, cx, cy, v in path))
        cut('map%d' % (n + 1), b''.join(bytes([(t + 0x80) & 255 for t in c]) + bytes([f | (8 if t > 255 else 0) for t, f in zip(c, a)]) for c, a in cols))
        finishes.append((int((track.length - FINISH) // STEP), len(cols)))

    # les sprites
    lynel, link = cells('chariot.txt'), link_cells()
    save('lynels', b''.join(tile_bytes(turned(lynel[c], k)) for c in (0, 2) for k in range(16)))
    misc = [np.zeros((16, 16), np.uint8)] * 3 + [lynel[6], lynel[7]] + [big_digit(n) for n in range(1, 10)] + [art(CROWN), art(HEAD)]
    save('misc', b''.join(tile_bytes(a) for a in misc).ljust(0x800, b'\0'))
    save('cart', b''.join(tile_bytes(turned(lynel[5], k)) for k in range(ANGLES)))
    save('sword', b''.join(tile_bytes(turned(art(SWORD), k)) for k in range(ANGLES)))
    for name in ('lynels', 'misc', 'cart', 'sword'):
        size = os.path.getsize(os.path.join(OUT, name + '.bin'))
        chunks.append('\t m_section_superfree Ballade_Chariot_%s ALIGN $10\nchariot_%s:\n\t\t.incbin "data/ages/chariot/%s.bin" SKIP 0 READ $%x\n\t.ends' % (name, name, name, size))
    cut('link', b''.join(tile_bytes(turned(c, k)) for c in link for k in range(ANGLES)))

    head = ['; Généré par tools/make_chariot.py (ne pas modifier à la main) : le grand huit des Lynels']
    head += ['.define CHARIOT_%s $%02x' % (k, (HUD_TILE + v + 0x80) & 255) for k, v in hud_places.items()]
    head += ['.define CHARIOT_START %d' % (START // STEP), '']
    body = ['chariotFinish:'] + ['\t.dw %d' % f for f, _ in finishes] + ['chariotColumns:'] + ['\t.dw %d' % c for _, c in finishes]
    # (la barre : l'arrivée est à 80 points du départ)
    body += ['chariotProgress:', '\t.db ' + ' '.join('%d' % round(80 * 256 / (f / 32)) for f, _ in finishes)]
    body += ['', '; Où est le centre d\'une image, par angle (x, y) : un Lynel sur chaque rail, le chariot de Link, Link', 'chariotOffsets:']
    for up in (RAIL + 8, 8, -RAIL + 8, 7, 16):
        row = [v for k in range(ANGLES) for v in (signed(-math.sin(2 * math.pi * k / ANGLES) * up), signed(-math.cos(2 * math.pi * k / ANGLES) * up))]
        body.append('\t.db ' + ' '.join('$%02x' % v for v in row))
    body += ['; Le milieu de l\'épée, par angle', 'chariotSwordOffsets:',
             '\t.db ' + ' '.join('$%02x' % v for k in range(ANGLES) for v in (signed(math.cos(2 * math.pi * k / ANGLES) * 15), signed(-math.sin(2 * math.pi * k / ANGLES) * 15)))]
    quarter = [0 if k <= 4 or k >= 28 else 1 if k < 12 else 2 if k <= 20 else 3 for k in range(ANGLES)]
    body += ['; De combien de quarts de tour le chariot est tourné (45 degrés : pas encore)', 'chariotQuarters:', '\t.db ' + ' '.join('%d' % q for q in quarter)]
    body += ['chariotBgPalettes:'] + [rgb16(p) for p in BG] + ['chariotObjPalettes:'] + [rgb16(p) for p in OBJ]
    for name, lines in (('balladeChariotData', head + body + [''] + text), ('balladeChariotGfx', head[:1] + chunks)):
        path, data = os.path.join(DISASM, 'code', 'ages', name + '.s'), '\n'.join(lines) + '\n'
        if not os.path.exists(path) or open(path, encoding='utf-8').read() != data:
            open(path, 'w', encoding='utf-8', newline='\n').write(data)


def preview(folder, rides):
    os.makedirs(folder, exist_ok=True)
    rgb = (np.array(BG) * 255 // 31).astype(np.uint8)
    lynel, link = cells('chariot.txt'), link_cells()
    for n, (track, path, fam, idx) in enumerate(rides):
        # (le circuit entier, en bandes)
        pic = rgb[fam, idx]
        band = 1600
        rows = [np.pad(pic[:, k:k + band], ((0, 6), (0, max(0, band - (track.width - k))), (0, 0))) for k in range(0, track.width, band)]
        Image.fromarray(np.concatenate(rows)).save(os.path.join(folder, 'circuit%d.png' % (n + 1)))
        shots = []
        for s in np.linspace(START, track.length - FINISH, 24):
            x, y, a, cx, cy, _ = path[int(s // STEP)]
            scr = pic[cy:cy + VIEW_H, cx:cx + VIEW_W].copy()

            def stamp(cell, px, py, pal):
                for v in range(16):
                    for u in range(16):
                        q, X, Y = cell[v, u], int(round(px)) - 8 + u, int(round(py)) - 8 + v
                        if q and 0 <= X < VIEW_W and 0 <= Y < VIEW_H:
                            scr[Y, X] = np.array(OBJ[pal][q]) * 255 // 31

            def place(d, rail, up):
                x, y, a, *_ = path[int((s + d) // STEP)]
                t = a / ANGLES * 2 * math.pi
                o = (1 - rail) * RAIL + up
                return x - math.sin(t) * o - cx, y - math.cos(t) * o - cy, a
            for i, (d, rail) in enumerate(((-6, 0), (-30, 0), (10, 2), (-28, 1), (-52, 1), (-40, 2), (-60, 0), (44, 0))):
                px, py, a = place(d, rail, 8)
                stamp(turned(lynel[2 if i in (2,) else 0], a), px, py, 2 + i % 4)
            px, py, a = place(0, 1, 15)
            stamp(turned(link[2], a), px, py, 0)
            px, py, a = place(0, 1, 7)
            stamp(turned(lynel[5], a), px, py, 1)
            shots.append(scr)
        sheet = np.concatenate([np.concatenate([np.pad(z, ((0, 4), (0, 4), (0, 0))) for z in shots[r:r + 6]], 1) for r in range(0, 24, 6)])
        Image.fromarray(sheet).resize((sheet.shape[1] * 2, sheet.shape[0] * 2), 0).save(os.path.join(folder, 'ecrans%d.png' % (n + 1)))


def main():
    rides = []
    for y, pieces in RIDES:
        tiles = Tiles()
        tiles.add(np.zeros((8, 8), np.uint8))
        track = Track(y, pieces)
        path = ride_path(track)
        fam, idx = paint(track)
        cols = columns(fam, idx, tiles)
        rides.append((track, path, fam, idx, cols, tiles))
        time = sum(STEP * 16 / p[5] for p in path[START // STEP:int((track.length - FINISH) // STEP)]) / 60
        print('circuit : %d points, %d de large, %.0f s, %d colonnes (%d différentes), %d tuiles en tout'
              % (track.length, track.width, time, len(cols), len(set(cols)), len(tiles.list)))
    if len(sys.argv) > 1:
        preview(sys.argv[1], [r[:4] for r in rides])
        return
    write_game(rides)


if __name__ == '__main__':
    main()
