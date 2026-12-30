"""Les en-têtes de chargement des menus dessinés, dans chaque langue (sauf l'anglais).

loadGfxHeader (code/bank0.s) charge les images d'un écran d'après une liste (data/ages/gfxHeaders.s). Pour les listes de
HEADERS, chaque langue a la sienne : la même que l'anglaise, avec ses images à elle (gfx_copy -> gfx_copy_fr, _pt, _de,
_es : tools/make_menus_fr.py, tools/make_blurbs.py). balladeLangGfxHeader la trouve d'après wActiveLanguage.

Écrit dans oracles-disasm/data/ages : balladeLangGfxHeaders.s (les listes, incluses par gfxHeaders.s) et
balladeLangGfxFr.s, balladeLangGfxPt.s... (les images ; ages.s les met dans les banques $c4 à $c7 : include/gfxDataMacros.s).

Usage : python tools/make_entetes.py   (lancé par build.sh)
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import langue  # noqa: E402

DATA = os.path.join(langue.DISASM, 'data', 'ages')
GFX = os.path.join(langue.DISASM, 'gfx_compressible')
HEADERS = ['FILE_MENU_WITH_MESSAGE_SPEED', 'FILE_MENU', 'FILE_MENU_COPY', 'FILE_MENU_ERASE', 'NAME_ENTRY', 'NEW_FILE_OPTIONS',
           'SAVE_MENU_GFX', 'GAME_OVER_GFX', 'QUIT_GFX', 'DONE', 'ERROR_TEXT', 'INVENTORY_SCREEN',
           *('DUNGEON_%s_BLURB' % n for n in '12345678B9')]


def english():
    """{nom: ses lignes « m_GfxHeader »}, la suite comprise quand une liste continue dans la suivante."""
    out, open_ones = {}, []
    for line in open(os.path.join(DATA, 'gfxHeaders.s'), encoding='utf-8'):
        line = line.split(';')[0].strip()
        start = re.match(r'm_GfxHeaderStart \$\w+, GFXH_(\w+)', line)
        if start:
            open_ones.append(start.group(1))
            out[start.group(1)] = []
        elif line.startswith('m_GfxHeaderEnd'):
            open_ones = []
        elif line.startswith('m_GfxHeader'):
            for name in open_ones:
                out[name].append(line)
    return out


def main():
    lists = english()
    translated = {f[:-7] for folder in ('common', 'ages') for f in os.listdir(os.path.join(GFX, folder)) if f.endswith('_fr.png')}
    title = '; Généré par tools/make_entetes.py (ne pas modifier à la main) : '
    out = [title + 'les menus dessinés, dans chaque langue', '',
           '; Selon wActiveLanguage, sans l\'anglais : les listes qui changent (la liste, la sienne ; $00 : la fin)', 'balladeLangGfxHeaders:',
           '\t.dw ' + ' '.join('langGfxHeaders' + langue.SUFFIX[c] for c in langue.CODES[1:])]
    used = {}
    for code in langue.CODES[1:]:
        suffix = langue.SUFFIX[code]
        out += ['', '; ' + langue.NAMES[code], 'langGfxHeaders%s:' % suffix]
        for name in HEADERS:
            out += ['\t.db GFXH_%s' % name, '\t.dw langGfxHeader%s_%s' % (suffix, name)]
        out += ['\t.db $00']
        for name in HEADERS:
            out += ['langGfxHeader%s_%s:' % (suffix, name)]
            changed = 0
            for line in lists[name]:
                image = re.match(r'm_GfxHeader (\w+)', line).group(1)
                if image in translated:
                    line = line.replace(image, image + '_' + code, 1)
                    used[image] = changed = 1
                out.append('\t' + line)
            assert changed, 'aucune image à traduire dans GFXH_' + name
            out += ['\tm_GfxHeaderEnd']
    assert set(used) == translated, 'images traduites que rien ne charge : %s' % (translated - set(used))
    files = {'balladeLangGfxHeaders.s': out}
    for code in langue.CODES[1:]:
        files['balladeLangGfx%s.s' % langue.SUFFIX[code]] = [title + 'les images des menus (%s)' % langue.NAMES[code]] + [
            '\tm_GfxDataSimple %s_%s' % (image, code) for image in sorted(used)]
    for name, lines in files.items():
        with open(os.path.join(DATA, name), 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(lines) + '\n')
    print('menus dessinés : %d listes, %d images, %d langues' % (len(HEADERS), len(used), len(langue.CODES) - 1))


if __name__ == '__main__':
    main()
