"""Le sound test de la salle secrète, en plein écran : les musiques à gauche, les bruitages à droite, un ▶ devant chacun, qui
devient ■ tant qu'on l'entend, et un petit dessin.

Les noms : ceux du carnet de Zelda (tools/make_musiques.py, SONGS), puis story/sons.txt, dans les cinq langues. Une petite
police de 8 pixels de haut (art/petite_police.txt) : deux lignes de 55 pixels par nom, coupées ici ; le jeu les dessine
quand elles arrivent à l'écran (code/ages/balladeSons.s).

Les dessins (16 x 16) : ceux du carnet, d'autres faits à la main (art/sons.txt), et ceux du jeu (GAME). Huit tuiles pour
chacun, quatre sprites au plus : le jeu les charge avec le nom.

Écrit dans oracles-disasm/code/ages : balladeSonsData.s (la police, les numéros, les couleurs, les titres), balladeSonsFr.s,
balladeSonsEn.s... (les noms), balladeSonsDessins0.s, balladeSonsDessins1.s.

Usage : python tools/make_sons.py [APERCU.png]   (lancé par build.sh)
"""
import glob
import os
import re
import sys
import unicodedata

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_musiques as M  # noqa: E402

V, F = M.V, M.F
W, H = V.W, V.H
LANGS = ('Fr', 'En', 'Pt', 'De', 'Es')                # l'ordre des colonnes de story/sons.txt
TITLES = {'Fr': ('Musiques', 'Bruitages'), 'En': ('Music', 'Sounds'), 'Pt': ('Músicas', 'Sons'),
          'De': ('Musik', 'Geräusche'), 'Es': ('Músicas', 'Sonidos')}
CELLS, WIDTH = 7, 55                                  # la largeur d'un nom : sept tuiles, moins le trait entre les colonnes
PICTURE_X = 7                                         # la place du dessin, dans sa colonne
SPACE = 3
NEWLINE, END = 0xfe, 0xff
IN_BANK = 96                                          # les dessins d'une banque (128 octets chacun)
ROWS = 8                                              # les lignes à l'écran
SEA, WAVE = V.SEA, V.WAVE
PALETTES = [
    V.PALETTES[0],                                                              # le titre de la colonne où l'on est
    [SEA, WAVE, (24, 16, 64), (112, 16, 56)],                                   # un son : le nom, son ▶
    [(56, 24, 112), (56, 24, 112), (248, 216, 136), (255, 152, 40)],            # celui qu'on a choisi
    [(96, 64, 168), (96, 64, 168), (255, 232, 152), (255, 176, 216)],           # celui qu'on entend
    [(136, 192, 240), (255, 255, 255), (88, 136, 200), (88, 136, 200)],         # l'autre titre
]
PLAY = ['xx....', 'xxxx..', 'xxxxx.', 'xxxxxx', 'xxxxx.', 'xxxx..', 'xx....']
STOP = ['xxxxxx'] * 6
# les tuiles de la banque 0, avant celles des titres : du vide, ▶, ■
BLANK, PLAY_TILE, STOP_TILE, FIRST = 0x80, 0x81, 0x83, 5
ACCENTS = {'\u0301': ('..x.', '.x..'), '\u0300': ('.x..', '..x.'), '\u0302': ('.xx.', 'x..x'), '\u0308': ('x..x', '....'),
           '\u0303': ('.x.x', 'x.x.')}

