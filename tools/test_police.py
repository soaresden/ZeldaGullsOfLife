"""Test des lettres resserrées (code/ages/balladeTightText.s) : chaque texte de story/, dans les cinq
langues, est affiché par le jeu dans une vraie boîte, et chaque ligne dessinée est comparée, pixel par
pixel, au dessin attendu, calculé à part (tools/build/tightText.py). Une ligne ne doit jamais dépasser
la boîte, et chaque texte doit se fermer.

Les textes sont partagés entre plusieurs processus (--part i/n : un seul morceau).

Usage : python tools/test_police.py DOSSIER   (ROM=chemin pour une autre ROM)
"""
import glob
import json
import os
import re
import subprocess
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISASM = os.path.join(ROOT, 'oracles-disasm')
BUILD = os.path.join(DISASM, 'build_ages_h')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(DISASM, 'tools', 'build'))
import langue
import tightText as T
from debug_menu import TEXT_ACTIVE, Game

PARTS = 8
# wActiveLanguage : (où sont les numéros des textes, les textes compilés)
LANGUAGES = {n: ('textes.en.yaml' if code == 'en' else 'textes.yaml', 'text.yaml' if code == 'en' else 'text_%s.yaml' % code)
             for n, code in enumerate(langue.CODES)}
BACK = 0x3fd0          # une adresse libre de la banque 0 : le retour de showText
INVENTORY = (0x0900, 0x3000)
LOADER = getattr(yaml, 'CSafeLoader', yaml.SafeLoader)
SPECIAL = r'\\(call|jump|num|secret|cmd8|heartpiece|Child|child|item|sym|opt)'


def load(path):
    texts = {}
    for g in yaml.load(open(path, encoding='utf-8'), Loader=LOADER)['groups']:
        for e in g['data']:
            for n in (e['name'] if isinstance(e['name'], list) else [e['name']]):
                texts[n] = e['text']
    return texts


def symbols():
    out = {}
    for line in open(os.path.join(DISASM, 'ages.sym'), encoding='utf-8', errors='replace'):
        m = re.match(r'([0-9a-f]{2}):([0-9a-f]{4}) (\S+)$', line)
        if m:
            out[m.group(3)] = int(m.group(2), 16)
    return out


def names():
    numbers = {n: int(v, 16) for n, v in re.findall(r'\.define (TX_\w+) \$(\w+)',
                                                   open(os.path.join(BUILD, 'textDefines.s')).read())}
    return [(lang, n, numbers[n]) for lang, (source, _) in LANGUAGES.items()
            for n in load(os.path.join(ROOT, 'story', source)) if n in numbers]


class Drawing(T.Pen):
    """Le dessin attendu d'une ligne : 16 rangées de 128 pixels."""

    def __init__(self, glyphs, widths, color):
        super().__init__(widths, color)
        self.glyphs, self.rows = glyphs, [0] * 16

    def put(self, c):
        super().put(c)
        x = self.pen - self.w[c]
        if c != 0x20 and c not in T.BLANK and x < 128:
            for y in range(16):
                self.rows[y] |= (self.glyphs[c * 16 + y] << 128 >> x) >> 8


