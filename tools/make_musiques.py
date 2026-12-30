"""La liste des musiques, en plein écran : Zelda, en visite sur l'île de Marine, demande si on veut en
écouter.

L'écran, comme le menu de voyage (tools/make_voyage.py : le ciel, la mer, le cadre) : le titre, puis
huit airs, un dessin, un nom ; la liste défile. L'air qu'on écoute : sa ligne en violet, une
note qui danse.

Un nom = 16 x 2 tuiles (512 octets) : une langue, une banque de la ROM (32 noms) ; les suivants avec les
dessins. Huit places en
mémoire vidéo : l'air n va dans la place n modulo 8 (code/ages/balladeMusiques.s les remplit une par une).

Écrit dans oracles-disasm/code/ages : balladeMusiquesGfx.s (les dessins, le titre), balladeMusiquesFr.s,
balladeMusiquesEn.s... (les noms, un fichier par langue), balladeMusiquesData.s (les numéros des musiques, les cartes, les
couleurs, les listes de sprites).

Usage : python tools/make_musiques.py [APERCU.png]   (lancé par build.sh)
"""
import os
import re
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_voyage as V  # noqa: E402

F, W, H = V.F, V.W, V.H
TITLE = {'Fr': 'Nos musiques', 'En': 'Our music'}
# (la musique : constants/common/music.s, le dessin, le nom, le nom anglais), dans l'ordre du voyage ; $00 :
# plus rien de choisi, la musique du lieu revient
SONGS = [
    ('$00', 'maison', "Comme d'habitude", 'The usual'),
    ('MUS_TITLESCREEN', 'ile9', 'Écran titre', 'Title screen'),
    ('MUS_BALLADE_THEME', 'epee', 'Ballade de la Mouette', 'Ballad of the Gull'),
    ('MUS_BALLADE_ILE', 'ile1', 'Île de la Brume', 'Mist Island'),
    ('MUS_BALLADE_AUBERGE', 'lit', "L'auberge", 'The inn'),
    ('MUS_BALLADE_PHARE', 'ile1', 'Phare Éteint', 'Dark Lighthouse'),
    ('MUS_BALLADE_GRELOT', 'ile2', 'Hameau-Grelot', 'Jingle Hamlet'),
    ('MUS_BALLADE_COFFRE', 'coffre', 'Coffre à Jouets', 'Toy Chest'),
    ('MUS_BALLADE_LAGUNE', 'ile3', 'Lagune des Serments', 'Lagoon of Vows'),
    ('MUS_BALLADE_RECIF', 'poisson', 'Récif Murmurant', 'Murmuring Reef'),
    ('MUS_BALLADE_BRAISE', 'ile4', 'Mont-Braise', 'Ember Peak'),
    ('$27', 'lampe', 'Les Corons', 'Les Corons'),
    ('MUS_BALLADE_FORGE', 'enclume', 'Forge Endormie', 'Sleeping Forge'),
    ('$13', 'ile5', 'Île des Échos', 'Isle of Echoes'),
    ('$1a', 'bougie', 'Cathédrale des Échos', 'Echo Cathedral'),
    ('$19', 'raton', 'Chez Tarkin', "Tarin's house"),
    ('$15', 'ile6', 'Nid des Vents', 'Nest of Winds'),
    ('$14', 'spirale', 'Spirale Céleste', 'Sky Spiral'),
    ('MUS_BALLADE_TEMPETES', 'ocarina', 'Chant des Tempêtes', 'Song of Storms'),
    ('$1c', 'ile7', 'Grand Sommeil', 'The Great Sleep'),
    ('$16', 'flocon', 'Palais Givré', 'Frost Palace'),
    ('MUS_BALLADE_RYTHME_5', 'ile8', 'Tour Sans-Nuit', 'Sleepless Tower'),
    ('MUS_MINIBOSS', 'bouclier', 'Les gardiens', 'The guardians'),
    ('MUS_BALLADE_ZELDA2', 'temple', 'Dark Link', 'Dark Link'),
    ('MUS_BALLADE_GERUDO', 'violon', 'Vallée Gerudo', 'Gerudo Valley'),
    ('MUS_BALLADE_LYNELS', 'wagon', 'Lift Off!', 'Lift Off!'),
    ('MUS_BALLADE_QUIZ', 'quiz', 'Le quiz de Marine', "Marin's quiz"),
    ('MUS_BALLADE_BERCEUSE', 'ocarina', 'Berceuse de Zelda', "Zelda's Lullaby"),
    ('MUS_BALLADE_DEESSE', 'harpe', 'Ballade de la Déesse', "Goddess's Ballad"),
    ('MUS_BALLADE_LORULE', 'lorule', 'Lorule Castle', 'Lorule Castle'),
    ('MUS_BALLADE_PICROSS', 'grille', 'Picross de Zelda', "Zelda's picross"),
    ('MUS_BALLADE_VEILLEUR', 'fantome', 'Veilleur Creux', 'Hollow Watcher'),
    ('MUS_BALLADE_DUO', 'coeurs', 'Marine et Zelda', 'Marin and Zelda'),
    ('MUS_BALLADE_GENERIQUE', 'etoile', 'Le générique', 'The credits'),
]
COUNT = 34
NAMES = {'Fr': [s[2] for s in SONGS], 'En': [s[3] for s in SONGS]}
for lang in V.langue.OTHERS:
    NAMES[V.langue.SUFFIX[lang]] = V.langue.words(lang)['musiques']
    TITLE[V.langue.SUFFIX[lang]] = V.langue.words(lang)['titres'][1]