# Les titres du carnet qu'il faut couper ici
CUTS = {'Spielzeugtruhe': 'Spielzeug- truhe', 'Himmelsspirale': 'Himmels- spirale'}
# Les dessins du jeu : la planche (gfx*/*/spr_*.png), la rangée, la colonne (de 8 pixels), les couleurs (make_image_fin.SPR :
# gris foncé, gris clair, blanc), la largeur (8 ; « mir » : 8, et son reflet), « inv » : une planche sur fond blanc
GAME = {
    'ambi': ('seasonfairy_ambi', 0, 2, 'kfw'), 'araignee': ('veranbeetle_wing', 0, 5, 'kpP'),
    'arbre': ('ballade_objects', 0, 10, 'kvV'), 'bebe': ('link_baby', 0, 0, 'kvV'),
    'aimant': ('item_icons_2', 0, 9, 'kfw', 8), 'anneau': ('common_sprites', 0, 8, 'kcw', 'mir'),
    'anneau_large': ('common_sprites', 0, 9, 'kcw', 'mir'), 'bombe': ('item_icons_2', 0, 14, 'kcw', 8),
    'boomerang': ('item_icons_2', 0, 12, 'kcw', 8), 'bouclier_miroir': ('item_icons_2', 0, 5, 'kcw', 8),
    'boussole': ('map_compass_keys_bookofseals', 0, 2, 'kcw'), 'bouteille': ('quest_items_3', 0, 4, 'kcw'),
    'bracelet': ('item_icons_2', 0, 7, 'kdD', 8), 'brique': ('dungeon_sprites', 0, 7, 'kbo'),
    'bulle_aie': ('film', 0, 14, 'kgw'), 'bulle_quoi': ('film', 1, 12, 'kgw'),
    'chauve_souris': ('keese_firekeese_unknownbeams', 0, 0, 'kpP'),     'cle': ('map_compass_keys_bookofseals', 0, 6, 'kdD', 8), 'cloche': ('ballade_objects', 0, 2, 'kdD'),
    'coeur': ('film', 1, 10, 'kfw'), 'coup': ('swords', 0, 3, 'kcw'), 'croissant': ('projectiles_1', 0, 5, 'kcw', 8),
    'cube': ('colored_cube', 0, 5, 'kfo', 'inv'), 'curseur': ('minimap_icons', 0, 6, 'kfw', 8, 'inv'),
    'danse': ('gorondance_tingle_write', 0, 0, 'kob'),
    'deku': ('hostilescrub', 0, 2, 'kvV', 'inv'), 'dimitri': ('dimitri', 0, 0, 'kfw'),     'epee_bleue': ('item_icons_2', 0, 0, 'kcw', 8),     'epee_or': ('item_icons_2', 0, 2, 'kdD', 8), 'essence1': ('essences', 0, 0, 'kcw'), 'essence2': ('essences', 0, 4, 'kvV'),
    'essence3': ('essences', 0, 9, 'kdD'), 'etincelle': ('gibdo_stalfos_rope_whisp_spark_bubble_beetle', 0, 11, 'kcw'),
    'etincelles': ('common_sprites', 2, 4, 'kwf'), 'explosion': ('common_sprites', 0, 6, 'kof', 'mir'),
    'feu': ('flame', 0, 10, 'kof', 'inv'),
    'fleur': ('makuflower_book_seedling_weirdswirl_block', 0, 2, 'kpP'), 'flute_brune': ('item_icons_1_spr', 0, 11, 'kbo', 8),
    'flute_rouge': ('item_icons_1_spr', 0, 11, 'kfw', 8), 'flute_bleue': ('item_icons_1_spr', 0, 11, 'kcw', 8),
    'ganon': ('ganon_1', 0, 1, 'kfo'),     'goron': ('goron', 0, 6, 'kob'), 'graine': ('item_icons_1_spr', 0, 3, 'kfw', 8),
    'graine_mystere': ('item_icons_1_spr', 0, 7, 'kvV', 8), 'graine_parfum': ('item_icons_1_spr', 0, 4, 'kpP', 8),
    'graine_vent': ('item_icons_1_spr', 0, 6, 'kcw', 8), 'grande_cle': ('map_compass_keys_bookofseals', 0, 4, 'kdD'),
    'grappin': ('switch_hook', 0, 4, 'kgw'), 'gros_rubis': ('common_items', 0, 4, 'kvV'),
    'grosse_bombe': ('ballade_forain', 0, 0, 'kwg'), 'grosse_explosion': ('common_sprites', 0, 5, 'kof', 'mir'),
    'harpe_rouge': ('item_icons_1_spr', 0, 13, 'kfw', 8),
    'harpe_bleue': ('item_icons_1_spr', 0, 14, 'kcw', 8), 'harpe_rose': ('item_icons_1_spr', 0, 15, 'kpP', 8),
    'herbe': ('grass_tuft', 0, 0, 'kvV'), 'impact': ('common_sprites', 0, 7, 'kof', 'mir'),
    'lance_graines': ('item_icons_1_spr', 0, 10, 'kcw', 8), 'like': ('ballandchain_likelike', 0, 6, 'kfo', 'mir'),
    'link_assomme': ('link', 9, 10, 'kvV'), 'link_lance': ('link', 11, 4, 'kvV'), 'link_leve': ('link', 10, 12, 'kvV'),
    'link_nage': ('link', 7, 0, 'kcw'), 'link_tombe': ('link', 12, 0, 'kvV'), 'link_tourne': ('link', 12, 12, 'kvV'),
    'livre': ('triforce_sparkle_vineseed_bookofseals', 0, 12, 'kfw'), 'livre_ouvert': ('map_compass_keys_bookofseals', 0, 13, 'kbo'),
    'lune': ('present_past_symbols', 0, 0, 'kdD'), 'magicien': ('wizzrobe', 0, 3, 'kpP'),
    'maku': ('maku_child', 0, 2, 'kvV'), 'maku2': ('maku_child', 0, 10, 'kvV'), 'maple': ('maple', 5, 1, 'kpP'),
    'marine': ('marine_human', 0, 0, 'kod'),
    'masque_veran': ('shopkeeper_adlar_veranmask', 0, 12, 'kpP'), 'moblin': ('moblin', 0, 0, 'kof'),
    'moosh': ('moosh', 4, 11, 'kcw'), 'mouette_vole': ('marine_gull', 0, 14, 'kgw'), 'note_bleue': ('common_sprites', 2, 2, 'kcw', 8),
    'octorok': ('octorok_leever_tektite_zora', 0, 2, 'kfw'), 'onde_rose': ('keese_firekeese_unknownbeams', 0, 10, 'kpP', 8),
    'onde_rouge': ('projectiles_1', 0, 12, 'kfw'), 'onde_verte': ('keese_firekeese_unknownbeams', 0, 11, 'kvV', 8),
    'palmes': ('quest_items_5', 0, 2, 'kcw'), 'pelle': ('item_icons_2', 0, 11, 'kcw', 8),
    'plume': ('item_icons_2', 0, 6, 'kcw', 8), 'poing': ('item_icons_1_spr', 0, 8, 'kbo', 8), 'portail': ('timeportal', 0, 8, 'kcw', 'mir'),
        'poule': ('chickens_dog_forestfairy_other', 0, 2, 'kfw'), 'pousse': ('makuflower_book_seedling_weirdswirl_block', 0, 6, 'kvV'),
    'poussiere': ('common_sprites', 1, 14, 'kgw'), 'ralph': ('ralph_1', 0, 0, 'kfo'), 'rayon_epee': ('projectiles_1', 0, 0, 'kcw'),
    'revenant': ('friendlyghost', 0, 0, 'kcw'), 'ricky': ('ricky', 0, 6, 'kbo'), 'rocher': ('boulder', 0, 4, 'kwg', 'inv'),
    'rouleau': ('roller_owl_barrier_orb', 0, 0, 'kfw'), 'rubis': ('common_items', 0, 3, 'kvV', 8),
    'sablier': ('item_icons_3', 0, 7, 'kdD', 'mir'), 'singe': ('bear_monkey', 0, 10, 'kob'), 'soleil': ('present_past_symbols', 0, 5, 'kdD'),
    'stalfos': ('bluestalfos_1', 0, 0, 'kcw'), 'tektite': ('octorok_leever_tektite_zora', 0, 8, 'kfw', 'mir'),
    'tingle': ('gorondance_tingle_write', 0, 14, 'kvV'), 'tokay': ('tokay', 0, 0, 'kvV'), 'tourbillon': ('common_sprites', 1, 4, 'kgw'),
    'triforce': ('triforce_sparkle_vineseed_bookofseals', 0, 0, 'kdD'),     'veran': ('veran_human', 0, 0, 'kpP'), 'veran2': ('veran_human', 0, 10, 'kpP'), 'volley': ('ballade_volley', 0, 2, 'kfw'),
    'wagonnet': ('dungeon_sprites', 0, 0, 'kfo'),
}


