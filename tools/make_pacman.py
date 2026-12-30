"""PAC-LINK, le jeu d'arcade de Tarkin (code/ages/balladePac.s) : ses labyrinthes, ses couleurs, ses petites images.

Un labyrinthe (art/pacman.txt) tient en entier sur l'écran : 19 x 17 cases de 8 points, et une rangée pour la barre. Les
murs sont un trait au milieu des cases, arrondi aux coins : Link et les Lynels (16 points) passent dans un couloir
de 8. Le script vérifie les tracés, dessine les murs, et prend Link et les Lynels dans les images du jeu.
Écrit data/ages/pacman/*.bin et code/ages/balladePacData.s. Lancé par build.sh.

Usage : python tools/make_pacman.py [DOSSIER]    (dans ce dossier : les trois labyrinthes, pour voir)
"""
import os
import sys

import numpy as np
from PIL import Image

from make_chariot import DISASM, ROOT, big_digit, rgb16, tile_bytes

OUT = os.path.join(DISASM, 'data', 'ages', 'pacman')
W, H = 19, 17
PEN_ROW, DOOR = 9, (9, 8)
START = (9, 15)
# Les tuiles du décor : jusqu'à GEM on y passe ; à partir de WALL, les murs
FLOOR, DOT, GEM, DOOR_TILE, DIGITS, RUPEE, PIECE_OFF, PIECE_ON, HEART_OFF, HEART_ON, WALL = 0, 1, 2, 3, 4, 14, 15, 16, 17, 18, 24

BLACK = (0, 0, 0)
# Par labyrinthe : les murs (le fond, le bord sombre du trait, le trait, l'intérieur des gros murs), puis les rubis
WALLS = [
    [BLACK, (3, 6, 24), (8, 14, 31), (1, 1, 6)],
    [BLACK, (2, 15, 9), (8, 28, 15), (0, 4, 3)],
    [BLACK, (20, 3, 8), (31, 11, 11), (5, 0, 3)],
]
RUPEES = [
    [BLACK, (2, 16, 6), (10, 28, 10), (29, 31, 26)],
    [BLACK, (22, 3, 4), (31, 9, 9), (31, 28, 26)],
    [BLACK, (4, 9, 26), (11, 20, 31), (28, 31, 31)],
]
BG = [
    WALLS[0],
    RUPEES[0],
    [BLACK, (26, 15, 0), (31, 25, 3), (31, 31, 20)],    # 2 les morceaux de Triforce (ils brillent)
    [BLACK, (31, 15, 22), (31, 24, 28), (31, 31, 31)],  # 3 la porte
    [BLACK, (26, 15, 0), (31, 25, 3), (31, 31, 31)],    # 4 la barre : les chiffres, les morceaux ramassés
    [BLACK, (8, 6, 9), (31, 4, 6), (31, 24, 24)],       # 5 la barre : les cœurs
    [BLACK] * 4,
    [(31, 31, 31)] * 4,                                 # 7 les murs quand ils clignotent
]
SKIN = (31, 26, 17)
OBJ = [
    [BLACK, BLACK, (2, 21, 8), SKIN],                   # 0 Link
    [BLACK, (20, 8, 0), (31, 24, 2), (31, 31, 24)],     # 1 Link qui brille
    [BLACK, (12, 0, 2), (31, 3, 5), SKIN],              # 2 à 5 les Lynels : le rouge, le rose, le bleu, l'orange (leur
    [BLACK, (14, 3, 9), (31, 14, 24), SKIN],            # noir, sur le fond noir, devient une ombre de leur couleur)
    [BLACK, (0, 5, 14), (5, 21, 31), SKIN],
    [BLACK, (13, 5, 0), (31, 17, 0), SKIN],
    [BLACK, (3, 3, 20), (6, 9, 31), (31, 31, 31)],      # 6 ils ont peur
    [BLACK, (22, 5, 5), (31, 31, 31), (31, 12, 12)],    # 7 plus pour longtemps ; les yeux, les chiffres
]

