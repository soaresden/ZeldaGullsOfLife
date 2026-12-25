"""Test des retours de josephanimate2021 (PR 3 d'oracles-disasm, issue 1 ; 25/12/2026) :
- la chanteuse (3:29), réveillée par la Clochette d'Aube : en sortant, on est bien dans 1:b3 (son
  drapeau $01 remplaçait la salle) ; une vieille sauvegarde au drapeau $01 est réparée ;
- la barre d'état ne montre qu'un seul rubis ;
- au-delà de 16 cœurs, rien n'est écrit hors de la barre d'état.
Usage : python tools/test_retours.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import HEALTH, INV_A, INV_B, MAX_HEALTH, Game

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
SINGER_FLAGS = 0xc800 + 0xb3
TREASURE_FLUTE = 0x0e           # la Clochette d'Aube
BAR = 0xd240                    # w4StatusBarTileMap (banque 4)
ROOM_LAYOUT = 0xcf00
RUPEE = 0x04
errors = []
g = Game()


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        print('     ', g.describe())
        g.shot(os.path.join(OUT, 'rate_%02d.png' % len(errors)))


def layout():
    return [g.tile((r << 4) + c) for r in range(8) for c in range(10)]


g.level(7, 'Ville')
g.text_through()
g.warp(1, 0xb3, 0x55)
g.text_through()
village = layout()
g.shot(os.path.join(OUT, 'b3_avant.png'))

# --- Une vraie visite : elle dort, la Clochette la réveille, elle donne son quart de cœur, on sort
check(g.m[SINGER_FLAGS] & 0x07 == 0, 'elle dort')
g.warp(3, 0x29, 0x65)
g.text_through()
g.goto(None, 0x58)
g.goto(0x58, None)          # (juste devant elle)
g.m[INV_A] = 0x00
g.m[INV_B] = TREASURE_FLUTE
g.press('b', 10)
g.w(240)
g.text_through()
check(g.m[SINGER_FLAGS] & 0x05 == 0x04, 'la Clochette la réveille (drapeaux %02x)' % g.m[SINGER_FLAGS])
g.face('up')
g.press('a', 20)
check(g.wait_text(60), 'elle parle')
for _ in range(8):
    g.text_through()
    g.w(20)
check(g.m[SINGER_FLAGS] & 0x02, 'le quart de cœur (drapeaux %02x)' % g.m[SINGER_FLAGS])
g.shot(os.path.join(OUT, 'chanteuse.png'))
g.stand(6, 4)
check(g.go('down', (1, 0xb3)), 'on sort de la maison')
g.text_through()
g.shot(os.path.join(OUT, 'b3_apres.png'))
check(layout() == village, 'dehors : la même salle qu\'avant')

# --- Une vieille sauvegarde : le drapeau $01
g.m[SINGER_FLAGS] = (g.m[SINGER_FLAGS] & ~0x07) | 0x03
g.warp(1, 0xb1, 0x55)
g.warp(1, 0xb3, 0x55)
g.text_through()
check(layout() == village, 'vieille sauvegarde (drapeau $01) : la bonne salle')
g.warp(3, 0x29, 0x65)
g.w(30)
check(g.m[SINGER_FLAGS] & 0x07 == 0x06, 'son réveil passe au drapeau $04 (%02x)' % g.m[SINGER_FLAGS])

# --- La barre d'état : un seul rubis
g.warp(1, 0xb3, 0x55)
g.w(30)
bar = [g.m[4, BAR + i] for i in range(0x40)]
check(bar.count(RUPEE) == 1, 'un seul rubis dans la barre (%d)' % bar.count(RUPEE))
g.shot(os.path.join(OUT, 'barre.png'))

# --- Trop de cœurs (un randomizer, une triche) : rien ne déborde
PALETTES = BAR + 0x40            # w4PaletteData, juste après la barre : des zéros = des cœurs noirs
before = [g.m[4, PALETTES + i] for i in range(0x40)]
for hearts in (17, 21, 30):      # (32 et plus : la vie passe pour négative)
    g.m[MAX_HEALTH] = g.m[HEALTH] = hearts * 4
    g.w(500)
    diff = [hex(PALETTES + i) for i in range(0x40) if g.m[4, PALETTES + i] != before[i]]
    check(not diff, '%d cœurs : les couleurs intactes %s' % (hearts, diff[:6]))
g.shot(os.path.join(OUT, 'coeurs.png'))

print()
print('Tout est bon.' if not errors else '%d problème(s) : %s' % (len(errors), '; '.join(errors)))
sys.exit(1 if errors else 0)