def small_font():
    """{lettre : (huit rangées, largeur)}, les accents compris."""
    font, name = {}, None
    for line in open(os.path.join(V.ROOT, 'art', 'petite_police.txt'), encoding='utf-8').read().split('\n'):
        if line.startswith('@'):
            name = line[1]
            font[name] = []
        elif name and line.strip():
            font[name].append(line)
    for c, rows in font.items():
        assert len(rows) in (7, 8) and len({len(r) for r in rows}) == 1, 'la lettre %s' % c
        font[c] = rows + ['.' * len(rows[0])] * (8 - len(rows))

    def accented(c):
        base, *marks = unicodedata.normalize('NFD', c)
        if c == 'ç' or c == 'Ç':
            return font[base][:7] + [font[base][7][:1] + 'x' + font[base][7][2:]]
        rows = list(font[base])
        if base.isupper():                            # (une capitale : plus basse, sous son accent)
            rows = ['.' * len(rows[0])] * 2 + [rows[k] for k in (0, 1, 3, 5, 6)] + rows[7:]
        elif base == 'i':
            rows = ['...', '...'] + ['.x.'] * 5 + ['...']
        width = len(rows[0])
        for y, mark in enumerate(ACCENTS[marks[0]]):
            mark = mark[1 if width == 3 and marks[0] == '\u0301' else 0:][:width].ljust(width, '.')
            if base == 'i' and marks[0] == '\u0302':
                mark = ('.x.', 'x.x')[y]
            if base == 'i' and marks[0] == '\u0308':
                mark = ('x.x', '...')[y]
            rows[y] = mark
        return rows
    for c in 'àâáãäçèéêëíîïóôõöúùûüñÀÁÂÉÈÊÍÎÓÔÚÄÖÜÇ':
        font[c] = accented(c)
    return {c: (rows, len(rows[0]) + 1) for c, rows in font.items()}


