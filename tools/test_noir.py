"""Test du 4F de la Tour Sans-Nuit, l'étage dans le noir (5:c8, 5:c9, 5:ca ; code/ages/balladeDark.s),
par le menu de test caché : on ne voit que deux cases autour de Link, le reste est noir et cache les
ennemis (leurs yeux brillent et clignotent) ; les torches éclairent leur coin ; les trois du
labyrinthe ouvrent la porte ; la graine de feu montre l'autre bord du gouffre ; le menu ne casse
rien ; l'épée reprise, tout l'étage s'éclaire pour de bon ; un trou fait tomber au 3F (5:a5), sous la salle.

Usage : python tools/test_noir.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etage_noir as noir
from debug_menu import HEALTH, MAX_HEALTH, Game, sheet

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
FLAGS = 0xca00                 # wGroup5RoomFlags
errors, shots = [], []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        print('     ', g.describe())
        g.shot(os.path.join(OUT, 'rate_%02d.png' % len(errors)))


def shoot(name, label):
    path = os.path.join(OUT, name + '.png')
    g.shot(path)
    shots.append((path, label))


def jump(row, col, direction, double=False, back=0, run=2):
    g.stand(row, col)
    g.m[noir.INV_B] = noir.FEATHER
    if back:
        g.hold({'left': 'right', 'right': 'left'}[direction], back)
    g.pb.button_press(direction)
    g.w(run + back)
    for press in range(2 if double else 1):
        g.pb.button('b', 3)
        g.w(22 if press == 0 and double else 3)
    for i in range(70):
        g.w(1)
        if i > (30 if double else 4) and g.m[0xd00f] == 0:
            break
    g.pb.button_release(direction)
    g.w(20)


def picture(what):
    g.w(100)
    ok, bad = noir.picture_ok(g)
    check(ok, 'le noir est juste : %s %s' % (what, bad[:6]))


g = Game()
g.level(8, 'Donjon')
g.text_through()
g.warp(5, 0xc8, 0x87)
g.settled()
check(g.wait_text(200), 'Marine : « Il fait tout noir! »')
g.text_through()
picture("l'arrivée")
shoot('noir_arrivee', "L'arrivée : deux cases autour de Link")

# Les yeux : ceux d'une chauve-souris loin de Link, ouverts puis fermés
eyes = set()
for _ in range(80):
    g.w(3)
    eyes.add(sum(v == 'yeux' for v in noir.looks(g).values()))
check(max(eyes) >= 1 and 0 in eyes, 'des yeux dans le noir, qui clignotent (%s)' % sorted(eyes))
shoot('noir_yeux', 'Des yeux dans le noir')

# Le menu, la carte : le noir revient
g.press('start', 90)
g.press('start', 90)
g.m[HEALTH] = g.m[MAX_HEALTH]
noir.remove_enemies(g)
picture('après le menu')

noir.labyrinth(g, check, shoot, detail=True)
noir.to_door(g, check)
check(g.go('right', (5, 0xc9)), 'le gouffre (5:c9)')
check(g.wait_text(200), "Marine : « On ne voit pas l'autre bord »")
g.text_through()
noir.remove_enemies(g)
picture('le gouffre')
# Retour en arrière : la porte reste ouverte, les torches allumées
check(g.go('left', (5, 0xc8)), 'retour au labyrinthe')
noir.remove_enemies(g)
picture('les torches restent allumées')
check(g.tile(0x5e) == 0xa0 and g.tile(0x11) == 0x09, 'la porte reste ouverte')
g.stand(5, 13)
check(g.go('right', (5, 0xc9)), 'le gouffre (5:c9)')
g.text_through()
noir.chasm(g, check, jump, shoot, detail=True)
check(g.go('right', (5, 0xca)), "la salle de l'épée (5:ca)")
g.w(40)
shoot('noir_epee', "La salle de l'épée")
noir.to_sword(g)
picture("devant le coffre de l'épée")
g.route((5, 11), (6, 11), (6, 12))
g.hold('up', 12)
g.press('a', 30)
check(g.wait_text(200), "le coffre de l'épée")
g.text_through()
grown = []
for k in range(12):
    g.w(12)
    grown.append(sum(v == 'vu' for v in noir.looks(g).values()))
    if k == 3:
        shoot('noir_lumiere', "L'épée : la lumière grandit")
check(grown[-1] == 165 and sorted(grown) == grown, 'la lumière grandit : %s' % grown)
check(not g.enemies(), 'plus d\'ennemis')
check(g.wait_text(300), "Marine : « L'épée chasse le noir! »")
g.text_through()
g.w(30)
check(g.tile(0x87) == 0x45, "l'escalier")
shoot('noir_clair', "L'étage éclairé")


def all_lit(what):
    g.w(20)
    seen = noir.looks(g)
    check(all(v == 'vu' for v in seen.values()), '%s : tout éclairé %s' % (what, [k for k, v in seen.items() if v != 'vu'][:6]))


# L'étage entier reste éclairé ; la porte du labyrinthe reste ouverte
g.route((6, 11), (5, 11), (1, 11), (1, 9), (3, 9), (3, 5), (1, 5), (1, 3), (5, 3), (5, 1))
check(g.go('left', (5, 0xc9)), 'retour au gouffre')
g.text_through()
all_lit('le gouffre')
g.warp(5, 0xc8, 0x5d)
g.settled()
g.w(60)
g.text_through()
all_lit('le labyrinthe')
check(g.tile(0x5e) == 0xa0 and g.tile(0x11) == 0x09, 'la porte et les torches')

# Les trous : on tombe d'un étage, le sol gris n'est qu'un trou
for room, start, direction, (row, col) in ((0xc8, 0x97, 'right', (3, 7)), (0xc9, 0x24, 'right', (7, 7)), (0xca, 0x53, 'down', (7, 7))):
    g.warp(5, room, start)
    g.settled()
    g.text_through()
    noir.remove_enemies(g)
    # (le trou le plus proche dans la salle)
    pits = [(r, c) for r in range(noir.ROWS) for c in range(noir.COLS) if 0xf3 <= g.tile(r * 16 + c) <= 0xf7]
    check(pits, '5:%02x : des trous (%d cases)' % (room, len(pits)))
    y, x = g.link()
    r, c = min(pits, key=lambda p: abs(p[0] - y // 16) + abs(p[1] - x // 16))
    g.m[HEALTH] = life = g.m[MAX_HEALTH]
    g.m[0xd00b], g.m[0xd00d] = r * 16 + 8, c * 16 + 8
    check(g.wait_until(lambda: g.where() == (5, 0xa5), 400), "y tomber : l'étage du dessous (5:a5)")
    g.settled()
    g.w(60)
    y, x = g.link()
    check((y // 16, x // 16) == (row, col) and g.m[HEALTH] >= life - 4, 'sous le trou (%d,%d ; vie %d)' % (y // 16, x // 16, g.m[HEALTH]))
shoot('noir_chute', "Tombé d'un étage")

sheet(shots, os.path.join(OUT, 'planche.png'), 4)
print('\nTout est bon.' if not errors else '\n%d problème(s)' % len(errors))
sys.exit(1 if errors else 0)
