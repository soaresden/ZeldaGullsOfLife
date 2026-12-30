"""La salle secrète de l'île de Marine (5:ef) : la veillée sur la plage. Le soleil se couche, un feu de camp, et tous
les habitants rencontrés autour ; Marine, Zelda et Tarkin, au bord de l'eau, racontent.

La console n'affiche que 40 sprites (10 par ligne) : la foule est peinte dans le décor, immobile ;
Marine, Zelda, Tarkin, le feu et la porte sont de vrais objets (code/ages/balladeFoule.s). Pas de
doublons : beaucoup d'habitants ont le même dessin, un seul vient par dessin.

La salle entière (240 x 176) est peinte, puis découpée en tuiles et en briques : son décor à elle, le
$7a. Sans art/foule.png (gardé hors du dépôt), le décor déjà fabriqué sert. Chaque tuile prend la palette qui a toutes ses couleurs (PALETTES ; paletteDataFoule,
paletteData.s). art/foule.png : une case de 16 x 16 par personnage (leurs sprites du jeu ; noir = le sable,
puis les couleurs 1 à 3) ; les 8 dernières, les monstres du bestiaire, ne servent plus.

Écrit : gfx_tileset7a.png, tilesetMappings7a.bin, tilesetCollisions7a.bin, code/ages/balladeFouleData.s
(qui est où). Vérifie la salle (story/salles/ile_marine.txt), ses couleurs, et qu'on peut parler à tous.
Lancé par build.sh. Usage : python tools/make_foule.py [APERÇU.png]
"""
import glob
import math
import os
import re
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_maison_ile import DISASM, ROOT  # noqa: E402

DECOR = 0x7a
ART = os.path.join(ROOT, 'art', 'foule.png')
W, H = 240, 176
# les cases d'art/foule.png, dans l'ordre (celui des textes, TX_5c60 et la suite), et leur couleur
CELLS = [('aubergiste', 'b'), ('pinceau', 'r'), ('noe', 'b'), ('bonnet', 'o'), ('gaspard', 'b'), ('marchand', 'b'),
         ('lila', 'r'), ('heloise', 'o'), ('bulle1', 'b'), ('bulle2', 'b'), ('facteur', 'r'), ('brasia', 'r'),
         ('beche', 'b'), ('sonneur', 'r'), ('roi', 'b'), ('tic', 'o'), ('meunier', 'o'), ('fee', 'b')]
# Où ils sont : (rangée, colonne)
WHERE = {'lila': (4, 2), 'heloise': (4, 4), 'roi': (4, 10), 'pinceau': (4, 12), 'bonnet': (5, 3), 'brasia': (5, 11),
         'marchand': (6, 2), 'gaspard': (6, 4), 'facteur': (6, 10), 'sonneur': (6, 12), 'aubergiste': (7, 3),
         'noe': (7, 5), 'beche': (7, 9), 'meunier': (7, 11), 'tic': (8, 1), 'fee': (4, 5),
         'bulle1': (8, 10), 'bulle2': (8, 11)}
TRIO = [(4, 6), (4, 7), (4, 8)]         # Zelda, Marine, Tarkin (story/salles/objets.txt)
FIRE = (6, 7)
SHELLS, SIGN = [(8, 6), (8, 8)], (8, 13)      # les musiques, les bruitages, sous le feu ; les remerciements
DOOR = (10, 12)
HORIZON, SHORE, FENCE = 40, 64, 160

# V R O le ciel (et la mer, ses vagues, son reflet) ; Y l'horizon ; U le soleil ; K les ombres ; s le sable, d
# ses creux, p les planches ; k le contour des habitants, b r o leurs couleurs, c la peau
RGB = {'V': (9, 5, 17), 'R': (25, 9, 14), 'O': (31, 16, 6), 'Y': (31, 25, 9), 'U': (31, 31, 22), 'K': (4, 2, 6),
       's': (24, 16, 13), 'd': (19, 12, 11), 'p': (18, 10, 5), 'k': (0, 0, 0), 'b': (3, 16, 31), 'r': (31, 1, 5),
       'o': (31, 14, 1), 'c': (31, 26, 17)}