FONT = small_font()


def width(text):
    return sum(SPACE if c == ' ' else FONT[c][1] for c in text) - 1


def drawing(sheet, row, col, letters, *how):
    """Un dessin du jeu : 16 rangées de 16 lettres (make_image_fin.SPR), « . » : vide."""
    path, = [p for p in glob.glob(os.path.join(V.DISASM, 'gfx*', '*', 'spr_%s.png' % sheet))
             if os.path.basename(os.path.dirname(p)) != 'seasons']
    im = Image.open(path).convert('L')
    half = 8 in how or 'mir' in how
    out = []
    for y in range(16 * row, 16 * row + 16):
        line = ''
        for x in range(8 * col, 8 * col + (8 if half else 16)):
            v = im.getpixel((x, y)) // 85 if x < im.width else 0
            v = 3 - v if 'inv' in how else v
            line += letters[v - 1] if v else '.'
        out.append(line + line[::-1] if 'mir' in how else '....' + line + '....' if half else line)
    # (au milieu de sa ligne)
    full = [k for k, line in enumerate(out) if line.strip('.')]
    top, empty = full[0], ['.' * 16]
    out = out[top:full[-1] + 1]
    above = (16 - len(out)) // 2
    return empty * above + out + empty * (16 - above - len(out))


def drawings():
    """{nom : 16 rangées de lettres}, pour tous."""
    art = {**V.read_art(), **V.read_art('musiques.txt')}
    ours = V.read_art('sons.txt')
    # (la même flèche, dans les quatre sens)
    for a, b in (('haut', 'droite'), ('droite', 'bas'), ('bas', 'gauche')):
        ours[b] = [''.join(ours[a][15 - x][y] for x in range(16)) for y in range(16)]
    game = {name: drawing(*how) for name, how in GAME.items()}
    names = [*art, *ours, *game]
    assert len(set(names)) == len(names), 'deux dessins du même nom : %s' % [n for n in names if names.count(n) > 1]
    return {**art, **ours, **game}


def cut_sprites(rows):
    """Un dessin en sprites de 8 x 16 : [(la moitié, la palette, les 128 pixels)], quatre au plus."""
    out = []
    for half in (0, 1):
        flat = ''.join(r[8 * half:8 * half + 8].ljust(8, '.') for r in rows + ['.' * 16] * (16 - len(rows)))
        if not flat.strip('.'):
            continue
        left = set(flat) - {'.'}
        for p in F.split(flat):
            letters = F.SPR_PALETTES[p]
            out.append((half, p, tuple(letters.index(c) + 1 if c in letters and c in left else 0 for c in flat)))
            left -= set(letters)
    assert 0 < len(out) <= 4
    return out


def wrap(name):
    """Une ligne si ça tient, sinon deux, les plus égales possible. « Lance- graines » : un mot, coupé là s'il le faut."""
    name = CUTS.get(name, name)
    whole = name.replace('- ', '')
    if width(whole) <= WIDTH:
        return [whole]
    cuts = []
    for m in re.finditer(' |(?<=[^ ]-)(?=[^ ])', name):
        a, b = name[:m.start()], name[m.end():]
        # (le trait d'union reste au bout de la ligne ; ailleurs, le mot n'est pas coupé)
        a = a.replace('- ', '')
        b = b.replace('- ', '')
        if max(width(a), width(b)) <= WIDTH:
            cuts.append((max(width(a), width(b)), [a, b]))
    assert cuts, '« %s » ne tient pas en deux lignes de %d pixels' % (name, WIDTH)
    return min(cuts)[1]


