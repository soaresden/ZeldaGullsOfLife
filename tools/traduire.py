"""Les traductions du jeu : story/langues/<langue>/textes.txt, faciles à relire et à corriger.

    === TX_5a01
    Hey! Wake up, sleepyhead!\\stop
    ...\\stop
    Don't you recognize me?

- une ligne = une phrase ou un paragraphe, aussi long qu'on veut : l'outil coupe les lignes tout seul ;
- \\stop : on attend le bouton A, puis la boîte se vide ; \\col(1)...\\col(0) : en couleur ; \\Link : le nom du
  joueur ; \\opt() : un choix (la ligne reste telle quelle, 16 lettres au plus) ; ~ devant une ligne : centrée ;
- les autres commandes (\\call, \\num1, \\pos, \\wait...) restent les mêmes que dans le texte d'origine.

Usage :
  python tools/traduire.py modele FICHIER     tous les textes, en anglais et en français, à traduire
  python tools/traduire.py verifier LANGUE    vérifie story/langues/LANGUE (es, de, pt)
"""
import os
import re
import subprocess
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import langue as L  # noqa: E402

T = L.T
STORY = os.path.join(L.ROOT, 'story')
INVENTORY = T.INVENTORY_GROUPS
LINE = 16
COMMAND = re.compile(r'\\(\w+?)(\([^)]*\))?(?![\w(])|\\(\w+)(\([^)]*\))')
# Ce qu'une traduction doit garder ; le reste (\stop, \col, \Link) est libre
KEEP = ('opt', 'call', 'jump', 'num1', 'num2', 'pos', 'item', 'heartpiece', 'cmd8', 'sfx', 'wait', 'slow', 'speed', 'n')


def load(name):
    return yaml.safe_load(open(os.path.join(STORY, name), encoding='utf-8'))


def ages():
    """Les textes d'Ages, en anglais : {nom: texte}"""
    raw = subprocess.run(['git', 'show', 'upstream/hack-base:text/ages/text.yaml'], cwd=L.DISASM,
                         capture_output=True, check=True).stdout.decode('utf-8')
    doc = yaml.load(raw, Loader=getattr(yaml, 'CSafeLoader', yaml.SafeLoader))
    out = {}
    for g in doc['groups']:
        for e in g['data']:
            for n in e['name'] if isinstance(e['name'], list) else [e['name']]:
                out[n] = e['text']
    return out


def flow(text, words):
    """Un texte du jeu -> des paragraphes (les retours à la ligne mis faute de place sont enlevés)."""
    lines = text.split('\n')
    alone = [T.fixed(*l) for l in zip(lines, [''] + lines, lines[1:] + [''])]
    out = [lines[0]]
    for i in range(1, len(lines)):
        a, b = lines[i - 1:i + 1]
        new = None
        if not alone[i - 1] and not alone[i] and not T.ends(a) and T.soft(a, b):
            new = T.join(out[-1], b, words)
        if new is None:
            out.append(b)
        else:
            out[-1] = new
    return '\n'.join('~' + l.strip() if l.startswith(' ') and '\\opt' not in l and '\\num' not in l
                     else l.strip() if '\\opt' in l else l for l in out)


def size(line):
    """Le nombre de cases d'une ligne (les lettres font 8 pixels dans l'inventaire)."""
    line = re.sub(r'\\call\([^)]*\)', 'NN', line)
    line = re.sub(r'\\(jump|cmd8)\([^)]*\)|\\(heartpiece|n)(\(\))?', '', line)
    return T.columns(line)


