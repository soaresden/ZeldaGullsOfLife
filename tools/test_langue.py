"""La scène de la plage, au début d'une partie, dans une langue (PyBoy) : une image par page de texte.

Usage : python tools/test_langue.py DOSSIER_CAPTURES [en|fr|pt|de|es]
"""
import os
import sys

from pyboy import PyBoy

import langue

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1]
LANG = sys.argv[2] if len(sys.argv) > 2 else 'fr'
os.makedirs(OUT, exist_ok=True)
pb = PyBoy(os.environ.get('ROM') or os.path.join(ROOT, 'out', 'gulls_of_life.gbc'), window='null', sound_emulated=True, ram_file=langue.chosen(LANG))
pb.set_emulation_speed(0)
shots = [0]


def w(n):
    pb.tick(n, True)


def press(b, n=4):
    pb.button(b, 3)
    w(n)


def walk(b, n):
    pb.button_press(b)
    w(n)
    pb.button_release(b)
    w(4)


def shot():
    pb.screen.image.save(os.path.join(OUT, '%02d.png' % shots[0]))
    shots[0] += 1


def where(t):
    m = pb.memory
    print(t, 'groupe', m[0xcc2d], 'salle', hex(m[0xcc30]), 'y', hex(m[0xd00b]), 'x', hex(m[0xd00d]))


def goto(y=None, x=None, limit=400):
    """Guide Link jusqu'à une position (en pixels), un axe puis l'autre."""
    for axis, target, minus, plus in (('x', x, 'left', 'right'), ('y', y, 'up', 'down')):
        if target is None:
            continue
        addr = 0xd00d if axis == 'x' else 0xd00b
        for _ in range(limit):
            cur = pb.memory[addr]
            if abs(cur - target) <= 1:
                break
            b = minus if cur > target else plus
            pb.button_press(b)
            w(2)
            pb.button_release(b)


def warp(g, r, pos):
    for i, v in enumerate((0x80 | g, r, 0x00, pos, 0x03)):
        pb.memory[0xcc47 + i] = v
    w(220)


for c in 'w900 start w150 start w60 a w60 a w80 a w10 start w20 a w60 a w60 a'.split():
    w(int(c[1:])) if c[0] == 'w' else press(c)
print('langue', langue.CODES[pb.memory[0xc62a]])
for i in range(40):
    w(30)
    if pb.memory[0xcba0]:
        shot()
        press('a', 4)
    if pb.memory[0xcc8a] == 0 and i > 20:
        break
where('fin de la plage')
