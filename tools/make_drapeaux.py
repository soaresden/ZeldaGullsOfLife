"""L'écran du choix de la langue, au tout début du jeu : cinq drapeaux sur une ligne (oracles-disasm/code/ages/balladeLangue.s).

La nuit, la mer : les cinq drapeaux (art/drapeaux.txt, 24 x 16, une palette chacun), dans l'ordre de wActiveLanguage
(langue.CODES) ; un cadre d'or et Marine en mouette sur celui qui est visé, le nom de la langue dessous (la police du jeu).

Écrit dans oracles-disasm/code/ages : balladeDrapeauxGfx.s (une section alignée sur 16 octets, copiée par DMA). D'autres
écrans peuvent prendre les drapeaux : flagTiles (6 tuiles par drapeau : 3 en haut, 3 en bas) et flagColors (8 octets par
drapeau). Le bord blanc les détache aussi d'un fond noir.

Usage : python tools/make_drapeaux.py [APERCU.png]   (lancé par build.sh)
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import langue  # noqa: E402
import make_voyage as V  # noqa: E402

NIGHT = (16, 24, 72)
WHITE = (248, 248, 240)
COLORS = {      # le blanc du bord, puis les trois couleurs, dans l'ordre de la palette
    'en': {'w': WHITE, 'b': (0, 40, 136), 'r': (216, 16, 40)},
    'fr': {'w': WHITE, 'b': (0, 64, 176), 'r': (232, 24, 48)},
    'pt': {'w': WHITE, 'g': (0, 152, 64), 'y': (255, 216, 0), 'b': (0, 48, 144)},
    'de': {'w': WHITE, 'k': (8, 8, 8), 'r': (216, 0, 16), 'y': (255, 200, 0)},
    'es': {'w': WHITE, 'r': (192, 16, 32), 'y': (255, 192, 0)},
}
# Les trois autres palettes du décor : le nom de la langue, le ciel, la mer
TEXT = [NIGHT, (8, 8, 32), (160, 168, 200), (255, 255, 255)]
SKY = [NIGHT, (56, 72, 136), (128, 144, 200), (248, 240, 192)]
SEA = [NIGHT, (24, 64, 136), (40, 96, 176), (152, 200, 240)]
# Les sprites : le cadre, la mouette (paletteDataTitleSpr)
GOLD = [(0, 0, 0), (96, 56, 8), (208, 136, 24), (255, 224, 112)]
GULL = [(0, 0, 0), (32, 24, 32), (216, 40, 40), (248, 240, 216)]
# L'écran, en tuiles : tout est décalé de 4 pixels à droite (SCX), les drapeaux sont centrés
FLAG_ROW, NAME_ROW, NAME_COLUMN, NAME_WIDTH, SEA_ROW = 7, 11, 5, 9, 14
SKY_ART = [('lune', 15, 1), ('etoile1', 2, 2), ('etoile2', 6, 1), ('etoile2', 10, 3), ('etoile1', 12, 0), ('etoile2', 0, 5),
           ('etoile1', 8, 5), ('etoile2', 18, 5), ('etoile2', 3, 10), ('etoile1', 17, 11), ('etoile2', 1, 13), ('etoile2', 15, 13)]
FIRST = 0x80            # la première tuile ($8800) ; la 0 ($9000) reste vide


def cut(rows):
    """Des rangées de couleurs (0 à 3) -> les tuiles 8 x 8, ligne par ligne."""
    return [tuple(rows[y + j][x + i] for j in range(8) for i in range(8))
            for y in range(0, len(rows), 8) for x in range(0, len(rows[0]), 8)]


def data(tile):
    out = []
    for y in range(8):
        row = tile[y * 8:y * 8 + 8]
        out += [sum((v & 1) << (7 - x) for x, v in enumerate(row)), sum((v >> 1) << (7 - x) for x, v in enumerate(row))]
    return out


def colors(palette):
    return ['\tm_RGB16 $%02x $%02x $%02x' % tuple(v >> 3 for v in c) for c in palette + [(0, 0, 0)] * (4 - len(palette))]


def names():
    """Le nom de chaque langue, au milieu de NAME_WIDTH tuiles."""
    glyphs, widths = V.font()
    out = {}
    for code in langue.CODES:
        flat = [[0] * V.W for _ in range(16)]
        end = V.write(flat, 0, langue.NAMES[code], 3, glyphs, widths)
        rows, x0 = [[0] * V.W for _ in range(16)], (NAME_WIDTH * 8 - end + 1) // 2
        assert x0 >= 0, 'nom trop long : ' + langue.NAMES[code]
        V.write(rows, x0 + 1, langue.NAMES[code], 1, glyphs, widths)
        rows = rows[-1:] + rows[:-1]            # l'ombre : un pixel plus bas, un plus à droite
        V.write(rows, x0, langue.NAMES[code], 3, glyphs, widths)
        out[code] = cut([r[:NAME_WIDTH * 8] for r in rows])
    return out


def gull():
    """Les images de la mouette de l'écran titre (tools/make_title.py), 4 tuiles chacune : gauche, droite."""
    im = Image.open(os.path.join(langue.DISASM, 'gfx_compressible', 'ages', 'spr_title_gull.png')).convert('L')
    out = []
    for n in range(im.width // 8 * (im.height // 16)):
        x0, y0 = n % (im.width // 8) * 8, n // (im.width // 8) * 16
        for y in (0, 8):
            out.append(tuple(im.getpixel((x0 + i, y0 + y + j)) // 85 for j in range(8) for i in range(8)))
    return out


def main():
    art = V.read_art('drapeaux.txt')
    flags, palettes = [], []
    for code in langue.CODES:
        letters = list(COLORS[code])
        assert len(art[code]) == 16 and all(len(r) == 24 for r in art[code]), 'le drapeau %s fait 24 x 16' % code
        flags += cut([[letters.index(c) for c in r] for r in art[code]])
        palettes.append(list(COLORS[code].values()))
    words = names()
    tiles = [None] * (2 * NAME_WIDTH) + flags
    index = {}
    screen = [[(0, 5)] * 32 for _ in range(18)]

    def put(name, column, row, letters, palette):
        block = cut([[letters.index(c) for c in r] for r in art[name]])
        width = len(art[name][0]) // 8
        for n, t in enumerate(block):
            if not any(t):
                continue
            if t not in index:
                index[t] = len(tiles)
                tiles.append(t)
            screen[row + n // width][(column + n % width) % 32] = (FIRST + index[t], palette)

    for name, column, row in SKY_ART:
        put(name, column, row, '. nm', 6)
    for row in range(SEA_ROW, 18):
        for column in range(0, 32, 2):
            if row % 2 == SEA_ROW % 2:
                put('mer', column, row, '.stu', 7)
    # (une seule crête : les rangées du dessous reprennent le bas du dessin)
    for row in range(SEA_ROW + 2, 18):
        screen[row] = screen[SEA_ROW + 1][row % 4:] + screen[SEA_ROW + 1][:row % 4]
    for n in range(len(langue.CODES)):
        for t in range(6):
            screen[FLAG_ROW + t // 3][n * 4 + t % 3] = (FIRST + 2 * NAME_WIDTH + n * 6 + t, n)
    for t in range(2 * NAME_WIDTH):
        screen[NAME_ROW + t // NAME_WIDTH][NAME_COLUMN + t % NAME_WIDTH] = (FIRST + t, 5)
    assert len(tiles) <= 128, 'trop de tuiles : %d' % len(tiles)
    corner = cut([['.*dD'.index(c) for c in r] for r in art['coin'] + ['.' * 8] * 8])
    sprites = corner + gull()

    L = ['; Généré par tools/make_drapeaux.py (ne pas modifier à la main) : le choix de la langue, au début du jeu',
         '; (section alignée sur 16 octets, copiée par DMA)', '',
         '.define FLAGS_TILES %d ; le décor, depuis les drapeaux (à copier en $%04x)' % (len(tiles) - 2 * NAME_WIDTH, 0x8800 + 32 * NAME_WIDTH),
         '.define FLAGS_NAME_TILES %d ; un nom (à copier en $8800)' % (2 * NAME_WIDTH),
         '.define FLAGS_SPRITE_TILES %d ; le coin du cadre, puis la mouette (à copier en $8000)' % len(sprites),
         '.define FLAGS_Y %d' % (FLAG_ROW * 8), '', '; Les drapeaux, 6 tuiles chacun (3 en haut, 3 en bas) ; puis le ciel et la mer', 'flagTiles:']

    def db(values):
        return ['\t.db ' + ' '.join('$%02x' % b for b in values[i:i + 16]) for i in range(0, len(values), 16)]
    for t in tiles[2 * NAME_WIDTH:]:
        L += db(data(t))
    L += ['', '; Le nom de chaque langue, dans l\'ordre de wActiveLanguage', 'flagNames:']
    for code in langue.CODES:
        L += ['; ' + langue.NAMES[code]] + [x for t in words[code] for x in db(data(t))]
    L += ['', 'flagSprites:'] + [x for t in sprites for x in db(data(t))]
    L += ['', '; La carte (32 x 18), ses palettes', 'flagMap:'] + db([t for row in screen for t, _ in row])
    L += ['flagAttributes:'] + db([p for row in screen for _, p in row])
    L += ['', '; Les couleurs : une palette par drapeau, puis le nom, le ciel, la mer', 'flagColors:']
    for p in palettes + [TEXT, SKY, SEA]:
        L += colors(p)
    L += ['; (les sprites : le cadre, la mouette)', 'flagSpriteColors:'] + colors(GOLD) + colors(GULL)
    with open(os.path.join(langue.DISASM, 'code', 'ages', 'balladeDrapeauxGfx.s'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L) + '\n')
    print('choix de la langue : %d drapeaux, %d tuiles' % (len(langue.CODES), len(tiles)))

    if len(sys.argv) > 1:
        im = Image.new('RGB', (V.W, V.H))
        for x in range(V.W):
            for y in range(V.H):
                t, p = screen[y // 8][(x - 4) // 8 % 32]
                shown = tiles[t - FIRST] if t >= FIRST + 2 * NAME_WIDTH else words['en'][t - FIRST] if t else (0,) * 64
                im.putpixel((x, y), (palettes + [TEXT, SKY, SEA])[p][shown[y % 8 * 8 + (x - 4) % 8]])
        im.resize((V.W * 3, V.H * 3), Image.NEAREST).save(sys.argv[1])


if __name__ == '__main__':
    main()
