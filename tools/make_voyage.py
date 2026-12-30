"""Le menu de voyage du Bateau-Rondin et des Arbres-Passages, en plein écran.

L'écran (20 x 18 tuiles) : le titre, puis une ligne de deux tuiles de haut par île : son dessin (des
sprites, art/voyage.txt), son numéro, son nom (la police du jeu, lettres resserrées). Une île pas
encore repérée : « ? ». Après la fin, une 9e. Puis les donjons cachés déjà découverts, sans numéro. Au-delà de
huit lignes, la liste monte. La ligne choisie change de palette, et son dessin saute (code/ages/balladeVoyage.s).

Écrit dans oracles-disasm/code/ages : balladeVoyageFr.s, balladeVoyageEn.s... (les tuiles des noms, un fichier par
langue) et balladeVoyageGfx.s (les sprites), alignés pour la copie DMA ; balladeVoyageData.s (les cartes, les couleurs,
les sprites).

Usage : python tools/make_voyage.py [APERCU.png]   (lancé par build.sh)
"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISASM = os.path.join(ROOT, 'oracles-disasm')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DISASM, 'tools', 'build'))
import langue  # noqa: E402
import make_image_fin as F  # noqa: E402
import tightText as T  # noqa: E402

W, H = 160, 144
NAMES = {
    'Fr': ('Où va-t-on?', ['Île de la Brume', 'Hameau-Grelot', 'Lagune des Serments', 'Mont-Braise',
                           'Île des Échos', 'Nid des Vents', 'Île du Grand Sommeil', "Œil de l'Insomnis",
                           'Nid de la Mouette']),
    'En': ('Where to?', ['Mist Island', 'Jingle Hamlet', 'Lagoon of Vows', 'Ember Peak', 'Isle of Echoes',
                         'Nest of Winds', 'The Great Sleep', 'Eye of Insomnis', "Gull's Nest"]),
}
# Les donjons cachés (les lignes 10 et 11) : la Fosse, le Terrier (le nom le plus long en dernier, là où la flèche
# « la suite » n'est jamais)
HIDDEN = {'Fr': ['Fosse de Bulle', 'Terrier des Serpents'], 'En': ['Diving Pit', "Snakes' Burrow"]}
for lang in langue.OTHERS:
    NAMES[langue.SUFFIX[lang]] = langue.words(lang)['titres'][0], langue.words(lang)['iles']
    # (leurs noms sur la carte, en deux morceaux : « Schlangen- », « bau »)
    HIDDEN[langue.SUFFIX[lang]] = [' '.join(langue.words(lang)['donjons'][k]).replace('- ', '') for k in ('fosse', 'terrier')]
ICON_X, TEXT_X = 12, 34
HIDDEN_X = TEXT_X + 9          # (le nom d'un donjon : presque sous les autres, là où ses tuiles servent le plus)
# Le décor, comme la carte (Select) : le ciel et ses
# nuages, la mer ; l'île choisie : une ligne sombre. Quatre palettes (le fond, les vagues ou les
# nuages, le texte, le numéro)
SEA, WAVE = (152, 120, 216), (176, 148, 232)
PALETTES = [
    [(136, 192, 240), (255, 255, 255), (32, 32, 96), (32, 32, 96)],     # le ciel, le titre
    # (une île : du sombre ; le blanc se perdait sur la mer, plus pâle selon l'écran ou l'émulateur)
    [SEA, WAVE, (24, 16, 64), (112, 16, 56)],
    # (l'île choisie : pas du noir, qui se confond avec le bord de l'écran sur la dernière ligne)
    [(56, 24, 112), (56, 24, 112), (248, 216, 136), (255, 152, 40)],
    [SEA, WAVE, (112, 80, 176), (112, 80, 176)],                        # une île pas encore repérée
]
F.SPR = {
    'k': (16, 12, 32), 'w': (255, 255, 255), 'f': (232, 48, 56), 'd': (240, 176, 40), 'D': (255, 232, 128),
    'p': (224, 96, 136), 'P': (255, 176, 192), 'b': (144, 88, 56), 'o': (255, 136, 32), 'v': (40, 136, 80),
    'V': (152, 232, 136), 'c': (144, 200, 248), 'B': (112, 176, 255), 'Y': (255, 240, 160), 'g': (152, 160, 184),
}
F.SPR_PALETTES = ['kwf', 'kdD', 'kpP', 'kbo', 'kvV', 'kcw', 'kof', 'kwg']


def read_art(fname='voyage.txt'):
    blocks, name = {}, None
    for line in open(os.path.join(ROOT, 'art', fname), encoding='utf-8').read().split('\n'):
        if line.startswith('@'):
            name = line[1:].split()[0]
            blocks[name] = []
        elif not line.startswith('#') and line.strip() and name:
            blocks[name].append(line)
    for name, rows in blocks.items():
        assert len(rows) <= 16 and all(len(r) == len(rows[0]) for r in rows), 'dessin %s' % name
    return blocks


def font():
    """La police du jeu (gfx_font.png : 1 bit par pixel, 8 x 16) : lettres poussées à gauche, largeurs."""
    im = Image.open(os.path.join(DISASM, 'gfx', 'common', 'gfx_font.png')).convert('L')
    data = bytearray()
    for c in range(im.width // 8 * (im.height // 16)):
        x0, y0 = c % (im.width // 8) * 8, c // (im.width // 8) * 16
        for y in range(16):
            data.append(sum((im.getpixel((x0 + x, y0 + y)) < 128) << (7 - x) for x in range(8)))
    return T.font(bytes(data))


UP = 3           # le texte remonte : ses lettres au milieu de la rangée


def write(row, x, text, color, glyphs, widths):
    """Une ligne de texte dans une rangée de 160 x 16 (listes de couleurs) ; rend la fin."""
    for ch in text:
        c = T.chars(ch)[0]
        for y in range(16):
            for i in range(8):
                if glyphs[c * 16 + y] >> (7 - i) & 1:
                    assert x + i < W, 'trop long : ' + text
                    row[y - UP][x + i] = color
        x += widths[c]
    return x


def waves(n):
    """Le fond d'une rangée : de petites vagues."""
    row = [[0] * W for _ in range(16)]
    for k, x0 in enumerate(range((n * 5) % 7 * 8, W, 56)):       # (calées sur les tuiles : moins de tuiles)
        y = 3 if (n + k) % 2 else 10
        for i, dy in enumerate((1, 0, 0, 1, 1, 0, 0, 1)):
            if 0 <= x0 + i < W:
                row[y + dy][x0 + i] = 1
    return row


