"""Les picross de Zelda, sur l'île de Marine.

Chaque grille est un vrai sprite du jeu : on noircit certaines de ses couleurs (la colonne « noircir »
de LEVELS : 1 le contour, 2 la couleur, 3 le clair), et une fois juste, le sprite apparaît en grand,
dans ses couleurs, avec son nom. L'outil vérifie que chaque grille se résout ligne par ligne, sans
jamais deviner (donc une seule solution), et que les chiffres tiennent à l'écran.

L'écran (20 x 18 tuiles) : une case = une tuile, un chiffre = une tuile ; la grille et ses chiffres au
milieu, « 7/20 » en haut à gauche, et dessous les trois cœurs et les trois indices (toujours libre : la grille
commence au plus tôt à la 4e colonne et à la 4e rangée).

Quand on ne trouve plus, une flèche montre une ligne : l'ordre (steps) pour résoudre chaque grille, ligne par ligne, la plus
facile d'abord. La première étape qui n'est pas encore faite est toujours trouvable avec ce qui est déjà posé.

Le carnet, où l'on choisit sa grille : ses 20 cartes, 5 par rangée, de 4 x 3 tuiles ; une grille finie
montre son sprite, la prochaine son numéro sur fond jaune, les autres « ? ». Dessous, le nom de la carte
choisie. Six tuiles par carte (son milieu), trois pour ses côtés ; cinq palettes pour les 20 sprites (CARDS).

Écrit dans oracles-disasm/code/ages : balladePicrossGfx.s (les tuiles, le curseur, les cartes),
balladePicrossFr.s, balladePicrossEn.s... (les noms, les lignes du carnet, 40 tuiles chacun ; un fichier par langue),
balladePicrossData.s (les grilles, les couleurs).

Usage : python tools/make_picross.py [APERCU.png]   (lancé par build.sh)
"""
import glob
import os
import sys
from functools import lru_cache

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_voyage as V  # noqa: E402

W, H = V.W, V.H
GREEN, BLUE, RED, ORANGE = (16, 168, 64), (24, 128, 248), (248, 8, 40), (248, 120, 8)
CREAM, BLACK = (248, 208, 136), (0, 0, 0)
# (la feuille, sa rangée, sa colonne de 8 pixels, noircir, les couleurs 1 à 3, le nom, le nom anglais),
# du plus simple au plus dur ; les quatre amis à la fin
LEVELS = [
    ('ballade_grelot', 0, 2, '2', (BLACK, RED, CREAM), 'Le cerf-volant', 'The kite'),
    ('title_gull', 0, 10, '12', (BLACK, RED, CREAM), 'Un cœur', 'A heart'),
    ('ballade_terrier', 0, 14, '23', (BLACK, (0, 160, 200), (176, 240, 248)), 'Un fantôme', 'A ghost'),
    ('item_icons_3', 0, 7, '23', (BLACK, ORANGE, CREAM), 'Le sablier', 'The hourglass'),
    ('ballade_objects', 0, 2, '23', (BLACK, ORANGE, CREAM), 'Le grelot', 'The jingle bell'),
    ('common_items', 0, 4, '12', ((184, 248, 144), GREEN, BLACK), 'Un rubis', 'A rupee'),
    ('ballade_ile', 0, 0, '12', (BLACK, ORANGE, CREAM), "L'épée de Marine", "Marin's sword"),
    ('ballade_objects', 0, 10, '23', (BLACK, GREEN, CREAM), 'Un Arbre-Passage', 'A Passage Tree'),
    ('dungeon_sprites', 0, 0, '23', ((248, 176, 48), (216, 0, 0), BLACK), 'Le wagonnet', 'The minecart'),
    ('ballade_braise', 0, 14, '13', (BLACK, ORANGE, CREAM), 'Le téléphone', 'The telephone'),
    ('ballade_objects', 0, 4, '13', (BLACK, ORANGE, CREAM), 'Le Coffre à Jouets', 'The Toy Chest'),
    ('marine_gull', 0, 14, '23', (BLACK, ORANGE, CREAM), 'La mouette', 'The gull'),
    ('ballade_objects', 0, 14, '23', (BLACK, BLUE, CREAM), 'Bulle', 'Bulle'),
    ('ballade_ile', 0, 14, '12', (BLACK, BLUE, CREAM), 'Le masque des Eaux', 'The Water mask'),
    ('ballade_forain', 0, 2, '23', (BLACK, ORANGE, CREAM), 'Un Moblin masqué', 'A masked Moblin'),
    ('ballade_volley', 0, 0, '12', ((40, 72, 200), (232, 48, 56), (255, 255, 255)), 'Le ballon de volley', 'The volleyball'),
    ('link', 4, 2, '12', (BLACK, GREEN, CREAM), 'Link', 'Link'),
    ('ballade_tarkin', 0, 0, '23', (BLACK, RED, CREAM), 'Tarkin', 'Tarin'),
    ('marine_human', 0, 10, '23', (BLACK, ORANGE, CREAM), 'Marine', 'Marin'),
    ('zelda_1', 0, 0, '23', (BLACK, (248, 200, 32), (248, 208, 160)), 'Zelda', 'Zelda'),
]
NAMES = {'Fr': [lv[5] for lv in LEVELS], 'En': [lv[6] for lv in LEVELS]}
COUNT = 20
# Le carnet : après les noms, ce qu'on lit sous la prochaine grille, sous une grille fermée, le titre, l'aide
NOTEBOOK = {'Fr': ['À résoudre', 'Encore fermée', 'Le carnet de Zelda', ['A', ': jouer     ', 'Select', ': musique']],
            'En': ['To be solved', 'Still locked', "Zelda's notebook", ['A', ': play     ', 'Select', ': music']]}
