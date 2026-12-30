"""Test de Marine qui se bat à côté de Link, après la fin (code/ages/balladeEpee.s) :

- quand Link donne un coup d'épée, elle en donne un aussi, du côté où elle regarde : l'épée de Link, le même arc, le bras
  tendu, le bruit du coup ;
- elle court vers les ennemis (squelettes, chauves-souris, octoroks) et les tue sans l'aide de Link, puis revient ;
- elle laisse tranquilles les cocottes et les pièges ; elle abandonne un ennemi qu'elle ne peut pas atteindre.

Usage : python tools/test_epee.py DOSSIER   (ROM=, SYM=)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import Game, sheet

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
sym = lambda name: Game.symbol(name)[1]
FLAGS, CHANTE, FIN = 0xc6d0, 0x6e, 0x5d
SLASH = 0x74
DOWN, UP, LEFT, RIGHT = range(4)
errors, shots = [], []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)


g = Game()
m = g.pb.memory
g.level(7, 'Donjon')
g.w(60)
for _ in range(4):
    g.text_through()
    g.w(20)
for flag in (CHANTE, FIN):
    m[FLAGS + flag // 8] |= 1 << flag % 8
m[sym('wBalladeMarineFollow')] = 1


def enter(yx):
    g.warp(4, 0x55, yx)
    g.settled()
    g.w(40)
    g.text_through()
    m[sym('wBalladeChante')] = 5               # (elle ne demande pas à chanter)
    g.w(30)


def creuse(subid):
    """L'objet d'INTERAC_BALLADE_CREUSE qui a ce numéro"""
    for b in range(0xd000, 0xe000, 0x100):
        if m[b + 0x40] and m[b + 0x41] == 0xeb and m[b + 0x42] == subid:
            return b


def shoot(label):
    path = os.path.join(OUT, '%02d.png' % len(shots))
    g.shot(path)
    shots.append((path, label))


# --- Le coup d'épée, avec Link
sounds = []
g.pb.hook_register(*g.symbol('playSound'), lambda _: sounds.append(g.pb.register_file.A), None)
enter(0x77)
for key, name, look, place in (('up', 'haut', UP, (-16, -5)), ('right', 'droite', RIGHT, (0, 15)), ('down', 'bas', DOWN, (16, 4)),
                               ('left', 'gauche', LEFT, (0, -15))):
    g.hold(key, 40)
    g.w(40)
    m[creuse(0x19) + 0x71] = look              # (elle regarde comme Link, même si elle n'a pas fini de le rejoindre)
    sounds.clear()
    g.pb.button('b', 3)
    arc, tiles = [], []
    for k in range(24):
        g.w(1)
        s, b = creuse(0x1b), creuse(0x19)
        if s and m[s + 0x44]:
            offset = tuple((m[s + i] - m[b + i] + 128) % 256 - 128 for i in (0x4b, 0x4d))
            if not arc or arc[-1] != offset:
                arc.append(offset)
                tiles.append(m[b + 0x7e] // 4)
        if k in (5, 9):
            shoot('%s : %s' % (name, ('en biais', 'devant')[k == 9]))
    check(len(arc) == 4 and arc[2] == place, '%s : l\'épée fait son arc, puis pointe devant elle %s' % (name, arc))
    check(sounds.count(SLASH) >= 1 or len(sounds) >= 2, '%s : le bruit du coup' % name)
    check(not creuse(0x1b), '%s : l\'épée est rangée' % name)
    g.w(30)


# --- Les ennemis
def spawn(ident, places):
    for slot, (y, x) in enumerate(places, 4):
        a = 0xd000 + slot * 0x100
        for i in range(0x80, 0xc0):
            m[a + i] = 0
        m[a + 0x81], m[a + 0x8b], m[a + 0x8d], m[a + 0x80] = ident, y, x, 1


def alive(ident):
    return [a for a in range(0xd000, 0xe000, 0x100) if m[a + 0x80] and m[a + 0x81] == ident and m[a + 0xa9]]


for name, ident, places in (('deux squelettes', 0x31, ((0x38, 0x48), (0x38, 0xb8))), ('deux chauves-souris', 0x32, ((0x38, 0x58), (0x58, 0xa8))),
                            ('deux octoroks', 0x09, ((0x38, 0x38), (0x78, 0xb8)))):
    enter(0x57)
    y, x = g.link()
    spawn(ident, places)
    g.w(8)
    start = g.pb.frame_count
    seen = len(alive(ident))
    done = g.wait_until(lambda: not alive(ident), 900)
    check(seen == 2 and done, '%s : tués sans Link (%d images)' % (name, g.pb.frame_count - start))
    g.w(150)
    b = creuse(0x19)
    check(abs(m[b + 0x4b] - g.link()[0]) + abs(m[b + 0x4d] - g.link()[1]) < 32, '%s : elle revient près de Link' % name)
    check(m[b + 0x7e] < 16, '%s : elle est de nouveau debout' % name)

for name, ident in (('une cocotte', 0x36), ('un piège à lames', 0x0e)):
    enter(0x57)
    sounds.clear()
    spawn(ident, ((0x48, 0x78),))
    g.w(400)
    check(SLASH not in sounds and not creuse(0x1b), '%s : elle la laisse tranquille' % name)

# Un ennemi dans un mur : elle essaie, abandonne, revient
enter(0x57)
spawn(0x31, ((0x08, 0x78),))
far = 0
for _ in range(400):
    g.w(1)
    m[0xd48b], m[0xd48d] = 0x08, 0x78
    b = creuse(0x19)
    far += abs(m[b + 0x4b] - g.link()[0]) + abs(m[b + 0x4d] - g.link()[1]) < 24
check(far > 60, 'un ennemi hors d\'atteinte : elle n\'y reste pas collée (%d images près de Link)' % far)

sheet(shots, os.path.join(OUT, 'planche.png'))
print()
print('Tout est bon.' if not errors else '%d problème(s) : %s' % (len(errors), '; '.join(errors)))
sys.exit(1 if errors else 0)
