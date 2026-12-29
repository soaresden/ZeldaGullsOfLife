"""La deuxième langue du jeu, choisie à la compilation (l'anglais est toujours là, à côté).

    L2=es ./build.sh        fr (sinon), es, de, pt

Le français est dans story/textes.yaml et dans les outils ; les autres langues, chacune dans son dossier :
story/langues/<langue>/textes.txt (les dialogues), mots.yaml (les noms), menus.yaml (les menus dessinés) et
generique*.txt. Dans le code du jeu, la deuxième langue s'appelle toujours « Fr » (wActiveLanguage = 1).

La police du jeu n'a que les accents du français et la place de 34 lettres spéciales : une lettre d'une autre
langue prend la place d'une lettre qu'elle n'utilise pas. encode() remplace « á » par la lettre dont elle
prend la place ; font_image() redessine cette place.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISASM = os.path.join(ROOT, 'oracles-disasm')
sys.path.insert(0, os.path.join(DISASM, 'tools', 'build'))
import tightText as T  # noqa: E402

L2 = os.environ.get('L2', 'fr')
NAMES = {'fr': 'Français', 'es': 'Español', 'de': 'Deutsch', 'pt': 'Português'}
assert L2 in NAMES, 'langue inconnue : ' + L2
# lettre -> celle dont elle prend la place (les minuscules restent des minuscules : tightText.py en a besoin)
PLACES = {
    'fr': {},
    'es': dict(zip('ÁÍÓÚ¿¡áíóú', 'ÀÎÖÙÆŒàîöù')),
    'de': {'ß': 'ç'},
    'pt': dict(zip('ÁÃÍÓÔÕÚáãíóôõú', 'ÄÆÎÖŒÛÙäæîöœûù')),
}
BASE = set('ÀÂÄÆÇÈÉÊËÎÏÑÖŒÙÛÜàâäæçèéêëîïñöœùûü')       # la police d'Ages (version US)
SHARP_S = ['........', '..xxx...', '.x...x..', '.x...x..', '.x..x...', '.x...x..', '.x...x..', '.x...x..', '.x.xx...']


def letters(lang=None):
    """Les lettres accentuées qu'on peut écrire dans cette langue."""
    places = PLACES[lang or L2]
    return BASE - set(places.values()) | set(places)


def encode(text, lang=None):
    places = PLACES[lang or L2]
    for c in text:
        assert ord(c) < 127 or c in letters(lang), 'lettre absente de la police (%s) : %r dans %r' % (lang or L2, c, text)
    return ''.join(places.get(c, c) for c in text)


def decode(text, lang=None):
    """Le contraire, pour montrer un texte."""
    back = {v: k for k, v in PLACES[lang or L2].items()}
    return ''.join(back.get(c, c) for c in text)


def folder(lang=None):
    return os.path.join(ROOT, 'story', 'langues', lang or L2)


def read_yaml(name, lang=None):
    import yaml
    return yaml.safe_load(open(os.path.join(folder(lang), name), encoding='utf-8'))


def words(lang=None):
    """mots.yaml et menus.yaml de la langue ; rien en français : ces mots sont dans les outils."""
    if (lang or L2) == 'fr':
        return {}
    out = {}
    for name in ('mots.yaml', 'menus.yaml'):
        if os.path.exists(os.path.join(folder(lang), name)):
            out.update(read_yaml(name, lang))
    return out


def encoded(value, lang=None):
    """encode(), aussi dans une liste."""
    return encode(value, lang) if isinstance(value, str) else [encoded(v, lang) for v in value]


def word(key, french):
    """Des mots de la deuxième langue, prêts pour la police du jeu ; french : les mots français."""
    return encoded(words()[key]) if L2 != 'fr' else french


def base_font():
    """La police d'Ages, telle qu'enregistrée (le fichier du dossier peut avoir les lettres d'une autre langue)."""
    import io
    import subprocess
    from PIL import Image
    return Image.open(io.BytesIO(subprocess.run(['git', 'show', 'HEAD:gfx/common/gfx_font.png'], cwd=DISASM,
                                                capture_output=True, check=True).stdout))


def draw_font(get, put, lang=None):
    """Dessine les lettres de la langue. get(code) -> 16 lignes de 8 points (0 ou 1) ; put(code, lignes)."""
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
    for c, place in PLACES[lang or L2].items():
        if c in kinds:
            base, accent = kinds[c]
            out[place] = compose(capital[base][0], caps[accent])
        elif c in low:
            base, accent = low[c]
            out[place] = compose(dotless if base == 'i' else old[base], small[accent])
        elif c in '¿¡':
            # Le signe tourné d'un demi-tour, posé un peu plus bas
            rows = old['?' if c == '¿' else '!']
            used = [y for y in range(16) if any(rows[y])]
            turned = [list(reversed(rows[y])) for y in reversed(used)]
            top = used[0] + 2
            out[place] = [turned[y - top] if top <= y < top + len(turned) else [0] * 8 for y in range(16)]
        elif c == 'ß':
            base = max(y for y in range(16) if any(old['n'][y]))
            out[place] = [[0] * 8 for _ in range(16)]
            for i, r in enumerate(SHARP_S):
                out[place][base - len(SHARP_S) + 1 + i] = [int(k == 'x') for k in r]
    for place, rows in out.items():
        put(code(place), rows)


def font_image(im, lang=None):
    """La police (gfx_font.png d'Ages, 16 lettres de 8 x 16 par rangée) avec les lettres de la langue."""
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
    draw_font(get, put, lang)
    return im


def main():
    """La police du jeu, avec les lettres de la langue (le fichier n'est réécrit que s'il change)."""
    path = os.path.join(DISASM, 'gfx', 'common', 'gfx_font.png')
    from PIL import Image
    im = font_image(base_font())
    if list(Image.open(path).getdata()) != list(im.getdata()):
        im.save(path)
    print('langue :', NAMES[L2])


if __name__ == '__main__':
    main()