PALETTES = {2: 'VROK', 3: 'OYUK', 4: 'sdpK', 5: 'skbc', 6: 'skrc', 7: 'skoc'}
# Les deux coquillages du sound test, une note de musique dedans : les musiques, les bruitages
SHELL_ART = ["""
................
.....kkkkkk.....
...kkooooookk...
..koooccccoook..
..koocckkcccok..
.kooccckkkcccok.
.kooccckckkccok.
.kocccckcckccok.
.kocccckcccccok.
.koockkkcccccok.
.kookkkkcccccok.
..kookkcccccok..
..koooccccoook..
...kkoooooocckk.
.....kkkkkkkcccc
...........kkkk.""", """
................
.....kkkkkk.....
...kkooooookk...
..koooccccoook..
..koockkkkkcok..
.koocckkkkkccok.
.koocckccckccok.
.koccckccckccok.
.koccckccckccok.
.kookkkckkkccok.
.kookkkckkkccok.
..koocccccccok..
..koooccccoook..
...kkoooooocckk.
.....kkkkkkkcccc
...........kkkk."""]
SHELL_ART = [a.strip().split('\n') for a in SHELL_ART]
SIGN_ART = """
................
..kkkkkkkkkkkk..
.kccccccccccccc.
.kcooooooooooook
.kcokkokkkokkook
.kcooooooooooook
.kcokkkkokkkoook
.kcooooooooooook
.kkkkkkkkkkkkkk.
......kook......
......kook......
......kook......
......kook......
....kkkookkk....
................
................""".strip().split('\n')


