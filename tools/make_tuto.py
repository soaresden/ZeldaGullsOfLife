"""Le tuto du démineur et du Mamono, avec Marine (code/ages/balladeTuto.s) : un petit champ de sable de 4 x 5
cases à gauche, elle en grand à droite, comme la leçon de picross de Zelda (tools/make_lecon.py).

art/marine_tuto.png : ses visages (80 x 96 chacun ; FACES), en haut humaine (après la fin),
en bas en mouette. Chaque tuile prend une des cinq palettes calculées ici ; les couleurs en trop sont des
sprites par-dessus. Les cases sont celles de l'arène (décor $6a, tools/make_mamono.py, lancé avant).

STEPS : ce que Marine explique et demande, dans chaque jeu (les textes : story/textes.yaml). L'outil vérifie que
chaque case demandée se trouve par la logique, avec ce qui est déjà ouvert.

Écrit dans oracles-disasm/code/ages : balladeTutoGfx.s (les tuiles), balladeTutoData.s (le reste).

Usage : python tools/make_tuto.py [APERCU.png]   (lancé par build.sh)
"""
import itertools
import os
import re
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_lecon as L  # noqa: E402
import make_picross as P  # noqa: E402

V, ROOT, DISASM = P.V, P.V.ROOT, P.V.DISASM
FACES = ['sourit', 'parle', 'ferme', 'rale', 'gronde', 'rit', 'oh']
WHO = ['humaine', 'mouette']
FW, FH, AT = 10, 12, 10             # une image, en tuiles ; sa première colonne à l'écran
W, H, GX, GY = 4, 5, 1, 1           # le champ, en cases (16 x 16) ; sa place, en tuiles
SEA, INK, CREAM = (56, 136, 168), (24, 16, 56), (248, 224, 168)
SPRITES = [[(255, 255, 255), (40, 96, 216), (120, 176, 255)],                # les palettes 1 et 2 des sprites
           [(232, 64, 72), (248, 144, 32), (248, 200, 56)]]
CURSOR = [(248, 224, 168), (232, 64, 72), INK]                              # la 0 : le cadre
FIRST_SPRITE = 4
HINT = 176                          # l'aide, sous le champ : ses 80 tuiles, à la fin de la banque 1
HINTS = V.langue.each('tuto', (('A', ': dig   ', 'B', ': mark'), ('Start', ': quit')),
                      (('A', ': creuser   ', 'B', ': marquer'), ('Start', ': fin')))
# Les briques de l'arène, dans l'ordre : 0-3, le sable meuble, la croix, les notes 1-5, les monstres battus 1-2
BRICKS = [0xbf, 0x41, 0x42, 0x43, 0x12, 0x6e, 0x69, 0x6a, 0x6b, 0x6c, 0x6d, 0x6f, 0x70]
UNDUG, CROSS, NOTE, DEAD, BOOM = 4, 5, 6, 11, 13
# Les deux champs : # une bombe ; 1, 2 : le niveau d'un monstre
FIELDS = [['#...', '..#.', '....', '....', '....'],
          ['2...', '..1.', '....', '....', '....']]
DIG, MARK, SHOW, HIDDEN = 1, 2, 3, 0x80
NONE = None
# (le texte, celui d'une erreur, l'action, la case dont elle parle, les cases ; HIDDEN : à trouver, pas de jaune)
STEPS = [
    [(0xa6, 0xaf, DIG, NONE, [(1, 4)]),
     (0xa7, 0xaf, 0, (1, 2), []),
     (0xa8, 0xb0, MARK, (1, 2), [(2, 1)]),
     (0xa9, 0xaf, DIG, (3, 2), [(3, 1)]),
     (0xaa, 0xaf, DIG, (3, 1), [(2, 0), (3, 0)]),
     (0xab, 0xb1, DIG | HIDDEN, (2, 0), [(1, 0)]),
     (0xac, 0xb1, MARK | HIDDEN, (1, 0), [(0, 0)]),
     (0xad, 0xaf, SHOW, (2, 1), []),
     (0xae, 0xaf, 0, NONE, [])],
    [(0xb2, 0xaf, DIG, NONE, [(1, 4)]),
     (0xb3, 0xaf, 0, (1, 2), []),
     (0xb4, 0xaf, DIG, (1, 2), [(2, 1)]),
     (0xb5, 0xaf, DIG, (3, 2), [(3, 1), (2, 0), (3, 0), (1, 0)]),
     (0xb6, 0xb0, MARK, (1, 0), [(0, 0)]),
     (0xb7, 0xaf, DIG, (0, 0), [(0, 0)]),
     (0xb8, 0xaf, 0, NONE, [])],
]