for lang in V.langue.OTHERS:
    NAMES[V.langue.SUFFIX[lang]] = V.langue.words(lang)['picross']
    NOTEBOOK[V.langue.SUFFIX[lang]] = V.langue.words(lang)['carnet']
assert all(len(n) == COUNT for n in NAMES.values()), 'un nom de grille manque dans une langue'
# La grille, les chiffres, les chiffres d'une ligne juste, les mêmes sur la ligne du curseur, le tour. (À
# l'écran : la grille est la palette 5, le tour la 6 ; la 7 : Zelda quand elle gronde, ou le sprite trouvé ;
# la 0 : la boîte de texte ; tools/make_lecon.py)
PAPER, INK, ROSE = (255, 250, 232), (48, 40, 96), (120, 72, 136)
PALETTES = [
    [PAPER, (208, 200, 224), (152, 136, 192), INK],
    [(224, 216, 248), INK, INK, INK],
    [(224, 216, 248), (176, 168, 216)] + [(176, 168, 216)] * 2,
    [(255, 224, 120), INK, INK, INK],
    [(255, 224, 120), (216, 176, 72)] + [(216, 176, 72)] * 2,
    [ROSE, (144, 96, 160), (200, 160, 208), (255, 250, 232)],
]
CURSOR = [(248, 40, 40), (255, 255, 255), INK]       # les couleurs 1 à 3 du sprite
HEARTS = {'w': (255, 255, 255), 'r': (224, 32, 48), 'k': (24, 16, 56)}    # celles des cœurs (palette 3)
HEART_TILE = 0x40                                    # leur 1re tuile de sprite ($8400), après celles de Zelda
CORNER_TILE, PENCIL_TILE = HEART_TILE + 14, HEART_TILE + 16
PENCIL = (21, 12)                                    # le crayon, dans la carte d'une grille commencée
# Le carnet : le titre et l'aide ; le nom, les cartes fermées ; rouge, orange, vert, bleu ; la prochaine ; le ballon.
# Un sprite prend la palette la plus proche (CARDS ; ses couleurs 1 à 3 y deviennent PICKS)
YELLOW = (248, 200, 32)
ALBUM = [
    [ROSE, (255, 208, 64), (200, 160, 208), PAPER],
    [PAPER, (232, 226, 240), (152, 136, 192), INK],
    [PAPER, BLACK, RED, CREAM], [PAPER, BLACK, ORANGE, CREAM], [PAPER, BLACK, GREEN, CREAM], [PAPER, BLACK, BLUE, CREAM],
    [PAPER, BLACK, YELLOW, (248, 208, 160)],
    [PAPER, (40, 72, 200), (232, 48, 56), (255, 255, 255)],
]
LOCKED, NEXT = 1, 6
CARDS = [2, 2, 5, 3, 3, 4, 3, 4, 2, 3, 3, 3, 5, 5, 3, 7, 4, 2, 3, 6]
PICKS = {5: '321', 8: '321'}                         # (le rubis, le wagonnet : du clair au noir)
CARD = 0x80                                          # les milieux des cartes ($8800, banque 1)
SIDE = 0x00                                          # leurs côtés ($9000, banque 1) : finie, prochaine, fermée
# Les lignes de texte : leur 1re tuile, sa banque, leur palette. (Pas les tuiles $e0 à $f5 de la banque 0 : le jeu ne les
# recharge pas quand un menu se ferme)
LINES = {'TITLE': (0x80, 0, 0), 'NAME': (0xa8, 0, LOCKED), 'HELP': (0x30, 1, 0)}
BASE = 0x80                                          # la 1re tuile ($8800)
BLANK, CELLS, SOLID, DIGITS, SLASH = 0, 1, 13, 17, 38
DIGIT = ('.xxx.x...xx...xx...xx...xx...x.xxx.', '..x...xx....x....x....x....x...xxx.', '.xxx.x...x....x...x...x...x...xxxxx',
         'xxxxx...x...x...xxx.....xx...x.xxx.', '...x...xx..x.x.x..x.xxxxx...x....x.', 'xxxxxx....xxxx.....x....xx...x.xxx.',
         '..xx..x...x....xxxx.x...xx...x.xxx.', 'xxxxx....x...x...x...x....x....x...', '.xxx.x...xx...x.xxx.x...xx...x.xxx.',
         '.xxx.x...xx...x.xxxx....x...x..xx..')
