"""Test des lits : l'auberge (3:9e) et la maison de Lila quand elle dort (3:21), code link.s checkLinkAtBed :

- de chaque endroit à gauche du lit ou en dessous, l'épée sur A : « Dormir un peu ? » avec A, et en poussant
  une demi-seconde (A sortait l'épée et ne faisait rien ; pousser ne marchait qu'en haut du lit) ;
- trop loin, rien ;
- « Non » : Link reste debout ; « Oui » : il s'endort, et se réveille dans le Songe.

Usage : python tools/test_lit.py   (ROM=chemin pour une autre ROM)
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import GLOBAL_FLAGS, INV_A, TEXT_ACTIVE, Game

LILA_ASLEEP = 0x59
LEFT, BELOW, FAR = [(y, 0x74, 'right') for y in (0x12, 0x1e, 0x2a)], [(0x3c, x, 'up') for x in (0x83, 0x8c)], [(0x34, 0x60, 'up')]


def room(number):
    """Quelques gestes dans une salle : [(ok, quoi)]"""
    g, out = Game(), []
    g.level(2 if number == 0x9e else 4, 'Ville')
    g.text_through()
    g.m[INV_A] = 5
    if number == 0x21:
        g.m[GLOBAL_FLAGS + LILA_ASLEEP // 8] |= 1 << (LILA_ASLEEP % 8)
    name = "l'auberge" if number == 0x9e else 'chez Lila'

    def start(y, x, d):
        g.warp(3, number, 0x37)
        g.w(20)
        g.text_through()
        g.m[0xd00b], g.m[0xd00d] = y, x
        g.w(2)

    for y, x, d in LEFT + BELOW + FAR:
        want = (y, x, d) not in FAR
        for mode in ('A', 'pousser'):
            start(y, x, d)
            g.hold(d, 14 if mode == 'A' else 60)
            if mode == 'A':
                g.press('a', 12)
            out.append((bool(g.m[TEXT_ACTIVE]) == want, '%s, départ %02x,%02x (%s), %s : %s' % (
                name, y, x, d, mode, 'la question' if want else 'rien')))
    for option in (1, 0):
        start(*LEFT[0])
        g.hold('right', 14)
        g.press('a', 12)
        g.choose(option)
        if option:
            g.w(20)
            out.append((not g.m[TEXT_ACTIVE] and g.where() == (3, number) and g.m[0xd004] == 1, name + ' : Non, il reste debout'))
        else:
            ok = g.wait_until(lambda: g.where()[0] == 2, 900)
            out.append((ok, name + ' : Oui, il se réveille dans le Songe %s' % (g.where(),)))
    g.stop()
    return out


if __name__ == '__main__':
    with ProcessPoolExecutor(2) as ex:
        res = sum(ex.map(room, (0x9e, 0x21)), [])
    for ok, what in res:
        print(('ok   ' if ok else 'RATÉ ') + what)
    bad = sum(not ok for ok, _ in res)
    print('\nTout est bon.' if not bad else '\n%d problème(s)' % bad)
    sys.exit(bool(bad))
