"""Test de la boîte en carton et des gardes de la Tour Sans-Nuit (code/ages/balladeGhost.s), au 2F (5:c2),
par le menu de test caché : le regard des gardes (deux points devant chacun) ; la boîte (A devant :
Link entre dedans, caché) ; au milieu de la salle, sous leurs yeux, Link dans sa boîte n'est pas vu
(un « ? » au-dessus d'eux) ; A : il en sort.
(Le 4F, où il y avait l'infiltration jusqu'au 26/12 : tools/test_noir.py.)

Usage : python tools/test_ghost.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import GLOBAL_FLAGS, INV_A, INV_B, Game

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
BOX = 0xc5a7                 # wBalladeGhostBox
GHOST_HUD, HUD_BAS = 0xc598, 0xc593   # wBalladeGhostHud, wBalladeHudBas
OPTION_BAS = 0x3ff0          # la barre en bas partout (BALLADE_OPT_HUD_BAS, tools/options.py)
WEAPON = 0xd600              # w1WeaponItem.enabled (l'épée sortie)
INTERAC_BALLADE_CREUSE = 0xeb
errors = []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        print('     ', g.describe())
        g.shot(os.path.join(OUT, 'rate_%02d.png' % len(errors)))


def objects(subid):
    """Les emplacements des objets INTERAC_BALLADE_CREUSE de ce sous-type."""
    return [s for s in range(0xd0, 0xe0)
            if g.m[(s << 8) + 0x40] and g.m[(s << 8) + 0x41] == INTERAC_BALLADE_CREUSE
            and g.m[(s << 8) + 0x42] == subid]


g = Game()
g.level(8, 'Donjon')
g.m[INV_A], g.m[INV_B] = 0x00, 0x05     # l'épée en B
g.text_through()
# (les fantômes ne gardent la tour que tant que Link est prisonnier : GLOBALFLAG_BALLADE_PRISON $6a)
g.m[GLOBAL_FLAGS + 0x6a // 8] |= 1 << (0x6a % 8)
g.warp(5, 0xc2, 0x87)
g.settled()
g.m[0xcc8a] |= 0x04          # (les gardes figés le temps d'arriver)
g.w(60)
g.text_through()
g.w(30)
check(g.where() == (5, 0xc2), "le 2F de la Tour, l'arrivée (5:c2)")
check(len(g.enemies(0x54)) == 2, 'deux gardes')
check(len(objects(6)) == 4, 'le regard : deux points devant chaque garde (%d)' % len(objects(6)))
check(not objects(8) and not objects(9) and not objects(0x23), 'plus de radar ni de « NO ITEM »')
check(len(objects(4)) == 1, 'une boîte en carton')
check(g.m[GHOST_HUD] == 0 and g.m[HUD_BAS] == g.m[OPTION_BAS], "la barre d'état reste à sa place")
g.shot(os.path.join(OUT, 'g01_regard.png'))

# La boîte (8,12) : Link à gauche, tourné vers elle, A
g.stand(8, 11, y_first=True)
g.face('right')
g.press('a', 20)
g.w(10)
check(g.m[BOX] != 0, 'Link entre dans la boîte')
check(not g.m[0xd01a] & 0x80, 'Link est caché')
g.m[0xcc8a] &= ~0x04 & 0xff
g.shot(os.path.join(OUT, 'g02_boite.png'))

# Au milieu, sous les yeux des fantômes : pas vu
g.route((8, 8), (5, 8))
seen_question, spotted = False, False
for _ in range(60):
    g.w(10)
    if objects(7) and not seen_question:
        seen_question = True
        g.shot(os.path.join(OUT, 'g03_question.png'))
    if g.m[0xcba0]:
        spotted = True
        break
check(not spotted, 'dans sa boîte, les fantômes ne le voient pas')
check(seen_question, 'un « ? » au-dessus d\'un fantôme')

# A : il en sort, la boîte reste
g.press('a', 20)
g.w(10)
check(g.m[BOX] == 0 and g.m[0xd01a] & 0x80, 'A : Link sort de la boîte')
check(len(objects(4)) == 1, 'la boîte reste par terre')
g.shot(os.path.join(OUT, 'g04_sortie.png'))

# En quittant la salle : la barre d'état redevient comme avant, l'épée revient
g.warp(5, 0xc9, 0x51)
g.text_through()
g.w(30)
check(g.m[GHOST_HUD] == 0 and g.m[HUD_BAS] == g.m[OPTION_BAS], "hors de la salle : la barre d'état à sa place")
g.press('b', 2)
sword = False
for _ in range(12):
    g.w(1)
    sword = sword or g.m[WEAPON] != 0
check(sword, "hors de la salle : B, l'épée sort")
g.shot(os.path.join(OUT, 'g05_apres.png'))
print('\nTout est bon.' if not errors else '\n%d problème(s)' % len(errors))