DOT_ART = ('........', '........', '...#....', '..#o#...', '..#w#...', '..#o#...', '...#....', '........')
GEM_ART = ('........', '...oo...', '...ww...', '..owwo..', '..owwo..', '.owwwwo.', '.owwwwo.', '########')
RUPEE_ART = ('...#....', '..#o#...', '.#owo#..', '.#owo#..', '.#owo#..', '.#owo#..', '..#o#...', '...#....')
HEART_ART = ('........', '.##.##..', '#ww#oo#.', '#woooo#.', '#ooooo#.', '.#ooo#..', '..#o#...', '...#....')
SMALL = ('.###. #...# #..## #.#.# ##..# #...# .###.', '..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.', '.###. #...# ....# ..##. .#... #.... #####',
         '.###. #...# ....# ..##. ....# #...# .###.', '...#. ..##. .#.#. #..#. ##### ...#. ...#.', '##### #.... ####. ....# ....# #...# .###.',
         '.###. #.... ####. #...# #...# #...# .###.', '##### ....# ...#. ..#.. ..#.. .#... .#...', '.###. #...# #...# .###. #...# #...# .###.',
         '.###. #...# #...# .#### ....# ...#. .##..')
# Un Lynel battu : il ne reste que ses yeux et ses cornes, qui rentrent à l'enclos
EYES = ('................', '................', '..o..........o..', '..oo........oo..', '...oo......oo...', '................', '...ooo....ooo...', '..ooooo..ooooo..',
        '..ooooo..ooooo..', '..oowwo..oowwo..', '..oowwo..oowwo..', '...ooo....ooo...', '................', '................', '................', '................')
STAR = ('................', '.......oo.......', '.......oo.......', '..o....oo....o..', '...oo..oo..oo...', '....oo....oo....', '................', '.ooooo....ooooo.',
        '.ooooo....ooooo.', '................', '....oo....oo....', '...oo..oo..oo...', '..o....oo....o..', '.......oo.......', '.......oo.......', '................')


# Un Lynel de profil : celui du jeu fait 24 points de large ; ici 16, ses deux pas (. l'ombre, o sa couleur, # sa peau)
SIDE = ('   . . ....     ', '   .......#..   ', '    .....#o.  ..', ' ....#o..oo. .oo', ' ..o##o..o.  .o.', ' .oooo..oo. .o. ', ' .ooooooo.o..o. ', '  ..ooo..oooo.  ',
        '.......oo.oo#.. ', '.#####.oooo..o. ', ' .####.oo.oo.o. ', '  ......oooooo. ')
LEGS = (('     ..ooo..oo. ', '     .oo. .ooo. ', '     .##.  .##. ', '     ....  .... '), ('    .ooo...oo.  ', '    .##.  .oo.  ', '    ....  .##.  '))


def mazes():
    text = open(os.path.join(ROOT, 'art', 'pacman.txt'), encoding='utf-8').read().split('\n')
    start = next(i for i, l in enumerate(text) if set(l) == {'#'})
    out = [m.split('\n') for m in '\n'.join(text[start:]).rstrip('\n').split('\n\n')]
    for n, m in enumerate(out, 1):
        check(n, m)
    return out


