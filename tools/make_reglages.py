"""La page « Options » du menu (code/ages/balladeReglages.s) : les cinq drapeaux (art/drapeaux.txt), puis deux petits
écrans du jeu (art/reglages.txt), la barre d'état en haut sur l'un, en bas sur l'autre. Pas de mots, sauf le titre, écrit
dans chaque langue.

L'écran : une carte de 32 x 18 tuiles, et les deux rangées du titre pour chaque langue. Tout est décalé de 4 pixels à
droite (SCX) : les cinq drapeaux et les petits écrans sont centrés. Écrit dans oracles-disasm/code/ages :
balladeReglagesGfx.s (les tuiles et les cartes, alignées pour la copie DMA), balladeReglagesData.s (les palettes, les
sprites).

Usage : python tools/make_reglages.py [APERCU.png]   (lancé par build.sh)
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import langue  # noqa: E402
import make_drapeaux as F  # noqa: E402
import make_voyage as V  # noqa: E402

W, H = 160, 144
SHIFT = 4                           # le décalage de tout l'écran, en pixels
TITLES = langue.each('options', 'OPTIONS', 'OPTIONS')
TITLE_ROW, FLAG_ROW, FIRST_ROW = 2, 6, 10   # la rangée du titre, celle des drapeaux, celle du haut des petits écrans
COLUMNS = (2, 11)                   # leur première colonne : la barre en haut, la barre en bas
FLAG_STEP = 4                       # d'un drapeau à l'autre, en tuiles
COLS, ROWS = 6, 5
TEXT, BAR, FIELD = 0, 1, 2
PALETTES = [
    [(0, 0, 0), (96, 96, 112), (160, 160, 176), (248, 200, 64)],       # le fond, le cadre, le titre
    [(248, 240, 200), (224, 32, 40), (48, 96, 216), (16, 16, 16)],     # la barre
    [(248, 224, 152), (56, 168, 64), (56, 120, 232), (16, 24, 16)],    # l'image
]
INK = {'barre': '.rbk', 'image': '.vbk'}
# Le cadre : d'or sur la rangée où l'on est, gris sur l'autre
SPRITE_COLORS = [{'k': (0, 0, 0), 'd': (248, 176, 32), 'D': (255, 240, 144)},
                 {'k': (0, 0, 0), 'd': (88, 88, 104), 'D': (152, 152, 168)}]


def read_art():
    blocks, name = {}, None
    for line in open(os.path.join(V.ROOT, 'art', 'reglages.txt'), encoding='utf-8').read().split('\n'):
        if line.startswith('@'):
            name, size = line[1:].split()
            blocks[name] = []
        elif line and not line.startswith('#'):
            blocks[name].append(line)
            assert len(line) == int(size.split('x')[0]), '%s : %r' % (name, line)
    return blocks


def rows2bpp(t):
    for y in range(len(t) // 8):
        row = t[y * 8:y * 8 + 8]
        yield sum((c & 1) << (7 - x) for x, c in enumerate(row))
        yield sum((c >> 1) << (7 - x) for x, c in enumerate(row))


def db(data, per=20):
    data = list(data)
    return ['\t.db ' + ' '.join('$%02x' % b for b in data[i:i + per]) for i in range(0, len(data), per)]


def rgb15(c):
    return '$%04x' % (c[0] >> 3 | c[1] >> 3 << 5 | c[2] >> 3 << 10)


def write_title(px, title, glyphs, widths):
    end = V.write([[0] * W for _ in range(16)], 0, title, 3, glyphs, widths)
    V.write(px[TITLE_ROW * 8:TITLE_ROW * 8 + 16], (W - end) // 2 - SHIFT, title, 3, glyphs, widths)


def screen(art, flags):
    """L'écran sans le titre (des couleurs 0 à 3) et la palette de chaque tuile."""
    px, pal = [[0] * W for _ in range(H)], [[TEXT] * 20 for _ in range(18)]
    for n, code in enumerate(langue.CODES):
        letters = list(F.COLORS[code])
        for y, line in enumerate(flags[code]):
            for x, c in enumerate(line):
                px[FLAG_ROW * 8 + y][n * FLAG_STEP * 8 + x] = letters.index(c)
                pal[FLAG_ROW + y // 8][n * FLAG_STEP + x // 8] = len(PALETTES) + n
    for col, bar_row in zip(COLUMNS, (0, ROWS - 1)):
        x0, y0 = col * 8, FIRST_ROW * 8
        for y in range(-2, ROWS * 8 + 2):           # le cadre : un trait, à un pixel
            for x in range(-2, COLS * 8 + 2):
                if x in (-2, COLS * 8 + 1) or y in (-2, ROWS * 8 + 1):
                    px[y0 + y][x0 + x] = 1
        for name, first in (('barre', bar_row), ('image', 0 if bar_row else 1)):
            lines = art[name]
            if name == 'barre' and bar_row:         # (en bas, son trait noir est au-dessus)
                lines = lines[-1:] + lines[:-1]
            for y, line in enumerate(lines):
                for x, c in enumerate(line):
                    px[y0 + first * 8 + y][x0 + x] = INK[name].index(c)
                    pal[FIRST_ROW + first + y // 8][col + x // 8] = BAR if name == 'barre' else FIELD
    return px, pal


def frame(x, y, width, height, margin, palette):
    """Le cadre du choix autour d'une image : son coin, retourné ($20 : gauche-droite, $40 : haut-bas ; 16 lignes de haut)"""
    return [(y - margin + dy * (height + 2 * margin - 16), x + SHIFT - margin + dx * (width + 2 * margin - 8), 0,
             0x20 * dx | 0x40 * dy | palette) for dy in (0, 1) for dx in (0, 1)]


def main():
    art = read_art()
    glyphs, widths = V.font()
    tiles, index = [(0,) * 64], {(0,) * 64: 0}

    def cells(px, rows):
        """Les tuiles de ces rangées, en rangées de 32"""
        out = []
        for ty in rows:
            for tx in range(20):
                t = tuple(px[ty * 8 + y][tx * 8 + x] for y in range(8) for x in range(8))
                if t not in index:
                    index[t] = len(tiles)
                    tiles.append(t)
                out.append(index[t])
            out += [0] * 12
        return out

    px, pal = screen(art, V.read_art('drapeaux.txt'))
    background, titles = cells(px, range(18)), {}
    for lang, title in TITLES.items():
        write_title(clean := [[0] * W for _ in range(H)], title, glyphs, widths)
        titles[lang] = cells(clean, (TITLE_ROW, TITLE_ROW + 1))
    assert len(tiles) <= 256, '%d tuiles' % len(tiles)
    corner = [('.' + 'dDk').index(c) for r in art['coin'] for c in r] + [0] * 64
    frames = {'reglagesFrame': [frame(COLUMNS[0] * 8, FIRST_ROW * 8, COLS * 8, ROWS * 8, 6, p) for p in (0, 1)],
              'reglagesFlagFrame': [frame(0, FLAG_ROW * 8, 24, 16, 4, p) for p in (0, 1)]}
    print('page des options : %d tuiles' % len(tiles))

    head = '; Généré par tools/make_reglages.py (ne pas modifier à la main) : la page des options'
    L = [head + ', les tuiles et les cartes (copiées par DMA)', '', 'reglagesTiles:']
    for t in tiles:
        L += db(rows2bpp(t), 16)
    if len(tiles) < 256:
        L += ['\t.dsb %d $00' % ((256 - len(tiles)) * 16)]
    L += ['reglagesSprites:'] + db(rows2bpp(corner), 32)
    # (les tuiles vont en $8800-$97ff : la 1re a le numéro $80)
    L += ['; La carte (32 x 18 tuiles), la palette de chaque tuile', 'reglagesMap:'] + db((t ^ 0x80 for t in background), 32)
    L += ['reglagesAttributes:'] + db((p for r in pal for p in r + [TEXT] * 12), 32)
    L += ['; Les deux rangées du titre, dans l\'ordre de wActiveLanguage', 'reglagesTitles:']
    L += [x for lang in langue.CODES for x in db((t ^ 0x80 for t in titles[lang]), 32)]
    dest = os.path.join(V.DISASM, 'code', 'ages')
    open(os.path.join(dest, 'balladeReglagesGfx.s'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
    L = [head, '.define REGLAGES_APART %d ; d\'un petit écran à l\'autre, en pixels' % ((COLUMNS[1] - COLUMNS[0]) * 8),
         '.define REGLAGES_SHIFT %d ; le décalage de l\'écran' % SHIFT,
         '.define REGLAGES_TITLE $%04x ; où va le titre' % (0x9800 + TITLE_ROW * 32), '']
    L += ['reglagesBgPalettes:'] + ['\t.dw ' + ' '.join(rgb15(c) for c in (list(p) + [(0, 0, 0)] * 4)[:4])
                                    for p in PALETTES + [F.COLORS[c].values() for c in langue.CODES]]
    L += ['reglagesBgPalettesEnd:', 'reglagesSpritePalettes:']
    L += ['\t.dw $0000 ' + ' '.join(rgb15(p[c]) for c in 'dDk') for p in SPRITE_COLORS]
    L += ['; Le cadre du choix, sur le premier petit écran, sur le premier drapeau : d\'or, puis gris']
    for name, both in frames.items():
        for label, sprites in zip((name, name + 'Grey'), both):
            L += [label + ':', '\t.db %d' % len(sprites)]
            L += ['\t.db $%02x $%02x $%02x $%02x' % (y + 16, x + 8, t, a) for y, x, t, a in sprites]
    open(os.path.join(dest, 'balladeReglagesData.s'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')

    if len(sys.argv) > 1:
        colors = PALETTES + [list(F.COLORS[c].values()) for c in langue.CODES]
        sheet = Image.new('RGB', (W * len(langue.CODES), H))
        for n, lang in enumerate(langue.CODES):
            im = Image.new('RGB', (W, H))
            for y in range(H):
                for x in range(W):
                    c, r = (x - SHIFT) // 8 % 32, y // 8
                    t = (titles[lang][(r - TITLE_ROW) * 32 + c] if r in (TITLE_ROW, TITLE_ROW + 1) else background[r * 32 + c])
                    im.putpixel((x, y), colors[(pal[r] + [TEXT] * 12)[c]][tiles[t][y % 8 * 8 + (x - SHIFT) % 8]])
            for sprites, dx in ((frames['reglagesFrame'][0], n % 2 * (COLUMNS[1] - COLUMNS[0]) * 8),
                                (frames['reglagesFlagFrame'][1], n * FLAG_STEP * 8)):
                for y, x, t, a in sprites:
                    for i in range(128):
                        c = corner[i]
                        X, Y = x + dx + (7 - i % 8 if a & 0x20 else i % 8), y + (15 - i // 8 if a & 0x40 else i // 8)
                        if c and 0 <= X < W:
                            im.putpixel((X, Y), SPRITE_COLORS[a & 7]['dDk'[c - 1]])
            sheet.paste(im, (n * W, 0))
        sheet.resize((sheet.width * 3, H * 3), 0).save(sys.argv[1])


if __name__ == '__main__':
    main()
