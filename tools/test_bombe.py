"""Test de la bombe de Marine, après la fin :
code/ages/balladeMarine.s checkBombPower,
balladeFin.s @bombThrow.

- avant la fin : Select, une bombe en main : la mouette l'emporte (comme toujours) ;
- après la fin, sans Marine : pas de mouette, un mot dit d'aller la chercher ; Link garde sa bombe ;
- avec elle : pas de mouette non plus ; elle prend la bombe et la lance 80 pixels devant Link, dans son
  axe, des quatre côtés ; près d'un bord, la bombe reste dans la salle ;
- les énigmes marchent encore : le grelot du Coffre à Jouets (4:34), Pantin-Sans-Fil (4:2b).

Usage : python tools/test_bombe.py DOSSIER_CAPTURES [salle|boss]   (ROM=chemin pour une autre ROM)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import BOMBS, GLOBAL_FLAGS, HEALTH, INV_A, INV_B, MAX_HEALTH, TREASURES, Game

OUT = sys.argv[1]
PART = sys.argv[2:] or ['salle', 'boss']
os.makedirs(OUT, exist_ok=True)
FOLLOW, TIMER, BOMB = 0xc4bf, 'wBalladeSelectTimer', 0x03
errors = []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        print('     ', g.describe())
        g.shot(os.path.join(OUT, 'rate_%02d.png' % len(errors)))


def interactions(ident, subid):
    return [s << 8 for s in range(0xd0, 0xe0) if g.m[(s << 8) + 0x40] and g.m[(s << 8) + 0x41] == ident
            and g.m[(s << 8) + 0x42] == subid]


def bombs():
    return [s << 8 for s in range(0xd6, 0xdc) if g.m[s << 8] and g.m[(s << 8) + 1] == BOMB]


def flag(n, on):
    a = GLOBAL_FLAGS + n // 8
    g.m[a] = g.m[a] | 1 << n % 8 if on else g.m[a] & ~(1 << n % 8)


def ready(fin, follow):
    """Des bombes en A, le pouvoir de Marine ; la fin vue ou pas, Marine avec Link ou pas."""
    g.m[TREASURES] |= 1 << BOMB
    g.m[BOMBS], g.m[INV_A], g.m[INV_B] = 0x20, BOMB, 0x05
    flag(0x58, True)
    flag(0x5d, fin)
    g.m[FOLLOW] = follow
    g.m[HEALTH] = g.m[MAX_HEALTH]


def lift():
    g.tap('a', 26)
    return bombs()[-1] if bombs() else 0


g = Game()
if 'salle' in PART:
    g.level(1, 'Ville')
    g.text_through()
    # une grande place, sans rien autour : la plage aux palmiers de l'île de Marine (1:6c)
    ready(False, 0)
    g.warp(1, 0x6c, 0x44)
    g.settled()
    g.w(40)
    g.face('right')
    check(lift(), 'Link tient une bombe')
    g.press('select', 10)
    check(len(interactions(0xe7, 6)) == 1, 'avant la fin : la mouette emporte la bombe')
    g.w(200)

    ready(True, 0)
    g.warp(1, 0x6c, 0x44)
    g.settled()
    g.w(40)
    g.face('right')
    lift()
    g.press('select', 10)
    check(not interactions(0xe7, 6), 'après la fin, sans Marine : pas de mouette')
    check(g.wait_text(30) and g.text == 0x5c97, '« Marine n\'est pas avec toi ! » (TX_%04x)' % g.text)
    g.w(40)
    g.shot(os.path.join(OUT, 'b01_seul.png'))
    g.text_through()
    check(g.m[0xcbcb] == 0, 'la carte ne s\'ouvre pas en plus')
    g.w(200)

    for direction, dy, dx, pos in (('right', 0, 80, 0x42), ('left', 0, -80, 0x47), ('down', 80, 0, 0x14), ('up', -80, 0, 0x44),
                                   ('right', 0, 80, 0x46)):
        ready(True, 1)
        g.warp(1, 0x6c, pos)
        g.settled()
        g.w(50)
        g.face(direction)
        g.w(20)
        her = interactions(0xeb, 0x19)
        base = lift()
        y, x = g.link()
        want = max(8, min(y + dy, 128 - 8)), max(8, min(x + dx, 160 - 8))
        g.press('select', 2)
        gull, top, frames, at = False, 0, 0, (0, 0)
        for k in range(110):
            g.m[HEALTH], g.m[0xd02b] = g.m[MAX_HEALTH], 0x10      # (les Octoroks de la plage)
            g.w(1)
            gull = gull or bool(interactions(0xe7, 6))
            if k == 14:
                g.shot(os.path.join(OUT, 'b02_%s_%02x_leve.png' % (direction, pos)))
            if k == 34:
                g.shot(os.path.join(OUT, 'b02_%s_%02x_vol.png' % (direction, pos)))
            if g.m[her[0] + 0x40 + 0x3d]:
                frames = k
                top = max(top, 256 - g.m[base + 0x0f])
                at = g.m[base + 0x0b], g.m[base + 0x0d]
            elif k > 10:
                break
        check(her and not gull, '%s (%02x) : Marine est là, pas de mouette' % (direction, pos))
        check(max(abs(at[0] - want[0]), abs(at[1] - want[1])) <= 4,
              '%s : Link en %s, la bombe tombe en %s (voulu %s), %d images, %d pixels de haut' % (direction, (y, x), at, want, frames, top))
        g.w(30)
        check(not g.m[her[0] + 0x40 + 0x3d], 'elle a fini, elle suit de nouveau Link')
        g.w(150)

if 'boss' in PART:
    g.stop()
    g = Game()
    g.level(2, 'Donjon')
    g.text_through()
    ready(True, 1)
    g.warp(4, 0x34, 0x55)
    g.settled()
    g.w(60)
    g.text_through()
    g.stand(5, 5)
    g.face('right')
    g.w(20)
    check(len(interactions(0xeb, 0x19)) == 1, 'Marine est entrée avec Link dans la salle du grelot (4:34)')
    lift()
    g.press('select', 10)
    g.w(30)
    g.shot(os.path.join(OUT, 'b03_grelot.png'))
    g.w(170)
    check(g.room_flags(4, 0x34) & 0x40, 'la bombe passe le gouffre : le grelot a sonné')

    # Pantin-Sans-Fil, vu de côté : elle la lance vers le haut
    g.stop()
    g = Game()
    g.level(2, 'Boss')
    g.settled()
    g.text_through()
    ready(True, 1)
    HEAD_THWOMP, GREEN, PURPLE = 0x79, 0, 4      # (comme tools/test_coffre.py)
    g.stand(5, 4, y_first=True)
    g.stand(1, 4)
    check(g.go('up', (4, 0x2b)), "l'échelle monte chez Pantin-Sans-Fil (4:2b)")
    g.wait_text(200)
    g.w(40)
    g.text_through()

    def boss(offset):
        b = g.enemies(HEAD_THWOMP)
        return g.m[b[0] + offset] if b else None
    check(len(interactions(0xeb, 0x19)) == 1, 'Marine est là aussi')
    won = False
    for n in range(12):
        g.m[HEALTH] = g.m[MAX_HEALTH]
        g.goto(None, 0x78)
        if not g.enemies(HEAD_THWOMP):
            won = True
            break
        g.wait_until(lambda: boss(4) in (9, None), 1200)
        g.wait_until(lambda: boss(8) in (GREEN, None), 900)
        g.m[0xd02b] = 0x40
        g.tap('a', 4)
        g.wait_until(lambda: boss(8) in (PURPLE, None), 900)
        g.m[0xd02b] = 0x40
        g.w(8)
        g.press('select', 6)
        health = boss(0x29)
        for k in range(40):
            g.m[HEALTH], g.m[0xd02b] = g.m[MAX_HEALTH], 0x10
            g.w(1)
            if n == 0 and k in (12, 30):
                g.shot(os.path.join(OUT, 'b04_pantin_%02d.png' % k))
        g.wait_until(lambda: boss(4) != 9, 80)
        g.wait_until(lambda: boss(4) in (9, None) or boss(0x29) != health, 1500)
        print('      bombe %d : vie %s -> %s' % (n + 1, health, boss(0x29)), flush=True)
        g.w(60)
    check(won or not g.enemies(HEAD_THWOMP), 'Pantin-Sans-Fil avale les bombes que Marine lui lance (%d essais)' % (n + 1))

print('\nTout est bon.' if not errors else '\n%d problème(s)' % len(errors))
g.stop()
