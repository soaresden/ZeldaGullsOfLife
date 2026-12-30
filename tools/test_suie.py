"""Le vrai combat contre la Suie (le mini-boss de la Forge Endormie), jusqu'au bout, à la Lanterne et à l'épée.

Rien n'est retiré : elle charge dans le dos de Link, il pose une flamme et avance. Vérifie qu'il faut au moins
cinq coups, un seul par charge, et qu'un contre parfait (l'épée sortie juste avant qu'elle touche Link :
balladeParry.s) ne lui enlève pas plus qu'une flamme.

Usage : python tools/test_suie.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import GLOBAL_FLAGS, HEALTH, INV_A, INV_B, MAX_HEALTH, TEXT_ACTIVE, Game

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
SWORD, LANTERN, HAG, FLAG_CONTRE = 0x05, 0x11, 0x7a, 0x61
CHARGE = 0x12       # l'état de la Suie quand elle charge
errors = []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)


def fight(parry):
    """Le combat ; rend la suite de ses points de vie, et les coups pris à chaque charge."""
    g = Game()
    g.level(4, 'Donjon')
    g.text_through()
    if parry:
        g.m[GLOBAL_FLAGS + FLAG_CONTRE // 8] |= 1 << (FLAG_CONTRE % 8)
    g.warp(4, 0xb6, 0x57)
    g.clear_enemies()
    g.stand(2, 7)
    g.go('up', (4, 0xb1))
    g.m[INV_A], g.m[INV_B] = SWORD, LANTERN
    hag = g.enemies(HAG)[0]
    life, charges, state, counters, reach = [g.m[hag + 0x29]], [0], 0, 0, 20
    tick = g.w

    def spy(n=1):
        nonlocal state
        for _ in range(n):
            tick(1)
            if g.m[hag + 0x29] != life[-1]:
                life.append(g.m[hag + 0x29])
                charges[-1] += 1
            if g.m[hag + 4] == CHARGE != state:
                charges.append(0)
            state = g.m[hag + 4]
    g.w = spy
    for _ in range(6000):
        g.m[HEALTH] = g.m[MAX_HEALTH]
        if g.m[hag + 1] != HAG or not life[-1]:
            break
        if g.m[TEXT_ACTIVE]:
            g.press('a', 10)
        elif parry and not counters and g.m[hag + 4] == CHARGE:
            # Dos à elle, sans bouger ; l'épée sort juste avant qu'elle le touche (la distance change à chaque essai)
            if g.m[hag + 0x0b] - g.link()[0] <= reach:
                before = life[-1]
                g.press('a', 12)
                counters += life[-1] < before
                reach = reach + 1 if reach < 28 else 18
                g.wait_until(lambda: g.m[hag + 4] != CHARGE, 120)
            else:
                g.w(1)
        elif g.m[hag + 4] in (0x11, CHARGE):
            g.press('b', 2)
            g.hold('up', 1)
        else:
            y, x = g.link()
            if abs(y - 0x58) > 6 or abs(x - 0x78) > 6:
                g.stand(5, 7)
                g.stand(4, 7)
                g.hold('up', 3)
            g.w(1)
    g.shot(os.path.join(OUT, 'suie_%s.png' % ('contre' if parry else 'flammes')))
    g.stop()
    return life, charges, counters


name, parry = {'flammes': ('sans contre', False), 'contre': ('avec un contre parfait', True)}[
    sys.argv[2] if len(sys.argv) > 2 else 'contre']
life, charges, counters = fight(parry)
print('     ', name, ': vie', life, '; coups par charge', charges)
check(life[-1] == 0, 'la Suie est battue (%s)' % name)
check(len(life) - 1 >= 5, 'il a fallu au moins cinq coups (%d)' % (len(life) - 1))
check(max(a - b for a, b in zip(life, life[1:])) <= 2, "aucun coup n'enlève plus qu'une flamme")
check(max(charges) <= 1, 'un seul coup par charge')
check(counters == parry, 'le contre a bien eu lieu' if parry else 'aucun contre')
print('\nTout est bon.' if not errors else '\n%d problème(s)' % len(errors))
sys.exit(1 if errors else 0)