assert all(len(n) == COUNT == len(SONGS) for n in NAMES.values()), 'un nom de musique manque dans une langue'
IN_BANK = 32                                 # les noms d'une langue dans sa banque ; les autres : avec les dessins
TEXT_X, NAME_X = 32, 2                       # la place d'un nom ; le nom, dedans
ROW_W = W - TEXT_X
PALETTES = V.PALETTES[:3] + [[(64, 40, 128), (64, 40, 128), (255, 232, 152), (255, 176, 216)]]
BLANK = 0x80                                # la 1re tuile du titre (banque 0, $8800) : du vide


def check_songs():
    """Une musique de music/ absente de la liste (sauf les étapes du boss en rythme et la pièce de
    monnaie des boss, qui joue le thème) : le dire."""
    text = open(os.path.join(V.DISASM, 'constants', 'common', 'music.s'), encoding='utf-8').read()
    numbers = {}
    for m in re.finditer(r'^\s*(MUS_\w+)\s+db ; \$([0-9a-f]{2})', text, re.M):
        numbers.setdefault(m.group(1), int(m.group(2), 16))
    for m in re.finditer(r'^\.define (MUS_\w+)\s+\$([0-9a-f]{2})', text, re.M):
        numbers[m.group(1)] = int(m.group(2), 16)
    used = [int(s[0][1:], 16) if s[0][0] == '$' else numbers[s[0]] for s in SONGS]
    assert len(set(used)) == len(SONGS) == COUNT, 'un air en double, ou pas %d airs' % COUNT
    pointers = open(os.path.join(V.DISASM, 'audio', 'ages', 'soundPointers.s'), encoding='utf-8').read()
    ours = {int(m.group(1), 16): m.group(2) for m in
            re.finditer(r'/\* 0x([0-9a-f]{2}) \*/ m_soundPointer (musBallade\w+)', pointers)}
    for n in used[1:]:
        assert n in ours, '$%02x : pas un de nos airs' % n
    heard = {ours[n] for n in used[1:]}
    # (la fête de la salle secrète et le second générique : on ne les entend que là-bas ; le Palais Givré à partir du
    # refrain : le même morceau ; la harpe : la fin du duo)
    missing = {v for v in ours.values() if v not in heard and not v.startswith(('musBalladeRythme', 'musBalladeMedley'))
               and v not in ('musBalladeGenerique2', 'musBalladeFete', 'musBalladePalaisRefrain', 'musBalladePalaisMouette',
                             'musBalladeHarpe')}
    assert not missing, 'pas dans la liste : %s' % ', '.join(sorted(missing))
    return used


def decor(n, end):
    """Le fond d'une ligne : une petite note, dans la mer, s'il reste de la place après le nom."""
    row = [[0] * W for _ in range(16)]
    x = 118 + (n * 37) % 34
    y = 2 + (n * 5) % 5
    if x > end + 6:
        for dy, bits in enumerate(('.xxx', '.x.x', '.x.x', 'xx.x', 'xxxx', '..xx')):
            for dx, b in enumerate(bits):
                if b == 'x' and x + dx < W:
                    row[y + dy][x + dx] = 1
    return row


