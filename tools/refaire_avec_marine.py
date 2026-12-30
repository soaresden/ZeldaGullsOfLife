"""Un donjon refait « de zéro », après la fin, avec Marine : le test du donjon (tools/test_*.py), joué du début à la fin
avec elle, et le surveillant (tools/surveillance.py) sans arrêt.

Usage : python tools/refaire_avec_marine.py DOSSIER PARTIE.state NUMERO TEST [--seul]
        (PARTIE.state : une partie finie où Marine suit Link : 01_viens.state de tools/avec_marine.py ;
        1 temple, 2 coffre, 3 recif, 4 forge, 5 cathedrale, 6 spirale, 7 palais)
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import debug_menu  # noqa: E402
from surveillance import Surveillance  # noqa: E402

FOLLOW, QUESTION = 0xc4bf, 0x5a17
DOORS = {1: (4, 0x24), 2: (4, 0x39), 3: (5, 0x44), 4: (4, 0xbb), 5: (5, 0xaa), 6: (4, 0x3c), 7: (4, 0x55), 11: (4, 0xd0)}
ALONE = '--seul' in sys.argv              # (pour comparer : la même chose sans elle)
out, state, number, test = [a for a in sys.argv[1:] if a != '--seul']
number = int(number)
os.makedirs(out, exist_ok=True)


def fresh():
    """À la porte du donjon : « De zéro »."""
    g = debug_menu.Game()
    m = g.m
    with open(state, 'rb') as f:
        g.pb.load_state(f)
    g.w(4)
    if ALONE:
        m[FOLLOW] = 0
    group, room = DOORS[number]
    g.text = 0
    for i, v in enumerate((0x80 | group, room, 0x00, 0x87, 0x03)):
        m[0xcc47 + i] = v
    g.w(30)
    g.settled()
    if not (g.wait_text(200) and g.text == QUESTION):
        print('RATÉ donjon %d : pas de question (%04x)' % (number, g.text))
    g.choose(1)
    g.wait_until(lambda: not m[debug_menu.TEXT_ACTIVE] and g.text == 0x5a51, 200)
    g.text_through()
    g.w(20)
    path = os.path.join(out, 'refaire_%d.state' % number)
    with open(path, 'wb') as f:
        g.pb.save_state(f)
    print('le donjon %d de zéro : %s, Marine %d' % (number, g.describe(), m[FOLLOW]), flush=True)
    return path


os.environ['ETAT'] = fresh()
watch = []


class Watched(debug_menu.Game):
    def level(self, *a, **k):
        super().level(*a, **k)
        self.m[debug_menu.BOMBS] = 0x30       # (la partie finie n'en a plus beaucoup ; les énigmes en demandent)
        watch.append(Surveillance(self, os.path.join(out, 'veille'), 'donjon%d' % number))


debug_menu.Game = Watched
sys.argv = ['test_%s.py' % test, os.path.join(out, test)]
os.makedirs(sys.argv[1], exist_ok=True)
code = 0
try:
    runpy.run_path(os.path.join(HERE, 'test_%s.py' % test), run_name='__main__')
except SystemExit as e:
    code = e.code or 0
for v in watch:
    print('VEILLE : %d image(s) avec Marine, %d anomalie(s) ; textes : %s' % (v.seen, len(v.lines), ' '.join('%04x' % t for t in sorted(v.texts))))
    v.sheets(os.path.join(out, 'textes_%d' % number))
sys.exit(code)
