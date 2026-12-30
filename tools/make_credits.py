"""Le générique de fin qui défile, comme celui de Link's Awakening :
story/generique.txt -> le texte de CUTSCENE_BALLADE_GENERIQUE
(code/ages/cutscenes/generique.s). Et le second, la vraie fin (story/generique2.txt), sur le même écran ; et les
mots de l'écran de la progression.

- Les lettres : celles des dialogues, chacune avec sa largeur (oracles-disasm/tools/build/tightText.py). Le jeu les
  dessine lui-même, une ligne de 160 x 16 pixels à la fois (tightLineWrite, code/ages/balladeTightText.s) : ici, on
  calcule seulement où chaque ligne commence, pour qu'elle soit centrée, et on vérifie qu'elle tient dans l'écran.
- Une ligne : un octet, où elle commence (bit 7 : un titre, en or), ses lettres (les numéros de la police), 0. Une ligne
  vide : BLANK. La fin : END. D'abord FIRST lignes vides : le texte arrive par le bas.
- Le défilement : la dernière ligne (« Merci d'avoir joué! ») s'arrête au milieu de l'écran (son haut
  à y = 64) à l'image STOP_FRAME de la musique ; la vitesse (en 1/256 de pixel par image) en découle : autant de lignes
  dans toutes les langues. Ensuite, la dernière image (tools/make_image_fin.py), sur la dernière reprise de la Ballade (A2).

Usage : python tools/make_credits.py [APERCU.png]   (lancé par build.sh ; l'aperçu : le premier générique, le second, la
progression, dans chaque langue)
Sortie : oracles-disasm/code/ages/balladeCreditsText.s (les textes, tous dans la même banque), balladeCreditsData.s (les
constantes)
"""
import os
import re
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import langue  # noqa: E402
import make_voyage as V  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISASM = os.path.join(ROOT, 'oracles-disasm')
OUT = os.path.join(DISASM, 'code', 'ages')
# music/generique.txt : INTRO (4 mesures de 8) A (8) PONT (2 de 6) ZELDA (23 de 6) B (8) A2 (8)
# croches, à 15 images la croche
MUSIC_FRAMES = (4 * 8 + 8 * 8 + 2 * 6 + 23 * 6 + 8 * 8 + 8 * 8) * 15
A2_FRAME = MUSIC_FRAMES - 8 * 8 * 15  # la dernière reprise de la Ballade : la dernière image
PICTURE_FRAME = A2_FRAME - 60         # le fondu au noir commence, un peu avant
STOP_FRAME = PICTURE_FRAME - 150      # la dernière ligne reste 2 s et demie au milieu
W, H, LINE = 160, 144, 16
FIRST = H // LINE           # les lignes vides du début : un écran
BLANK, END = 0xfe, 0xff
LINE_SIZE = 48              # les octets d'une ligne, au plus (generique.s en copie autant à chaque fois)
# L'écran de la progression, neuf lignes : le titre, les sept sortes, le total. Où commencent les mots, et où sont les
# « / » : le nombre avant, son maximum après (écrits par le jeu), en pixels
PROGRESS = langue.each('progression', ('PROGRESS', ['Verses', 'Hearts', 'Pieces', 'Items', 'Rings', 'Chests', 'Song'], 'Total'),
                       ('PROGRESSION', ['Couplets', 'Cœurs', 'Quarts', 'Objets', 'Anneaux', 'Coffres', 'Chanson'], 'Total'))
PROGRESS_X, PROGRESS_SLASH_X = 28, 114
COLORS = [(0, 0, 0), (255, 255, 255), (255, 206, 66)]       # (l'aperçu : le fond, un nom, un titre)


def read_credits(name):
    langs, cur = {}, None
    lines = open(os.path.join(ROOT, 'story', name), encoding='utf-8').read().split('\n')
    for lang in langue.OTHERS:      # (un fichier par langue, sans « == es == »)
        lines += ['== %s ==' % lang] + open(os.path.join(langue.folder(lang), name), encoding='utf-8').read().split('\n')
    for line in lines:
        if line.startswith('#'):
            continue
        m = re.match(r'== (\w+) ==$', line)
        if m:
            cur = langs.setdefault(m.group(1), [])
            continue
        if cur is not None:
            title = line.startswith('* ')
            cur.append((line[2:] if title else line).strip() and ((line[2:] if title else line).strip(), title))
    for lines in langs.values():
        while lines and not lines[-1]:
            lines.pop()
    return langs


def text_line(text, title, widths, x=None):
    """Les octets d'une ligne ; x : où elle commence (centrée, sinon)"""
    codes = [V.T.chars(c)[0] for c in langue.check(text)]
    ink = sum(widths[c] for c in codes) - (widths[codes[-1]] < 8)       # (sans le blanc après la dernière lettre)
    if x is None:
        x = (W - ink) // 2
    assert 0 <= x and x + ink <= W, 'trop long (%d pixels) : %s' % (ink, text)
    assert len(codes) + 2 <= LINE_SIZE, 'trop de lettres : %s' % text
    return [x | 0x80 * title] + codes + [0]