def draw(lines):
    """Un nom, comme le jeu le dessine : 16 rangées de 56 pixels (0 ou 2)."""
    out = [[0] * 8 * CELLS for _ in range(16)]
    for k, text in enumerate(lines):
        x, top = 0, 8 * k if len(lines) == 2 else 4
        for c in text:
            if c != ' ':
                for y, row in enumerate(FONT[c][0]):
                    for i, v in enumerate(row):
                        if v == 'x':
                            out[top + y][x + i] = 2
            x += SPACE if c == ' ' else FONT[c][1]
    return out


def sounds():
    """[les musiques, les bruitages] : [(numéro, {langue : nom}, dessin)]."""
    out, part = [[], []], None
    for n, song in list(zip(M.check_songs(), range(M.COUNT)))[1:]:
        out[0].append((n, {lang: M.NAMES[lang][song] for lang in LANGS}, M.SONGS[song][1]))
    for line in open(os.path.join(V.ROOT, 'story', 'sons.txt'), encoding='utf-8').read().split('\n'):
        if line.startswith('@'):
            part = ('musiques', 'bruitages').index(line[1:].strip())
        elif line.strip() and not line.startswith('#'):
            n, *names, picture = [s.strip() for s in line.split('|')]
            assert len(names) == 5, line
            out[part].append((int(n, 16), dict(zip(LANGS, names)), picture))
    used = [n for part in out for n, *_ in part]
    assert len(set(used)) == len(used), 'un son en double : %s' % [hex(n) for n in used if used.count(n) > 1]
    # Tout ce qu'on entend dans le jeu y est ; ne manquent que les doubles, et un son vide
    missing = set(range(1, 0xd7)) - set(used)
    allowed = {0x05: 0, 0x23: 0, 0x30: 0, 0x31: 0, 0xb7: 0,     # (le mégamedley, pris plus loin)
               0x2e: 0, 0x46: 0, 0xca: 0}                      # (la Ballade, le Palais au refrain, rien)
    assert missing <= set(allowed), 'pas de nom : %s' % [hex(n) for n in sorted(missing - set(allowed))]
    return out


SOUNDS = sounds()
COUNTS = [len(p) for p in SOUNDS]
DRAWINGS = drawings()
PICTURES = sorted({p for part in SOUNDS for *_, p in part})                     # ceux qui servent, dans l'ordre de la banque
SPRITES = {p: cut_sprites(DRAWINGS[p]) for p in PICTURES}
CHARS = sorted({c for part in SOUNDS for _, names, _ in part for n in names.values() for c in n} - {' '})
CODES = {' ': 0, **{c: k for k, c in enumerate(CHARS, 1)}}


def tiles_of(rows, w):
    return [tuple(rows[ty + y][tx + x] for y in range(8) for x in range(8)) for ty in (0, 8) for tx in range(0, w, 8)]


