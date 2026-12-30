"""Test du tuto du forain (code/ages/balladeTuto.s), au démineur et au Mamono : le forain le propose, sans rubis ;
l'écran s'ouvre, Marine explique en grand (en mouette ; humaine après la fin du jeu) ; une
erreur la fait râler ; on suit toutes ses étapes, ou Start au milieu ; retour chez le forain, sans rien gagner ni perdre.

Usage : python tools/test_tuto.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import GLOBAL_FLAGS, HEALTH, INV_A, INV_B, Game, sheet

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
RUPEES, FIN, MENU = 0xc6ad, 0x5d, 0xcbcb
MODE, STEP, FACE, CURSOR, WHO = 0xcbb3, 0xcbb5, 0xcbb6, 0xcbb7, 0xcbb9
BOARD = 0xd900
# Ce que Link fait, sans regarder les données du jeu : le bouton, la case (x, y)
MOVES = [[('a', 1, 4), ('b', 2, 1), ('a', 3, 1), ('a', 2, 0), ('a', 3, 0), ('a', 1, 0), ('b', 0, 0)],
         [('a', 1, 4), ('a', 2, 1), ('a', 3, 1), ('a', 2, 0), ('a', 3, 0), ('a', 1, 0), ('b', 0, 0), ('b', 0, 0),
          ('a', 0, 0)]]
# le jeu, après la fin du jeu, Marine en mouette, Start au milieu
RUNS = {'demineur': (0, False, 1, False), 'mamono': (1, False, 1, False), 'demineur_fin': (0, True, 0, False),
        'mamono_fin': (1, True, 0, False), 'quitter': (1, False, 1, True)}


def play(name):
    mode, ended, who, leave = RUNS[name]
    out, shots = [], []

    def check(ok, what):
        out.append((bool(ok), '%s : %s' % (name, what)))

    def shoot(label):
        path = os.path.join(OUT, '%s_%02d.png' % (name, len(shots)))
        g.shot(path)
        shots.append((path, '%s %s' % (name, label)))

    def wait(modes, frames=900):
        """attend un des états ; passe les textes, avec une image de chacun"""
        for _ in range(frames):
            if g.m[0xcba0]:
                g.w(60)
                shoot('TX %02x' % g.m[0xcba2])
                for _ in range(8):
                    if not g.m[0xcba0]:
                        break
                    g.press('a', 40)
            elif g.m[MODE] in modes:
                return True
            else:
                g.w(1)
        return False

    def go(x, y):
        for _ in range(12):
            c = g.m[CURSOR]
            if c == y << 4 | x:
                return True
            b = ('right' if (c & 15) < x else 'left') if c & 15 != x else 'down' if c >> 4 < y else 'up'
            g.press(b, 6)
        return False

    g = Game()
    g.level(1, 'Ville')
    for _ in range(5):
        g.text_through()
        g.w(20)
    if ended:
        g.m[GLOBAL_FLAGS + FIN // 8] |= 1 << FIN % 8
    g.m[INV_A], g.m[INV_B] = 0x05, 0x03
    g.m[RUPEES], g.m[RUPEES + 1] = 0, 0
    g.warp(1, 0xac, 0x27)
    g.w(30)
    talked = False
    for x, y, b in ((7, 3, 'up'), (7, 1, 'down'), (8, 2, 'left'), (6, 2, 'right')):
        g.stand(x, y)
        g.press(b, 4)
        g.press('a', 30)
        if g.m[0xcba0]:
            talked = True
            break
    check(talked, 'le forain parle')
    g.choose(mode, 2)
    g.w(30)
    g.choose(1, 2)
    g.w(60)
    life = g.m[HEALTH]
    check(g.m[0xcc30] == 0xac and g.m[MENU], "l'écran s'ouvre")
    check(g.m[WHO] == who, 'Marine en %s' % ('mouette' if who else 'humaine'))
    scolded = False
    for i, (button, x, y) in enumerate(MOVES[mode]):
        if not wait((2,)):
            check(False, 'étape %d : elle attend Link' % g.m[STEP])
            break
        if i == 1:      # une erreur, d'abord : l'autre bouton
            go(x, y)
            g.press('b' if button == 'a' else 'a', 20)
            scolded = g.m[FACE] in (3, 4) and g.m[MODE] == 5
            wait((2,))
            check(scolded and g.m[STEP] == (2, 2)[mode], 'une erreur : elle râle, et la case attend toujours')
        if leave and i == 3:
            g.press('start', 8)
            break
        if not go(x, y):
            check(False, 'le cadre va en (%d, %d)' % (x, y))
            break
        if i in (3, 6):
            shoot('à Link')
        g.press(button, 8)
        if i in (0, 5):
            g.w(30)
            shoot('ouvert')
    if mode == 0:
        # la bombe
        boom = False
        for _ in range(900):
            if g.m[MODE] == 6 and g.m[FACE] == 6:
                boom = True
                break
            if g.m[0xcba0]:
                g.w(60)
                shoot('TX %02x' % g.m[0xcba2])
                for _ in range(8):
                    if not g.m[0xcba0]:
                        break
                    g.press('a', 40)
            g.w(1)
        g.w(12)
        shoot('BOUM')
        check(boom, 'BOUM')
    board = [g.m[5, BOARD + 16 * y + x] for y in range(5) for x in range(4)]
    if not leave:
        wait((7,))
        shoot('fini')
        check(g.m[MODE] == 7, 'toutes ses étapes (%d)' % (g.m[STEP] + 1))
        check(all(board), 'tout le champ est ouvert ou marqué')
    for _ in range(300):
        g.w(1)
        if not g.m[MENU] and g.m[0xcba0]:
            break
    g.w(50)
    shoot('chez le forain')
    check(g.m[0xcba0] and g.m[0xcba2] == 0x4b, 'le forain propose de nouveau le niveau (%02x)' % g.m[0xcba2])
    g.choose(3, 2)
    g.w(120)
    check(g.m[RUPEES] == 0 and g.m[RUPEES + 1] == 0 and g.m[HEALTH] == life, 'rien gagné, rien perdu')
    check(g.m[INV_A] == 0x05 and g.m[INV_B] == 0x03 and g.m[0xcc30] == 0xac, 'Link a ses objets, au même endroit')
    at = g.link()
    for b in ('left', 'down', 'right', 'up'):
        g.hold(b, 16)
        if g.link() != at:
            break
    check(g.link() != at, 'Link marche')
    g.stop()
    return out, shots


if __name__ == '__main__':
    with ProcessPoolExecutor(5) as ex:
        results = list(ex.map(play, RUNS))
    errors = 0
    for name, (out, shots) in zip(RUNS, results):
        for ok, what in out:
            print(('ok   ' if ok else 'RATÉ ') + what)
            errors += not ok
        sheet(shots, os.path.join(OUT, 'planche_%s.png' % name))
    print('\nTout est bon.' if not errors else '\n%d problème(s)' % errors)
    sys.exit(1 if errors else 0)