def draw(lines, glyphs, widths):
    """Les lignes, telles que le jeu les dessine : des rangées de W couleurs (0 le fond, 1 un nom, 2 un titre)"""
    out = []
    for data in lines:
        rows = [[0] * W for _ in range(LINE)]
        if data[0] < BLANK:
            x = data[0] & 0x7f
            for c in data[1:-1]:
                for y in range(16):
                    for i in range(8):
                        if glyphs[c * 16 + y] >> (7 - i) & 1:
                            rows[y][x + i] = 1 + (data[0] >> 7)
                x += widths[c]
        out += rows
    return out


def texts(widths):
    """{langue : les lignes du premier générique}, {langue2 : celles du second}, {langue : la progression}"""
    rolls = [{}, {}]
    for n, out in zip(('', '2'), rolls):
        for lang, lines in read_credits('generique%s.txt' % n).items():
            out[lang + n] = [[BLANK]] * FIRST + [text_line(*entry, widths) if entry else [BLANK] for entry in lines]
        assert len({len(v) for v in out.values()}) == 1, 'generique%s.txt : autant de lignes dans toutes les langues (%s)' % (
            n, ', '.join('%s %d' % (k, len(v) - FIRST) for k, v in out.items()))
    progress = {}
    for lang, (title, labels, total) in PROGRESS.items():
        progress[lang] = [text_line(title, True, widths)] + [text_line(t, False, widths, PROGRESS_X) for t in labels]
        progress[lang] += [text_line(total, True, widths, PROGRESS_X)]
        assert len(progress[lang]) == FIRST, 'la progression : neuf lignes'
    return rolls + [progress]


def main():
    glyphs, widths = V.font()
    first, second, progress = texts(widths)
    head = ['; Généré par tools/make_credits.py depuis story/generique.txt (ne pas modifier à la main) :',
            '; le générique qui défile (code/ages/cutscenes/generique.s).',
            '.define CREDITS_PICTURE_FRAME %d ; le fondu vers la dernière image' % PICTURE_FRAME,
            '.define CREDITS_BLANK $%02x ; une ligne vide' % BLANK, '.define CREDITS_END $%02x ; la fin du texte' % END,
            '.define CREDITS_LINE_SIZE %d ; les octets d\'une ligne, au plus' % LINE_SIZE]
    report = []
    for name, out in (('générique', first), ('second', second)):
        for lang, lines in out.items():
            end = (len(lines) - 1) * LINE - (H - LINE) // 2
            step = round(end * 256 / STOP_FRAME)
            head += ['.define CREDITS_SCROLL_END_%s %d ; la dernière ligne au milieu de l\'écran (en pixels)' % (lang.upper(), end),
                     '.define CREDITS_STEP_%s $%02x ; la vitesse, en 1/256 de pixel par image' % (lang.upper(), step)]
        assert 0 < step < 160, 'trop vite pour lire : %d/256' % step
        report.append('%s : %d lignes, arrêt à %d px, vitesse %d/256' % (name, len(lines) - FIRST, end, step))
    head += ['.define PROGRESS_SLASH_X %d ; la progression : le « / », en pixels' % PROGRESS_SLASH_X]
    body = ['; Généré par tools/make_credits.py (ne pas modifier à la main) : les textes du générique et de la progression.',
            '; Une ligne : où elle commence, en pixels (bit 7 : en or), ses lettres, 0 ; $%02x : vide ; $%02x : la fin' % (BLANK, END)]
    size = 0
    for label, out in (('creditsText', first), ('creditsText', second), ('progressText', progress)):
        for lang, lines in out.items():
            body += ['', '%s%s:' % (label, lang.capitalize())]
            body += ['\t.db ' + ' '.join('$%02x' % b for b in line) for line in lines + [[END]]]
            size += sum(map(len, lines)) + 1
    assert size < 0x4000, 'les textes du générique ne tiennent plus dans une banque (%d octets)' % size
    for name, lines in (('Data', head), ('Text', body)):
        open(os.path.join(OUT, 'balladeCredits%s.s' % name), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
    print('%s ; %d octets de texte' % (' ; '.join(report), size))

    if len(sys.argv) > 1:
        strips = [draw(lines, glyphs, widths) for out in (first, second, progress) for lines in out.values()]
        im = Image.new('RGB', (len(strips) * (W + 8), max(map(len, strips))), (64, 0, 64))
        for n, rows in enumerate(strips):
            strip = Image.new('RGB', (W, len(rows)))
            strip.putdata([COLORS[c] for r in rows for c in r])
            im.paste(strip, (n * (W + 8), 0))
        im.save(sys.argv[1])


if __name__ == '__main__':
    main()
