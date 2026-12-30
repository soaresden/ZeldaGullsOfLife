"""Test de Marine qui saute et qui nage avec Link, après la fin (code/ages/balladeNage.s) :

- quand Link saute (Plume, Cape), elle saute juste après, à la même hauteur, et plane avec lui ; elle passe les trous ;
- quand Link nage, elle nage ; elle ressort dès que la terre est là. À chaque image : dans l'eau, elle nage ; sur la terre,
  elle marche ; jamais dans un trou, sauf en l'air ;
- elle arrive à la nage dans la salle voisine et n'y reste pas coincée ; Link sur la rive et elle enfermée dans l'eau : elle
  réapparaît près de lui ;
- elle reste à la surface quand Link plonge ; pas de coup d'épée dans l'eau ; la flaque se marche ; sous l'eau et en vue de
  côté, rien ne change ; un texte ouvert, elle ne saute pas ;
- sa planche de nage arrive entière en mémoire vidéo, à une place libre, et rend l'ancienne.

Usage : python tools/test_saut_nage.py DOSSIER   (ROM=, SYM=)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import Game, sheet

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
sym = lambda name: Game.symbol(name)[1]
FLAGS, CHANTE, FIN = 0xc6d0, 0x6e, 0x5d
LAYOUT, COLLISIONS = 0xcf00, 0xce00
WATER, HOLES, PUDDLE = (0xfa, 0xfc, 0xfe, 0xff), (0xf3, 0xf4, 0xf5, 0xf6, 0xf7), 0xf9
WALK, SWIM, SLASH = 0x19, 0x3f, 0x1b        # ses numéros ; son coup d'épée
SHEET = 0xfa                                # sa planche de nage
LOOK = {'up': 0, 'right': 1, 'down': 2, 'left': 3}
AIR, SWIMMING, GFX = sym('wLinkInAir'), sym('wLinkSwimmingState'), sym('wLoadedObjectGfx')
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
m[0xc688] = 0x17                            # la Plume sur B


def creuse(*subids):
    """L'objet d'INTERAC_BALLADE_CREUSE qui a un de ces numéros"""
    for b in range(0xd000, 0xe000, 0x100):
        if m[b + 0x40] and m[b + 0x41] == 0xeb and m[b + 0x42] in subids:
            return b


marine = lambda: creuse(WALK, SWIM)
at = lambda b: (m[b + 0x4b], m[b + 0x4d])
tile = lambda y, x: m[LAYOUT + (y & 0xf0) + (x >> 4)]
under = lambda b: tile(m[b + 0x4b] + 4, m[b + 0x4d])
height = lambda z: (256 - m[z]) % 256
swims = lambda b: m[b + 0x42] == SWIM
flying = lambda b: m[b + 0x58] >= 0x80


def distance():
    y, x = at(marine())
    return max(abs(y - g.link()[0]), abs(x - g.link()[1]))


def enter(group, room, yx, side=None):
    g.warp(group, room, yx)
    g.settled()
    g.w(40)
    g.text_through()
    m[sym('wBalladeChante')] = 5            # (elle ne demande pas à chanter)
    if side:                                # Link au milieu de sa case (en bas : au bord), Marine sur lui
        y, x = (yx & 0xf0) + (2 if side == 'down' else 8), (yx & 15) * 16 + 8
        b = marine()
        m[0xd00b], m[0xd00d], m[0xd008], m[b + 0x4b], m[b + 0x4d] = y, x, LOOK[side], y, x
        g.w(2)


def shoot(label):
    path = os.path.join(OUT, '%02d.png' % len(shots))
    g.shot(path)
    shots.append((path, label))


wrong = []


def watch(n=1):
    """n images ; à chacune : nage-t-elle dans l'eau, et seulement là ? (trois images pour changer de tenue)"""
    late = 0
    for _ in range(n):
        g.w(1)
        b = marine()
        if not b or m[sym('wScrollMode')] != 1:
            late = 0
            continue
        t = under(b)
        if not flying(b) and t in HOLES:
            wrong.append('dans un trou, salle %d:%02x' % g.where())
        late = late + 1 if not flying(b) and (t in WATER) != swims(b) else 0
        if late > 3:
            wrong.append('%s, brique %02x, salle %d:%02x' % (('à pied dans l\'eau', 'à la nage sur la terre')[swims(b)], t, *g.where()))


