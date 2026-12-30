"""Les cinq langues du jeu, toutes dans la même ROM, et la police qui a leurs lettres.

L'ordre de CODES est la valeur de wActiveLanguage (code/ages/balladeLangue.s) : 0 l'anglais, 1 le français, 2 le
portugais du Brésil, 3 l'allemand, 4 l'espagnol. L'ordre des drapeaux aussi.

L'anglais et le français sont dans story/textes.en.yaml, story/textes.yaml et dans les outils ; les autres langues,
chacune dans son dossier : story/langues/<langue>/textes.txt (les dialogues), mots.yaml (les noms), menus.yaml (les
menus dessinés) et generique*.txt.

La police du jeu (gfx_font.png) a les accents du français ; les lettres des autres langues (Á, ã, ß, ¿...) sont dans des
cases libres (NEW), dessinées ici à partir de celles d'Ages : la même police sert aux cinq langues.

Usage : python tools/langue.py   (lancé par build.sh : la police avec toutes ses lettres)
"""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISASM = os.path.join(ROOT, 'oracles-disasm')
sys.path.insert(0, os.path.join(DISASM, 'tools', 'build'))
import tightText as T  # noqa: E402

CODES = ['en', 'fr', 'pt', 'de', 'es']      # wActiveLanguage = 0 à 4
OTHERS = CODES[2:]                          # celles qui sont dans story/langues
NAMES = {'en': 'English', 'fr': 'Français', 'pt': 'Português', 'de': 'Deutsch', 'es': 'Español'}
SUFFIX = {c: c.capitalize() for c in CODES}         # dans les noms du code : musicNamesFr, musicNamesPt...
BASE = set('ÀÂÄÆÇÈÉÊËÎÏÑÖŒÙÛÜàâäæçèéêëîïñöœùûü')       # la police d'Ages (version US)
NEW = 'ÁÃÍÓÔÕÚ¿¡ßáãíóôõú'                    # nos lettres (leurs cases : tightText.py, ACCENTS)
SHARP_S = ['........', '..xxx...', '.x...x..', '.x...x..', '.x..x...', '.x...x..', '.x...x..', '.x...x..', '.x.xx...']


def letters():
    """Les lettres accentuées qu'on peut écrire."""
    return BASE | set(NEW)


def check(text, where=''):
    """Le texte, si toutes ses lettres sont dans la police."""
    for c in text:
        assert ord(c) < 127 or c in letters(), 'lettre absente de la police : %r dans %r %s' % (c, text, where)
    return text


def chosen(lang='en'):
    """La mémoire d'une cartouche neuve où la langue est déjà choisie, pour PyBoy (ram_file=) : l'écran des drapeaux
    (oracles-disasm/code/ages/balladeLangue.s) ne s'affiche pas."""
    sram = bytearray(0x2000)
    sram[0x1ff0], sram[0x1ff3] = CODES.index(lang), CODES.index(lang) + 0x4c
    return io.BytesIO(bytes(sram))


def folder(lang):
    return os.path.join(ROOT, 'story', 'langues', lang)


def read_yaml(name, lang):
    import yaml
    return yaml.safe_load(open(os.path.join(folder(lang), name), encoding='utf-8'))


def words(lang):
    """mots.yaml et menus.yaml d'une langue ; rien en anglais et en français : ces mots sont dans les outils."""
    out = {}
    if lang in OTHERS:
        for name in ('mots.yaml', 'menus.yaml'):
            if os.path.exists(os.path.join(folder(lang), name)):
                out.update(read_yaml(name, lang))
    return out


def each(key, english, french):
    """{langue: ses mots}, dans l'ordre des langues ; english, french : les mots qui sont dans l'outil."""
    out = {'en': english, 'fr': french}
    for lang in OTHERS:
        out[lang] = words(lang)[key]
    return out


def base_font():
    """La police telle qu'enregistrée (les lettres d'Ages n'y changent jamais)."""
    import io
    import subprocess
    from PIL import Image
    return Image.open(io.BytesIO(subprocess.run(['git', 'show', 'HEAD:gfx/common/gfx_font.png'], cwd=DISASM,
                                                capture_output=True, check=True).stdout))