def tiles_of(row, x0, x1):
    return [tuple(row[ty + y][tx + x] for y in range(8) for x in range(8))
            for ty in (0, 8) for tx in range(x0, x1, 8)]


def main():
    used = check_songs()
    art = {**V.read_art(), **V.read_art('musiques.txt')}
    glyphs, widths = V.font()
    width = lambda text: sum(widths[V.T.chars(c)[0]] for c in text)
    names, titles = {}, {}
    for lang in NAMES:
        row = V.sky()
        x = (W - width(TITLE[lang])) // 2
        V.write(row, x, TITLE[lang], 2, glyphs, widths)
        tiles, cells = [(0,) * 64], []
        for t in tiles_of(row, 0, W):
            if t not in tiles:
                tiles.append(t)
            cells.append(tiles.index(t))
        titles[lang] = tiles, cells
        names[lang] = []
        for n, text in enumerate(NAMES[lang], 1):
            end = TEXT_X + NAME_X + width(text)
            assert end <= 151, '%s : %d pixels de trop' % (text, end - 151)      # (150 : les flèches)
            row = decor(n, end)
            V.write(row, TEXT_X + NAME_X, text, 2, glyphs, widths)
            names[lang].append(tiles_of(row, TEXT_X, W))
    icons = [s[1] for s in SONGS]
    spr = F.Sprites()
    lists = {name: spr.layout(art[name], V.ICON_X, 0) for name in dict.fromkeys(icons)}
    (_, _, corner, pal), = spr.layout(art['cadre'], 0, 0)
    lists['cadre'] = [(3 * dy, V.ICON_X - 3 + 14 * dx, corner, pal | 0x20 * dx | 0x40 * (dy > 0))
                      for dy in (-1, 1) for dx in (0, 1)]
    lists['note'] = spr.layout(art['note'], 1, 2)
    lists['bas'] = spr.layout(art['suite'], 150, 5)
    lists['haut'] = [(y - 9, x, t, p | 0x40) for y, x, t, p in lists['bas']]
    # Une tuile déjà là, retournée : la même (les dessins symétriques n'en prennent que la moitié)
    kept, same = [], {}
    for n, t in enumerate(spr.tiles):
        flip = tuple(t[y * 8 + 7 - x] for y in range(16) for x in range(8))
        if flip in kept:
            same[n] = kept.index(flip), 0x20
        else:
            same[n] = len(kept), 0
            kept.append(t)
    spr.tiles = kept
    lists = {name: [(y, x, same[t // 2][0] * 2, p ^ same[t // 2][1]) for y, x, t, p in l] for name, l in lists.items()}
    most = max(sum(len(lists[i]) for i in icons[k:k + 8]) for k in range(COUNT - 7))
    extra = sum(len(lists[n]) for n in ('cadre', 'note', 'bas', 'haut'))
    print('liste des musiques : %d airs, %s tuiles pour le titre, %d dessins de sprites, %d sprites au plus' % (
        COUNT, ' / '.join(str(len(t[0])) for t in titles.values()), len(spr.tiles), most + extra))
    assert len(spr.tiles) <= 64 and most + extra <= 40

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
    head = '; Généré par tools/make_musiques.py (ne pas modifier à la main) : la liste des musiques'
    title_tiles = max(len(t[0]) for t in titles.values())
    L = [head + ', les dessins et le titre', '']
    for lang, (tiles, _) in titles.items():
        L += ['musicTitle%s:' % lang]
        for t in tiles + [(0,) * 64] * (title_tiles - len(tiles)):
            L += db(rows2bpp(t), 16)
    L += ['musicSprites:']
    for t in spr.tiles:
        L += db(rows2bpp(t), 32)

    def name_lines(lang, first, last):
        for name, tiles in list(zip(NAMES[lang], names[lang]))[first:last]:
            yield '; ' + name
            for t in range(0, 32, 2):
                yield from db([b for u in tiles[t:t + 2] for b in rows2bpp(u)], 32)
    for lang in names:
        L += ["musicNames%s2: ; les noms qui ne tiennent pas dans la banque de la langue" % lang, *name_lines(lang, IN_BANK, COUNT)]
    save('balladeMusiquesGfx.s', L)
    for lang in names:
        save('balladeMusiques%s.s' % lang, [head + ', les noms (512 octets par air)', '', 'musicNames%s:' % lang,
                                           *name_lines(lang, 0, IN_BANK)])
    L = [head, '.define MUSIC_COUNT %d' % COUNT,
         '.define MUSIC_SPRITE_BLOCKS %d ; les tuiles des sprites (blocs de 16 octets)' % (len(spr.tiles) * 2),
         '.define MUSIC_TITLE_BLOCKS %d' % title_tiles,
         '.define MUSIC_BLANK $%02x ; une tuile vide (banque 0)' % BLANK, '',
         "; Le ciel et le titre, un air, l'air choisi, l'air qu'on écoute", 'musicBgPalettes:']
    L += ['\t.dw ' + ' '.join(rgb15(c) for c in p) for p in PALETTES]
    L += ['musicSpritePalettes:']
    L += ['\t.dw $0000 ' + ' '.join(rgb15(F.SPR[c]) for c in p) for p in F.SPR_PALETTES]
    L += ['', '; Le numéro de chaque musique', 'musicNumbers:']
    L += ['\t.db $%02x ; %s' % (u, s[2]) for u, s in zip(used, SONGS)]
    for lang, (_, cells) in titles.items():
        L += ['', 'musicTitleMap%s:' % lang] + db(BLANK + t for t in cells)
    L += ['', '; Les dessins', 'musicIcons:']
    L += ['\t.dw ' + ' '.join('music_' + i for i in icons[k:k + 8]) for k in range(0, COUNT, 8)]
    for name, l in lists.items():
        L += ['music_%s:' % name, '\t.db %d' % len(l)]
        L += ['\t.db $%02x $%02x $%02x $%02x' % (y + 16 & 0xff, x + 8, t, p) for y, x, t, p in l]
    save('balladeMusiquesData.s', L)

    if len(sys.argv) > 1:
        def screen(lang, scroll, cursor, playing):
            im = Image.new('RGB', (W, H))

            def cell(tx, ty, t, pal):
                for j, c in enumerate(t):
                    im.putpixel((tx * 8 + j % 8, ty * 8 + j // 8), PALETTES[pal][c])
            tiles, cells = titles[lang]
            for i, t in enumerate(cells):
                cell(i % 20, i // 20, tiles[t], 0)
            sprites = [(16, 'haut')] * (scroll > 0) + [(128, 'bas')] * (scroll < COUNT - 8)
            for r in range(8):
                n = scroll + r
                pal = 2 if n == cursor else 3 if n == playing else 1
                for ty in (0, 1):
                    for tx in range(4):
                        cell(tx, 2 + 2 * r + ty, (0,) * 64, pal)
                for i, t in enumerate(names[lang][n]):
                    cell(4 + i % 16, 2 + 2 * r + i // 16, t, pal)
                y = 16 + 16 * r
                sprites += [(y - 2 * (n == cursor), icons[n])]
                sprites = [(y, 'cadre')] * (n == cursor) + sprites + [(y, 'note')] * (n == playing)
            for dy, name in reversed(sprites):
                for y, x, t, a in reversed(lists[name]):
                    for i, c in enumerate(spr.tiles[t // 2]):
                        X = x + (7 - i % 8 if a & 0x20 else i % 8)
                        Y = y + (15 - i // 8 if a & 0x40 else i // 8) + dy
                        if c and 0 <= X < W and 0 <= Y < H:
                            im.putpixel((X, Y), F.SPR[F.SPR_PALETTES[a & 7][c - 1]])
            return im.resize((W * 3, H * 3), 0)
        shots = [('Fr', 0, 3, 1), ('Pt', 8, 10, 14), ('De', 16, 23, 18), ('Es', 24, 30, 30),
                 ('En', 0, 1, 2), ('En', 8, 13, 8), ('En', 16, 20, 23), ('En', 24, 27, 31)]
        sheet = Image.new('RGB', (4 * (W * 3 + 8), 2 * (H * 3 + 8)))
        for n, a in enumerate(shots):
            sheet.paste(screen(*a), (n % 4 * (W * 3 + 8), n // 4 * (H * 3 + 8)))
        sheet.save(sys.argv[1])


if __name__ == '__main__':
    main()