def show_all(part, total):
    sym = symbols()
    glyphs, widths = T.font(open(os.path.join(BUILD, 'gfx', 'gfx_font.bin'), 'rb').read())
    wrapped = {lang: load(os.path.join(BUILD, built)) for lang, (_, built) in LANGUAGES.items()}
    g = Game()
    g.title()
    g.new_game()
    g.text_through(40)
    pb, m = g.pb, g.pb.memory
    lines, state, call = [], {'new': False}, {}

    def take():
        gfx = bytes(m[7, 0xd200:0xd400])
        lines.append(([int.from_bytes(bytes((gfx[c * 32 + y * 2] & gfx[c * 32 + y * 2 + 1]) ^ 255
                                            for c in range(16)), 'big') for y in range(16)], m[7, 0xd0f5]))

    def new_line(_):
        if pb.register_file.HL == sym['tightClearBuffer']:
            state['new'] = True

    def line_drawn(_):
        if state['new']:
            state['new'] = False
            take()

    def start(_):
        if call.get('step') == 0:
            r = pb.register_file
            call['saved'] = (r.SP, r.PC, r.A, r.F, r.B, r.C, r.D, r.E, r.HL)
            call['step'] = 1
            r.SP -= 2
            m[r.SP], m[r.SP + 1] = BACK & 255, BACK >> 8
            r.B, r.C, r.PC = call['text'] >> 8, call['text'] & 255, sym['showText']

    def back(_):
        r = pb.register_file
        r.SP, r.PC, r.A, r.F, r.B, r.C, r.D, r.E, r.HL = call['saved']
        call['step'] = 2

    # (PyBoy oublie le 9e bit de la banque : pas de crochet au-delà de la banque $ff)
    pb.hook_register(0, sym['interBankCall'], new_line, None)
    pb.hook_register(0, sym['_nextThread'], start, None)
    pb.hook_register(0, BACK, back, None)
    pb.hook_register(0x3f, sym['dmaTextGfxBuffer'], line_drawn, None)

    bad, same, special, widest = [], 0, 0, 0
    for lang, name, number in names()[part::total]:
        if number & 0xff00 in INVENTORY:
            continue
        m[sym['wActiveLanguage']], m[sym['wTextSpeed']] = lang, 4
        m[sym['wTextboxFlags']] = 0
        for k in range(4):                     # les nombres des \call($fc) à \call($ff) : « 58 »
            m[sym['wTextSubstitutions'] + k] = 0x80 + 58
        lines.clear()
        state['new'] = False
        call.update(step=0, text=number)
        frames = 0
        while (call['step'] != 2 or m[TEXT_ACTIVE]) and frames < 4000:
            pb.button('a', 2)
            pb.tick(5, False)
            frames += 5
        if frames >= 4000 or not lines:
            bad.append('%d %s : %s' % (lang, name, 'ne se ferme pas' if lines else 'ne s\'affiche pas'))
        color, jumped = T.COLORS[0][0], False
        expected = wrapped[lang][name].split('\n')
        for i, (rows, ink) in enumerate(lines):
            widest = max(widest, ink)
            if ink > 129:
                bad.append('%d %s : ligne %d trop longue (%d pixels)' % (lang, name, i, ink))
            if i >= len(expected):
                continue
            text = expected[i]
            jumped = jumped or bool(re.search(r'\\(call|jump)', text))
            if jumped or re.search(SPECIAL, text):
                special += 1
                for q in re.findall(r'\\col\(([^)]*)\)', text):
                    color = int(q, 0) if int(q, 0) >= 0x80 else T.COLORS[int(q, 0)][0]
                continue
            pen = Drawing(glyphs, widths, color)
            pen.add(text.replace('\\Link', 'A').replace('\\link', 'A').replace('\\stop', ''))
            color = pen.color
            if [r & ((1 << 128) - 1) for r in pen.rows] == rows:
                same += 1
            else:
                bad.append('%d %s : ligne %d différente : %s' % (lang, name, i, text))
    print(json.dumps({'same': same, 'special': special, 'widest': widest, 'bad': bad}))
    sys.stdout.flush()
    os._exit(0)


def main():
    if sys.argv[1] == '--part':
        return show_all(*map(int, sys.argv[2].split('/')))
    jobs = [subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--part', '%d/%d' % (i, PARTS)],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE) for i in range(PARTS)]
    same = special = widest = 0
    bad = []
    for i, job in enumerate(jobs):
        out, err = job.communicate(timeout=300)
        found = [l for l in out.decode('utf-8', 'replace').split('\n') if l.startswith('{')]
        if not found:
            bad.append('partie %d : %s' % (i, err.decode('utf-8', 'replace')[-300:]))
            continue
        r = json.loads(found[0])
        same, special, widest = same + r['same'], special + r['special'], max(widest, r['widest'])
        bad += r['bad']
    print('%s %d lignes identiques au dessin attendu, %d lignes spéciales (choix, nombres...), %d pixels au plus'
          % ('RATÉ ' if bad else 'ok   ', same, special, widest - 1))
    for b in bad:
        print('RATÉ ', b)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