def paint():
    px = [['s'] * W for _ in range(H)]

    def put(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            px[y][x] = c

    # le ciel : quatre bandes, une trame entre deux
    bands = [(0, 'V'), (13, 'R'), (24, 'O'), (36, 'Y')]
    for y in range(HORIZON):
        for x in range(W):
            c = [b for a, b in bands if y >= a][-1]
            for a, b in bands[1:]:
                if (a - 3 <= y < a - 1 and (x + 2 * y) % 4 == 0) or (y == a - 1 and x % 2):
                    c = b
            put(x, y, c)
    # quelques étoiles
    for x, y in ((52, 3), (70, 7), (93, 2), (118, 5), (141, 3), (160, 8), (186, 4)):
        put(x, y, 'O')
    # le soleil, à moitié couché
    for y in range(HORIZON - 15, HORIZON):
        for x in range(W):
            if (x + .5 - W / 2) ** 2 + (y + .5 - HORIZON) ** 2 < 15 ** 2:
                put(x, y, 'U')
    # la mer, ses vagues, le reflet
    for y in range(HORIZON, SHORE):
        for x in range(W):
            put(x, y, 'V')
    for y, x0 in ((44, 22), (49, 54), (46, 176), (53, 204), (57, 30), (52, 154), (59, 76), (43, 208), (58, 168),
                  (55, 60), (60, 214), (61, 134)):
        for x in range(x0, x0 + 10):
            put(x, y - (2 <= x - x0 <= 6), 'R')
    for y in range(HORIZON, SHORE - 2):
        half = 15 - (y - HORIZON) // 3 + (y * 7 % 5)
        for x in range(W // 2 - half, W // 2 + half):
            if y % 3 != 2 and (x + y * 3) % 7:
                put(x, y, 'O' if y < 56 or y % 2 else 'R')
    # l'écume, le bord mouillé
    for x in range(W):
        w = x // 4 % 4 == 1
        put(x, SHORE + w, 'c')
        if w:
            put(x, SHORE, 'c')
    # la lueur du feu, sur le sable
    fx, fy = FIRE[1] * 16 + 8, FIRE[0] * 16 + 10
    for y in range(SHORE + 4, FENCE):
        for x in range(W):
            d = math.hypot((x + .5 - fx) / 1.4, y + .5 - fy)
            if (d < 17 and (x + y) % 2 == 0) or (d < 23 and x % 2 == 0 and y % 2 == 0) or (d < 29 and x % 4 == y % 4 == 1):
                put(x, y, 'c')
    # les creux du sable, là où il n'y a personne
    for y, x0 in ((86, 72), (149, 150), (133, 194), (92, 212), (118, 212), (152, 104), (150, 88), (149, 40)):
        for x in range(x0, x0 + 12):
            if px[y + (x - x0) // 4 % 2][x] == 's':
                put(x, y + (x - x0) // 4 % 2, 'd')
    # les palmiers, en ombre
    for flip in (0, 1):
        def shade(x, y):
            put(W - 1 - x if flip else x, y, 'k' if y >= SHORE else 'K')
        tx, ty = 20, 20
        for y in range(ty, 90):
            t = (y - ty) / (90 - ty)
            x = round(tx - 15 * t ** 1.5)
            for i in range(3 + (y > 60)):
                shade(x + i, y)
        for dx, dy, up in ((-24, 9, 12), (-17, -5, 11), (-7, -13, 9), (9, -13, 9), (17, -6, 11), (18, 9, 12),
                           (13, 15, 6), (-12, 15, 6)):
            for i in range(61):
                t = i / 60
                cx, cy = tx + 1 + dx * t, ty + dy * t * t - up * math.sin(math.pi * t) * .55
                for i2 in range(-1, int(1 + 2.4 * math.sin(math.pi * min(1, t * 1.05)) ** .8) + 1):
                    if round(cy + i2) < HORIZON + 6:
                        shade(round(cx), round(cy + i2))
    # la palissade : en bas (la porte y est), et des pieux de chaque côté
    for y in range(SHORE, H):
        for x in range(W):
            i, j = x % 8, y % 16
            if y >= FENCE:
                top = FENCE + (i in (0, 7))
                if y >= top:
                    put(x, y, 'K' if i == 7 or y in (top, FENCE + 12) else 'd' if i in (0, 1) else 'p')
            elif (x < 8 or x >= W - 8) and y >= 96:
                put(x, y, 'K' if i in (0, 7) or j in (0, 15) else 'd' if i in (1, 2) else 'p')
    # les habitants, les objets
    art = Image.open(ART).convert('L')
    for n, (name, color) in enumerate(CELLS):
        r, c = WHERE[name]
        for i in range(256):
            v = art.getpixel((n * 16 + i % 16, i // 16)) // 85
            put(c * 16 + i % 16, r * 16 + i // 16, ('s', 'k', color, 'c')[v])
    for (r, c), rows in [*zip(SHELLS, SHELL_ART), (SIGN, SIGN_ART)]:
        for i in range(256):
            ch = rows[i // 16][i % 16]
            put(c * 16 + i % 16, r * 16 + i // 16, 's' if ch == '.' else ch)
    # les bûches
    for y, row in enumerate(('..kkookkkkookk..', '.kookkkookkkook.', '..kk.kkkkkk.kk..')):
        for x, ch in enumerate(row):
            if ch != '.':
                put(FIRE[1] * 16 + x, FIRE[0] * 16 + 12 + y, ch)
    return px


def safe_bricks():
    """Les numéros de brique sans effet spécial dans une salle d'intérieur (data/ages/tile_properties :
    les listes « indoors », qui finissent par $00) ; puis ceux qui n'en ont un que si on les touche : pour le
    ciel, où personne ne va."""
    used, touched = set(range(0x10)) | {0xff}, set()
    for path in glob.glob(os.path.join(DISASM, 'data', 'ages', 'tile_properties', '*.s')):
        if 'timewarp' in path:
            continue
        inside = False
        for line in open(path, encoding='utf-8'):
            line = line.split(';')[0].strip()
            if line.startswith('@'):
                inside = inside or 'indoors' in line.lower()
            values = [int(v, 16) for v in re.findall(r'\$([0-9a-fA-F]{2})\b', line)]
            if not inside or not line.startswith('.db') or not values:
                continue
            if values[0] == 0:
                inside = False
            else:
                (used if 'Substitution' in path or 'seaEffect' in path else touched).update(values)
    # (les blocs qui montent, l'interrupteur... : les constantes)
    names = open(os.path.join(DISASM, 'constants', 'common', 'tileIndices.s'), encoding='utf-8').read()
    used |= {int(v, 16) for v in re.findall(r'TILEINDEX_\w+\s+\$([0-9a-fA-F]{2})\b', names)}
    return [b for b in range(256) if b not in used | touched], sorted(touched - used)


def reach(solid):
    """On peut parler à chacun : une case libre à coté, où Link va depuis la porte."""
    seen, todo = set(), [(DOOR[0] - 1, DOOR[1])]
    while todo:
        cell = todo.pop()
        if cell in seen or cell in solid or not (SHORE // 16 <= cell[0] < FENCE // 16 and 1 <= cell[1] <= 13):
            continue
        seen.add(cell)
        todo += [(cell[0] + 1, cell[1]), (cell[0] - 1, cell[1]), (cell[0], cell[1] + 1), (cell[0], cell[1] - 1)]
    for r, c in solid - {FIRE}:
        if not {(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)} & seen:
            sys.exit('foule : personne ne peut aller parler en rangée %d, colonne %d' % (r, c))
    # les appareils et le panneau : par-devant, et rien ne les cache
    for r, c in [*SHELLS, SIGN]:
        if (r + 1, c) not in seen:
            sys.exit('foule : on ne peut pas se mettre devant la rangée %d, colonne %d' % (r, c))


def main():
    if not os.path.exists(ART):
        print('foule : pas de art/foule.png, le décor %02x reste tel quel' % DECOR)
        return
    px = paint()
    assert sorted(WHERE) == sorted(n for n, _ in CELLS)
    solid = set(WHERE.values()) | set(TRIO) | set(SHELLS) | {SIGN, FIRE}
    assert len(solid) == len(WHERE) + 3 + 2 + 2, 'deux personnages sur une case'
    reach(solid)

    gfx, placed = Image.new('L', (128, 128), 255), {}

    def tile(r, c):
        cell = tuple(tuple(px[r * 8 + y][c * 8:c * 8 + 8]) for y in range(8))
        used = {v for line in cell for v in line}
        pal = next((p for p in PALETTES if used <= set(PALETTES[p])), None)
        assert pal, 'aucune palette pour %s (x %d, y %d)' % (sorted(used), c * 8, r * 8)
        look = tuple(tuple(PALETTES[pal].index(v) for v in line) for line in cell)
        for flag, same in ((0, look), (0x20, tuple(l[::-1] for l in look)), (0x40, look[::-1]),
                           (0x60, tuple(l[::-1] for l in look[::-1]))):
            if same in placed:
                return placed[same] ^ 0x80, 0x08 | flag | pal
        n = placed[look] = len(placed)
        assert n < 256, 'foule : plus de 256 tuiles'
        for i in range(64):
            gfx.putpixel((n % 16 * 8 + i % 8, n // 16 * 8 + i // 8), 255 - 85 * look[i // 8][i % 8])
        return n ^ 0x80, 0x08 | pal

    (pool, far), bricks, grid = safe_bricks(), {}, []
    maps, cols = bytearray(256 * 8), bytearray(256)
    for r in range(11):
        grid.append([])
        for c in range(15):
            quad = [tile(r * 2 + q // 2, c * 2 + q % 2) for q in range(4)]
            wall = 0x0f if r < SHORE // 16 or r >= FENCE // 16 or (r, c) in solid else 0x0a if c == 0 else 0x05 if c == 14 else 0
            if (r, c) in TRIO:
                wall = 0            # (de vrais personnages : leur case devient solide toute seule)
            look = bytes([t for t, _ in quad] + [f for _, f in quad]) + bytes([wall])
            if look not in bricks:
                b = bricks[look] = (far if r < 3 and far else pool).pop(0)
                maps[b * 8:b * 8 + 8], cols[b] = look[:8], wall
            grid[r].append(bricks[look])
    rows = [' '.join('%02x' % b for b in row) for row in grid]

    if len(sys.argv) > 1:
        im = Image.new('RGB', (W, H))
        for y in range(H):
            for x in range(W):
                im.putpixel((x, y), tuple(v * 255 // 31 for v in RGB[px[y][x]]))
        im.resize((W * 4, H * 4), 0).save(sys.argv[1])
        print('\n'.join(rows))
        print(len(bricks), 'briques,', len(placed), 'tuiles,', len(pool), 'briques encore libres')
        print('\n'.join('\t; %d\n' % p + '\n'.join('\tm_RGB16 $%02x $%02x $%02x' % RGB[c] for c in PALETTES[p])
                        for p in sorted(PALETTES)))
        return
    text = open(os.path.join(ROOT, 'story', 'salles', 'ile_marine.txt'), encoding='utf-8').read()
    if text.split('salle 5:ef decor %02x\n' % DECOR)[-1].split('\n')[:11] != rows:
        sys.exit('foule : la salle 5:ef decor %02x (story/salles/ile_marine.txt) doit être\n' % DECOR + '\n'.join(rows))
    data = open(os.path.join(DISASM, 'data', 'ages', 'paletteData.s'), encoding='utf-8').read()
    data = data.split('\npaletteDataFoule:')[1]
    written = [tuple(int(v, 16) for v in m) for m in re.findall(r'm_RGB16 \$(\w+) \$(\w+) \$(\w+)', data)[:24]]
    assert written == [RGB[c] for p in sorted(PALETTES) for c in PALETTES[p]], 'paletteDataFoule : autres couleurs'

    lay = os.path.join(DISASM, 'tileset_layouts_expanded', 'ages', 'tileset%s%02x.bin')
    original = Image.open(os.path.join(DISASM, 'gfx', 'ages', 'gfx_tileset2b.png'))
    out = gfx.convert('P')
    out.putpalette(original.getpalette())
    out.putdata([{255: 0, 170: 1, 85: 2, 0: 3}[v] for v in gfx.tobytes()])
    out.save(os.path.join(DISASM, 'gfx', 'ages', 'gfx_tileset%02x.png' % DECOR))
    open(lay % ('Mappings', DECOR), 'wb').write(maps)
    open(lay % ('Collisions', DECOR), 'wb').write(cols)

    L = ['; Généré par tools/make_foule.py (ne pas modifier à la main) : la foule de la salle secrète', '',
         "; La case de chacun (yx), et son texte (TX_5c60 et la suite) ; Bulle a deux cases", 'fouleCells:']
    n = 0
    for name, _ in CELLS:
        L += ['\t.db $%02x $%02x ; %s' % (WHERE[name][0] * 16 + WHERE[name][1], n, name)]
        n += name != 'bulle1'
    L += ['\t.db $ff']
    with open(os.path.join(DISASM, 'code', 'ages', 'balladeFouleData.s'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L) + '\n')
    print('foule : %d habitants, %d briques, %d tuiles, dans le décor %02x' % (n, len(bricks), len(placed), DECOR))


if __name__ == '__main__':
    main()