def around(c):
    return [(x, y) for x in range(c[0] - 1, c[0] + 2) for y in range(c[1] - 1, c[1] + 2)
            if (x, y) != c and 0 <= x < W and 0 <= y < H]


def check(field, steps):
    """Les nombres du champ ; et chaque case demandée : la seule possible, d'après les nombres visibles."""
    level = {(x, y): {'.': 0, '#': 1}.get(c) if c in '.#' else int(c) for y, r in enumerate(field) for x, c in enumerate(r)}
    number = {c: sum(level[n] for n in around(c)) for c in level}
    known, kinds = {}, sorted({v for v in level.values()})

    def dig(c):
        if c not in known:
            known[c] = level[c]
            if not level[c] and not number[c]:
                for n in around(c):
                    dig(n)

    def forced(c):
        """ce que c peut être, d'après chaque nombre visible à côté"""
        can = set(kinds)
        for n in around(c):
            if n in known and not level[n]:
                hidden = [k for k in around(n) if k not in known]
                left = number[n] - sum(known[k] for k in around(n) if k in known)
                can &= {v[hidden.index(c)] for v in itertools.product(kinds, repeat=len(hidden)) if sum(v) == left}
        return can
    for i, (_, _, action, _, cells) in enumerate(steps):
        for c in cells:
            act = action & 127
            assert not i or c in known or forced(c) == {level[c]}, 'étape %d, case %s : %s' % (i + 1, c, forced(c))
            if act == MARK:
                assert level[c]
                known[c] = level[c]
            else:
                dig(c)
    assert set(known) == set(level), 'il manque des cases'
    return [128 | level[x, y] if level[x, y] else number[x, y] for y in range(H) for x in range(W)]


