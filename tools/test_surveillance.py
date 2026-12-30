"""Le surveillant voit-il ce qui cloche ? On abîme le jeu exprès, une chose à la fois (tools/surveillance.py).

Usage : python tools/test_surveillance.py DOSSIER PARTIE.state   (une partie où Marine suit Link)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from debug_menu import Game  # noqa: E402
from surveillance import Surveillance  # noqa: E402

out, state = sys.argv[1], sys.argv[2]
errors = 0


def case(name, harm, frames=900, room=(1, 0x5c, 0x67)):
    global errors
    g = Game()
    with open(state, 'rb') as f:
        g.pb.load_state(f)
    g.warp(*room)
    g.settled()
    veille = Surveillance(g, out, name)
    for _ in range(frames // 4):
        harm(g, veille)
        g.w(4)
    seen = {l.split()[0] for l in veille.lines}
    ok = seen == ({name} if name != 'RIEN' else set())
    errors += not ok
    print('%s %s : %s' % ('ok  ' if ok else 'RATÉ', name, ' '.join(sorted(seen)) or 'rien'))


def put(y, x):
    def harm(g, v):
        for o in v.marine():
            g.m[o + 0x4b], g.m[o + 0x4d], g.m[o + 0x4f] = y, x, 0
    return harm


def disabled(g, v):
    g.m[v.at['wDisabledObjects']] = 0x01


def vanish(g, v):
    for o in v.marine():
        g.m[o + 0x40] = 0


def twice(g, v):
    here = v.marine()
    if len(here) == 1:
        to = next(o for o in range(0xdf00, 0xd200, -0x100) if not g.m[o + 0x40])
        for i in range(0x40):
            g.m[to + 0x40 + i] = g.m[here[0] + 0x40 + i]


def stuck(g, v):
    if g.link()[0] > 0x62:
        g.pb.button_press('up')
    else:
        g.pb.button_press('up')


case('RIEN', lambda g, v: None)
case('FIGÉ', disabled)
case('DISPARUE', vanish)
case('DOUBLE', twice)
case('MUR', put(0x34, 0x18))
print('Tout est bon' if not errors else '%d problème(s)' % errors)
sys.exit(bool(errors))
