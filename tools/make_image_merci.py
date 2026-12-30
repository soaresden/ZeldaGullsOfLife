"""L'image du second générique, la vraie fin : la photo de famille, la nuit, sur la plage.
art/image_merci.png en est la version Game Boy Color : 160 x 176, chaque tuile avec une des
huit palettes de quatre couleurs de art/image_merci_palettes.txt (la couleur 0 d'abord). On peut la retoucher,
ou en mettre une autre, en respectant ces limites.

Plus haute que l'écran : la caméra descend sur le groupe, « Merci! », signé Soaresden, s'écrit dans le sable ;
elle remonte, et « FIN! (Je jure) » s'affiche dans le ciel. Par-dessus : le ballon de volley, un cœur, des feux
d'artifice (des sprites de 8 x 16, dix par ligne au plus). L'image de fin du premier générique
(tools/make_image_fin.py) reste au premier.

Écrit dans oracles-disasm/code/ages : balladeImageMerci.s (les tuiles, la carte), balladeImageMerciData.s
(les palettes, les listes de sprites, ce qui bouge : code/ages/cutscenes/generique.s, drawMerci).

Usage : python tools/make_image_merci.py [APERCU.png]   (lancé par build.sh)
"""
import math
import os
import sys

from PIL import Image

import make_image_fin as F

ROOT = F.ROOT
W, H = 160, 176             # (l'écran : 144 lignes)
SCREEN = 144
TILES = 384                 # 256 dans la banque 1 de la VRAM, le reste dans la 0
# la caméra (les mêmes moments dans generique.s) : elle descend, puis remonte, d'un pixel toutes les deux images
DOWN, UP = 100, 580