def fold(text):
    """Des paragraphes -> les lignes du jeu."""
    out = []
    for line in text.split('\n'):
        if line.startswith('~'):
            line = line[1:].strip()
            out.append(' ' * max(0, (LINE - size(line)) // 2) + line)
        elif '\\opt' in line:
            out.append(('  ' if size(line) + 2 <= LINE else '') + line)
        else:
            cur = None
            for word in line.split(' ') if not line.startswith(' ') else [line]:
                if cur is None:
                    cur = word
                elif size(cur) + 1 + size(word) <= LINE:
                    cur += ' ' + word
                else:
                    out.append(cur)
                    cur = word
            out.append(cur)
    return '\n'.join(out)


def read(lang):
    """textes.txt -> {nom: paragraphes}"""
    texts, name = {}, None
    for n, line in enumerate(open(os.path.join(L.folder(lang), 'textes.txt'), encoding='utf-8'), 1):
        line = line.rstrip('\r\n')
        m = re.match(r'=== (TX_\w+)$', line)
        if m:
            name = m.group(1)
            assert name not in texts, '%s : deux fois (ligne %d)' % (name, n)
            texts[name] = []
        elif line.startswith('#') and not line.startswith('#('):
            continue
        elif name:
            texts[name].append(line)
    return {k: '\n'.join(v).strip('\n') for k, v in texts.items()}


def commands(text):
    """Les commandes à garder, dans l'ordre des noms."""
    out = []
    for m in re.finditer(r'\\(%s)(?:(\([^)]*\))|(?!\w))' % '|'.join(KEEP), text):
        out.append(m.group(1) + (m.group(2) or '').replace('()', ''))
    return sorted(out)


def document(lang):
    """Le document YAML complet d'une langue : la structure du français, les textes traduits."""
    doc, texts = load('textes.yaml'), read(lang)
    for g in doc['groups']:
        for e in g['data']:
            empty = re.match('\n*', e['text']).group()       # (les lignes vides du début)
            e['text'] = empty + fold(L.encode(texts[e['name']], lang))
    return doc


def check(lang):
    bad = []
    fr, en = load('textes.yaml'), load('textes.en.yaml')
    english = {e['name']: e['text'] for g in en['groups'] for e in g['data']}
    texts = read(lang)
    group = {e['name']: g['group'] for g in fr['groups'] for e in g['data']}
    french = {e['name']: e['text'] for g in fr['groups'] for e in g['data']}
    bad += ['%s : manque' % n for n in french if n not in texts] + ['%s : inconnu' % n for n in texts if n not in french]
    font = L.font_image(L.base_font(), lang).convert('L')
    data = bytes(sum((font.getpixel((c % 16 * 8 + x, c // 16 * 16 + y)) < 128) << (7 - x) for x in range(8))
                 for c in range(256) for y in range(16))
    _, widths = T.font(data)
    pixels = lambda s: sum(widths[c] for t in T.tokens(s) for c in T.chars(t) or [])
    writable = lambda t: all(ord(c) < 127 or c in L.letters(lang) for c in t)
    words = T.corpus(fold(L.encode(t, lang)) for t in texts.values() if writable(t))
    for name in french:
        if name not in texts:
            continue
        text = texts[name]
        say = lambda what: bad.append('%s : %s' % (name, what))
        if not text and french[name]:
            say('vide')
            continue
        odd = {c for c in text if ord(c) > 126 and c not in L.letters(lang)}
        if odd:
            say('lettres absentes de la police : %s' % ' '.join(sorted(odd)))
            continue
        have = commands(text)
        want = [commands(t) for t in (french[name], english.get(name)) if t is not None]
        if have not in want:
            say('commandes %s au lieu de %s' % (have, ' ou '.join(map(str, want))))
        colors = re.findall(r'\\col\((\w+)\)', text)
        if colors and colors[-1] != '0' and not re.findall(r'\\col\((\w+)\)', french[name])[-1:] == colors[-1:]:
            say('une couleur ouverte n\'est pas refermée par \\col(0)')
        if re.search(r'\\(?!%s|col|stop|Link|up|down|left|right|abtn|bbtn|heart|triangle|circle)' % '|'.join(KEEP), text):
            say('commande inconnue : %s' % re.findall(r'\\\w*', text))
        try:
            folded = fold(L.encode(text, lang))
        except (TypeError, AssertionError) as error:
            say('illisible : %s' % error)
            continue
        for line in folded.split('\n'):
            n = size(line)
            if group[name] in INVENTORY and n > LINE:
                say('inventaire, %d lettres (16 au plus) : %s' % (n, L.decode(line, lang)))
            elif '\\opt' in line and n > LINE:
                say('choix trop long, %d lettres (16 au plus) : %s' % (n, L.decode(line, lang)))
            elif group[name] not in INVENTORY and '\\opt' not in line and pixels(line) > 128:
                say('ligne ou mot trop long, %d pixels (128 au plus) : %s' % (pixels(line), L.decode(line, lang)))
        if group[name] not in INVENTORY:
            try:
                T.wrap(folded, widths, words)
            except Exception as error:
                say(L.decode(str(error), lang))
    bad += check_words(lang, pixels)
    return bad


def check_words(lang, pixels):
    bad = []
    path = os.path.join(L.folder(lang), 'mots.yaml')
    if not os.path.exists(path):
        return ['mots.yaml : manque']
    w = L.words(lang)
    model = yaml.safe_load(open(os.path.join(STORY, 'langues', 'modele.yaml'), encoding='utf-8'))

    def compare(key, value, limit):
        for n, (mine, theirs) in enumerate(zip(value, model[key])):
            try:
                px = pixels(L.encode(mine, lang))
            except AssertionError as error:
                bad.append('mots.yaml, %s : %s' % (key, error))
                continue
            if key == 'iles' and 2 <= n <= 6:       # (les flèches ne sont qu'en haut et en bas)
                px -= 12
            if px > limit:
                bad.append('mots.yaml, %s : %d pixels (%d au plus) : %s' % (key, px, limit, mine))
        if len(value) != len(model[key]):
            bad.append('mots.yaml, %s : %d noms au lieu de %d' % (key, len(value), len(model[key])))
    for key, limit in (('iles', 100), ('musiques', 116), ('picross', 150), ('titres', 150)):
        if key in w:
            compare(key, w[key], limit)
        else:
            bad.append('mots.yaml : %s manque' % key)
    for name in ('generique.txt', 'generique2.txt'):
        path = os.path.join(L.folder(lang), name)
        if not os.path.exists(path):
            bad.append(name + ' : manque')
            continue
        mine = [l.rstrip('\r\n') for l in open(path, encoding='utf-8') if not l.startswith('#')]
        while mine and not mine[-1]:
            mine.pop()
        ref = open(os.path.join(STORY, name), encoding='utf-8').read().split('== fr ==\n')[1].split('\n== en ==')[0].rstrip('\n').split('\n')
        if len(mine) != len(ref):
            bad.append('%s : %d lignes au lieu de %d' % (name, len(mine), len(ref)))
        for n, (a, b) in enumerate(zip(mine, ref), 1):
            text = a[2:] if a.startswith('* ') else a
            if len(text) > 20:
                bad.append('%s, ligne %d : %d lettres (20 au plus) : %s' % (name, n, len(text), text))
            if any(ord(c) > 126 and c not in L.letters(lang) for c in text):
                bad.append('%s, ligne %d : lettre absente de la police : %s' % (name, n, text))
            if a.startswith('* ') != b.startswith('* '):
                bad.append('%s, ligne %d : le « * » (en or) doit être au même endroit que dans le modèle : %s' % (name, n, a))
    return bad


def model(path):
    fr, en, base = load('textes.yaml'), load('textes.en.yaml'), ages()
    english = {e['name']: e['text'] for g in en['groups'] for e in g['data']}
    words = T.corpus(e['text'] for d in (fr, en) for g in d['groups'] for e in g['data'])
    # Les commentaires (la scène, qui parle), pour comprendre le texte
    notes, pending = {}, []
    for line in open(os.path.join(STORY, 'textes.yaml'), encoding='utf-8'):
        if re.match(r' *#', line):
            pending.append(line.strip(' #\n'))
        elif re.match(r' *- name: ', line):
            notes[line.split('name: ')[1].strip()] = ' '.join(pending)
            pending = []
        elif not line.strip():
            continue
        elif not line.startswith('      '):
            continue
        else:
            pending = []
    out = []
    for g in fr['groups']:
        kind = {0x09: " (l'inventaire : 16 lettres par ligne ; la 1re ligne est le nom)", 0x30: ' (les anneaux : 16 lettres par ligne)'}
        out.append('\n######## groupe %02x%s\n' % (g['group'], kind.get(g['group'], '')))
        for e in g['data']:
            n = e['name']
            out.append('=== ' + n)
            if notes.get(n):
                out.append('# ' + notes[n])
            out.append('EN ' + flow(english.get(n, base.get(n, '')), words).replace('\n', '\n   '))
            out.append('FR ' + flow(e['text'], words).replace('\n', '\n   ') + '\n')
    open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
    print('%d textes -> %s' % (sum(len(g['data']) for g in fr['groups']), path))


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('modele', 'verifier'):
        sys.exit(__doc__)
    if sys.argv[1] == 'modele':
        model(sys.argv[2])
    else:
        problems = check(sys.argv[2])
        print('\n'.join(problems[:200]))
        print('%d problème(s)' % len(problems))
        sys.exit(1 if problems else 0)
