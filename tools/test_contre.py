"""Test du contre parfait (comme dans Onimusha ; code/ages/balladeParry.s, collisionEffects.s), dans une
salle de la Forge Endormie (4:bc) : un Stalfos vient tout droit vers Link, à 1 pixel par image, et
Link sort l'épée n images avant le choc.
- sans rien faire, il touche Link ;
- dos à lui, 3 images avant : pas de dégâts, il meurt d'un coup, Link passe de l'autre côté ; 10 images avant,
  c'est trop tôt (BALLADE_PARRY_WINDOW) : touché ;
- FACE à lui, 1, 3 et 5 images avant : le contre aussi (l'épée le touchait avant lui, et le contre ne partait
  jamais) ; 10 images avant : un coup d'épée ordinaire ;
- deux fois plus vite, deux fois plus lentement : pareil ;
- pas encore appris (la Fosse, GLOBALFLAG_BALLADE_CONTRE $61) : jamais.
Usage : python tools/test_contre.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import GLOBAL_FLAGS, HEALTH, INV_A, MAX_HEALTH, Game, sheet

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
PARRY_ARMED = 0xcde4        # wcde3+1 : l'épée est sortie (remis à 0 par le contre)
FLAG_CONTRE = 0x61
FACE, BACK = 3, 1           # le Stalfos vient de la gauche
errors, shots = [], []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)


g = Game()
g.level(6, 'Donjon')
for _ in range(6):
    g.text_through()
    g.w(20)
g.m[INV_A] = 0x05
g.m[GLOBAL_FLAGS + FLAG_CONTRE // 8] |= 1 << (FLAG_CONTRE % 8)
g.warp(4, 0xbc, 0x57)
g.w(40)
g.m[HEALTH] = g.m[MAX_HEALTH]
start = io.BytesIO()
g.pb.save_state(start)


def scene(before=None, direction=FACE, speed=1.0, learned=True, name=None):
    """Ce qui arrive : 'touché', 'contre', 'épée', et l'image du choc (before = None)."""
    start.seek(0)
    g.pb.load_state(start)
    if not learned:
        g.m[GLOBAL_FLAGS + FLAG_CONTRE // 8] &= ~(1 << (FLAG_CONTRE % 8)) & 0xff
    life, (ly, lx) = g.m[HEALTH], g.link()
    enemy, *others = g.enemies()
    for o in others:
        g.m[o + 0x24] = 0       # (les autres ne touchent rien)
    press = None if before is None else CONTACT[speed] - before
    result = None
    for f in range(100):
        if f == press:
            g.m[0xd008] = direction
            g.pb.button('a', 2)
        if g.m[enemy + 0x29] and not g.m[enemy + 0x2b]:
            g.m[enemy + 0x0b], g.m[enemy + 0x0d], g.m[enemy + 0x0f] = ly, int(lx - 45 + speed * f) & 0xff, 0
        g.w(1)
        if g.m[HEALTH] < life:
            result = 'touché'
        elif press is not None and f > press:
            if g.link()[1] < lx and g.m[PARRY_ARMED] == 0:
                result = 'contre'
            elif enemy not in g.enemies() or g.m[enemy + 0x2b] or not g.m[enemy + 0x29]:
                result = 'épée'
        if result:
            break
    if name:
        g.w(4)
        path = os.path.join(OUT, name + '.png')
        g.shot(path)
        shots.append((path, name))
    if before is None:
        return result, f
    g.w(4)
    return result, life - g.m[HEALTH], enemy not in g.enemies() or g.m[enemy + 0x29] == 0


CONTACT = {}
for speed in (0.5, 1.0, 2.0):
    result, CONTACT[speed] = scene(speed=speed, name='sans_rien' if speed == 1 else None)
    check(result == 'touché', 'sans rien faire, %.1f pixel(s) par image : Link est touché' % speed)
check(scene(3, BACK, name='de_dos') == ('contre', 0, True), 'de dos, 3 images avant : le contre, pas de dégâts, il meurt')
check(scene(10, BACK)[0] == 'touché', 'de dos, 10 images avant : trop tôt, touché')
for n in (1, 3, 5):
    r = scene(n, name='de_face' if n == 3 else None)
    check(r == ('contre', 0, True), 'de face, %d image(s) avant : le contre, il meurt (%s)' % (n, r))
check(scene(10)[0] == 'épée', "de face, 10 images avant : un coup d'épée ordinaire")
for speed in (0.5, 2.0):
    check(scene(3, speed=speed)[0] == 'contre', 'de face, %.1f pixel(s) par image, 3 images avant : le contre' % speed)
    check(scene(14, speed=speed)[0] == 'épée', "... 14 images avant : un coup d'épée ordinaire")
check(scene(3, learned=False)[0] in ('épée', 'touché'), 'pas encore appris, de face : pas de contre')
check(scene(3, BACK, learned=False)[0] == 'touché', 'pas encore appris, de dos : touché')

sheet(shots, os.path.join(OUT, 'planche.png'))
print('\nTout est bon.' if not errors else '\n%d problème(s) : %s' % (len(errors), '; '.join(errors)))
sys.exit(1 if errors else 0)