def scroll(n):
    if n >= UP:
        return max(0, 32 - (n - UP) // 2)
    return min(32, max(0, n - DOWN) // 2)


def scale2x(rows):
    """Deux fois plus grand, en gardant les courbes (l'algorithme EPX / Scale2x)."""
    h, w = len(rows), len(rows[0])
    out = [[None] * (w * 2) for _ in range(h * 2)]

    def at(x, y):
        return rows[y][x] if 0 <= x < w and 0 <= y < h else '.'
    for y in range(h):
        for x in range(w):
            p, a, b, c, d = at(x, y), at(x, y - 1), at(x + 1, y), at(x - 1, y), at(x, y + 1)
            q = (a if c == a and c != d and a != b else p, b if a == b and a != c and b != d else p,
                 c if d == c and d != b and c != a else p, d if b == d and b != a and d != c else p)
            for i in range(4):
                out[y * 2 + i // 2][x * 2 + i % 2] = q[i]
    return [''.join(r) for r in out]


# --- Les sprites (transparent, puis trois couleurs)
SPR = {
    'k': (12, 8, 28), 'r': (216, 72, 24), 'O': (248, 160, 48), 'y': (255, 236, 160), 'c': (255, 208, 152),
    'o': (248, 120, 32), 'h': (232, 40, 72), 'w': (255, 250, 236), 'b': (72, 144, 248), 'd': (248, 192, 72),
    'D': (255, 240, 176), 'p': (248, 88, 152), 'P': (255, 200, 224), 'e': (72, 152, 255), 'E': (208, 240, 255),
    'g': (72, 200, 120), 'q': (208, 255, 208),
}
# (le blanc des mots et l'or de « FIN! » : à la même place que dans l'image du premier générique)
SPR_PALETTES = ['rOy', 'kbw', 'koc', 'khw', 'kpP', 'kdD', 'keE', 'kgq']


class Sprites(F.Sprites):
    """Comme ceux de l'image de fin, avec ces palettes-ci ; une tuile déjà là, retournée, ressert."""
    def layout(self, rows, ox, oy, pal, bank=0):
        out, letters = [], SPR_PALETTES[pal]
        width = max(map(len, rows))
        for cy in range(0, len(rows), 16):
            for cx in range(0, width, 8):
                part = [[0] * 8 for _ in range(16)]
                for y in range(16):
                    for x in range(8):
                        c = rows[cy + y][cx + x] if cy + y < len(rows) and cx + x < len(rows[cy + y]) else '.'
                        part[y][x] = 0 if c == '.' else letters.index(c) + 1
                if not any(map(any, part)):
                    continue
                for flip in (0, 0x20, 0x40, 0x60):
                    q = [r[::-1] if flip & 0x20 else r for r in (part[::-1] if flip & 0x40 else part)]
                    flat = tuple(v for r in q for v in r)
                    if flat in self.index:
                        break
                else:
                    flip, flat = 0, tuple(v for r in part for v in r)
                out.append((oy + cy, ox + cx, self.add(flat), pal | flip | bank))
        return out


F.LETTERS.update({
    'c': ['...', '...', '...', '.ww', 'w..', 'w..', 'w..', '.ww'],
    'o': ['....', '....', '....', '.ww.', 'w..w', 'w..w', 'w..w', '.ww.'],
    'S': ['.www', 'w...', 'w...', '.ww.', '...w', '...w', '...w', 'www.'],
    'd': ['...w', '...w', '...w', '.www', 'w..w', 'w..w', 'w..w', '.www'],
    'T': ['wwwww'] + ['..w..'] * 7,
    'h': ['w...', 'w...', 'w...', 'www.', 'w..w', 'w..w', 'w..w', 'w..w'],
    'k': ['w...', 'w...', 'w..w', 'w.w.', 'ww..', 'w.w.', 'w..w', 'w..w'],
    '!': ['w', 'w', 'w', 'w', 'w', 'w', '.', 'w'],
    # (les autres langues : « (Lo juro) », « ¡Gracias! », « (Ehrlich!) », « Danke! », « (Eu juro) », « Valeu! »)
    '¡': ['.', '.', 'w', '.', 'w', 'w', 'w', 'w'],
    'L': ['w...'] * 7 + ['wwww'],
    'G': ['.www', 'w...', 'w...', 'w...', 'w.ww', 'w..w', 'w..w', '.www'],
    'E': ['wwww', 'w...', 'w...', 'www.', 'w...', 'w...', 'w...', 'wwww'],
    'D': ['www.', 'w..w', 'w..w', 'w..w', 'w..w', 'w..w', 'w..w', 'www.'],
    'V': ['w...w', 'w...w', 'w...w', 'w...w', 'w...w', '.w.w.', '.w.w.', '..w..'],
    'l': ['w'] * 8,
    't': ['...', '.w.', '.w.', 'www', '.w.', '.w.', '.w.', '..w'],
})


def written(text, big=False, line=False):
    """Un mot à la main (deux fois plus grand ; souligné), avec un contour sombre."""
    rows = ['.'.join(F.LETTERS[c][y] for c in text) for y in range(8)]
    if big:
        rows = scale2x(rows)
    if line:
        rows += ['.' * len(rows[0]), 'w' * len(rows[0])]
    return F.outline(rows)


def bursts(spr):
    """Un feu d'artifice : quatre moments, un quart dessiné, les trois autres retournés ; trois couleurs."""
    lists = {}
    # (les rayons du trait, puis ceux des points, au bout)
    for stage, (trail, dots) in enumerate((((0, 1, 2), ()), ((3, 4, 5, 6), (7,)), ((8, 10), (12, 13)), ((), (12, 15)))):
        quarter = [['.'] * 16 for _ in range(16)]
        for n, a in enumerate((7, 37, 63, 88)):
            for radius in trail + dots:
                k = radius - (n % 2) * (stage > 0)      # (un trait sur deux, plus court)
                x, y = int(k * math.cos(math.radians(a)) + .5), int(k * math.sin(math.radians(a)) + .5)
                if x < 16 and y < 16:
                    quarter[y][x] = 'X' if radius in dots else 'Y'
        full = [r[::-1] + r for r in quarter]
        full = full[::-1] + full
        for color, pal in enumerate((4, 5, 6)):
            letters = SPR_PALETTES[pal]
            rows = [''.join('.' if c == '.' else letters[1] if c == 'X' else letters[2] for c in r) for r in full]
            lists['burst%d%d' % (color, stage)] = spr.layout(rows, -16, -16, pal)
    return lists


HIDE = (0xa0, 0)


def tracks():
    """Ce qui bouge : (y, x) à chaque image, en boucle, dans l'image (pas dans l'écran)."""
    # le ballon rebondit sur les têtes du fond, et revient
    heads = [(46, 15), (48, 35), (48, 54), (46, 96), (48, 118), (52, 137), (48, 118), (46, 96), (48, 54), (48, 35)]
    ball = []
    for (y0, x0), (y1, x1) in zip(heads, heads[1:] + heads[:1]):
        for i in range(25):
            t = i / 25
            ball.append((round(y0 + (y1 - y0) * t - 9 - 72 * t * (1 - t)), round(x0 + (x1 - x0) * t)))
    heart = [(round(96 - i / 4), 47 + (0, 1, 2, 1)[i // 10 % 4]) if i < 100 else HIDE for i in range(240)]
    return {'ballon': ball, 'coeur': heart}


def main():
    art = Image.open(os.path.join(ROOT, 'art', 'image_merci.png')).convert('RGB')
    assert art.size == (W, H), art.size
    lines = open(os.path.join(ROOT, 'art', 'image_merci_palettes.txt'), encoding='utf-8').read().split('\n')
    palettes = [[tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in l.split()] for l in lines if l and l[0] != '#']
    assert len(palettes) == 8 and all(len(p) == 4 for p in palettes), palettes
    tiles, index, tilemap, attrs = [], {}, [], []
    for ty in range(H // 8):
        for tx in range(20):
            cells = [art.getpixel((tx * 8 + x, ty * 8 + y)) for y in range(8) for x in range(8)]
            used = set(cells)
            p = next((i for i, q in enumerate(palettes) if used <= set(q)), None)
            assert p is not None, 'aucune palette pour %s (x %d, y %d)' % (sorted(used), tx * 8, ty * 8)
            t = tuple(palettes[p].index(c) for c in cells)
            for flip in (0, 0x20, 0x40, 0x60):
                f = tuple(t[(7 - y if flip & 0x40 else y) * 8 + (7 - x if flip & 0x20 else x)] for y in range(8) for x in range(8))
                if f in index:
                    break
            else:
                f, flip = t, 0
                index[f] = len(tiles)
                tiles.append(f)
            tilemap.append(index[f])
            attrs.append(p | flip)

    # Les sprites : ce qui bouge (banque 0), les mots (banque 1)
    small, name = {}, None
    for line in open(os.path.join(ROOT, 'art', 'image_merci.txt'), encoding='utf-8').read().split('\n'):
        if line.startswith('@'):
            name = line[1:]
            small[name] = []
        elif line and line[0] != '#' and name:
            small[name].append(line)
    spr = Sprites()
    lists = {'ballon': spr.layout(small['ballon'], 0, 0, 1), 'coeur': spr.layout(small['coeur'], 0, 0, 3)}
    lists.update(bursts(spr))

    # Les mots : leurs tuiles à part, chaque langue les siennes ; la signature d'abord (les mêmes numéros partout)
    words = {}
    for lang, (_, end, swear, thanks) in F.langue.each('fin', ('', 'THE END!', '(I swear)', 'Thanks!'),
                                                       ('', 'FIN!', '(Je jure)', 'Merci!')).items():
        lang = lang.capitalize()
        letters = words[lang] = Sprites()
        rows = written('Soaresden', line=True)
        sign = letters.layout(rows, W - 3 - len(rows[0]), 163, 3, 8)

        def centered(rows, y, pal):
            return letters.layout(rows, (W - max(map(len, rows))) // 2, y, pal, 8)
        lists['fin' + lang] = centered(F.capitals(end), -2, 5) + centered(F.handwriting(swear), 14, 3)
        rows = written(thanks, big=True)
        # (calé en bas de ses sprites : ceux de la signature, dessous, commencent juste après)
        rows = ['.'] * (32 - len(rows)) + rows
        lists['merci' + lang] = letters.layout(rows, W - 3 - len(rows[-1]), 131, 3, 8)
    for n in range(1, len(sign) + 1):
        lists['signe%d' % n] = sign[:n]
    moves = tracks()
    print('image « Merci » : %d tuiles, %d sprites, %s pour les mots, signature en %d' % (
        len(tiles), len(spr.tiles), ' / '.join(str(len(s.tiles)) for s in words.values()), len(sign)))
    assert len(tiles) <= TILES and len(spr.tiles) <= 64 and max(len(s.tiles) for s in words.values()) <= 64
    write(palettes, tiles, tilemap, attrs, spr, words, lists, moves, len(sign))

    def frame(n, lang):
        """L'image n, comme drawMerci."""
        im, sc = Image.new('RGB', (W, H)), scroll(n)
        for k, (t, a) in enumerate(zip(tilemap, attrs)):
            for i in range(64):
                x, y = i % 8, i // 8
                c = tiles[t][(7 - y if a & 0x40 else y) * 8 + (7 - x if a & 0x20 else x)]
                im.putpixel((k % 20 * 8 + x, k // 20 * 8 + y), palettes[a & 7][c])
        what = [('fin' + lang, 0, 0)] * (n >= 690) + [('merci' + lang, 0, 0)] * (n >= 200)
        if n >= 300:
            what += [('signe%d' % min(len(sign), (n - 300) // 12 + 1), 0, 0)]
        for name, path in moves.items():
            y, x = path[n % len(path)]
            what += [(name, y, x)] * (y != 0xa0)
        stage = next((i for i, e in enumerate(STAGES) if n % 64 < e), None)
        if n >= 64 and stage is not None:
            y, x, color = BURSTS[n // 64 % 8]
            what += [('burst%d%d' % (color, stage), y, x)]
        for name, dy, dx in reversed(what):
            for y, x, t, a in reversed(lists[name]):
                for i in range(128):
                    px, py = i % 8, i // 8
                    c = (words[lang] if a & 8 else spr).tiles[t // 2][(15 - py if a & 0x40 else py) * 8 + (7 - px if a & 0x20 else px)]
                    X, Y = x + px + dx, y + py + dy
                    if c and 0 <= X < W and 0 <= Y < H:
                        im.putpixel((X, Y), SPR[SPR_PALETTES[a & 7][c - 1]])
        return im.crop((0, sc, W, sc + SCREEN))
    worst = max(((frame_lines(lists, moves, n, lang, len(sign)), n, lang) for n in range(0, 2000, 3) for lang in words))
    print('  %d sprites sur une ligne au plus (image %d, %s)' % worst)
    if len(sys.argv) > 1:
        shots = [frame(40, 'Fr'), frame(460, 'Es'), frame(860, 'Pt'), frame(970, 'De')]
        out = Image.new('RGB', (W * 8 + 8, SCREEN * 8 + 8))
        for n, im in enumerate(shots):
            out.paste(im.resize((W * 4, SCREEN * 4), 0), (n % 2 * (W * 4 + 8), n // 2 * (SCREEN * 4 + 8)))
        out.save(sys.argv[1])
        if len(sys.argv) > 2:
            shots[2].resize((W * 6, SCREEN * 6), 0).save(sys.argv[2])


# Les moments d'un feu d'artifice (il en part un toutes les 64 images) ; où (son centre : y, x), sa couleur
STAGES = (8, 16, 28, 42)
BURSTS = [(20, 112, 0), (18, 76, 1), (24, 100, 2), (16, 60, 0), (22, 118, 1), (20, 84, 2), (18, 30, 0), (24, 110, 1)]


def frame_lines(lists, moves, n, lang, signs):
    """Le nombre de sprites sur la ligne la plus chargée."""
    what = [('fin' + lang, 0)] * (n >= 690) + [('merci' + lang, 0)] * (n >= 200)
    what += [('signe%d' % signs, 0)] * (n >= 300 + 12 * signs)
    what += [(k, p[n % len(p)][0]) for k, p in moves.items()]
    if n >= 64 and n % 64 < 42:
        what += [('burst02', BURSTS[n // 64 % 8][0])]
    per = [0] * 400
    for name, dy in what:
        for y, x, t, a in lists[name]:
            for yy in range(max(0, y + dy), y + dy + 16):
                per[yy] += 1
    return max(per[scroll(n):scroll(n) + SCREEN])


def write(palettes, tiles, tilemap, attrs, spr, words, lists, moves, signs):
    def rows2bpp(t):
        for y in range(len(t) // 8):
            row = t[y * 8:y * 8 + 8]
            yield sum((c & 1) << (7 - x) for x, c in enumerate(row))
            yield sum((c >> 1) << (7 - x) for x, c in enumerate(row))

    def db(data, per=16):
        data = list(data)
        return ['\t.db ' + ' '.join('$%02x' % (b & 255) for b in data[i:i + per]) for i in range(0, len(data), per)]

    def rgb15(c):
        return '$%04x' % (c[0] >> 3 | c[1] >> 3 << 5 | c[2] >> 3 << 10)
    dest = os.path.join(ROOT, 'oracles-disasm', 'code', 'ages')
    grid = [[(tilemap[y * 20 + x] & 0xff ^ 0x80 if k == 0 else attrs[y * 20 + x] | 8 * (tilemap[y * 20 + x] < 256)) if x < 20 else 0
             for y in range(H // 8) for x in range(32)] for k in (0, 1)]
    L = ['; Généré par tools/make_image_merci.py (ne pas modifier à la main) : l\'image du second générique, dans',
         '; une section alignée sur 16 octets (copiée par DMA)', '', 'imageMerciTiles:']
    for t in tiles:
        L += db(rows2bpp(t))
    L += ['\t.dsb %d $00' % ((TILES - len(tiles)) * 16)] * (len(tiles) < TILES)
    L += ['imageMerciSprites:']
    for t in spr.tiles:
        L += db(rows2bpp(t), 32)
    L += ['imageMerciMap:'] + db(grid[0], 32) + ['imageMerciAttributes:'] + db(grid[1], 32)
    open(os.path.join(dest, 'balladeImageMerci.s'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
    count = max(len(s.tiles) for s in words.values())
    L = ['; Généré par tools/make_image_merci.py (ne pas modifier à la main) : les mots de l\'image du second générique,',
         '; dans chaque langue (section alignée sur 16 octets, copiée par DMA)']
    for lang, s in words.items():
        L += ['', 'imageMerciLetters%s:' % lang]
        for t in s.tiles + [(0,) * 128] * (count - len(s.tiles)):
            L += db(rows2bpp(t), 32)
    open(os.path.join(dest, 'balladeImageMerciMots.s'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
    L = ['; Généré par tools/make_image_merci.py (ne pas modifier à la main) : les couleurs, les sprites et ce qui',
         '; bouge dans l\'image du second générique (inclus par code/ages/cutscenes/generique.s : drawMerci)',
         '.define IMAGE_MERCI_SPRITE_BLOCKS %d ; les tuiles des sprites (blocs de 16 octets)' % (len(spr.tiles) * 2),
         '.define IMAGE_MERCI_LETTER_BLOCKS %d ; celles des mots, dans l\'autre banque' % (count * 2),
         '.define IMAGE_MERCI_SIGN %d ; la signature s\'écrit en tant de fois' % signs,
         '', '; Les 8 palettes du décor, puis celles des sprites (la couleur 0 : transparente)', 'imageMerciPalettes:']
    L += ['\t.dw ' + ' '.join(rgb15(c) for c in p) for p in palettes]
    L += ['\t.dw $0000 ' + ' '.join(rgb15(SPR[c]) for c in p) for p in SPR_PALETTES]
    L += ['imageMerciPalettesEnd:']
    for name, l in lists.items():
        L += ['', 'imageMerci_%s:' % name, '\t.db %d' % len(l)]
        L += ['\t.db $%02x $%02x $%02x $%02x' % ((y + 16) & 255, (x + 8) & 255, t, a) for y, x, t, a in l]
    L += ['', '; Ce qui bouge : le dessin, le chemin, sa longueur (en images)', 'imageMerciMoves:']
    L += ['\t.dw imageMerci_%s, imageMerciPath_%s, %d' % (n, n, len(p)) for n, p in moves.items()]
    L += ['\t.dw $0000']
    L += ['', 'imageMerciSigns:', '\t.dw ' + ', '.join('imageMerci_signe%d' % (n + 1) for n in range(signs))]
    for name, path in moves.items():
        L += ['', 'imageMerciPath_%s: ; y, x' % name] + db([v for yx in path for v in yx], 32)
    L += ['', '; Les feux d\'artifice, un toutes les 64 images : y, x, puis ses quatre moments', 'imageMerciBursts:']
    L += ['\t.db $%02x $%02x\n\t.dw %s' % (y, x, ' '.join('imageMerci_burst%d%d' % (c, i) for i in range(4))) for y, x, c in BURSTS]
    open(os.path.join(dest, 'balladeImageMerciData.s'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