SMALL = ('xxxx.xx.xx.xx.xxxx', '.x.xx..x..x..x.xxx', 'xxx..x..xxxxx..xxx', 'xxx..xxxx..x..xxxx', 'x.xx.xxxx..x..x..x',
         'xxxx..xxx..x..xxxx', 'xxxx..xxxx.xx.xxxx', 'xxx..x..x.x..x..x.', 'xxxx.xxxxx.xx.xxxx', 'xxxx.xxxx..x..xxxx')


def runs(line):
    out, n = [], 0
    for v in list(line) + [0]:
        if v:
            n += 1
        elif n:
            out.append(n)
            n = 0
    return tuple(out) or (0,)


@lru_cache(None)
def fits(clue, n):
    """Toutes les façons de poser ces suites dans une ligne de n cases."""
    if clue == (0,):
        return ((0,) * n,)
    k, rest, out = clue[0], clue[1:], []
    for s in range(n - k - sum(rest) - len(rest) + 1):
        head = (0,) * s + (1,) * k
        out += [head + (0,) + t for t in fits(rest, n - s - k - 1)] if rest else [head + (0,) * (n - s - k)]
    return tuple(out)


def solve(rows, cols):
    """Le nombre de passages, ligne par ligne, sans jamais deviner ; 0 : on reste bloqué."""
    h, w = len(rows), len(cols)
    g, passes = [[None] * w for _ in rows], 0
    while any(None in r for r in g):
        moved, passes = False, passes + 1
        for i, clue in enumerate(rows + cols):
            cells = [(i, x) for x in range(w)] if i < h else [(y, i - h) for y in range(h)]
            now = [g[y][x] for y, x in cells]
            ok = [f for f in fits(clue, len(cells)) if all(c is None or c == v for c, v in zip(now, f))]
            for j, (y, x) in enumerate(cells):
                if now[j] is None and len({f[j] for f in ok}) == 1:
                    g[y][x], moved = ok[0][j], True
        if not moved:
            return 0
    return passes


def steps(d):
    """L'ordre pour la résoudre : (la ligne, ses cases qu'on y trouve) ; les rangées, puis les colonnes à partir de $10. À
    chaque fois, la ligne la plus facile : un seul chiffre qui la remplit, puis des chiffres qui la remplissent avec un trou
    entre chaque, puis un gros chiffre tout seul (son milieu est sûr : 12 cases sur 14, dix à noircir) ; ensuite, avec ce qui
    est déjà posé : celles qui n'ont plus qu'une façon, celles où on noircit, celles qui ont le moins de façons."""
    h, w, out = d['h'], d['w'], []
    g = [[None] * w for _ in range(h)]
    lines = [(y, c, [(y, x) for x in range(w)]) for y, c in enumerate(d['rows'])]
    lines += [(0x10 + x, c, [(y, x) for y in range(h)]) for x, c in enumerate(d['cols'])]
    ways = {n: fits(c, len(cells)) for n, c, cells in lines}
    # le milieu : les cases noires qu'un chiffre donne à lui seul, la grille vide
    middle = {n: [j for j in range(len(cells)) if len(c) == 1 and all(f[j] for f in ways[n])] for n, c, cells in lines}
    while any(None in r for r in g):
        best = None
        for n, clue, cells in lines:
            now = [g[y][x] for y, x in cells]
            if None not in now:
                continue
            ways[n] = ok = [f for f in ways[n] if all(c is None or c == v for c, v in zip(now, f))]
            found = [j for j, v in enumerate(now) if v is None and len({f[j] for f in ok}) == 1]
            full = sum(clue) + len(clue) - 1 == len(cells)
            sure = sum(now[j] is None for j in middle[n])
            key = (not full, full and len(clue) > 1, -sure,
                   len(ok) > 1, not any(ok[0][j] for j in found), len(ok), -len(found), n)
            if found and (best is None or key < best[0]):
                best = key, n, cells, ok[0], found
        _, n, cells, values, found = best
        now = [g[y][x] for y, x in cells]
        for j in found:
            g[cells[j][0]][cells[j][1]] = values[j]
        out.append((n, cells, now, {cells[j]: values[j] for j in found}))
    # on ne garde que l'utile : les cases à noircir, et les croix sans lesquelles la suite ne se trouverait pas
    kept, needed, clues = [], set(), {n: c for n, c, _ in lines}
    for n, cells, now, found in reversed(out):
        found = {c: v for c, v in found.items() if v or c in needed}
        if not found:
            continue
        known = {c: v for c, v in zip(cells, now) if v is not None}
        ways = fits(clues[n], len(cells))
        for c in sorted(known, key=lambda c: known[c]):
            less = {k: v for k, v in known.items() if k != c}
            ok = [f for f in ways if all(less.get(k, v) == v for k, v in zip(cells, f))]
            if all(f[cells.index(k)] == v for f in ok for k, v in found.items()):
                known = less
        needed |= {c for c, v in known.items() if not v}
        kept.append((n, sum(1 << cells.index(c) for c in found)))
    return kept[::-1]


