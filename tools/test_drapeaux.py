"""Sortir d'une salle et y revenir : la phrase d'arrivée de Marine ne doit rien changer d'autre.

Avant, elle partageait son drapeau avec le grelot (le pont apparaissait tout seul), la clé
enterrée du cimetière (elle disparaissait) et le garde endormi du 4F de la Tour (il partait).
Le contrôle du code lui-même est dans tools/check_flags.py.

Usage : python tools/test_drapeaux.py DOSSIER   (ROM=chemin)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import Game

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
errors = []
KEY, SHOVEL = 0x42, 0x15


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        g.shot(os.path.join(OUT, 'rate_%02d.png' % len(errors)))


def twice(group, room, pos, away):
    """Entrer (Marine parle), partir, revenir (elle ne parle plus)."""
    g.warp(group, room, pos)
    g.w(30)
    check(g.wait_text(240), '%d:%02x : Marine parle en arrivant' % (group, room))
    g.text_through()
    g.w(20)
    g.warp(*away)
    g.w(30)
    g.text_through()
    g.warp(group, room, pos)
    g.w(60)
    check(not g.wait_text(120), '%d:%02x : elle ne se répète pas' % (group, room))
    g.text_through()


def objects(ident, subid=None):
    return [h for h in range(0xd2, 0xe0) if g.m[h * 256 + 0x40] and g.m[h * 256 + 0x41] == ident
            and (subid is None or g.m[h * 256 + 0x42] == subid)]


g = Game()
g.level(2, 'Donjon')
g.text_through()
twice(4, 0x34, 0x55, (4, 0x33, 0x55))
check(g.tile(0x56) == 0xf4, 'le Coffre à Jouets : pas de pont sans le grelot (%02x)' % g.tile(0x56))
g.stop()

g = Game()
g.level(2, 0)
g.text_through()
twice(5, 0xb0, 0x97, (5, 0xb1, 0x55))
check(g.tile(0x47) != 0xef, 'la grotte de la Boîte : pas de pont sans le grelot')
g.stop()

g = Game()
g.level(5, 0)
g.text_through()
twice(1, 0x64, 0x65, (1, 0x63, 0x44))
g.stand(6, 5)
g.face('up')
g.m[0xc688] = SHOVEL
g.press('b', 40)
g.w(60)
g.text_through()
check(g.has(KEY), 'le cimetière : la clé est toujours sous la tombe fleurie')
g.stop()

g = Game()
g.level(8, 'Donjon')
g.text_through()
g.m[0xca00 + 0xc8] |= 0x80
twice(5, 0xc9, 0x5d, (5, 0xc3, 0x55))
check(objects(0xed, 0x2f), 'le 4F de la Tour : le garde dort toujours')
g.stop()

print('\n%d erreur(s)' % len(errors) if errors else '\nTout est bon.')
sys.exit(1 if errors else 0)
