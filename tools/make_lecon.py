"""La leçon de picross de Zelda :
une petite grille, la
Triforce, faite avec elle, une idée à la fois ; Zelda en grand, à droite, la commente.

art/zelda_lecon.png : sept visages côte à côte (80 x 96 chacun ; tirés de l'image de fin,
art/image_merci.png) : elle sourit, parle, ferme les yeux, fait un clin d'œil, râle, rit, gronde (râle, la bouche
ouverte). Elle sert aussi dans les vraies grilles : elle surgit quand on se trompe, et quand on a perdu. Le décor : deux
palettes (OUTSIDE pour les tuiles du bord, INSIDE pour les autres) ; le bleu, le blanc, l'orange et le rouge
sont des sprites par-dessus. Seul le rectangle du visage change d'une image à l'autre.

STEPS : ce que Zelda demande à chaque étape (les textes : story/textes.yaml). L'outil vérifie que chaque
case demandée se trouve vraiment par la logique, avec ce qui est déjà posé.

Écrit dans oracles-disasm/code/ages : balladeLeconGfx.s (les tuiles), balladeLeconData.s (la grille, les
étapes, les cartes, les couleurs, les sprites).

Usage : python tools/make_lecon.py [APERCU.png]   (lancé par build.sh, après make_picross.py)
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_picross as P  # noqa: E402

V = P.V
FACES = ['sourit', 'parle', 'ferme', 'clin', 'rale', 'rit', 'gronde']
FW, FH = 10, 12                     # une image, en tuiles
AT = 10                             # sa première colonne, à l'écran
ROSE, INK, GOLD, SKIN, CREAM = (120, 72, 136), (24, 16, 56), (248, 184, 56), (248, 200, 144), (248, 224, 168)
HIT = (232, 40, 56)
WHITE, BLUE, SKY, ORANGE, RED = (255, 255, 255), (40, 96, 216), (120, 176, 255), (240, 112, 40), (216, 64, 72)
OUTSIDE, INSIDE = [ROSE, INK, GOLD, SKIN], [INK, GOLD, SKIN, CREAM]
SPRITES = [[WHITE, BLUE, SKY], [ORANGE, RED, SKIN]]                         # les palettes 1 et 2 des sprites
UNDER = {WHITE: CREAM, BLUE: SKIN, SKY: SKIN, ORANGE: SKIN, RED: SKIN}      # dessous, dans le décor
# La palette 0 : la boîte de texte (sa couleur 2 : les lettres ; la 3 : le fond), l'aide sous la grille
TEXT = [(248, 184, 56), (248, 120, 64), (255, 250, 232), (0, 0, 0)]
# La grille (la 5) ; à la fin, l'encre devient de l'or
CELLS = [P.PAPER, (208, 200, 224), (152, 136, 192), P.INK]
FIRST_SPRITE = 4                    # (les quatre premières : le curseur)
HINT = 176                          # l'aide : ses 80 tuiles, à la fin de la banque 1 (une vraie grille : son nom)
HINTS = V.langue.each('lecon', (('A', ': fill in     ', 'B', ': a cross'), ('Start', ': quit   ', 'Select', ': music')),
                      (('A', ': noircir     ', 'B', ': une croix'), ('Start', ': fin   ', 'Select', ': musique')))

GRID = ['...x...',
        '..xxx..',
        '.x...x.',
        'xxx.xxx']
# (le texte, celui d'une erreur, ce qu'on pose, les cases (colonne, rangée), montrées en jaune ou à trouver)
STEPS = [
    (0x59, 0x59, 0, [], True),
    (0x8d, 0x93, 1, [(0, 3), (1, 3), (2, 3), (4, 3), (5, 3), (6, 3)], True),
    (0x8e, 0x94, 2, [(0, 2), (0, 1), (0, 0), (6, 2), (6, 1), (6, 0)], True),
    (0x8f, 0x93, 1, [(1, 2), (5, 2)], True),
    (0x96, 0x94, 2, [(1, 1), (1, 0), (5, 1), (5, 0)], True),
    (0x90, 0x93, 1, [(2, 1), (3, 1), (4, 1)], True),
    (0x91, 0x95, 1, [(3, 0)], False),
    (0x92, 0x92, 0, [], True),
]


def check_steps(grid):
    """Chaque case demandée : forcée par sa rangée ou sa colonne, avec ce qui est posé (et le reste d'une
    ligne finie : vide)."""
    h, w = len(grid), len(grid[0])
    lines = [[(x, y) for x in range(w)] for y in range(h)] + [[(x, y) for y in range(h)] for x in range(w)]
    known = {}

    def options(line):
        clue = P.runs([grid[y][x] for x, y in line])
        return [f for f in P.fits(clue, len(line)) if all(known.get(c, v) == v for c, v in zip(line, f))]

    def finished():
        for line in lines:
            if sum(known.get(c) == 1 for c in line) == sum(grid[y][x] for x, y in line):
                for c in line:
                    known.setdefault(c, 0)
    for n, (_, _, put, cells, _) in enumerate(STEPS, 1):
        finished()
        for c in cells:
            want = int(put == 1)
            forced = [all(f[line.index(c)] == want for f in options(line)) for line in lines if c in line]
            assert grid[c[1]][c[0]] == want and any(forced), 'étape %d, case %s : on ne peut pas le savoir' % (n, c)
        known.update({c: int(put == 1) for c in cells})
    black = {(x, y) for y in range(h) for x in range(w) if grid[y][x]}
    assert black == {c for s in STEPS if s[2] == 1 for c in s[3]}, 'il manque des cases'


def cover(pixels):
    """Des sprites de 8 x 16 qui couvrent ces pixels {(x, y): couleur} : [(x, y, palette, tuile)]."""
    out = []
    for n, pal in enumerate(SPRITES, 1):
        left = {k for k, c in pixels.items() if c in pal}
        while left:
            y0 = min(y for _, y in left)
            line = sorted(x for x, y in left if y == y0)
            x0 = max(range(line[0] - 7, line[0] + 1), key=lambda a: (sum(a <= x < a + 8 and y < y0 + 16 for x, y in left), a))
            tile = [pal.index(pixels[x0 + i % 8, y0 + i // 8]) + 1 if (x0 + i % 8, y0 + i // 8) in left else 0 for i in range(128)]
            left -= {(x, y) for x, y in left if x0 <= x < x0 + 8 and y0 <= y < y0 + 16}
            out.append((x0, y0, n, tuple(tile)))
    return out


def portrait():
    im = Image.open(os.path.join(V.ROOT, 'art', 'zelda_lecon.png')).convert('RGB')
    assert im.size == (FW * 8 * len(FACES), FH * 8), 'art/zelda_lecon.png : %d x %d' % im.size
    tiles, sprite_tiles, maps, lists, lost = [], [], [], [], 0
    for f in range(len(FACES)):
        px = {(x, y): im.getpixel((f * FW * 8 + x, y)) for y in range(FH * 8) for x in range(FW * 8)}
        assert set(px.values()) <= set(OUTSIDE + INSIDE) | set(UNDER), '%s : une autre couleur' % FACES[f]
        rows = []
        for ty in range(FH):
            row = []
            for tx in range(FW):
                t = [px[tx * 8 + i % 8, ty * 8 + i // 8] for i in range(64)]
                t = [UNDER.get(c, c) for c in t]
                pal = OUTSIDE if ROSE in t else INSIDE
                lost += sum(c not in pal for c in t)
                t = tuple(pal.index(c if c in pal else SKIN) for c in t)
                if t not in tiles:
                    tiles.append(t)
                row.append((tiles.index(t), 8 | (6 if pal is OUTSIDE else 7)))
            rows.append(row)
        maps.append(rows)
        found = cover({k: c for k, c in px.items() if c in UNDER})
        for y in range(FH * 8):
            assert sum(s[1] <= y < s[1] + 16 for s in found) <= 8, '%s : trop de sprites, ligne %d' % (FACES[f], y)
        for s in found:
            if s[3] not in sprite_tiles:
                sprite_tiles.append(s[3])
        lists.append([(x, y, pal, sprite_tiles.index(t)) for x, y, pal, t in found])
    assert len(tiles) <= HINT and FIRST_SPRITE + 2 * len(sprite_tiles) <= P.HEART_TILE, 'trop de tuiles (%d)' % len(tiles)
    # le rectangle qui change
    moving = [(x, y) for y in range(FH) for x in range(FW) if len({m[y][x] for m in maps}) > 1]
    x0, x1 = min(x for x, _ in moving), max(x for x, _ in moving)
    y0, y1 = min(y for _, y in moving), max(y for _, y in moving)
    return tiles, sprite_tiles, maps, lists, (x0, y0, x1 - x0 + 1, y1 - y0 + 1), lost


def hints(lang):
    glyphs, widths = V.font()
    out = []
    for line in HINTS[lang]:
        row = [[3] * V.W for _ in range(16)]
        x = (V.W - sum(widths[V.T.chars(c)[0]] for t in line for c in t)) // 2
        assert x >= 8, 'ça dépasse de la boîte de texte : %s' % ''.join(line)
        for i, t in enumerate(line):
            x = V.write(row, x, t, 2 if i % 2 else 0, glyphs, widths)
        out += [[row[ty + y][tx + x] for y in range(8) for x in range(8)] for ty in (0, 8) for tx in range(0, V.W, 8)]
    return out


def main():
    grid = [[int(c == 'x') for c in r] for r in GRID]
    h, w = len(grid), len(grid[0])
    check_steps(grid)
    rows, cols = [P.runs(r) for r in grid], [P.runs(c) for c in zip(*grid)]
    left, top = max(map(len, rows)), max(map(len, cols))
    gx, gy = AT - w, top + (FH - top - h) // 2
    assert P.solve(rows, cols) and gx + w <= AT
    tiles, sprite_tiles, maps, lists, (fx, fy, fw, fh), lost = portrait()
    words = {lang: hints(lang) for lang in HINTS}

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
    head = '; Généré par tools/make_lecon.py (ne pas modifier à la main) : le tuto de picross de Zelda'
    L = [head + ', les tuiles', '', 'lessonTiles: ; Zelda (art/zelda_lecon.png)']
    for t in tiles:
        L += db(rows2bpp(t), 16)
    L += ['lessonSpriteTiles: ; ses yeux, son joyau, ses boucles, sa bouche']
    for t in sprite_tiles:
        L += db(rows2bpp(t), 32)
    L += ["lessonHints: ; l'aide, sous la grille : 1280 octets par langue, dans l'ordre de wActiveLanguage"]
    for lang, ts in words.items():
        L += ['; ' + V.langue.NAMES[lang]]
        for t in ts:
            L += db(rows2bpp(t), 16)
    save('balladeLeconGfx.s', L)

    clue = lambda c, size: [P.BASE + P.BLANK] * (size - len(c)) + [P.BASE + P.DIGITS + k for k in c]
    more = max(0, len(tiles) - 128)
    L = [head, '.define LESSON_TILE_BLOCKS %d' % min(128, len(tiles)), '.define LESSON_TILE_BLOCKS_2 %d' % max(1, more),
         '.define LESSON_SPRITE_BLOCKS %d' % (2 * len(sprite_tiles)),
         '.define LESSON_HINT $%02x ; (banque 1)' % ((P.BASE + HINT) & 255),
         '.define LESSON_HINT_ADDRESS $%04x' % (0x8800 + HINT * 16),
         '.define LESSON_STEPS %d' % len(STEPS),
         '.define LESSON_X %d ; Zelda : sa place, sa taille' % AT, '.define LESSON_W %d' % FW, '.define LESSON_H %d' % FH,
         '.define LESSON_FACE_X %d ; ce qui change quand son visage change' % (AT + fx), '.define LESSON_FACE_Y %d' % fy,
         '.define LESSON_FACE_W %d' % fw, '.define LESSON_FACE_H %d' % fh]
    L += ['.define LESSON_%s %d' % (name.upper(), i) for i, name in enumerate(FACES)]
    L += ['.define LESSON_GOLD ' + rgb15(GOLD), '.define LESSON_HIT %s ; le fond, quand on se trompe' % rgb15(HIT), '',
          '; Le texte (la palette 0) ; la grille, Zelda (de la 5 à la 7) ; ses sprites (1 et 2)', 'lessonTextPalette:',
          '\t.dw ' + ' '.join(map(rgb15, TEXT)), 'lessonPalettes:']
    L += ['\t.dw ' + ' '.join(map(rgb15, p)) for p in (CELLS, OUTSIDE, INSIDE)]
    L += ['lessonSpritePalettes:'] + ['\t.dw $0000 ' + ' '.join(map(rgb15, p)) for p in SPRITES]
    L += ['', "; Les étapes : le texte, celui d'une erreur, ce qu'on pose (+ $80 : à trouver, rien en jaune), les cases",
          'lessonSteps:', '\t.dw ' + ' '.join('lessonStep%d' % (n + 1) for n in range(len(STEPS)))]
    for n, (text, wrong, put, cells, shown) in enumerate(STEPS, 1):
        L += ['lessonStep%d:' % n, '\t.db <TX_5c%02x, <TX_5c%02x, $%02x, %s$ff' % (
            text, wrong, put | (0 if shown else 0x80), ''.join('$%02x, ' % (y << 4 | x) for x, y in cells))]
    words_ = [sum(v << x for x, v in enumerate(r)) for r in grid] + [0] * (15 - h)
    L += ['', '; La grille, comme les autres (balladePicrossData.s), sans image', 'picrossLesson_level: ; la Triforce',
          '\t.db %d %d %d %d %d %d' % (w, h, gx, gy, left, top), '\t.dw ' + ' '.join('$%04x' % v for v in words_),
          '\t.dw $0000 $0000 $0000 $0000']
    L += db([t for c in rows for t in clue(c, left)], left)
    ups = [clue(c, top) for c in cols]
    L += db([ups[x][y] for y in range(top) for x in range(w)], w)
    code = lambda cell: (P.BASE + cell[0]) & 255
    L += ['', 'lessonMap: ; Zelda : ses tuiles, puis leurs palettes']
    L += db([code(c) for r in maps[0] for c in r], FW) + db([c[1] for r in maps[0] for c in r], FW)
    L += ['', 'lessonFaces:', '\t.dw ' + ' '.join('lessonFace%d' % i for i in range(len(FACES)))]
    for i, m in enumerate(maps):
        part = [c for r in m[fy:fy + fh] for c in r[fx:fx + fw]]
        L += ['lessonFace%d: ; %s' % (i, FACES[i])] + db(map(code, part), fw) + db([c[1] for c in part], fw)
    L += ['', 'lessonFaceSprites:', '\t.dw ' + ' '.join('lessonSprites%d' % i for i in range(len(FACES)))]
    for i, sprites in enumerate(lists):
        L += ['lessonSprites%d:' % i, '\t.db %d' % len(sprites)]
        L += ['\t.db $%02x $%02x $%02x $%02x' % (y + 16, x + AT * 8 + 8, 2 * t + FIRST_SPRITE, pal) for x, y, pal, t in sprites]
    save('balladeLeconData.s', L)
    print("leçon : %d étapes, %d tuiles, %d sprites (%d au plus à la fois), %d pixels arrondis, le visage : %d x %d tuiles" % (
        len(STEPS), len(tiles), len(sprite_tiles), max(map(len, lists)), lost, fw, fh))

    if len(sys.argv) > 1:
        cells, scale = P.make_tiles(), 3
        sheet = Image.new('RGB', (V.W * scale * 3, V.H * scale * 2))
        for i in range(6):
            im = Image.new('RGB', (V.W, V.H), ROSE)

            def cell(tx, ty, t, pal):
                for j, c in enumerate(t):
                    im.putpixel((tx * 8 + j % 8, ty * 8 + j // 8), pal[c])
            step = STEPS[min(i + 1, len(STEPS) - 1)]
            done = {c: s[2] for s in STEPS[:i + 1] for c in s[3]}
            for y in range(FH):
                for x in range(FW):
                    n, a = maps[i][y][x]
                    cell(AT + x, y, tiles[n], OUTSIDE if a & 7 == 6 else INSIDE)
            for x, y, pal, t in lists[i]:
                for j, c in enumerate(sprite_tiles[t]):
                    if c:
                        im.putpixel((AT * 8 + x + j % 8, y + j // 8), SPRITES[pal - 1][c - 1])
            for y in range(h):
                for k, t in enumerate(clue(rows[y], left)):
                    cell(gx - left + k, gy + y, cells[t - P.BASE], P.PALETTES[1])
                for x in range(w):
                    v = done.get((x, y), 0)
                    pal = P.PALETTES[4] if (x, y) in step[3] and step[4] else CELLS[:3] + [GOLD] if i == 5 else CELLS
                    cell(gx + x, gy + y, cells[P.CELLS + 4 * v + (x % 5 == 4) + 2 * (y % 5 == 4)], pal)
            for x in range(w):
                for k in range(top):
                    cell(gx + x, gy - top + k, cells[ups[x][k] - P.BASE], P.PALETTES[1])
            for y in range(FH, 18):
                for x in range(20):
                    cell(x, y, [3] * 64, TEXT)
            for k, t in enumerate(words['fr' if i < 5 else 'en']):
                cell(k % 20, 13 + k // 20, t, TEXT)
            sheet.paste(im.resize((V.W * scale, V.H * scale), 0), (i % 3 * V.W * scale, i // 3 * V.H * scale))
        sheet.save(sys.argv[1])


if __name__ == '__main__':
    main()