def swim(key, n):
    g.pb.button_press(key)
    watch(n)
    g.pb.button_release(key)


# --- Sauter
def jump(side, cape, label=None, run=1):
    """Un saut, après run images d'élan. Rend : son retard, les deux hauteurs, les deux durées en l'air"""
    g.pb.button_press(side)
    watch(run)
    g.pb.button_press('b')
    start, times, tops, frames = {}, {'link': 0, 'marine': 0}, {'link': 0, 'marine': 0}, 0
    for k in range(150):
        watch()
        if k == 17:
            g.pb.button_release('b')
        if k == 20 and cape:
            g.pb.button_press('b')
        for who, up, z in (('link', m[AIR] & 0x0f, 0xd00f), ('marine', flying(marine()), marine() + 0x4f)):
            if up:
                start.setdefault(who, k)
                times[who] += 1
                tops[who] = max(tops[who], height(z) if m[z] else 0)
        if label and k in (12, 40 if cape else 22):
            shoot(label)
        if k > 24 and not m[AIR]:
            g.pb.button_release(side)
            if not flying(marine()):
                break
    g.pb.button_release(side)
    g.pb.button_release('b')
    return start.get('marine', 999) - start.get('link', 0), tops, times


for level, name in ((1, 'Plume'), (2, 'Cape')):
    m[sym('wFeatherLevel')] = level
    for side in ('right', 'left', 'down'):
        enter(1, 0x5c, 0x64)
        delay, tops, times = jump(side, level == 2, side == 'right' and name)
        check(0 <= delay <= 8 and abs(tops['link'] - tops['marine']) <= 3 and abs(times['link'] - times['marine']) <= 8,
              '%s, %s : elle saute %d images après, hauteur %d / %d, en l\'air %d / %d images'
              % (name, side, delay, tops['marine'], tops['link'], times['marine'], times['link']))

for level, run, (group, room, yx, side, wide) in ((1, 18, (4, 0x3e, 0x4b, 'left', 1)), (2, 1, (4, 0x46, 0x26, 'down', 3)),
                                                  (2, 1, (4, 0x53, 0x48, 'left', 3)), (2, 1, (5, 0x3d, 0x5a, 'left', 2))):
    m[sym('wFeatherLevel')] = level
    m[0xc6aa] = m[0xc6ab]
    enter(group, room, yx, side)
    y0, x0 = g.link()
    _, _, times = jump(side, level == 2, '%d case%s de vide' % (wide, 's' * (wide > 1)), run)
    watch(120)
    moved = max(abs(g.link()[0] - y0), abs(g.link()[1] - x0))
    check(moved > wide * 16 and times['marine'] > 24 and distance() <= 34 and not flying(marine()), '%d:%02x, %d case%s de vide : elle vole par-dessus avec lui (distance %d)'
          % (group, room, wide, 's' * (wide > 1), distance()))

jumped = {}
for text in (0, 1):                         # (le même saut, avec et sans texte)
    enter(1, 0x5c, 0x64)
    g.pb.button('b', 2)
    g.wait_until(lambda: m[AIR], 10)
    m[sym('wTextIsActive')] = text
    jumped[text] = g.wait_until(lambda: flying(marine()), 12)
    m[sym('wTextIsActive')] = 0
    g.w(60)
check(jumped[0] and not jumped[1], 'un texte ouvert : elle ne saute pas')

# --- Nager
enter(1, 0x14, 0x47)
check(not swims(marine()), 'sur la plage, elle marche')
g.pb.button_press('right')
for k in range(90):
    watch()
    if swims(marine()):
        break
g.w(2)
shoot('elle entre dans l\'eau')
g.pb.button_release('right')
check(m[SWIMMING] and swims(marine()), 'Link nage : elle entre dans l\'eau (%d images)' % k)

enter(1, 0x15, 0x16)
sizes = []
for key, name in (('right', 'de côté'), ('down', 'de face'), ('left', 'de côté'), ('up', 'de dos')):
    swim(key, 34)
    shoot('elle nage ' + name)
    sizes.append(distance())