def draw_font(get, put):
    """Dessine les lettres de NEW. get(code) -> 16 lignes de 8 points (0 ou 1) ; put(code, lignes)."""
    code = lambda c: T.ACCENTS.get(c, ord(c))
    old = {c: get(code(c)) for c in 'ÀÉÊÑÖàéêñö' + 'AEINOUaeinou?!îÎ'}

    def mark(accented, letter):
        """L'accent seul : les lignes au-dessus de la lettre."""
        a, b = old[accented], old[letter]
        top = min(y for y in range(16) if any(b[y]))
        return [a[y] if y < top else [0] * 8 for y in range(16)]

    def centre(rows):
        on = [x for r in rows for x in range(8) if r[x]]
        return (min(on) + max(on)) / 2

    def compose(base, accent):
        shift = round(centre(base) - centre(accent) + 0.01)
        out = [list(r) for r in base]
        for y in range(16):
            for x in range(8):
                if accent[y][x] and 0 <= x + shift < 8:
                    out[y][x + shift] = 1
        return out

    small = {'´': mark('é', 'e'), '^': mark('ê', 'e'), '~': mark('ñ', 'n')}
    # Les capitales accentuées sont plus basses : la lettre est celle de sa version accentuée, sans l'accent
    def body(accented):
        rows = old[accented]
        first = min(y for y in range(16) if any(rows[y]))
        gap = next(y for y in range(first, 16) if not any(rows[y]))
        return [r if y > gap else [0] * 8 for y, r in enumerate(rows)], [r if y < gap else [0] * 8 for y, r in enumerate(rows)]
    capital = {}
    for c, a in (('E', 'É'), ('A', 'À'), ('O', 'Ö'), ('N', 'Ñ'), ('Ê', 'Ê')):
        capital[c] = body(a)
    caps = {'´': capital['E'][1], '^': capital['Ê'][1], '~': capital['N'][1]}
    ibody, _ = body('Î')
    dotless = [r if y >= min(k for k in range(16) if any(old['n'][k])) else [0] * 8 for y, r in enumerate(old['î'])]
    kinds = {'Á': ('A', '´'), 'Ã': ('A', '~'), 'Í': ('I', '´'), 'Ó': ('O', '´'), 'Ô': ('O', '^'), 'Õ': ('O', '~'), 'Ú': ('U', '´')}
    low = {'á': ('a', '´'), 'ã': ('a', '~'), 'í': ('i', '´'), 'ó': ('o', '´'), 'ô': ('o', '^'), 'õ': ('o', '~'), 'ú': ('u', '´')}
    get_u = get(code('Ù'))
    first = min(y for y in range(16) if any(get_u[y]))
    gap = next(y for y in range(first, 16) if not any(get_u[y]))
    capital['U'] = ([r if y > gap else [0] * 8 for y, r in enumerate(get_u)], None)
    capital['I'] = (ibody, None)
    out = {}
    for c in NEW:
        if c in kinds:
            base, accent = kinds[c]
            out[c] = compose(capital[base][0], caps[accent])
        elif c in low:
            base, accent = low[c]
            out[c] = compose(dotless if base == 'i' else old[base], small[accent])
        elif c in '¿¡':
            # Le signe tourné d'un demi-tour, posé un peu plus bas
            rows = old['?' if c == '¿' else '!']
            used = [y for y in range(16) if any(rows[y])]
            turned = [list(reversed(rows[y])) for y in reversed(used)]
            top = used[0] + 2
            out[c] = [turned[y - top] if top <= y < top + len(turned) else [0] * 8 for y in range(16)]
        elif c == 'ß':
            base = max(y for y in range(16) if any(old['n'][y]))
            out[c] = [[0] * 8 for _ in range(16)]
            for i, r in enumerate(SHARP_S):
                out[c][base - len(SHARP_S) + 1 + i] = [int(k == 'x') for k in r]
    for c, rows in out.items():
        put(code(c), rows)


def font_image(im):
    """La police (gfx_font.png d'Ages, 16 lettres de 8 x 16 par rangée) avec les lettres de toutes les langues."""
    grey = im.convert('L')
    ink = next(im.getpixel((x, y)) for y in range(80, 96) for x in range(im.width) if grey.getpixel((x, y)) >= 128)
    paper = next(im.getpixel((x, y)) for y in range(80, 96) for x in range(im.width) if grey.getpixel((x, y)) < 128)

    def get(c):
        x0, y0 = c % 16 * 8, c // 16 * 16
        return [[int(grey.getpixel((x0 + x, y0 + y)) >= 128) for x in range(8)] for y in range(16)]

    def put(c, rows):
        x0, y0 = c % 16 * 8, c // 16 * 16
        for y in range(16):
            for x in range(8):
                im.putpixel((x0 + x, y0 + y), ink if rows[y][x] else paper)
    draw_font(get, put)
    return im


def main():
    """La police du jeu, avec toutes ses lettres (le fichier n'est réécrit que s'il change)."""
    path = os.path.join(DISASM, 'gfx', 'common', 'gfx_font.png')
    from PIL import Image
    im = font_image(base_font())
    if list(Image.open(path).getdata()) != list(im.getdata()):
        im.save(path)
    print('langues :', ', '.join(NAMES.values()))


if __name__ == '__main__':
    main()
