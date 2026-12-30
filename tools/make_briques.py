"""L'écran du casse-pierres des Gorons (3:2d) : la galerie vue de face, le cadre de rochers, les pierres à
casser, les chances en haut ; et les trois tableaux. Le jeu : code/ages/balladeBriques.s ; Roulo, la poutre :
art/briques.txt.

Son décor à lui, le $64 : gfx_tileset64.png, tilesetMappings64.bin, tilesetCollisions64.bin. Une pierre fait
16 x 8 ; une brique (16 x 16) en montre deux, l'une sur l'autre : seize briques de suite, STONES + 4 x celle
du haut + celle du bas (0 rien, 1 une pierre brune, 2 une grise : deux coups, 3 une dorée : un rubis).
Écrit aussi code/ages/balladeBriquesData.s (les numéros des briques, les tableaux) ; vérifie la salle
(story/salles/braise_interieurs.txt) et ses couleurs (paletteData.s). Lancé par build.sh.

Usage : python tools/make_briques.py [APERÇU.png]
"""
import math
import os
import re
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_foule import DISASM, ROOT, safe_bricks  # noqa: E402

DECOR = 0x64
STONES = 0x40           # les seize briques de pierres (Link ne les touche jamais)
W, H = 160, 128
LEFT, RIGHT, TOP, GROUND = 16, 144, 16, 120
# D d le fond de la galerie, K le noir, G g la terre ; B b n les pierres brunes, C c m les grises, O o p les
# dorées, R r s les rochers du cadre ; Y y Roulo (ses chances)
RGB = {'D': (4, 2, 4), 'd': (8, 4, 5), 'K': (1, 0, 1), 'G': (24, 11, 4), 'g': (15, 6, 3),
       'B': (30, 15, 7), 'b': (22, 8, 3), 'n': (12, 4, 2), 'C': (25, 27, 30), 'c': (14, 16, 20), 'm': (7, 8, 12),
       'O': (31, 29, 14), 'o': (29, 19, 3), 'p': (17, 8, 1), 'R': (16, 8, 7), 'r': (10, 5, 5), 's': (6, 3, 3),
       'Y': (31, 27, 16), 'y': (27, 15, 4)}
PALETTES = {2: 'DdGg', 3: 'DBbn', 4: 'DCcm', 5: 'DOop', 6: 'KRrs', 7: 'KYyr'}

# Les pierres, 16 x 8 (deux dessins par sorte ne serviraient à rien : une brique, un dessin)
SHAPES = {
    1: ('DBBBBBBBBBBBBBDD', 'BBbbbbbbbbbbbbnD', 'BbbbbnbbbbbbbbnD', 'BbbbnbbbbbBbbbnD',
        'BbbbbbbbbbbbbbnD', 'BbbbbbbbbnbbbnnD', 'DnnnnnnnnnnnnnDD', 'DDDDDDDDDDDDDDDD'),
    2: ('DCCCCCCCCCCCCCDD', 'CCcccccccccccCmD', 'CcCmccccccCmccmD', 'CccccccccccccccD',
        'CccccccccccccccD', 'CcCmccccccCmccmD', 'CmmmmmmmmmmmmmmD', 'DDDDDDDDDDDDDDDD'),
    3: ('DOOOOOOOOOOOOODD', 'OOooooOOooooooPD', 'OooooOoopoooooPD', 'OoooOooooPooooPD',
        'OoooOooooPooooPD', 'OooooOooPoooooPD', 'DPPPPPPPPPPPPPDD', 'DDDDDDDDDDDDDDDD'),
}
SHAPES = {k: tuple(l.replace('P', 'p') for l in v) for k, v in SHAPES.items()}
# Une chance (la tête de Roulo), et la place vide
CHANCE = ('................', '................', '.....KKKKKK.....', '....KyyYYyyK....', '...KyyyyyyyyK...',
          '..KyyyyyyyyyyK..', '..KyyKYYYYKyyK..', '..KyyKYYYYKyyK..', '..KyYYYYYYYYyK..', '..KyYYYKKYYYyK..',
          '...KyYYYYYYyK...', '....KyyyyyyK....', '.....KKKKKK.....', '................', '................', '................')
# Les tableaux : huit pierres par rangée, six rangées
LEVELS = [
    ('........', '11111111', '11311311', '11111111', '........', '........'),
    ('...22...', '..2112..', '.211112.', '.213312.', '..2112..', '...22...'),
    ('.22..22.', '21122112', '21311312', '.211112.', '..2112..', '...22...'),
]
# La vitesse de Roulo (en points par image) : les trois tableaux, puis plus vite encore ; ses départs, de la
# gauche à la droite de la poutre (en degrés, depuis le haut)
SPEEDS = (1.35, 1.6, 1.85, 2.1)
ANGLES = (-57, -40, -24, -8, 8, 24, 40, 57)


