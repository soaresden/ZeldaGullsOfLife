"""Le combat contre l'Insomnis (5:cc) joué par quelqu'un qui ne connaît pas le jeu.

Le robot de tools/test_rythme.py lit dans la mémoire du jeu l'instant de chaque note. Ici, le joueur ne regarde QUE L'IMAGE : il frappe quand une note rouge touche la bleue.
La mémoire ne sert qu'à compter les points (sauf pour « connait », qui sait la chanson par cœur).

Seuls ceux qui ratent sont aidés.
- connait : il joue juste dès le début, il ne voit jamais l'aide ;
- epee_a, epee_b : perdu au premier tour ; Marine (« Non non non ! »), elle chante la phrase, les notes
  se voient, et il gagne en ne regardant que l'écran, l'épée sur A ou sur B (elle ne bouge pas) ;
- perdu : il joue juste deux niveaux, puis s'arrête ; la leçon, puis le morceau de son niveau revient ;
- maladroit : il frappe en retard et en rate une sur trois, il y arrive aussi ;
- rien : il ne fait rien, Marine réagit, rechante, et le combat attend ; tape : sans arrêt, ça ne marche pas.

Usage : python tools/test_regard.py DOSSIER_CAPTURES [SCÉNARIO]   (ROM=chemin pour une autre ROM)
Sans scénario : tous, chacun dans son processus, en même temps.
"""
import os
import random
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
SCENARIOS = ('connait', 'perdu', 'epee_a', 'epee_b', 'maladroit', 'rien', 'tape')

if len(sys.argv) < 3:
    runs = [(n, subprocess.Popen([sys.executable, os.path.abspath(__file__), OUT, n], stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, encoding='utf-8', errors='replace'))
            for n in SCENARIOS]
    bad = 0
    for n, p in runs:
        text = p.communicate()[0]
        print('--- ' + n)
        print('\n'.join(line for line in text.split('\n') if line and 'Warning' not in line), flush=True)
        bad += p.returncode != 0
    print('\nTout est bon.' if not bad else '\n%d scénario(s) raté(s)' % bad)
    sys.exit(1 if bad else 0)

from debug_menu import TEXT_ACTIVE, Game  # noqa: E402

name = sys.argv[2]
STAGE, INVENTORY, CC_FLAGS = 0xcdec, 0xc688, 0xca00 + 0xcc
SWORD, SABLIER = 0x05, 0x14
errors = []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
    return ok


g = Game()
m = g.m


def boss():
    """L'objet du combat (sous-type 0)."""
    for p in range(0xd000, 0xe000, 0x100):
        if m[p + 0x40] and m[p + 0x41] == 0xea and m[p + 0x42] == 0:
            return p


def lane():
    """Ce qu'on voit en haut de la salle : les colonnes bleues ou dorées, et les rouges."""
    im = g.pb.screen.image.convert('RGB')
    top = 26 if bar_on_top else 10
    px, blue, red = im.load(), set(), set()
    for x in range(160):
        for y in range(top, top + 22):
            r, v, b = px[x, y]
            if b > 180 and r < 110:
                blue.add(x)
            elif r > 180 and v < 80 and b < 110:
                red.add(x)
    return blue, red


def groups(xs):
    """Les notes : des colonnes voisines."""
    out = []
    for x in sorted(xs):
        if out and x - out[-1][-1] <= 1:
            out[-1].append(x)
        else:
            out.append([x])
    return [sum(c) / len(c) for c in out]


lang = 'en' if name in ('epee_b', 'rien') else 'fr'
g.level(8, 'Boss', lang)
g.warp(5, 0xc4, 0x67)
g.w(60)
g.text_through()
view = g.pb.screen.image.convert('RGB')       # la barre d'état (crème) : en haut ou en bas
bar_on_top = sum(view.getpixel((x, y))[0] > 220 for x in range(160) for y in range(16)) > 1000
hands = [SWORD, SABLIER] if name == 'epee_b' else [SABLIER, SWORD]
rest = [m[INVENTORY + i] for i in range(18)]
rest = [i for i in rest if i not in hands and i]
for i, v in enumerate((hands + rest + [0] * 18)[:18]):
    m[INVENTORY + i] = v
m[CC_FLAGS] = m[CC_FLAGS] & 0x7f
m[STAGE] = 0
g.warp(5, 0xcc, 0x97)
g.w(20)

# --- « Allez, donne-moi le La ! », puis le tic-tac, comme avant (sans appuyer)
for _ in range(600):
    if boss() and m[boss() + 0x77]:
        break
    g.w(1)
check(boss() and m[boss() + 0x77] == 1, '« donne-moi le La ! », puis le morceau commence tout seul')
check([m[INVENTORY], m[INVENTORY + 1]] == hands, "l'épée et l'objet n'ont pas changé de place")

# --- Le joueur
rnd = random.Random(48)
button = 'b' if name == 'epee_b' else 'a'
state = dict(target=None, seen=0, wait=0, pressed=0, levels=[0], fails=0, demos=0, last=0, demo=0, frame=0, text=0, early=False, note=None, music=[])
with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'oracles-disasm', 'data', 'ages',
                       'balladeRhythmNotes.s'), encoding='utf-8') as f:
    NOTES = [int(a, 16) for a in re.findall(r'\.dw \$(\w+)\n\t\.db', f.read()) if a != 'ffff']