g.w(60)
check(max(sizes) <= 48 and distance() <= 32, 'en mer, quatre directions : elle suit (au plus %d pixels)' % max(sizes))

slot = (m[marine() + 0x5d] & 0xe0) >> 5
check(m[GFX + slot * 2] == SHEET and m[GFX + slot * 2 + 1], 'sa planche de nage est à sa place')
check(sum(bool(m[GFX + k * 2 + 1]) and m[GFX + k * 2] == 0xe2 for k in range(8)) == 0, 'l\'ancienne a rendu la sienne')

y, x = at(marine())
for i in range(0x80, 0xc0):
    m[0xd400 + i] = 0
m[0xd481], m[0xd48b], m[0xd48d], m[0xd480] = 0x32, y - 12, x, 1
slashes = 0
for _ in range(90):
    watch()
    slashes += bool(creuse(SLASH))
check(not slashes and swims(marine()), 'une chauve-souris à côté : pas de coup d\'épée dans l\'eau')

enter(1, 0x15, 0x16)
g.w(40)
g.pb.button('b', 4)
g.w(20)
shoot('Link plonge')
watch(20)
check(m[SWIMMING] & 0x80 and swims(marine()) and m[marine() + 0x5a] & 0x80, 'Link plonge : elle reste à la surface')

enter(1, 0x25, 0x18)
swim('right', 60)
g.settled()
watch(10)
check(g.where() == (1, 0x26) and swims(marine()), 'la salle voisine, à la nage : elle arrive en nageant')
start = at(marine())
swim('right', 40)
watch(60)
check(at(marine()) != start and distance() <= 34, 'elle n\'y est pas coincée (distance %d)' % distance())

enter(1, 0x14, 0x48)
g.w(30)
swim('left', 30)
shoot('Link est sorti')
for k in range(120):
    watch()
    if not swims(marine()):
        break
shoot('elle ressort')
watch(90)
shoot('à sec')
check(not m[SWIMMING] and not swims(marine()) and 8 <= distance() <= 34, 'la terre est là : elle ressort, à côté de lui (distance %d)' % distance())

enter(1, 0x14, 0x43)
b = marine()
m[b + 0x4b], m[b + 0x4d] = 0x44, 0x88
walls = [COLLISIONS + r * 16 + c for r in range(3, 6) for c in (7, 8, 9) if (r, c) != (4, 8)]
saved = [m[a] for a in walls]
for a in walls:
    m[a] = 0x0f
g.w(4)
inside = swims(marine())
g.w(130)
for a, v in zip(walls, saved):
    m[a] = v
check(inside and not swims(marine()) and distance() <= 24, 'enfermée dans l\'eau, Link à terre : elle réapparaît près de lui')

enter(1, 0x5c, 0x64)
g.w(40)
y, x = at(marine())
for r in range(8):
    for c in range(10):
        if m[COLLISIONS + r * 16 + c] == 0:
            m[LAYOUT + r * 16 + c] = PUDDLE
g.w(30)
check(under(marine()) == PUDDLE and not swims(marine()), 'une flaque : elle marche')

for room, name in ((0x2d, 'sous l\'eau'), (0xd0, 'en vue de côté')):
    enter(5, room, 0x55)
    seen = set()
    m[sym('wFeatherLevel')] = 1
    g.pb.button_press('right')
    g.w(4)
    g.pb.button('b', 4)
    for _ in range(60):
        g.w(1)
        b = marine()
        seen.add((m[b + 0x42], flying(b)))
    g.pb.button_release('right')
    check(seen == {(WALK, False)}, '%s : elle ne nage ni ne saute' % name)

check(not wrong, 'à chaque image, elle nage dans l\'eau et marche sur la terre%s' % (' : ' + '; '.join(sorted(set(wrong))[:4]) if wrong else ''))
g.stop()
sheet(shots, os.path.join(OUT, 'planche.png'))
print()
print('Tout est bon.' if not errors else '%d problème(s) : %s' % (len(errors), '; '.join(errors)))
sys.exit(1 if errors else 0)