def sky():
    """Le haut de la carte (Select) : le ciel et ses nuages (gfx_minimap_tiles_common.png)."""
    folder = os.path.join(DISASM, 'gfx_compressible', 'ages')
    sheet = Image.open(os.path.join(folder, 'gfx_minimap_tiles_common.png')).convert('L')
    m = open(os.path.join(folder, 'map_present_minimap.bin'), 'rb').read()
    f = open(os.path.join(folder, 'flg_present_minimap.bin'), 'rb').read()
    row = [[0] * W for _ in range(16)]
    for ty in range(2):
        for tx in range(20):
            t, a = m[ty * 32 + tx], f[ty * 32 + tx]
            for y in range(8):
                for x in range(8):
                    v = sheet.getpixel((t % 16 * 8 + (7 - x if a & 0x20 else x), t // 16 * 8 + (7 - y if a & 0x40 else y)))
                    row[ty * 8 + y][tx * 8 + x] = 1 if a & 7 == 4 and v > 200 else 0
    return row


def quiet(row, x0, x1):
    """Pas de vagues sous le texte."""
    return [[0 if c == 1 and x0 <= x < x1 else c for x, c in enumerate(r)] for r in row]


def main():
    art = read_art()
    glyphs, widths = font()
    out = {}
    for lang, (title, names) in NAMES.items():
        rows = []
        row = sky()
        end = write([[0] * W for _ in range(16)], 0, title, 2, glyphs, widths)
        write(row, (W - end) // 2, title, 2, glyphs, widths)
        rows.append(row)
        for n, name in enumerate(names, 1):
            for text in (name, '?' if n < 9 else name):         # (la 9e et les donjons : là seulement une fois connus)
                row = waves(n)
                write(row, TEXT_X, str(n), 3, glyphs, widths)
                end = write(row, TEXT_X + 12, text, 2, glyphs, widths)
                rows.append(quiet(row, TEXT_X - 4, end + 4))
        for n, name in enumerate(HIDDEN[lang], len(names) + 1):
            row = waves(n)
            end = write(row, HIDDEN_X, name, 2, glyphs, widths)
            rows += [quiet(row, TEXT_X - 4, end + 4)] * 2
        tiles, index, maps = [(0,) * 64], {(0,) * 64: 0}, []
        for row in rows:
            cells = []
            for ty in (0, 8):
                for tx in range(0, W, 8):
                    t = tuple(row[ty + y][tx + x] for y in range(8) for x in range(8))
                    if t not in index:
                        index[t] = len(tiles)
                        tiles.append(t)
                    cells.append(index[t])
            maps.append(cells)
        assert len(tiles) <= 256, '%d tuiles' % len(tiles)
        out[lang] = tiles, maps
    spr = F.Sprites()
    lists = {name: spr.layout(rows, *{'ici': (1, 4), 'suite': (150, 5), 'cadre': (0, 0)}.get(name, (ICON_X, 0)))
             for name, rows in art.items()}
    # Le cadre : son coin, retourné ($20 : gauche-droite, $40 : haut-bas), 3 pixels autour du dessin
    (_, _, corner, pal), = lists['cadre']
    lists['cadre'] = [(3 * dy - (0 if dy > 0 else 0), ICON_X - 3 + 14 * dx, corner, pal | 0x20 * dx | 0x40 * (dy > 0))
                      for dy in (-1, 1) for dx in (0, 1)]
    # La suite, retournée, à côté du titre : la première île est plus haut
    lists['retour'] = [(y - 9, x, t, p | 0x40) for y, x, t, p in lists['suite']]
    print('menu de voyage : %s tuiles, %d sprites différents (%d au plus par île)' % (
        ' / '.join(str(len(v[0])) for v in out.values()), len(spr.tiles), max(len(v) for v in lists.values())))
    assert len(spr.tiles) <= 48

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
    head = '; Généré par tools/make_voyage.py (ne pas modifier à la main) : le menu de voyage'
    dest = os.path.join(DISASM, 'code', 'ages')

    def save(name, lines):
        with open(os.path.join(dest, name), 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(lines) + '\n')
    for lang, (tiles, _) in out.items():
        L = [head + ', les noms', '', 'voyageTiles%s:' % lang]
        for t in tiles:
            L += db(rows2bpp(t), 16)
        L += ['\t.dsb %d $00' % ((256 - len(tiles)) * 16)] * (len(tiles) < 256)
        save('balladeVoyage%s.s' % lang, L)
    L = [head + ', les dessins', '', 'voyageSprites:']
    for t in spr.tiles:
        L += db(rows2bpp(t), 32)
    save('balladeVoyageGfx.s', L)
    # (les tuiles vont en $8800-$97ff, banque 1 : la 1re a le numéro $80)
    L = [head, '.define VOYAGE_SPRITE_BLOCKS %d ; les tuiles des sprites (blocs de 16 octets)' % (len(spr.tiles) * 2), '',
         '; Le décor : le titre, une île, l\'île choisie, une île pas encore repérée', 'voyageBgPalettes:']
    L += ['\t.dw ' + ' '.join(rgb15(c) for c in p) for p in PALETTES]
    L += ['voyageSpritePalettes:']
    L += ['\t.dw $0000 ' + ' '.join(rgb15(F.SPR[c]) for c in p) for p in F.SPR_PALETTES]
    for lang, (_, maps) in out.items():
        L += ['', '; Le titre, puis chaque île : son nom, et sans lui (deux rangées de 20 tuiles)', 'voyageMap%s:' % lang]
        for m in maps:
            L += db(t ^ 0x80 for t in m)
    L += ['', '; Les dessins des îles', 'voyageIcons:', '\t.dw ' + ' '.join('voyage_ile%d' % n for n in range(1, 12))]
    for name, l in lists.items():
        L += ['voyage_%s:' % name, '\t.db %d' % len(l)]
        L += ['\t.db $%02x $%02x $%02x $%02x' % (y + 16, x + 8, t, p) for y, x, t, p in l]
    save('balladeVoyageData.s', L)

    if len(sys.argv) > 1:
        def screen(lang, known, cursor, here, hidden=()):
            tiles, maps = out[lang]
            im = Image.new('RGB', (W, H))
            lines = list(range(1, max(known, 8) + 1)) + list(hidden)
            scroll = max(lines.index(cursor) - 7, 0)
            sprites = [(128, 'suite')] * (scroll + 8 < len(lines)) + [(0, 'retour')] * (scroll > 0)
            known = [k for k in lines if k <= known or k > 9]
            for line, k in enumerate([0] + lines[scroll:scroll + 8]):
                m = maps[0] if not k else maps[2 * k - 1 + (k not in known)]
                pal = 0 if not k else 3 if k not in known else 2 if k == cursor else 1
                for i, t in enumerate(m):
                    for j, c in enumerate(tiles[t]):
                        im.putpixel((i % 20 * 8 + j % 8, line * 16 + i // 20 * 8 + j // 8), PALETTES[pal][c])
                if k in known:
                    sprites += [(line * 16 - (2 if k == cursor else 0), 'ile%d' % k)]
                    sprites = [(line * 16, 'cadre')] * (k == cursor) + sprites + [(line * 16, 'ici')] * (k == here)
            for dy, name in reversed(sprites):
                for y, x, t, a in reversed(lists[name]):
                    p = a & 7
                    for i, c in enumerate(spr.tiles[t // 2]):
                        X = x + (7 - i % 8 if a & 0x20 else i % 8)
                        Y = y + (15 - i // 8 if a & 0x40 else i // 8) + dy
                        if c and 0 <= X < W and 0 <= Y < H:
                            im.putpixel((X, Y), F.SPR[F.SPR_PALETTES[p][c - 1]])
            return im.resize((W * 4, H * 4), 0)
        sheet = Image.new('RGB', (W * 8 + 8, H * 8 + 8))
        for n, a in enumerate((('Fr', 9, 10, 8, (10, 11)), ('Pt', 9, 11, 2, (10, 11)), ('De', 5, 10, 1, (10,)), ('Es', 9, 11, 1, (10, 11)))):
            sheet.paste(screen(*a), (n % 2 * (W * 4 + 8), n // 2 * (H * 4 + 8)))
        sheet.save(sys.argv[1])


if __name__ == '__main__':
    main()