def look():
    """Une image : le joueur regarde, et frappe s'il le veut."""
    state['frame'] += 1
    p = boss()
    if p and m[STAGE] == 1:
        if m[p + 0x7a] not in state['levels']:
            state['levels'].append(m[p + 0x7a])
        if m[p + 0x7d] > state['last']:
            state['fails'] += m[p + 0x7d] - state['last']
        state['last'] = m[p + 0x7d]
        if m[p + 0x7c] and not state['demo']:
            state['demos'] += 1
        state['demo'] = m[p + 0x7c]
    if m[TEXT_ACTIVE]:
        # on lit, on passe avec A (les bulles courtes se ferment toutes seules)
        state['text'] += 1
        if state['fails'] == 1 and state['text'] in (60, 130, 240, 340, 440):
            g.shot(os.path.join(OUT, '%s_0_lecon%03d.png' % (name, state['text'])))
        if state['text'] % 80 == 79:
            g.pb.button('a', 3)
        return
    state['text'] = 0
    if m[0xcc35] != (state['music'] or [0])[-1]:
        state['music'].append(m[0xcc35])
    knows = name == 'connait' or name == 'perdu' and m[p + 0x7a] < 2
    if knows and p and m[STAGE] == 1 and not state['fails']:
        # il sait la chanson par cœur : l'instant de chaque note, lu dans la mémoire
        note, base = m[p + 0x70], m[p + 0x71] | m[p + 0x72] << 8
        late = (m[0xcde9] | m[0xcdea] << 8) - base + (0x10000 if base & 0x8000 else 0) - NOTES[min(note, 17)]
        if 0 <= late < 8 and state['note'] != (base, note):
            state['note'] = base, note
            g.pb.button(button, 2)
    if not state['fails']:
        # (le combat commence comme avant : rien à l'écran)
        if state['frame'] % 5 == 0 and any(lane()):
            state['early'] = True
        return
    if name == 'tape':
        if state['frame'] % 9 == 0:
            g.pb.button(button, 2)
        if state['target'] is not None:
            return
    if name == 'rien' and state['target'] is not None:
        return
    blue, red = lane()
    if state['target'] is None:
        b = groups(blue)
        if len(b) != 1:
            return
        state['target'] = b[0]
    state['wait'] = max(0, state['wait'] - 1)
    x = state['target']
    late = state.pop('swing_in', None)
    if late is not None:
        if late:
            state['swing_in'] = late - 1
        else:
            g.pb.button(button, 2)
            state['pressed'] += 1
    # une note rouge arrive sur la bleue
    near = [r for r in groups(red) if x - 3 <= r <= x + (9 if name == 'maladroit' else 5)]
    if near and not state['wait']:
        state['wait'] = 11
        state['seen'] += 1
        if name == 'maladroit':
            if state['seen'] % 3:
                state['swing_in'] = rnd.randint(3, 15)
        else:
            g.pb.button(button, 2)
            state['pressed'] += 1


limit = 60 * 110 if name in ('rien', 'tape') else 60 * 330
f = 0
for f in range(limit):
    if m[STAGE] != 1:
        break
    look()
    g.w(1)
    if f in (200, 700, 1500, 1700, 2100, 2500, 3000):
        g.shot(os.path.join(OUT, '%s_1_%04d.png' % (name, f)))
print('     niveaux %s, tours ratés %d, phrases chantées %d, coups %d, %d s' % (
    state['levels'], state['fails'], state['demos'], state['pressed'], f // 60))
check(not state['early'], "aucune note à l'écran tant qu'on n'a pas raté")
if name != 'connait':
    check(state['target'] is not None, 'puis la note bleue se voit (x = %s)' % state['target'])
if name in ('rien', 'tape'):
    check(m[STAGE] == 1 and state['levels'] == [0], 'la chanson ne revient pas toute seule')
    check(state['fails'] >= 2 and state['demos'] >= 1, 'Marine réagit et chante la phrase')
    check(m[0xc6aa] > 0 and m[boss() + 0x77] == 1, 'le combat attend toujours')
else:
    check(m[STAGE] >= 2 and state['levels'] == [0, 1, 2, 3, 4], "gagné, les cinq niveaux")
    if name == 'connait':
        check(state['fails'] == 0 and state['demos'] == 0, "sans rater un seul tour : jamais d'aide")
    if name == 'perdu':
        check(state['music'][:5] == [0x47, 0x49, 0x4b, 0x47, 0x4b],
              'la leçon au niveau 3, puis sa musique revient (%s)' % ' '.join('%02x' % i for i in state['music']))
    if name not in ('connait', 'maladroit'):
        check(state['fails'] == 1 and state['demos'] == 1, "raté une fois, puis plus jamais, en ne regardant que l'écran")
    g.w(40)
    n = sum(1 for p in range(0xd000, 0xe000, 0x100) if m[p + 0x40] and m[p + 0x41] == 0xea)
    check(n == 1, 'les notes sont parties quand Marine chante')
    for _ in range(3000):
        if m[STAGE] == 3:
            break
        g.w(1)
    g.w(60)
    check(g.tile(0x50) == 0xa0 and m[CC_FLAGS] & 0x80, "l'Insomnis est battu, la porte de Ganon s'ouvre")

sys.stdout.flush()
os._exit(1 if errors else 0)
