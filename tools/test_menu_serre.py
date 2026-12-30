"""Test du texte qui défile en bas du menu Start (code/textbox.s, inventoryTextCode ; lettres serrées).

Chaque objet et chaque anneau, dans une langue : le nom au milieu, puis le texte qui défile, dessiné lettre par lettre
comme prévu (tools/build/tightText.py), et le nom qui revient au milieu.

Usage : python tools/test_menu_serre.py DOSSIER_CAPTURES [en|fr|pt|de|es]   (ROM=chemin)
"""
import os
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
DISASM = os.path.join(os.path.dirname(HERE), 'oracles-disasm')
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(DISASM, 'tools', 'build'))
import tightText
from debug_menu import Game, sheet

OUT = sys.argv[1]
LANG = sys.argv[2] if len(sys.argv) > 2 else 'fr'
os.makedirs(OUT, exist_ok=True)
build = next(d for d in ('build_ages_h', 'build_ages') if os.path.exists(os.path.join(DISASM, d, 'tightFont.bin')))
FONT, WIDTHS = (open(os.path.join(DISASM, build, n), 'rb').read() for n in ('tightFont.bin', 'tightWidths.bin'))
BUFFER, STATE, INDICES = (Game.symbol(n) for n in ('w7TextGfxBuffer', 'w7TextDisplayState', 'w4SubscreenTextIndices'))
ACTIVE = Game.symbol('wInventory')[1] + 8     # wInventory.activeText
errors, shots = [], []

doc = yaml.load(open(os.path.join(DISASM, 'text', 'ages', 'text%s.yaml' % ('' if LANG == 'en' else '_' + LANG)), encoding='utf-8'),
                Loader=getattr(yaml, 'CSafeLoader', yaml.SafeLoader))
TEXTS = {g['group'] << 8 | e['index']: e['text'] for g in doc['groups'] for e in g['data'] if isinstance(e['index'], int)}


def codes(text):
    out = []
    for t in tightText.tokens(text):
        out += [0x20] if t == '\n' else tightText.chars(t)
    return out


def draw(strip, pen, line):
    """Les colonnes de pixels de ces caractères (16 bits chacune), à partir de pen"""
    for c in line:
        for y, row in enumerate(FONT[c * 16:c * 16 + 16]):
            for x in range(8):
                if row >> (7 - x) & 1:
                    strip[pen + x] = strip.get(pen + x, 0) | 1 << y
        pen += WIDTHS[c]
    return pen


def shown():
    """Le texte à l'écran : 128 colonnes de pixels"""
    data = g.pb.memory[BUFFER[0], BUFFER[1]:BUFFER[1] + 0x200]
    out = []
    for tile in range(16):
        rows = [~(data[tile * 32 + y * 2] & data[tile * 32 + y * 2 + 1]) & 0xff for y in range(16)]
        out += [sum((rows[y] >> (7 - x) & 1) << y for y in range(16)) for x in range(8)]
    return out


def state():
    return g.pb.memory[STATE[0], STATE[1]]


def ask(value):
    for i in range(0x20):
        g.pb.memory[INDICES[0], INDICES[1] + i] = value
    g.pb.memory[ACTIVE] = 0
    g.pb.tick(3, False)


def one(value, text):
    """'' : ce texte s'affiche comme prévu"""
    name, _, rest = text.partition('\n')
    name = codes(name)
    width = sum(WIDTHS[c] for c in name)
    if width > 128:
        return 'nom trop long (%d pixels)' % width
    ask(value)
    start = (128 - width) // 2
    strip = {}
    draw(strip, start, name)
    end = draw(strip, 128, codes(rest)) if rest else 128
    got = dict(enumerate(shown()))
    if [got[x] for x in range(128)] != [strip.get(x, 0) for x in range(128)]:
        return 'le nom'
    if not rest:
        g.pb.tick(200, False)
        return '' if [got[x] for x in range(128)] == shown() else 'pas de texte, mais ça bouge'
    last, offset = shown(), 0
    for _ in range(600):
        g.pb.tick(4, False)
        now = shown()
        if now != last:
            offset += 8
            got.update((offset + x, v) for x, v in enumerate(now))
            last = now
        if state() == 3:
            break
    else:
        return 'le texte ne finit pas'
    if offset + 128 < end - 8:
        return 'le texte est coupé (%d sur %d)' % (offset + 128, end)
    bad = [x for x in range(128, end) if got.get(x, 0) != strip.get(x, 0)]
    if bad:
        return 'le texte, au pixel %d sur %d' % (bad[0], end)
    for _ in range(400):
        g.pb.tick(4, False)
        if state() == 1:
            break
    else:
        return 'le nom ne revient pas'
    now = shown()
    for shift in range(-4, 5):
        if now == [strip.get(x - shift, 0) if 0 <= x - shift < 128 else 0 for x in range(128)]:
            return ''
    return 'le nom, revenu, n\'est pas au milieu'


g = Game(lang=LANG)
g.level(4, 'Ville', lang=LANG)
for _ in range(6):
    g.text_through()
    g.w(20)
g.press('start', 90)
g.press('select', 90)       # (la 2e page prend ses textes dans w4SubscreenTextIndices)
todo = [(i, TEXTS[0x900 | i]) for i in range(1, 0x80) if TEXTS.get(0x900 | i)]
todo += [(0xc0 | r, TEXTS[0x3040 + r] + '\n' + TEXTS[0x3080 + r]) for r in range(0x40) if TEXTS.get(0x3040 + r) and TEXTS.get(0x3080 + r)]
good = 0
for n, (value, text) in enumerate(todo):
    wrong = one(value, text)
    if wrong:
        errors.append(value)
        print('RATÉ %02x %s : %s' % (value, text.replace('\n', ' / ')[:60], wrong), flush=True)
        g.w(1)
        g.shot(os.path.join(OUT, 'rate_%02x.png' % value))
    else:
        good += 1
    if n % 12 == 5 or value in (0x44, 0x43):
        ask(value)
        for wait in (20, 130):
            g.w(wait)
            path = os.path.join(OUT, '%02x_%d.png' % (value, wait))
            g.shot(path)
            shots.append((path, text.split('\n')[0][:24]))
print('ok   %s : %d textes sur %d' % (LANG, good, len(todo)))
g.w(60)
ok = state() in (1, 2, 3, 4, 5)
g.press('start', 90)
print(('ok   ' if ok and not g.m[0xcbcb] else 'RATÉ ') + 'le menu se ferme')
sheet(shots, os.path.join(OUT, 'planche.png'), 6)
print('\nTout est bon.' if not errors else '\n%d problème(s)' % len(errors))
g.stop()
sys.exit(bool(errors))