def paint():
    px = [['D'] * W for _ in range(H)]
    # le fond : quelques traces de pioche (le même motif toutes les 16 colonnes et lignes)
    for y in range(H):
        for x in range(W):
            if (x % 16, y % 16) in ((3, 4), (4, 5), (5, 5), (12, 11), (11, 12)):
                px[y][x] = 'd'
    # la terre
    for y in range(GROUND, H):
        for x in range(LEFT, RIGHT):
            px[y][x] = 'G' if y == GROUND else 'g'
            if y > GROUND + 1 and (x % 16, y - GROUND) in ((2, 4), (3, 4), (9, 3), (12, 6), (13, 6), (6, 6)):
                px[y][x] = 'G'
    # le cadre : des blocs de rocher de 16 x 16, en quinconce
    rock = ('KKKKKKKKKKKKKKKK', 'KRRRRRRKRRRRRRRK', 'KRrrrrsKRrrrrrsK', 'KRrrrrsKRrrrrrsK', 'KRrrrssKRrrrrrsK',
            'KrrrssKKRrrrrssK', 'KssssKRKrsssssKK', 'KKKKKRRRKKKKKKRK', 'KRRKRRrrrsKRRRRK', 'KRrKRrrrrrsKRrrK',
            'KrrKRrrrrrsKRrsK', 'KrsKRrrrrrsKRrsK', 'KrsKrrrrrssKrrsK', 'KssKrssssssKrssK', 'KKKKKKKKKKKKKKKK', 'KKKKKKKKKKKKKKKK')
    for y in range(H):
        for x in range(W):
            if y < TOP or x < LEFT or x >= RIGHT:
                px[y][x] = rock[y % 16][x % 16]
    return px