def titles():
    """{langue : (tuiles, carte de 40 cases)}."""
    glyphs, widths = V.font()
    measure = lambda t: sum(widths[V.T.chars(c)[0]] for c in t)
    out = {}
    for lang in LANGS:
        row = V.sky()
        for k, text in enumerate(TITLES[lang]):
            V.write(row, 80 * k + (80 - measure(text)) // 2, text, 2, glyphs, widths)
        tiles, cells = [], []
        for t in tiles_of(row, W):
            if any(t) and t not in tiles:
                tiles.append(t)
            cells.append(FIRST + tiles.index(t) if any(t) else 0)
        out[lang] = tiles, cells
    return out


def icon(rows, top):
    out = [[0] * 8 for _ in range(16)]
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c == 'x':
                out[top + y][x] = 3
    return tiles_of(out, 8)


FIXED = [(0,) * 64, *icon(PLAY, 5), *icon(STOP, 5)]


def arrows():
    """Les tuiles, et les listes de sprites, des deux flèches d'une colonne : de part et d'autre de son titre."""
    spr = F.Sprites()
    lists = {'bas': spr.layout(V.read_art()['suite'], 71, 5)}
    lists['haut'] = [(y - 11, 1, t, p | 0x40) for y, x, t, p in lists['bas']]
    return spr, lists


def main():
    heads = titles()
    spr, lists = arrows()
    most = max(len(FIXED) + len(t) for t, _ in heads.values())
    # (l'écran le plus chargé : huit musiques, huit bruitages, les quatre flèches)
    many = sum(max(sum(len(SPRITES[s[2]]) for s in part[k:k + ROWS]) for k in range(len(part) - ROWS + 1)) for part in SOUNDS)
    many += 2 * sum(len(l) for l in lists.values())
    print('sound test : %d musiques, %d bruitages, %d lettres, %d tuiles, %d dessins, %d sprites au plus' % (
        *COUNTS, len(CHARS), most, len(PICTURES), many))
    assert many <= 40 and len(PICTURES) <= 2 * IN_BANK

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
    head = '; Généré par tools/make_sons.py (ne pas modifier à la main) : le sound test'
    L = [head, '.define SONS_MUSICS %d' % COUNTS[0], '.define SONS_SFX %d' % COUNTS[1],
         '.define SONS_BLANK $%02x ; les tuiles de la banque 0 : du vide, jouer, arrêter' % BLANK,
         '.define SONS_PLAY $%02x' % PLAY_TILE, '.define SONS_STOP $%02x' % STOP_TILE,
         '.define SONS_TITLE_BLOCKS %d' % most, '.define SONS_SPRITE_BLOCKS %d' % (len(spr.tiles) * 2),
         '.define SONS_PICTURES_0 %d ; les dessins de la première banque' % IN_BANK, '.define SONS_PICTURE_X %d' % PICTURE_X,
         '.define SONS_NEWLINE $%02x' % NEWLINE, '', '; Les numéros : les musiques, les bruitages']
    for label, part in zip(('sonsMusics', 'sonsSfx'), SOUNDS):
        L += [label + ':'] + db(n for n, *_ in part)
    L += ['', '; Le dessin de chacun (les musiques, puis les bruitages) ; dans chaque dessin, quatre sprites au plus : $80, + $10 pour la',
          '; moitié droite, + la palette ; 0 : pas de sprite']
    L += ['sonsPictures:'] + db(PICTURES.index(p) for part in SOUNDS for *_, p in part)
    L += ['sonsPictureSprites:']
    for p in PICTURES:
        L += db([0x80 | half << 4 | pal for half, pal, _ in SPRITES[p]] + [0] * (4 - len(SPRITES[p])))
        L[-1] += ' ; ' + p
    L += ['', '; La petite police : la largeur de chaque lettre (0 : une espace), puis ses huit rangées', 'sonsWidths:']
    L += db([SPACE] + [FONT[c][1] for c in CHARS])
    L += ['sonsFont:'] + db([0] * 8, 8)
    for c in CHARS:
        L += [db([sum(1 << (7 - i) for i, v in enumerate(r) if v == 'x') for r in FONT[c][0]], 8)[0] + ' ; ' + c]
    L += ['', 'sonsBgPalettes:'] + ['\t.dw ' + ' '.join(rgb15(c) for c in p) for p in PALETTES]
    L += ['sonsSpritePalettes:'] + ['\t.dw $0000 ' + ' '.join(rgb15(F.SPR[c]) for c in p) for p in F.SPR_PALETTES]
    for lang, (_, cells) in heads.items():
        L += ['sonsTitleMap%s:' % lang] + db(BLANK + t for t in cells)
    for name, l in lists.items():
        L += ['sons_%s:' % name, '\t.db %d' % len(l)]
        L += ['\t.db $%02x $%02x $%02x $%02x' % (y + 16 & 0xff, x + 8, t, p) for y, x, t, p in l]
    save('balladeSonsData.s', L)
    L = [head + ', ses tuiles']
    for lang, (tiles, _) in heads.items():
        L += ['sonsTiles%s:' % lang]
        for t in FIXED + tiles + [(0,) * 64] * (most - len(FIXED) - len(tiles)):
            L += db(rows2bpp(t), 16)
    L += ['sonsSprites:']
    for t in spr.tiles:
        L += db(rows2bpp(t), 32)
    save('balladeSonsGfx.s', L)
    for bank in (0, 1):
        L = [head + ', les petits dessins : quatre sprites (128 octets) pour chacun ; %d par banque' % IN_BANK, 'sonsPictureTiles%d:' % bank]
        for p in PICTURES[IN_BANK * bank:IN_BANK * bank + IN_BANK]:
            L += ['; ' + p]
            for t in [t for *_, t in SPRITES[p]] + [(0,) * 128] * (4 - len(SPRITES[p])):
                L += db(rows2bpp(t), 32)
        save('balladeSonsDessins%d.s' % bank, L)
    for lang in LANGS:
        L = [head + ', les noms : où il commence (1, ou 9 : quatre pixels plus bas, sur une seule ligne), ses lettres', '']
        names = [wrap(names[lang]) for part in SOUNDS for _, names, _ in part]
        L += ['sonsNames%s:' % lang] + ['\t.dw @n%d' % k for k in range(len(names))]
        for k, lines in enumerate(names):
            data = [9 if len(lines) == 1 else 1]                 # (la rangée * 2 + 1 : le 2e plan)
            data += [c for n, text in enumerate(lines) for c in [NEWLINE] * n + [CODES[ch] for ch in text]] + [END]
            L += ['@n%d: ; %s' % (k, ' / '.join(lines))] + db(data, 40)
            assert len(data) <= 40
        save('balladeSons%s.s' % lang, L)

    if len(sys.argv) > 1:
        shots = [('Fr', 0, (0, 0), (1, 3), (5, None)), ('Fr', 1, (30, 4), (33, 7), (None, 7)), ('De', 1, (6, 13), (9, 16), (9, 14)),
                 ('Es', 1, (40, 60), (44, 63), (40, None)), ('Pt', 0, (56, 30), (60, 33), (60, None)), ('En', 1, (20, 90), (24, 93), (21, 93))]
        out = Image.new('RGB', (W * 3 * 3 + 20, H * 3 * 2 + 10), (40, 40, 40))
        for k, (lang, col, scroll, cursor, playing) in enumerate(shots):
            out.paste(screen(heads, spr, lists, lang, col, scroll, cursor, playing).resize((W * 3, H * 3), 0), (k % 3 * (W * 3 + 10), k // 3 * (H * 3 + 10)))
        out.save(sys.argv[1])


def screen(heads, spr, lists, lang, col, scroll, cursor, playing, with_arrows=True):
    """L'écran, comme le jeu le montre."""
    im = Image.new('RGB', (W, H))

    def cell(tx, ty, t, pal):
        for j, c in enumerate(t):
            im.putpixel((tx * 8 + j % 8, ty * 8 + j // 8), PALETTES[pal][c])
    tiles, cells = heads[lang]
    for i, t in enumerate(cells):
        cell(i % 20, i // 20, tiles[t - FIRST] if t else FIXED[0], 0 if (i % 20 >= 10) == col else 4)
    sprites = []
    for c in (0, 1):
        for r in range(ROWS):
            n = scroll[c] + r
            pal = 2 if (c, n) == (col, cursor[c]) else 3 if n == playing[c] else 1
            x, y = 10 * c, 2 + 2 * r
            k = STOP_TILE if n == playing[c] else PLAY_TILE
            for ty in (0, 1):
                cell(x, y + ty, FIXED[k - BLANK + ty], pal)
                cell(x + 1, y + ty, FIXED[0], pal)
                cell(x + 2, y + ty, FIXED[0], pal)
            name = draw(wrap(SOUNDS[c][n][1][lang]))
            if not c:                                 # (le trait entre les colonnes)
                for line in name:
                    line[-1] = 1
            for i, t in enumerate(tiles_of(name, 8 * CELLS)):
                cell(x + 3 + i % CELLS, y + i // CELLS, t, pal)
            for half, p, t in SPRITES[SOUNDS[c][n][2]]:
                for i, v in enumerate(t):
                    if v:
                        im.putpixel((8 * x + PICTURE_X + 8 * half + i % 8, 8 * y + i // 8), F.SPR[F.SPR_PALETTES[p][v - 1]])
        sprites += [('haut', 80 * c, 0)] * (scroll[c] > 0) + [('bas', 80 * c, 0)] * (scroll[c] < COUNTS[c] - ROWS)
    for name, dx, dy in sprites * with_arrows:
        for y, x, t, a in lists[name]:
            for i, c in enumerate(spr.tiles[t // 2]):
                X, Y = x + i % 8 + dx, y + (15 - i // 8 if a & 0x40 else i // 8) + dy
                if c and 0 <= X < W and 0 <= Y < H:
                    im.putpixel((X, Y), F.SPR[F.SPR_PALETTES[a & 7][c - 1]])
    return im


if __name__ == '__main__':
    main()
