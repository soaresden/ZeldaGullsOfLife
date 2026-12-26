"""L'auberge du Songe (2:9e) par la PORTE, sans avoir jamais dormi dans le lit (26/12/2026 : la scène du
câlin posait Link au lit pendant ses pas d'entrée, et il finissait dans le mur). Il entre, il marche,
il parle à Marine : le câlin ; il ressort, il revient : elle ne fouille ses poches que près de lui.

Usage : python tools/test_auberge.py DOSSIER_CAPTURES   (ROM=chemin)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import INV_A, INV_B, ROOM_FLAGS, TEXT_ACTIVE, Game, sheet

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
bad, shots = 0, []


def check(ok, text):
    global bad
    bad += not ok
    print('ok  ' if ok else 'RATÉ', text)


def shot(name):
    p = os.path.join(OUT, name + '.png')
    g.shot(p)
    shots.append((p, name))


def by_door():
    g.warp(0, 0x9a, 0x45)
    g.w(60)
    g.hold('up', 30)
    g.wait_until(lambda: g.where() == (2, 0x9e) and g.m[0xd004] == 1, 400)
    g.w(30)


def scene(limit=6000):
    """Passer la scène (A) jusqu'à ce que Link ait la main."""
    quiet = 0
    for _ in range(limit // 6):
        if g.m[TEXT_ACTIVE]:
            g.press('a', 6)
        else:
            g.w(6)
        quiet = 0 if g.m[TEXT_ACTIVE] or g.m[0xcc8a] else quiet + 1
        if quiet > 20:
            return True
    return False


g = Game()
g.level(8, 'Ville')
g.text_through()
g.m[INV_A] = g.m[INV_B] = 0
by_door()
check(g.where() == (2, 0x9e) and g.link()[1] == 0x50 and 0x40 < g.link()[0] < 0x70, "entré par la porte, Link debout sur le plancher %s" % (g.link(),))
check(not g.m[TEXT_ACTIVE] and not g.m[0xcc8a], 'la scène attend')
shot('a1_porte')
g.goto(0x4c, None)
g.goto(None, 0x68)
g.goto(0x39, None)
g.face('up')
g.press('a', 30)
check(g.m[TEXT_ACTIVE] == 1 or g.m[0xcc8a] == 0x91, 'il lui parle : le câlin commence')
g.w(60)
shot('a2_calin')
check(scene(), 'la scène finit, Link a la main')
check(g.m[ROOM_FLAGS[2] + 0x9e] & 0x40, 'le câlin est retenu')
shot('a3_apres')
by_door()
check(not g.m[TEXT_ACTIVE] and not g.m[0xcc8a], 'revenu par la porte : elle attend pour les poches')
g.goto(0x4c, None)
g.goto(None, 0x68)
g.goto(0x40, None)
g.w(30)
check(g.m[TEXT_ACTIVE] == 1, "près d'elle : « fais voir... »")
shot('a4_poches')
g.stop()
sheet(shots, os.path.join(OUT, 'planche.png'), 4)
print('Tout est bon.' if not bad else '%d raté(s)' % bad)
sys.exit(1 if bad else 0)