def main():
    px = paint()
    gfx, placed = Image.new('L', (128, 128), 255), {}

    def tile(cell):
        used = {v for line in cell for v in line}
        pal = next((p for p in PALETTES if used <= set(PALETTES[p])), None)
        assert pal, 'aucune palette pour %s' % sorted(used)
        look = tuple(tuple(PALETTES[pal].index(v) for v in line) for line in cell)
        for flag, same in ((0, look), (0x20, tuple(l[::-1] for l in look)), (0x40, look[::-1]),
                           (0x60, tuple(l[::-1] for l in look[::-1]))):
            if same in placed:
                return placed[same] ^ 0x80, 0x08 | flag | pal
        n = placed[look] = len(placed)
        assert n < 256, 'briques : plus de 256 tuiles'
        for i in range(64):
            gfx.putpixel((n % 16 * 8 + i % 8, n // 16 * 8 + i // 8), 255 - 85 * look[i // 8][i % 8])
        return n ^ 0x80, 0x08 | pal

    def brick(square):
        quad = [tile([square[q // 2 * 8 + y][q % 2 * 8:q % 2 * 8 + 8] for y in range(8)]) for q in range(4)]
        return bytes([t for t, _ in quad] + [f for _, f in quad])

    pool = [b for b in safe_bricks()[0] if not STONES <= b < STONES + 16]
    maps, cols, bricks, grid = bytearray(256 * 8), bytearray(256), {}, []
    for r in range(H // 16):
        grid.append([])
        for c in range(W // 16):
            wall = 0x0f if r == 0 or c in (0, 9) else 0
            look = brick([px[r * 16 + y][c * 16:c * 16 + 16] for y in range(16)]) + bytes([wall])
            if look not in bricks:
                b = bricks[look] = pool.pop(0)
                maps[b * 8:b * 8 + 8], cols[b] = look[:8], wall
            grid[r].append(bricks[look])
    # les pierres, deux par brique ; vide : le fond (la rangée du bas du fond a les mêmes traces partout)
    floor = [px[32 + y][32:48] for y in range(16)]
    for n in range(16):
        square = [list(SHAPES[n >> 2][y]) if n >> 2 else floor[y] for y in range(8)]
        square += [list(SHAPES[n & 3][y]) if n & 3 else floor[8 + y] for y in range(8)]
        maps[(STONES + n) * 8:(STONES + n) * 8 + 8] = brick(square)
    # les chances : sur les rochers du haut
    chance, none = pool.pop(0), grid[0][1]
    maps[chance * 8:chance * 8 + 8] = brick([['K' if v == '.' else v for v in CHANCE[y]] for y in range(16)])
    cols[chance] = 0x0f
    rows = [' '.join('%02x' % b for b in row) for row in grid]

    # les tableaux : quatre rangées de briques (y 16 à 79) ; les pierres commencent une demi-brique plus bas
    data = ['; Généré par tools/make_briques.py (ne pas modifier à la main) : le casse-pierres des Gorons',
            '.define BRIQUES_STONES $%02x' % STONES, '.define BRIQUES_CHANCE $%02x' % chance,
            '.define BRIQUES_NO_CHANCE $%02x' % none, '.define BRIQUES_LEVELS %d' % len(LEVELS), '',
            '; Le nombre de pierres de chaque tableau', 'briquesCounts:',
            '\t.db ' + ' '.join('%d' % sum(ch != '.' for row in lv for ch in row) for lv in LEVELS), '',
            '; Quatre rangées de huit briques : 4 x la pierre du haut + celle du bas', 'briquesLevels:']
    for n, level in enumerate(LEVELS):
        lines = ['........'] + list(level) + ['........']
        assert len(level) == 6 and all(len(l) == 8 for l in level)
        v = [[0 if ch == '.' else int(ch) for ch in line] for line in lines]
        data.append('\t; tableau %d' % (n + 1))
        data += ['\t.db ' + ' '.join('$%x' % (v[r][c] * 4 + v[r + 1][c]) for c in range(8)) for r in range(0, 8, 2)]

    data += ['', '; Les vitesses (x puis y, 8.8), pour les huit parts de la poutre', 'briquesSpeeds:']
    for s in SPEEDS:
        data += ['\t.dw ' + ' '.join('$%04x $%04x' % (round(256 * s * math.sin(math.radians(a))) & 0xffff,
                                                     round(-256 * s * math.cos(math.radians(a))) & 0xffff) for a in ANGLES)]

    if len(sys.argv) > 1:
        im = Image.new('RGB', ((W + 4) * (len(LEVELS) + 1), H))
        shapes = {0: None, **SHAPES}
        for n in range(len(LEVELS) + 1):
            view = [row[:] for row in px]
            if n:
                for r, line in enumerate(LEVELS[n - 1]):
                    for c, ch in enumerate(line):
                        if ch != '.':
                            for y in range(8):
                                view[24 + r * 8 + y][16 + c * 16:32 + c * 16] = shapes[int(ch)][y]
            for k in range(3):
                for y in range(16):
                    for x in range(16):
                        view[y][96 + k * 16 + x] = 'K' if CHANCE[y][x] == '.' else CHANCE[y][x]
            for y in range(H):
                for x in range(W):
                    im.putpixel((n * (W + 4) + x, y), tuple(v * 255 // 31 for v in RGB[view[y][x]]))
        im.resize((im.width * 2, im.height * 2), 0).save(sys.argv[1])
        print('\n'.join(rows))
        print(len(bricks) + 17, 'briques,', len(placed), 'tuiles')
        print('\n'.join('\t; %d\n' % p + '\n'.join('\tm_RGB16 $%02x $%02x $%02x' % RGB[c] for c in PALETTES[p])
                        for p in sorted(PALETTES)))
        return
    text = open(os.path.join(ROOT, 'story', 'salles', 'braise_interieurs.txt'), encoding='utf-8').read()
    if text.split('salle 3:2d decor %02x\n' % DECOR)[-1].split('\n')[:8] != rows:
        sys.exit('briques : la salle 3:2d decor %02x (story/salles/braise_interieurs.txt) doit être\n' % DECOR + '\n'.join(rows))
    pals = open(os.path.join(DISASM, 'data', 'ages', 'paletteData.s'), encoding='utf-8').read()
    pals = pals.split('\npaletteDataBriques:')[1]
    written = [tuple(int(v, 16) for v in m) for m in re.findall(r'm_RGB16 \$(\w+) \$(\w+) \$(\w+)', pals)[:24]]
    assert written == [RGB[c] for p in sorted(PALETTES) for c in PALETTES[p]], 'paletteDataBriques : autres couleurs'

    lay = os.path.join(DISASM, 'tileset_layouts_expanded', 'ages', 'tileset%s%02x.bin')
    original = Image.open(os.path.join(DISASM, 'gfx', 'ages', 'gfx_tileset2b.png'))
    out = gfx.convert('P')
    out.putpalette(original.getpalette())
    out.putdata([{255: 0, 170: 1, 85: 2, 0: 3}[v] for v in gfx.tobytes()])
    out.save(os.path.join(DISASM, 'gfx', 'ages', 'gfx_tileset%02x.png' % DECOR))
    open(lay % ('Mappings', DECOR), 'wb').write(maps)
    open(lay % ('Collisions', DECOR), 'wb').write(cols)
    with open(os.path.join(DISASM, 'code', 'ages', 'balladeBriquesData.s'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(data) + '\n')
    print('casse-pierres : %d briques, %d tuiles, dans le décor %02x' % (len(bricks) + 17, len(placed), DECOR))


if __name__ == '__main__':
    main()