def arrow(d, n):
    """La flèche d'une ligne : (y, x en pixels + son sens : 0 vers la droite, 1 la gauche, 2 le bas, 3 le haut). Juste devant ses
    chiffres, ou de l'autre côté de la grille ; sans place, elle clignote sur la dernière case."""
    if n < 0x10:
        y, x = d['gy'] + n, d['gx'] - len(d['rows'][n]) - 1
        turn = x < 0
        if turn:
            x = min(d['gx'] + d['w'], 19)
        return y * 8, x * 8 + turn
    x, y = d['gx'] + n - 0x10, d['gy'] - len(d['cols'][n - 0x10]) - 1
    turn = y < 0
    if turn:
        y = min(d['gy'] + d['h'], 17)
    return y * 8, x * 8 + 2 + turn


def sprite(name, row, col):
    path, = [p for p in glob.glob(os.path.join(V.DISASM, 'gfx*', '*', 'spr_%s.png' % name)) if 'seasons' not in p]
    im = Image.open(path).convert('L')
    picture = [[im.getpixel((col * 8 + x, row * 16 + y)) // 85 for x in range(16)] for y in range(16)]
    # (Marine de face, en train de chanter : la feuille n'a que sa moitié gauche, tools/make_marine_dx.py)
    return [r[:8] + r[7::-1] for r in picture] if name == 'marine_human' else picture


def level(n):
    name, row, col, ink = LEVELS[n][:4]
    picture = sprite(name, row, col)
    grid = [[int(str(v) in ink) for v in r] for r in picture]
    ys = [y for y in range(16) if any(grid[y])]
    xs = [x for x in range(16) if any(r[x] for r in grid)]
    grid = [r[xs[0]:xs[-1] + 1] for r in grid[ys[0]:ys[-1] + 1]]
    h, w = len(grid), len(grid[0])
    rows, cols = [runs(r) for r in grid], [runs(c) for c in zip(*grid)]
    left, top = max(map(len, rows)), max(map(len, cols))
    where = '%d. %s' % (n + 1, LEVELS[n][5])
    assert w <= 15 and h <= 15 and left + w <= 20 and top + h <= 18, '%s : trop grand' % where
    passes = solve(rows, cols)
    assert passes, '%s : il faudrait deviner' % where
    # au milieu, en laissant la place de « 7/20 » en haut à gauche (trois tuiles, la 1re rangée)
    gx, gy = left + (20 - left - w) // 2, top + (18 - top - h) // 2
    if gx < 3 and gy == top:
        gx = 3
    assert gx + w <= 20 and (gx >= 3 or gy > top), '%s : pas de place pour le numéro' % where
    return dict(picture=picture, grid=grid, rows=rows, cols=cols, w=w, h=h, left=left, top=top, gx=gx, gy=gy,
                passes=passes)


def bits(text, w, x0, y0, color, tile=None):
    tile = tile or [0] * 64
    for i, c in enumerate(text):
        if c == 'x':
            tile[(y0 + i // w) * 8 + x0 + i % w] = color
    return tile


def number(n, color):
    if n < 10:
        return bits(DIGIT[n], 5, 1, 0, color)
    return bits(SMALL[n % 10], 3, 4, 1, color, bits(SMALL[n // 10], 3, 0, 1, color))


def make_tiles():
    tiles = [[0] * 64]
    # une case : vide, noircie, une croix ; un trait à droite et en bas, plus fort toutes les cinq cases
    for state in range(3):
        for edges in range(4):
            t = [0] * 64
            for i in range(7):
                for j in range(7):
                    if state == 1 or state == 2 and 1 <= i <= 5 and 1 <= j <= 5 and (i == j or i + j == 6):
                        t[i * 8 + j] = 3 if state == 1 else 2
            for i in range(8):
                t[i * 8 + 7] = 2 if edges & 1 else 1
            for i in range(8):
                t[56 + i] = 2 if edges & 2 else max(1, t[56 + i])
            tiles.append(t)
    assert len(tiles) == SOLID
    tiles += [[c] * 64 for c in range(4)]
    assert len(tiles) == DIGITS
    # (les chiffres : couleur 3 ; dans les palettes 1 à 4, les trois couleurs sont la même)
    for n in range(21):
        tiles.append(number(n, 3))
    assert len(tiles) == SLASH
    tiles.append(bits('....x....x...x...x...x...x....x....', 5, 1, 0, 3))
    return tiles


def cursor_tiles():
    """Le cadre du curseur, 10 x 10, autour d'une case : deux sprites de 8 x 16."""
    im = [[0] * 16 for _ in range(16)]
    for i in range(10):
        for y, x in ((0, i), (9, i), (i, 0), (i, 9)):
            im[y][x] = 1
    return [[im[y][x0 + x] for y in range(16) for x in range(8)] for x0 in (0, 8)]


def heart_tiles():
    """Un cœur, un cœur perdu, la colère, un indice, un indice pris, les deux flèches, un coin du cadre et le crayon du
    carnet (art/picross_coeurs.txt) : des sprites de 8 x 16."""
    out = []
    for line in open(os.path.join(V.ROOT, 'art', 'picross_coeurs.txt'), encoding='utf-8').read().split('\n'):
        if line.startswith('@'):
            out.append([])
        elif out and line and line[0] != '#':
            out[-1] += [' wrk'.index(c) if c != '.' else 0 for c in line]
    assert len(out) == 9 and all(len(t) % 8 == 0 for t in out)
    return [t + [0] * (128 - len(t)) for t in out]


def names(lang):
    """Les 20 noms, puis les lignes du carnet : 20 x 2 tuiles chacun, au milieu."""
    glyphs, widths = V.font()
    out = []
    for text in NAMES[lang] + NOTEBOOK[lang]:
        parts = [text] if isinstance(text, str) else text
        row = [[0] * W for _ in range(16)]
        size = lambda c: widths[V.T.chars(c)[0]]
        # en français : un « ô » fait d'un o et du chapeau du ê, un « œ » moins large (un o et un e collés)
        steps = {'ô': size('o'), 'œ': size('o') + size('e') - 2} if lang == 'Fr' else {}
        x = (W - sum(steps.get(c) or size(c) for part in parts for c in part)) // 2
        assert x >= 0, 'trop long : %s' % text
        # (l'aide : ses boutons en couleur 1)
        for c, color in [(c, 1 if len(parts) > 1 and i % 2 == 0 else 3) for i, part in enumerate(parts) for c in part]:
            if c in steps and c == 'ô':
                V.write(row, x, 'o', color, glyphs, widths)
                hat, e = (glyphs[V.T.chars(k)[0] * 16:][:16] for k in 'êe')
                for y in range(16):
                    for i in range(8):
                        if (hat[y] & ~e[y]) >> (7 - i) & 1:
                            row[y - V.UP][x + i] = color
            elif c in steps:
                V.write(row, x, 'o', color, glyphs, widths)
                V.write(row, x + size('o') - 2, 'e', color, glyphs, widths)
            else:
                V.write(row, x, c, color, glyphs, widths)
            x += steps.get(c) or size(c)
        out.append([[row[ty + y][tx + x] for y in range(8) for x in range(8)] for ty in (0, 8) for tx in range(0, W, 8)])
    return out


def cards(levels):
    """Les cartes du carnet, 32 x 24 : les milieux (16 x 24 : les sprites, les numéros, « ? »), les côtés
    (celui de droite est celui de gauche, retourné) d'une grille finie, de la prochaine, d'une fermée."""
    def side(edge, fill):
        im = [[0] * 8 for _ in range(24)]
        for y in range(1, 23):
            for x in range(1, 8):
                corner = min(y - 1, 22 - y) + x - 1
                im[y][x] = 0 if corner < 1 else edge if y in (1, 22) or x == 1 or corner < 2 else fill
        return im

    def middle(edge, fill, picture):
        """picture : 16 x 16, None là où l'on voit la carte."""
        im = [[fill] * 16 for _ in range(24)]
        im[0], im[1], im[22], im[23] = [0] * 16, [edge] * 16, [edge] * 16, [0] * 16
        for y in range(16):
            for x in range(16):
                if picture[y][x] is not None:
                    im[4 + y][x] = picture[y][x]
        return im

    def big(rows, color):
        """Un dessin, deux fois plus grand, au milieu."""
        h, w = len(rows) * 2, len(rows[0]) * 2
        out = [[None] * 16 for _ in range(16)]
        for y in range(h):
            for x in range(w):
                if rows[y // 2][x // 2] == 'x':
                    out[(16 - h) // 2 + y][(16 - w) // 2 + x] = color
        return out

    def cut(im):
        return [[im[ty + y][tx + x] for y in range(8) for x in range(8)] for ty in range(0, 24, 8) for tx in range(0, len(im[0]), 8)]
    pictures = []
    for n, d in enumerate(levels):
        pick = [0] + [int(c) for c in PICKS.get(n, '123')]
        pictures.append(cut(middle(1, 0, [[pick[v] for v in r] for r in d['picture']])))
    numbers = []
    for n in range(1, COUNT + 1):
        digits = [[SMALL[int(c)][i:i + 3] for i in range(0, 18, 3)] for c in str(n)]
        numbers.append(cut(middle(1, 2, big(['.'.join(r) for r in zip(*digits)], 1))))
    mark = cut(middle(2, 1, big(['.xxx.', 'x...x', '...x.', '..x..', '.....', '..x..'], 2)))
    return pictures, numbers, mark, [cut(side(*c)) for c in ((1, 0), (1, 2), (2, 1))]


def main():
    levels = [level(n) for n in range(len(LEVELS))]
    assert len(levels) == COUNT
    tiles, cursor = make_tiles(), cursor_tiles()
    words = {lang: names(lang) for lang in NAMES}
    pictures, numbers, mark, sides = cards(levels)

    def rows2bpp(t):
        for y in range(len(t) // 8):
            r = t[y * 8:y * 8 + 8]
            yield sum((c & 1) << (7 - x) for x, c in enumerate(r))
            yield sum((c >> 1) << (7 - x) for x, c in enumerate(r))

    def db(data, per=20):
        data = list(data)
        return ['\t.db ' + ' '.join('$%02x' % b for b in data[i:i + per]) for i in range(0, len(data), per)]

    def rgb15(c):
        return '$%04x' % (c[0] >> 3 | c[1] >> 3 << 5 | c[2] >> 3 << 10)

    def save(name, lines):
        with open(os.path.join(V.DISASM, 'code', 'ages', name), 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(lines) + '\n')
    head = '; Généré par tools/make_picross.py (ne pas modifier à la main) : les picross de Zelda'
    L = [head + ', les tuiles et le curseur', '', 'picrossTiles:']
    for t in tiles:
        L += db(rows2bpp(t), 16)
    L += ['picrossCursorTiles:']
    for t in cursor:
        L += db(rows2bpp(t), 32)
    L += ['picrossHeartTiles: ; les cœurs, la colère, les indices, les flèches, le cadre et le crayon du carnet (art/picross_coeurs.txt)']
    for t in heart_tiles():
        L += db(rows2bpp(t), 32)
    for label, rows in (('albumPictures: ; le carnet : le milieu des cartes, 96 octets chacune ; les sprites', pictures),
                        ('albumNumbers: ; ... les numéros', numbers), ('albumMark: ; ... « ? »', [mark]),
                        ("albumSides: ; les côtés : d'une grille finie, de la prochaine, d'une fermée", sides)):
        L += [label]
        for card in rows:
            for t in card:
                L += db(rows2bpp(t), 16)
    save('balladePicrossGfx.s', L)
    for lang, rows in words.items():
        L = [head + ', les noms, les lignes du carnet (640 octets chacun)', '', 'picrossNames%s:' % lang]
        texts = NAMES[lang] + [t if isinstance(t, str) else ''.join(t) for t in NOTEBOOK[lang]]
        for text, t in zip(texts, rows, strict=True):
            L += ['; ' + text]
            for i in range(0, 40, 2):
                L += db([b for u in t[i:i + 2] for b in rows2bpp(u)], 32)
        save('balladePicross%s.s' % lang, L)

    clue = lambda c, size: [BASE + BLANK] * (size - len(c)) + [BASE + DIGITS + k for k in c]
    L = [head, '.define PICROSS_COUNT %d' % COUNT,
         '.define PICROSS_TILE_BLOCKS %d' % len(tiles),
         '.define PICROSS_BLANK $%02x' % (BASE + BLANK),
         '.define PICROSS_CELL $%02x ; + 4 * (0 vide, 1 noircie, 2 une croix) + les traits forts' % (BASE + CELLS),
         '.define PICROSS_SOLID $%02x ; les quatre couleurs du sprite' % (BASE + SOLID),
         '.define PICROSS_NUMBER $%02x' % (BASE + DIGITS),
         '.define PICROSS_SLASH $%02x' % (BASE + SLASH),
         '.define PICROSS_HEARTS_ADDRESS $%04x' % (0x8000 + HEART_TILE * 16),
         '.define PICROSS_HEART_BLOCKS %d' % (2 * len(heart_tiles())),
         '.define ALBUM_NEXT %d ; le carnet : après les noms, ce qui est écrit sous la prochaine grille' % COUNT,
         '.define ALBUM_LOCKED %d ; ... sous une grille fermée' % (COUNT + 1),
         '.define ALBUM_TITLE %d ; ... le titre' % (COUNT + 2), '.define ALBUM_HELP %d ; ... les boutons' % (COUNT + 3)]
    for name, (tile, bank, pal) in LINES.items():
        L += ['.define ALBUM_%s_TILE $%02x ; sa 1re tuile ; sa banque et sa palette ; où la copier (+ la banque)' % (name, tile),
              '.define ALBUM_%s_FLAGS $%02x' % (name, bank << 3 | pal),
              '.define ALBUM_%s_ADDRESS $%04x' % (name, (0x8000 if tile >= 0x80 else 0x9000) + tile * 16 + bank)]
    L += ['.define ALBUM_CARD $%02x ; (banque 1) le milieu des cartes, six tuiles chacune' % CARD,
          '.define ALBUM_SIDE $%02x ; ... leurs côtés, trois tuiles chacun' % SIDE,
          '.define ALBUM_LOCKED_FLAGS $%02x ; la banque et la palette des cartes fermées, de la prochaine' % (8 | LOCKED),
          '.define ALBUM_NEXT_FLAGS $%02x' % (8 | NEXT), '',
         "; (de la 1 à la 4) les chiffres, ceux d'une ligne juste, les mêmes sur la ligne du curseur ; les autres : tools/make_lecon.py", 'picrossBgPalettes:']
    L += ['\t.dw ' + ' '.join(rgb15(c) for c in p) for p in PALETTES[1:5]]
    L += ['picrossSpritePalette:', '\t.dw $0000 ' + ' '.join(rgb15(c) for c in CURSOR)]
    L += ['picrossHeartPalette:', '\t.dw $0000 ' + ' '.join(rgb15(HEARTS[c]) for c in 'wrk')]
    L += ['picrossCursorSprites:', '\t.db 2', '\t.db $0f $07 $00 $00', '\t.db $0f $0f $02 $00']
    for i, name in enumerate(('Heart', 'HeartLost', 'Anger')):
        L += ['picross%sSprite:' % name, '\t.db 1', '\t.db $10 $08 $%02x $03' % (HEART_TILE + 2 * i)]
    for i, name in enumerate(('Hint', 'HintUsed')):
        L += ['picross%sSprite:' % name, '\t.db 1', '\t.db $10 $08 $%02x $02' % (HEART_TILE + 6 + 2 * i)]
    # (retournée de haut en bas, elle passe dans la moitié du bas de son sprite)
    for name, y, tile, attr in (('Right', 0x10, 10, 0x03), ('Left', 0x10, 10, 0x23), ('Down', 0x10, 12, 0x03), ('Up', 0x08, 12, 0x43)):
        L += ['picrossArrow%sSprite:' % name, '\t.db 1', '\t.db $%02x $08 $%02x $%02x' % (y, HEART_TILE + tile, attr)]
    # le cadre de la carte choisie (il respire) : un coin, retourné ; le crayon d'une grille commencée
    for far in (0, 1):
        L += ['albumCursorSprites%d:' % far, '\t.db 4']
        L += ['\t.db $%02x $%02x $%02x $%02x' % (0x10 + (8 + far if down else -far), 0x08 + (24 + far if right else -far),
                                             CORNER_TILE, 0x20 * right + 0x40 * down) for down in (0, 1) for right in (0, 1)]
    L += ['albumPencilSprite:', '\t.db 1', '\t.db $%02x $%02x $%02x $03' % (0x10 + PENCIL[1], 0x08 + PENCIL[0], PENCIL_TILE)]
    L += ['', 'albumPalettes:'] + ['\t.dw ' + ' '.join(rgb15(c) for c in p) for p in ALBUM]
    L += ['albumColors: ; la banque et la palette du sprite de chaque grille', '\t.db ' + ' '.join('$%02x' % (8 | c) for c in CARDS)]
    # une grille commencée : son numéro, le contraire, ses cœurs, puis quatre cases par octet
    sizes = [3 + (d['w'] * d['h'] + 3) // 4 for d in levels]
    assert sum(sizes) <= 0x400, 'w5BalladePicrossKept : plus de place (%d)' % sum(sizes)
    L += ['picrossKept: ; où chaque grille commencée est gardée', '\t.dw ' + ' '.join('w5BalladePicrossKept+%d' % sum(sizes[:n]) for n in range(COUNT))]
    L += ['']
    L += ['picrossLevels:'] + ['\t.dw picross%d' % (n + 1) for n in range(COUNT)]
    L += ['\t.dw picrossLesson_level ; la leçon (tools/make_lecon.py)']
    order = [steps(d) for d in levels]
    L += ['picrossSteps:'] + ['\t.dw picrossSteps%d' % (n + 1) for n in range(COUNT)]
    L += ["; L'ordre pour les résoudre : une ligne (+ $10 : une colonne), un bit par case qu'on y trouve, sa flèche ; $ff"]
    for n, o in enumerate(order, 1):
        L += ['picrossSteps%d:' % n] + db([b for k, v in o for b in (k, v & 255, v >> 8, *arrow(levels[n - 1], k))] + [255], 25)
    L += ['', "; Largeur, hauteur, la place de la grille (x, y), les chiffres par rangée, par colonne ; la solution",
          "; (un mot par rangée, la case de gauche dans le bit 0) ; les couleurs du sprite ; les chiffres des",
          '; rangées, des colonnes ; le sprite, 16 x 16']
    for n, (lv, d) in enumerate(zip(levels_text(), levels), 1):
        L += ['', 'picross%d: ; %s (%d x %d, %d passages)' % (n, lv, d['w'], d['h'], d['passes']),
              '\t.db %d %d %d %d %d %d' % (d['w'], d['h'], d['gx'], d['gy'], d['left'], d['top'])]
        words_ = [sum(v << x for x, v in enumerate(r)) for r in d['grid']] + [0] * (15 - d['h'])
        L += ['\t.dw ' + ' '.join('$%04x' % v for v in words_)]
        L += ['\t.dw ' + ' '.join(rgb15(c) for c in (PAPER,) + LEVELS[n - 1][4])]
        L += db([t for c in d['rows'] for t in clue(c, d['left'])], d['left'])
        cols = [clue(c, d['top']) for c in d['cols']]
        L += db([cols[x][y] for y in range(d['top']) for x in range(d['w'])], d['w'])
        L += db([BASE + SOLID + v for r in d['picture'] for v in r], 16)
    save('balladePicrossData.s', L)
    print('picross : %d grilles, toutes sans deviner (%s passages), %d tuiles' % (
        COUNT, ' '.join(str(d['passes']) for d in levels), len(tiles)))

    if len(sys.argv) > 1:
        def screen(n, done):
            im, d = Image.new('RGB', (W, H), PALETTES[5][0]), levels[n]

            def cell(tx, ty, t, pal):
                for j, c in enumerate(t):
                    im.putpixel((tx * 8 + j % 8, ty * 8 + j // 8), pal[c])
            if done:
                for y in range(16):
                    for x in range(20):
                        v = d['picture'][y][x - 2] if 2 <= x < 18 else 0
                        cell(x, y, tiles[SOLID + v], (PAPER,) + LEVELS[n][4])
                for i, t in enumerate(words['Fr'][n]):
                    cell(i % 20, 16 + i // 20, t, PALETTES[5])
            else:
                for i, t in enumerate((DIGITS + n + 1, SLASH, DIGITS + 20)):
                    cell(i, 0, tiles[t], PALETTES[5])
                for y in range(d['h']):
                    for i, t in enumerate(clue(d['rows'][y], d['left'])):
                        cell(d['gx'] - d['left'] + i, d['gy'] + y, tiles[t - BASE], PALETTES[1])
                    for x in range(d['w']):
                        t = CELLS + 4 * d['grid'][y][x] * (y < d['h'] // 2)
                        cell(d['gx'] + x, d['gy'] + y, tiles[t + (x % 5 == 4) + 2 * (y % 5 == 4)], PALETTES[0])
                for x in range(d['w']):
                    for i, t in enumerate(clue(d['cols'][x], d['top'])):
                        cell(d['gx'] + x, d['gy'] - d['top'] + i, tiles[t - BASE], PALETTES[1])
            return im.resize((W * 2, H * 2), 0)
        sheet = Image.new('RGB', (8 * (W * 2 + 6), 5 * (H * 2 + 6)), 'white')
        for n in range(COUNT):
            for done in (0, 1):
                k = n % 4 * 2 + done
                sheet.paste(screen(n, done), (k * (W * 2 + 6), n // 4 * (H * 2 + 6)))
        sheet.save(sys.argv[1])


def levels_text():
    return [lv[5] for lv in LEVELS]


if __name__ == '__main__':
    main()
