"""La salle secrète (5:ef) : le music test et le sound test. Chaque son est joué ; -1 depuis le premier
mène au dernier vrai son (plus loin, la table des sons est finie : le jeu plantait).

Usage : python tools/test_sons.py DOSSIER   (ROM=chemin)
"""
import concurrent.futures as cf
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import Game
from test_sauver import control

# (l'appareil, le premier et le dernier son, la part à jouer)
RANGES = ((0x4b, 0x01, 0x4b), (0x4a, 0x4c, 0xd6))
JOBS = [(sub, lo, hi, a, min(hi, a + 27)) for sub, lo, hi in RANGES for a in range(lo, hi + 1, 28)]


def job(args):
    sub, lo, hi, first, last = args
    g = Game()
    g.level(8, 'Ville')
    g.text_through()
    m = g.m
    g.warp(5, 0xef, 0x77)
    control(g)
    p = next(p for p in range(0xd040, 0xe000, 0x100) if m[p] and m[p + 1] == 0xed and m[p + 2] == sub)
    m[0xd00b], m[0xd00d] = m[p + 0x0b] + 14, m[p + 0x0d]
    g.face('up')
    g.press('a', 20)
    lines = []

    def check(ok, text):
        lines.append(('ok   ' if ok else 'RATÉ ') + 'appareil %02x : ' % sub + text)
        return ok
    if first == lo:
        g.choose(1, 4)                  # -1 depuis le premier : le dernier
        g.w(20)
        check(m[p + 0x30] == hi, '-1 depuis le premier : %02x (prévu %02x)' % (m[p + 0x30], hi))
        g.choose(2, 4)                  # Jouer
        g.w(20)
        g.choose(0, 4)                  # +1 : le premier
        g.w(20)
        check(m[p + 0x30] == lo, '+1 depuis le dernier : %02x' % m[p + 0x30])
    g.w(30)
    m[p + 0x30] = first
    for n in range(first, last + 1):
        frame = m[0xcc00]
        g.choose(2, 4)
        g.w(90)
        if m[0xcc00] == frame:
            check(False, 'le son %02x plante le jeu' % n)
            break
        g.choose(0, 4)
        g.w(12)
    else:
        g.choose(3, 4)
        check(control(g, 300), 'sons %02x à %02x joués, Link a la main' % (first, last))
    g.stop()
    return lines


def main():
    with cf.ProcessPoolExecutor(4) as ex:
        lines = [l for r in ex.map(job, JOBS) for l in r]
    print('\n'.join(lines))
    bad = sum(l.startswith('RATÉ') for l in lines)
    print('Tout est bon.' if not bad else '%d raté(s)' % bad)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