def check(n, m):
    def need(ok, what):
        if not ok:
            sys.exit('art/pacman.txt, labyrinthe %d : %s' % (n, what))
    need(len(m) == H and all(len(r) == W for r in m), 'il faut %d x %d cases' % (W, H))
    need(all(r == r[::-1] for r in m), 'pas symétrique')
    need(sum(r.count('o') for r in m) == 3, 'il faut trois morceaux de Triforce')
    need(m[START[1]][START[0]] == 'L' and m[DOOR[1]][DOOR[0]] == '-' and m[DOOR[1] - 1][DOOR[0]] == '.' and m[PEN_ROW][6:13] == '#ppppp#', "l'enclos et Link ont leur place")

    def way(x, y):
        return m[y][x % W] in '.oL' or (x % W in (0, W - 1) and y == PEN_ROW)
    cells = [(x, y) for y in range(H) for x in range(W) if way(x, y)]
    for x, y in cells:
        need(sum(way(x + a, y + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) >= 2, 'un cul-de-sac en %d,%d' % (x, y))
        need(not (way(x + 1, y) and way(x, y + 1) and way(x + 1, y + 1)), 'trop large en %d,%d' % (x, y))
    seen, todo = {cells[0]}, [cells[0]]
    while todo:
        x, y = todo.pop()
        for c in (((x + 1) % W, y), ((x - 1) % W, y), (x, y + 1), (x, y - 1)):
            if c not in seen and way(*c):
                seen.add(c)
                todo.append(c)
    need(len(seen) == len(cells), 'une partie est coupée du reste')


def small(lines, letters='.#ow'):
    return np.array([[letters.index(c) for c in r] for r in lines], np.uint8)


def small_digit(n):
    a = np.zeros((8, 8), np.uint8)
    for y, line in enumerate(SMALL[n].split()):
        for x, c in enumerate(line):
            a[y, x + 1] = 3 if c == '#' else 0
    return a


def walls(m):
    """(H*8, W*8) : 0 le fond, 1 le bord du trait, 2 le trait, 3 l'intérieur"""
    way = np.array([[c in '.oLp-' for c in r] for r in m])
    # (les bouts de la rangée 9 sont des passages ; dehors, sinon, il n'y a rien à longer)
    way[PEN_ROW, 0] = way[PEN_ROW, -1] = True
    big = np.pad(way, 1)
    big[PEN_ROW + 1, 0] = big[PEN_ROW + 1, -1] = True
    ys, xs = np.nonzero(big)
    a = np.zeros((H * 8, W * 8), np.uint8)
    for y in range(H * 8):
        for x in range(W * 8):
            if way[y // 8, x // 8]:
                continue
            px, py = x + 8.5, y + 8.5
            dx = np.maximum(np.maximum(xs * 8 - px, px - xs * 8 - 8), 0)
            dy = np.maximum(np.maximum(ys * 8 - py, py - ys * 8 - 8), 0)
            d = np.sqrt(dx * dx + dy * dy).min()
            a[y, x] = 0 if d < 3 else 2 if d < 4 else 1 if d < 5 else 3
    return a


def points(n):
    """Ce que rapporte un Lynel : 5, 10, 20, 50"""
    a = np.zeros((16, 16), np.uint8)
    text = str(n)
    left = 8 - 3 * len(text)
    for k, c in enumerate(text):
        for y, line in enumerate(SMALL[int(c)].split()):
            for x, v in enumerate(line):
                if v == '#':
                    a[4 + y, left + 6 * k + x] = 2
    return a


def sprites():
    """Les images de 16 x 16, dans l'ordre des PACSPR_... de balladePac.s"""
    link = np.array(Image.open(os.path.join(DISASM, 'gfx', 'common', 'spr_link.png')).convert('L')) // 85
    lynel = np.array(Image.open(os.path.join(DISASM, 'gfx_compressible', 'common', 'spr_lynel.png')).convert('L')) // 85

    def cell(im, c, r):
        return im[r * 16:r * 16 + 16, c * 16:c * 16 + 16].astype(np.uint8)
    out = [cell(link, 0, 0), cell(link, 1, 0), cell(link, 2, 0), cell(link, 3, 0), cell(link, 0, 1), cell(link, 1, 1)]
    out += [cell(lynel, 1, 0)]
    for rows in (SIDE + LEGS[0], (' ' * 16,) + SIDE + LEGS[1]):
        assert len(rows) == 16 and all(len(r) == 16 for r in rows)
        out.append(np.array([[' .o#'.index(c) for c in r] for r in rows], np.uint8))
    out += [cell(lynel, 0, 0)]
    out += [small(EYES), small(STAR)] + [points(n) for n in (5, 10, 20, 50)] + [big_digit(n) for n in (1, 2, 3)]
    return out


def main():
    levels = mazes()
    tiles = [np.zeros((8, 8), np.uint8), small(DOT_ART), small(GEM_ART), np.zeros((8, 8), np.uint8)]
    tiles[3][3:5] = 2
    tiles += [small_digit(n) for n in range(10)] + [small(RUPEE_ART)]
    gem = small(GEM_ART)
    tiles += [np.where(gem, 1, 0).astype(np.uint8), np.where(gem == 1, 1, np.where(gem, 2, 0)).astype(np.uint8)]
    heart = small(HEART_ART)
    tiles += [np.where(heart, 1, 0).astype(np.uint8), heart]
    tiles += [np.zeros((8, 8), np.uint8)] * (WALL - len(tiles))
    known, maps, counts, pictures = {}, b'', [], []
    for m in levels:
        a = walls(m)
        pictures.append(a)
        rows = []
        for y in range(H):
            row = []
            for x in range(W):
                c = m[y][x]
                if c in ' #' and a[y * 8:y * 8 + 8, x * 8:x * 8 + 8].any():
                    t = a[y * 8:y * 8 + 8, x * 8:x * 8 + 8]
                    if t.tobytes() not in known:
                        known[t.tobytes()] = len(tiles)
                        tiles.append(t)
                    row.append(known[t.tobytes()])
                else:
                    row.append({'.': DOT, 'o': GEM, '-': DOOR_TILE}.get(c, FLOOR))
            rows.append(row)
        maps += bytes(v for r in rows for v in r)
        counts.append(sum(r.count('.') for r in m) + 3)
    if len(tiles) > 128:
        sys.exit('PAC-LINK : trop de tuiles (%d)' % len(tiles))
    os.makedirs(OUT, exist_ok=True)

    def save(name, data):
        path = os.path.join(OUT, name + '.bin')
        if not os.path.exists(path) or open(path, 'rb').read() != data:
            open(path, 'wb').write(data)
    images = sprites()
    save('tiles', b''.join(tile_bytes(t) for t in tiles).ljust(0x800, b'\0'))
    save('sprites', b''.join(tile_bytes(a) for a in images).ljust((len(images) * 64 + 0xff) & ~0xff, b'\0'))
    save('maps', maps)
    text = ['; Généré par tools/make_pacman.py (ne pas modifier à la main) : PAC-LINK',
            'pacCounts:\t; combien à ramasser dans chaque labyrinthe', '\t.db ' + ' '.join('%d' % c for c in counts),
            'pacWallPalettes:'] + [rgb16(p) for pair in zip(WALLS, RUPEES) for p in pair] + ['pacBgPalettes:'] + [rgb16(p) for p in BG] + ['pacObjPalettes:'] + [rgb16(p) for p in OBJ]
    path, data = os.path.join(DISASM, 'code', 'ages', 'balladePacData.s'), '\n'.join(text) + '\n'
    if not os.path.exists(path) or open(path, encoding='utf-8').read() != data:
        open(path, 'w', encoding='utf-8', newline='\n').write(data)
    print('PAC-LINK : %d tuiles, à ramasser : %s' % (len(tiles), counts))
    if len(sys.argv) > 1:
        preview(sys.argv[1], levels, tiles, maps, images)


def preview(folder, levels, tiles, maps, images):
    os.makedirs(folder, exist_ok=True)
    out = []
    for n in range(len(levels)):
        pal = [WALLS[n], RUPEES[n]] + BG[2:]
        a = np.zeros((144, 160, 3), np.uint8)
        for y in range(H):
            for x in range(W):
                t = maps[n * W * H + y * W + x]
                p = 0 if t >= WALL else {DOT: 1, GEM: 2, DOOR_TILE: 3}.get(t, 0)
                a[8 + y * 8:16 + y * 8, 4 + x * 8:12 + x * 8] = (np.array(pal[p])[tiles[t]] * 255 // 31)
        for x, t, p in [(0, RUPEE, 1), (1, DIGITS + 1, 4), (2, DIGITS + 4, 4), (3, DIGITS + 5, 4), (8, PIECE_ON, 4), (9, PIECE_ON, 4), (10, PIECE_OFF, 5), (16, HEART_ON, 5), (17, HEART_ON, 5), (18, HEART_OFF, 5)]:
            a[0:8, 4 + x * 8:12 + x * 8] = (np.array(pal[p])[tiles[t]] * 255 // 31)
        for k, (cx, cy, p) in {9: (9, 7, 2), 7: (4, 3, 3), 10: (13, 5, 7), 0: (9, 11, 0), 2: (9, 15, 1), 11: (5, 11, 7), 12: (1, 11, 7), 14: (13, 11, 7), 15: (17, 5, 7), 18: (9, 9, 7)}.items():
            for v in range(16):
                for u in range(16):
                    if images[k][v, u]:
                        a[8 + cy * 8 - 4 + v, 4 + cx * 8 - 4 + u] = np.array(OBJ[p][images[k][v, u]]) * 255 // 31
        out.append(np.pad(a, ((0, 0), (0, 4), (0, 0)), constant_values=90))
    im = Image.fromarray(np.concatenate(out, 1))
    im.resize((im.width * 3, im.height * 3), 0).save(os.path.join(folder, 'labyrinthes.png'))


if __name__ == '__main__':
    main()