def sand():
    """Les briques de l'arène (des images 16 x 16, couleurs 0-3), et leurs quatre couleurs."""
    im = Image.open(os.path.join(DISASM, 'gfx', 'ages', 'gfx_tileset6a.png')).convert('L')
    maps = open(os.path.join(DISASM, 'tileset_layouts_expanded', 'ages', 'tilesetMappings6a.bin'), 'rb').read()
    out = []
    for b in BRICKS:
        pic = [[0] * 16 for _ in range(16)]
        for q in range(4):
            n, at = maps[b * 8 + q] ^ 0x80, maps[b * 8 + 4 + q]
            assert at & 7 == 4, 'la brique %02x : une autre palette' % b
            for y in range(8):
                for x in range(8):
                    sx, sy = 7 - x if at & 0x20 else x, 7 - y if at & 0x40 else y
                    pic[q // 2 * 8 + y][q % 2 * 8 + x] = 3 - im.getpixel((n % 16 * 8 + sx, n // 16 * 8 + sy)) // 85
        out.append(pic)
    # la bombe déterrée : une étoile sur le sable
    star = [row[:] for row in out[0]]
    for y in range(16):
        for x in range(16):
            dx, dy = abs(x - 7.5), abs(y - 7.5)
            r = min(dx + 3 * dy, 3 * dx + dy, 1.6 * (dx + dy) + abs(dx - dy) * 1.2)
            if r < 16:
                star[y][x] = 3
            if r < 11:
                star[y][x] = 0
            if dx + dy < 3.2:
                star[y][x] = 3
    text = open(os.path.join(DISASM, 'data', 'ages', 'paletteData.s'), encoding='utf-8').read()
    rgb = re.findall(r'm_RGB16 \$(\w+) \$(\w+) \$(\w+)', text[text.index('paletteData4c40:'):])[8:12]
    return out + [star], [tuple(int(v, 16) * 8 for v in c) for c in rgb]


def cover(pixels):
    old, L.SPRITES = L.SPRITES, SPRITES
    try:
        return L.cover(pixels)
    finally:
        L.SPRITES = old


def portrait(who):
    im = Image.open(os.path.join(ROOT, 'art', 'marine_tuto.png')).convert('RGB')
    assert im.size == (FW * 8 * len(FACES), FH * 8 * len(WHO))
    over = {c for p in SPRITES for c in p}
    faces = [[[[im.getpixel((f * FW * 8 + tx * 8 + i % 8, who * FH * 8 + ty * 8 + i // 8)) for i in range(64)]
               for tx in range(FW)] for ty in range(FH)] for f in range(len(FACES))]
    sets = {}
    for f in faces:
        for r in f:
            for t in r:
                sets[tuple(t)] = {c: t.count(c) for c in set(t)}
    looks = list(sets.values())
    colors = sorted({c for s in looks for c in s})
    near = {c: min((k for k in colors if k not in over), key=lambda k: sum((a - b) ** 2 for a, b in zip(c, k))) for c in colors}

    def cost(look, pal):
        return sum(n * (1 if c in over else 6) + (24 if c in over else 0) for c, n in look.items() if c not in pal)
    # cinq palettes ; la première a la mer et l'encre
    pals = [frozenset(p) for p in itertools.combinations(colors, 4)]
    table = {p: [cost(s, p) for s in looks] for p in pals}
    first = [p for p in pals if SEA in p and INK in p]
    best = None
    for start in first:
        chosen, now = [start], table[start]
        for _ in range(4):
            p = min(pals, key=lambda p: sum(map(min, now, table[p])))
            chosen.append(p)
            now = list(map(min, now, table[p]))
        for _ in range(3):
            for i in range(1, 5):
                rest = [min(v) for v in zip(*(table[c] for j, c in enumerate(chosen) if j != i))]
                chosen[i] = min(pals, key=lambda p: sum(map(min, rest, table[p])))
        total = sum(min(v) for v in zip(*(table[c] for c in chosen)))
        if best is None or total < best[0]:
            best = total, chosen
    chosen = [[SEA, INK] + sorted(best[1][0] - {SEA, INK})] + [sorted(p) for p in best[1][1:]]

    tiles, sprite_tiles, maps, lists, lost = [], [], [], [], 0
    for f in faces:
        rows, extra = [], {}
        for ty in range(FH):
            row = []
            for tx in range(FW):
                t = f[ty][tx]
                n = min(range(5), key=lambda i: cost(sets[tuple(t)], frozenset(chosen[i])))
                pal, out = chosen[n], []
                for i, c in enumerate(t):
                    if c not in pal:
                        if c in over:
                            extra[tx * 8 + i % 8, ty * 8 + i // 8] = c
                        else:
                            lost += 1
                        c = min(pal, key=lambda k: sum((a - b) ** 2 for a, b in zip(near[c], k)))
                    out.append(pal.index(c))
                t = tuple(out)
                if t not in tiles:
                    tiles.append(t)
                row.append((tiles.index(t), 8 | 3 + n))
            rows.append(row)
        maps.append(rows)
        found = cover(extra)
        # (une ligne porte dix sprites ; le cadre est à gauche, jamais à la même hauteur que trop d'autres)
        for y in range(FH * 8):
            assert sum(s[1] <= y < s[1] + 16 for s in found) <= 8, '%s : trop de sprites, ligne %d' % (WHO[who], y)
        for s in found:
            if s[3] not in sprite_tiles:
                sprite_tiles.append(s[3])
        lists.append([(x, y, pal, sprite_tiles.index(t)) for x, y, pal, t in found])
    assert len(tiles) <= HINT, '%s : trop de tuiles (%d)' % (WHO[who], len(tiles))
    print('tuto, Marine %s : %d tuiles, %d de sprites (%d au plus à la fois), %d pixels arrondis' % (
        WHO[who], len(tiles), len(sprite_tiles), max(map(len, lists)), lost))
    return tiles, sprite_tiles, maps, lists, chosen


def soot(c):
    """Après la bombe : la même couleur, sous la suie."""
    if c in (SEA, INK, *SPRITES[0]):        # (ses yeux restent clairs)
        return c
    v = (c[0] * 3 + c[1] * 6 + c[2]) // 10
    return tuple(int(k + v * .28) for k in (24, 20, 30))


def frame_tiles():
    """art/cadre.txt : le cadre autour d'une case, deux sprites de 8 x 16."""
    rows = [r for r in open(os.path.join(ROOT, 'art', 'cadre.txt'), encoding='utf-8').read().split('\n') if r and r[0] != '#']
    return [['.wrk'.index(rows[y][x0 + x]) for y in range(16) for x in range(8)] for x0 in (0, 8)]


def edge_tiles():
    """La mer (0), puis le bord du champ : un trait d'encre côté case (haut, bas, gauche, droite, les coins)."""
    out = [[0] * 64]
    line = lambda t: [[int(t(x, y)) for x in range(8)] for y in range(8)]
    for t in (lambda x, y: y > 5, lambda x, y: y < 2, lambda x, y: x > 5, lambda x, y: x < 2,
              lambda x, y: x > 5 and y > 5 and x + y > 12, lambda x, y: x < 2 and y > 5 and y - x > 5,
              lambda x, y: x > 5 and y < 2 and x - y > 5, lambda x, y: x < 2 and y < 2 and x + y < 2):
        out.append(sum(line(t), []))
    return out


def hints(lang):
    old, L.HINTS = L.HINTS, HINTS
    try:
        return L.hints(lang)
    finally:
        L.HINTS = old


def main():
    fields = [check(f, s) for f, s in zip(FIELDS, STEPS)]
    bricks, ground = sand()
    lit = [tuple((c[i] + 2 * (255, 224, 72)[i]) // 3 if k < 3 else c[i] for i in range(3)) for k, c in enumerate(ground)]
    edges = edge_tiles()
    tiles = edges + [[b[q // 2 * 8 + i // 8][q % 2 * 8 + i % 8] for i in range(64)] for b in bricks for q in range(4)]
    people = [portrait(n) for n in range(2)]
    words = {lang: hints(lang) for lang in HINTS}

    def rows2bpp(t):
        for y in range(len(t) // 8):
            r = t[y * 8:y * 8 + 8]
            yield sum((c & 1) << (7 - x) for x, c in enumerate(r))
            yield sum((c >> 1) << (7 - x) for x, c in enumerate(r))

    def db(data, per=20):
        data = list(data)
        return ['\t.db ' + ' '.join('$%02x' % b for b in data[i:i + per]) for i in range(0, len(data), per)]

    rgb15 = lambda c: '$%04x' % (c[0] >> 3 | c[1] >> 3 << 5 | c[2] >> 3 << 10)
    dw = lambda p: '\t.dw ' + ' '.join(map(rgb15, p))

    def save(name, lines):
        with open(os.path.join(DISASM, 'code', 'ages', name), 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(lines) + '\n')
    head = '; Généré par tools/make_tuto.py (ne pas modifier à la main) : le tuto du démineur et du Mamono'
    G = [head + ', les tuiles', '', 'tutoTiles: ; la mer, le bord, les cases']
    for t in tiles:
        G += db(rows2bpp(t), 16)
    G += ['tutoFrameTiles: ; le cadre (art/cadre.txt)']
    for t in frame_tiles():
        G += db(rows2bpp(t), 32)
    for n, (ts, ss, _, _, _) in enumerate(people):
        G += ['tutoMarine%dTiles: ; %s (art/marine_tuto.png)' % (n, WHO[n])]
        for t in ts:
            G += db(rows2bpp(t), 16)
        G += ['tutoMarine%dSprites:' % n]
        for t in ss:
            G += db(rows2bpp(t), 32)
    G += ["tutoHints: ; l'aide, sous le champ : 1280 octets par langue, dans l'ordre de wActiveLanguage"]
    for lang, ts in words.items():
        G += ['; ' + V.langue.NAMES[lang]]
        for t in ts:
            G += db(rows2bpp(t), 16)
    save('balladeTutoGfx.s', G)

    base = lambda n: (P.BASE + n) & 255
    D = [head, '.define TUTO_TILE_BLOCKS %d' % len(tiles), '.define TUTO_SEA $%02x' % base(0), '.define TUTO_EDGE $%02x' % base(1),
         '.define TUTO_BRICK $%02x ; + 4 x la brique + le quart' % base(len(edges)),
         '.define TUTO_UNDUG %d' % UNDUG, '.define TUTO_CROSS %d' % CROSS, '.define TUTO_NOTE %d' % NOTE,
         '.define TUTO_DEAD %d' % DEAD, '.define TUTO_BOOM %d' % BOOM,
         '.define TUTO_HINT $%02x ; (banque 1)' % base(HINT), '.define TUTO_HINT_ADDRESS $%04x' % (0x8800 + HINT * 16),
         '.define TUTO_W %d' % W, '.define TUTO_H %d' % H, '.define TUTO_GX %d' % GX, '.define TUTO_GY %d' % GY,
         '.define TUTO_MARINE_X %d' % AT, '.define TUTO_MARINE_W %d' % FW, '.define TUTO_MARINE_H %d' % FH]
    D += ['.define TUTO_FACE_%s %d' % (n.upper(), i) for i, n in enumerate(FACES)]
    for n, (ts, ss, _, _, _) in enumerate(people):
        D += ['.define TUTO_MARINE%d_BLOCKS %d' % (n, min(128, len(ts))), '.define TUTO_MARINE%d_BLOCKS_2 %d' % (n, max(1, len(ts) - 128)),
              '.define TUTO_MARINE%d_SPRITE_BLOCKS %d' % (n, 2 * len(ss))]
    D += ['', '; Le texte (la palette 0) ; les cases, les cases en jaune ; puis Marine (de la 3 à la 7)', 'tutoPalettes:',
          dw(L.TEXT), dw(ground), dw(lit)]
    for n, person in enumerate(people):
        D += ['tutoMarine%dPalettes: ; %s' % (n, WHO[n])] + [dw(p) for p in person[4]]
        D += ['tutoMarine%dSoot: ; sous la suie' % n] + [dw(map(soot, p)) for p in person[4]]
    D += ['tutoSpritePalettes: ; le cadre ; par-dessus Marine'] + ['\t.dw $0000 ' + ' '.join(map(rgb15, p)) for p in [CURSOR] + SPRITES]
    D += ['', '; Les champs : le nombre de chaque case, ou $80 + le niveau de ce qui y est caché']
    for n, f in enumerate(fields):
        D += ['tutoField%d: ; %s' % (n, ('le démineur', 'le Mamono')[n])] + db(f, W)
    D += ['', "; Les étapes : le texte, celui d'une erreur, l'action (0 rien, 1 creuser, 2 marquer, 3 la bombe ; + $80 : à", '; trouver, rien en jaune), la case dont elle parle ($ff : aucune), les cases']
    for n, steps in enumerate(STEPS):
        D += ['.define TUTO_STEPS_%d %d' % (n, len(steps)), 'tutoSteps%d:' % n,
              '\t.dw ' + ' '.join('tutoStep%d_%d' % (n, i) for i in range(len(steps)))]
        for i, (text, wrong, act, look, cells) in enumerate(steps):
            code = lambda c: '$ff' if c is None else '$%02x' % (c[1] << 4 | c[0])
            D += ['tutoStep%d_%d:' % (n, i), '\t.db <TX_5c%02x, <TX_5c%02x, $%02x, %s, %s$ff' % (
                text, wrong, act, code(look), ''.join(code(c) + ', ' for c in cells))]
    for n, (_, _, maps, lists, _) in enumerate(people):
        D += ['', 'tutoFaces%d: ; ses visages : les tuiles, puis leurs palettes' % n, '\t.dw ' + ' '.join('tutoFace%d_%d' % (n, i) for i in range(len(FACES)))]
        for i, m in enumerate(maps):
            D += ['tutoFace%d_%d: ; %s' % (n, i, FACES[i])] + db([base(c[0]) for r in m for c in r], FW) + db([c[1] for r in m for c in r], FW)
        D += ['', 'tutoFaceSprites%d:' % n, '\t.dw ' + ' '.join('tutoSprites%d_%d' % (n, i) for i in range(len(FACES)))]
        for i, sprites in enumerate(lists):
            D += ['tutoSprites%d_%d:' % (n, i), '\t.db %d' % len(sprites)]
            D += ['\t.db $%02x $%02x $%02x $%02x' % (y + 16, x + AT * 8 + 8, 2 * t + FIRST_SPRITE, pal) for x, y, pal, t in sprites]
    save('balladeTutoData.s', D)

    if len(sys.argv) > 1:
        scale = 2
        sheet = Image.new('RGB', (160 * scale * 4, 144 * scale * 4))
        for k in range(len(FACES) * 2):
            who, face = divmod(k, len(FACES))
            ts, ss, maps, lists, pals = people[who]
            im = Image.new('RGB', (160, 144), SEA)

            def cell(tx, ty, t, pal):
                for j, c in enumerate(t):
                    im.putpixel((tx * 8 + j % 8, ty * 8 + j // 8), tuple(pal[c]))
            for y in range(FH):
                for x in range(FW):
                    n, a = maps[face][y][x]
                    p = pals[(a & 7) - 3]
                    cell(AT + x, y, ts[n], [soot(c) for c in p] if face == 6 else p)
            for x, y, pal, t in lists[face]:
                for j, c in enumerate(ss[t]):
                    if c:
                        im.putpixel((AT * 8 + x + j % 8, y + j // 8), SPRITES[pal - 1][c - 1])
            for x in range(W):
                for y in range(H):
                    v = fields[who][y * W + x]
                    b = UNDUG if (x + y + face) % 3 == 0 else v if v < 128 else DEAD + v - 129 if who else BOOM
                    for q in range(4):
                        cell(GX + 2 * x + q % 2, GY + 2 * y + q // 2, tiles[len(edges) + 4 * b + q], lit if (x, y) == (3, 1) else ground)
            sheet.paste(im.resize((160 * scale, 144 * scale), 0), (k % 4 * 160 * scale, k // 4 * 144 * scale))
        sheet.save(sys.argv[1])


if __name__ == '__main__':
    main()
