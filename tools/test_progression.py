"""Test de l'écran de progression vers le 100 % (balladeTracker.s, MENU_BALLADE_PROGRESS) : la 4e
page du menu (Select depuis la 3e, ou B) ; Select : les options, puis la première ; un écran comme les secrets d'Ages : les couplets, les cœurs, les quarts trouvés, les
objets, les anneaux, les coffres, la chanson, le total ; A : retour au jeu.

Depuis le menu de test caché (6. Ville) ; puis un coffre de la Spirale marqué ouvert (drapeau $20 de
4:3f) et un anneau : les compteurs bougent ; les quarts de cœur notés un par un, jusqu'à 12. Enfin pendant un mini-boss (le Ghini géant) : le combat
continue où il en était (l'écran rechargeait la salle : portes fermées, Link figé pour toujours).

Usage : python tools/test_progression.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import Game, sheet
from make_map_marks import HEARTS

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
MENU, MENU_STATE, COUNTS = 0xcbcb, 0xcbcd, 0xcbb3   # wOpenedMenuType, wMenuActiveState, wTmpcbb3
PAGE = 0xcbcf   # wInventorySubmenu
errors, shots = [], []
g = Game()


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)


def shoot(name, label):
    path = os.path.join(OUT, name + '.png')
    g.shot(path)
    shots.append((path, label))


def tracker(tag):
    """Le menu, 4e page : l'écran de la progression (MENU_BALLADE_PROGRESS $0b) ; rend ses
    nombres (couplets, cœurs, quarts, objets, anneaux, coffres, chanson, pour cent) ; A : on
    revient où on était."""
    room = g.where()
    g.press('start', 6)
    g.w(60)
    for _ in range(2):
        g.press('select', 6)
        g.w(40)
    if tag == 'a':
        shoot('p01_menu', 'Le menu, 3e page')
    g.press('b' if tag == 'b' else 'select', 6)
    g.wait_until(lambda: g.m[MENU] == 0x0b and g.m[MENU_STATE] == 1, 400)
    check(g.m[MENU] == 0x0b, "%s : l'écran de la progression s'ouvre" % tag)
    got = [g.m[COUNTS + i] for i in range(8)]
    g.w(60)
    if tag == 'chanson':            # Select : les options, la première page, et le tour recommence
        g.press('select', 6)
        g.w(60)
        check(g.m[MENU] == 0x0d, 'Select : la page des options')
        g.press('select', 6)
        g.w(60)
        check(g.m[MENU] == 1 and g.m[PAGE] == 0, 'Select : la première page du menu')
        shoot('p03_retour', 'Select : la première page')
        for _ in range(3):
            g.press('select', 6)
            g.w(60)
        check(g.m[MENU] == 0x0b and [g.m[COUNTS + i] for i in range(8)] == got, 'trois fois Select : la progression')
    shoot('p02_%s' % tag, "L'écran de la progression (%s)" % tag)
    g.press('a', 8)
    g.wait_until(lambda: not g.m[MENU], 400)
    g.settled()
    g.w(40)
    check(g.where() == room and not g.m[MENU], '%s : A, retour au jeu (%d:%02x)' % ((tag,) + g.where()))
    return got


g.level(6, 'Ville')
g.text_through()
g.w(30)
a = tracker('a')
print('     ', a)
verses, hearts, pieces, items, rings, chests, song, pct = a
check(verses == bin(g.m[0xc6bf]).count('1'), 'les couplets (%d)' % verses)
check(hearts == g.m[0xc6ab] // 4, 'les cœurs (%d)' % hearts)
check(0 < pct < 100, 'le pour cent (%d)' % pct)

# Un coffre (la petite clé 1 de la Spirale, 4:3f) et un anneau (Force) de plus
g.m[0xc900 + 0x3f] |= 0x20
g.m[0xc616] |= 0x02               # wRingsObtained : POWER_RING_L1 ($01, le bit 1)
b = tracker('b')
print('     ', b)
check(b[5] == chests + 1, 'un coffre ouvert de plus (%s)' % b)
check(b[4] == rings + 1, 'un anneau de plus (%s)' % b)
check(b[7] > pct, 'le pour cent monte (%d -> %d)' % (pct, b[7]))

# La chanson du Palais Givré (GLOBALFLAG_BALLADE_CHANTE, $6e)
check(song == 0, 'la chanson : pas encore entendue')
g.m[0xc6d0 + 0x6e // 8] |= 1 << 0x6e % 8
c = tracker('chanson')
print('     ', c)
check(c[6] == 1 and c[7] > b[7], 'la chanson entendue compte (%d -> %d)' % (b[7], c[7]))

# Les quarts de cœur : chacun des 12 compte pour un (le bit qui dit « pris »)
flags = []
for _, name, mask, what in HEARTS:
    base, _, off = name.partition('+$')
    flags.append((Game.symbol(base)[1] + int(off or '0', 16), int(mask[1:], 16)))
check(len(flags) == 12, 'il y a 12 quarts de cœur (%d)' % len(flags))
check(pieces == sum(bool(g.m[a] & f) for a, f in flags), 'les quarts trouvés au départ (%d)' % pieces)
for a, f in flags:
    g.m[a] &= ~f & 0xff
seen = [tracker('quarts_0')[2]]
for n, (a, f) in enumerate(flags):
    g.m[a] |= f
    if n in (0, 8, 11):
        seen.append(tracker('quarts_%d' % (n + 1))[2])
check(seen == [0, 1, 9, 12], 'les quarts notés un par un : 0, 1, 9, 12 (%s)' % seen)

# Pendant un mini-boss : Link vient d'entrer chez le Ghini géant (4:18), il est au milieu de la salle
g.stop()
g = Game()
g.level(1, 'M-boss')
for _ in range(60):
    g.m[0xcc8f] = 2                 # (les deux torches de 4:16)
    g.w(2)
for _ in range(20):
    if g.where() == (4, 0x18):
        break
    g.clear_enemies()
    g.hold('up', 40)
g.w(500)
g.stand(6, 4)
before = (g.link(), [g.m[e + 1] for e in g.enemies()][:1], g.m[0xd084])
shoot('p03_combat', 'Le Ghini géant, avant')
tracker('combat')
shoot('p04_combat', 'Le Ghini géant, après')
after = (g.link(), [g.m[e + 1] for e in g.enemies()][:1])
check(before[1] == [0x70] and after[1] == [0x70], 'le mini-boss est toujours là')
check(g.m[0xd084] >= 0x09 and not g.m[0xcc8a] and not g.m[0xcc93], 'le combat continue (état %02x)' % g.m[0xd084])
y, x = g.link()
g.hold('left', 16)
g.hold('right', 16)
g.hold('down', 24)
check(g.link() != (y, x), 'Link a la main')

sheet(shots, os.path.join(OUT, 'planche.png'))
print()
print('Tout est bon.' if not errors else '%d problème(s) : %s' % (len(errors), '; '.join(errors)))
sys.exit(1 if errors else 0)
