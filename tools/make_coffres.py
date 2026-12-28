"""Un seul coffre dans tout le jeu : celui de Link's Awakening DX.

Ages en a deux dessins, un dehors et un dans les donjons ; nos décors, repris des siens, avaient donc
l'un ou l'autre. Un coffre, c'est la brique $f1 (fermé) et $f0 (ouvert) : le haut et le bas gauches,
et leur miroir à droite. Ces trois tuiles ne servent qu'aux coffres : on les redessine dans l'image
de chaque décor (art/coffre.txt), sans toucher aux briques. Une tuile qui n'est ni un coffre d'Ages
ni déjà le nôtre est laissée comme elle est (l'arène du Mamono y met ses chiffres, d'autres décors
n'ont pas de coffre).

Attention : dans les donjons et les maisons « du passé », le jeu recolle un autre coffre par-dessus
celui du décor en entrant dans la salle (gfx_past_chest.png, checkLoadPastSignAndChestGfx dans
roomGfxChanges.s) : c'est de là que venait le mélange. Il est redessiné aussi.

Couleurs : la palette 0 des décors a les quatre de DX, dans un autre ordre (0 bordeaux, 1 rouge,
2 crème, 3 noir).

Usage : python tools/make_coffres.py   (avant tools/make_songe.py, qui copie des décors)
"""
import glob
import os
import re

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISASM = os.path.join(ROOT, 'oracles-disasm')
ART = os.path.join(ROOT, 'art', 'coffre.txt')
PAST = os.path.join(DISASM, 'gfx', 'ages', 'gfx_past_chest.png')
CLOSED, OPENED = 0xf1, 0xf0
LEVEL = {'o': 255, '+': 170, '.': 85, '#': 0}      # les gris des images : couleurs 0, 1, 2, 3
# Les coffres d'Ages (donjon, dehors, et le décor $27), dans le même code que art/coffre.txt
AGES = {
    'ferme': ('######## #....... #..++++. #..++++. #..++++. #..++++. #..++++. #.......',
              '######## #o+++++# #.+++++# #+###### #.+++++# #.+++++# #......+ #++++++#'),
    'ouvert': ('######## #....... #.#ooooo #.#ooooo #.#ooooo #.#ooooo #.###### #.......',
               '######## #....... #.#ooooo #.#ooooo #.#ooooo #.#ooooo #.###### #.######'),
    'bas': ('######## #oo#o#+# #++#+#+# #++#+#.# #++###.. #++++### #+++++++ ########',
            '######## #o#oo#+# #+#++#o# #+#++#oo #+#++### #+#++++# #o#o+++# ########',
            '#....... ######## #++#+#+# #++#+#.# #++#+#.. #++##### #+++++++ ########'),
}


def read_art():
    parts = {}
    for line in open(ART, encoding='utf-8'):
        line = line.rstrip('\n')
        if line in AGES:
            parts[line] = rows = []
        elif re.fullmatch(r'[.+o#]{8}', line):
            rows.append(line)
    assert all(len(parts.get(k, [])) == 8 for k in AGES), 'art/coffre.txt : trois morceaux de 8 lignes'
    return parts


def redraw(path, places, art, known):
    """Redessiner les tuiles d'une image ; places : (morceau, colonne, rangée), en tuiles."""
    im = Image.open(path)
    grey = im.convert('L')
    value = {}                                 # gris -> valeur du pixel dans l'image d'origine
    for v, g in zip(im.getdata(), grey.getdata()):
        value.setdefault(g, v)
    code = {v: k for k, v in LEVEL.items()}
    touched = False
    for part, col, row in places:
        now = [''.join(code[grey.getpixel((col * 8 + x, row * 8 + y))] for x in range(8)) for y in range(8)]
        if now not in known[part] or now == art[part]:
            continue
        for y in range(8):
            for x in range(8):
                im.putpixel((col * 8 + x, row * 8 + y), value[LEVEL[art[part][y][x]]])
        touched = True
    if touched:
        im.save(path)
    return touched


def main():
    art = read_art()
    known = {k: [v.split() for v in vs] + [art[k]] for k, vs in AGES.items()}
    done = []
    paths = sorted(glob.glob(os.path.join(DISASM, 'gfx', 'ages', 'gfx_tileset??.png')))
    for path in paths:
        maps = open(os.path.join(DISASM, 'tileset_layouts_expanded', 'ages',
                                 'tilesetMappings%s.bin' % path[-6:-4]), 'rb').read()
        # (adressage signé : voir tools/render_room.py)
        done.append(redraw(path, [(part, n % 16, n // 16) for part, n in (
            ('ferme', maps[CLOSED * 8] ^ 0x80), ('ouvert', maps[OPENED * 8] ^ 0x80),
            ('bas', maps[CLOSED * 8 + 2] ^ 0x80))], art, known))
    past = redraw(PAST, [('ferme', 0, 0), ('ouvert', 1, 0), ('bas', 2, 0)], art, known)
    print('coffres de DX : %d décors redessinés sur %d%s' % (sum(done), len(done), ', et celui du passé' * past))


if __name__ == '__main__':
    main()
