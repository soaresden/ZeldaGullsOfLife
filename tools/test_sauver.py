"""Sauvegarder et Quitter, puis mourir, à CHAQUE point de retour du jeu : on entre par chaque porte à
nous (tools/check_warps.py) et par l'entrée de chaque donjon, on sauvegarde (Start+Select), on quitte,
on recharge le fichier : Link doit revenir à cet endroit, libre de bouger, sans rien avoir perdu.
Ensuite il meurt (« Continuer ») : même contrôle.

Usage : python tools/test_sauver.py DOSSIER_CAPTURES   (ROM=chemin)
"""
import concurrent.futures as cf
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_warps
from debug_menu import HEALTH, INV_A, INV_B, MAX_HEALTH, TEXT_ACTIVE, Game

RESPAWN = 0xc62b          # wDeathRespawnBuffer
SAVED = list(range(0xc600, 0xcb00))
# ce qui change tout seul : horloge, morts, point de retour, hasard, vie
FREE = set(range(0xc600, 0xc6a0)) - set(range(0xc69a, 0xc6a0))


def points():
    seen, out = set(), []
    for s, d in check_warps.ours()[0]:
        if d not in seen:
            seen.add(d)
            out.append(d)
    # l'auberge n'a pas de plan chez nous : sa sortie, à la main
    out.append(next(d for d in check_warps.destinations().values() if d[:3] == (1, 0x9a, 0x45)))
    return sorted(set(out))


def control(g, limit=900):
    """Attendre que Link ait la main (en passant les textes) ; False s'il ne l'a jamais."""
    quiet = 0
    for _ in range(limit // 5):
        g.w(5)
        if g.m[TEXT_ACTIVE]:
            g.press('a', 10)
            quiet = 0
        elif g.m[0xcc8a] & 0x81 or g.m[0xcd00] & 0x0e:   # (les autres bits : ennemis, objets)
            quiet = 0
        else:
            quiet += 1
            if quiet > 12:
                return True
    return False


def enter(g, d):
    table = check_warps.destinations()
    index = next(k for k, v in table.items() if v[:len(d)] == d)
    for i, v in enumerate((index[0], index[1], 0x00, 0x00, 0x03)):
        g.m[0xcc47 + i] = v
    g.w(40)


def moves(g):
    """De combien de pixels Link bouge, au mieux, dans une des quatre directions."""
    best = 0
    for b in ('down', 'up', 'left', 'right'):
        y, x, room = *g.link(), g.where()
        g.hold(b, 24)
        g.w(4)
        if g.where() != room:
            return 99
        best = max(best, abs(g.link()[0] - y) + abs(g.link()[1] - x))
    return best


def boot(g):
    """Écran titre, choix du fichier, reprise."""
    g.w(900)
    g.press('start', 150)
    g.press('start', 60)
    g.press('a', 60)
    g.press('a', 60)
    return control(g)


def quit_game(g, option):
    g.pb.button_press('start')
    g.pb.button_press('select')
    g.w(6)
    g.pb.button_release('start')
    g.pb.button_release('select')
    g.w(90)
    for _ in range(option):
        g.press('down', 20)
    g.press('a', 60)


def one(args):
    d, out = args
    group, room, pos, param, kind = d
    name = '%d:%02x@%02x' % (group, room, pos)
    lines, bad = [], 0

    def check(ok, text):
        nonlocal bad
        if not ok:
            bad += 1
            g.shot(os.path.join(out, name.replace(':', '_').replace('@', '_') + '_%d.png' % bad))
        lines.append('%s %s : %s' % ('ok  ' if ok else 'RATÉ', name, text))
    g = Game()
    g.level(8, 'Ville')
    g.text_through()
    # Rien dans les mains : le robot appuie sur A ; et un vrai point de retour avant (le menu de test
    # laisse le sien, que le jeu refuse) : sorti de l'auberge
    g.m[INV_A] = g.m[INV_B] = 0
    enter(g, (1, 0x9a, 0x45))
    control(g)
    # Entrer comme par la porte : la position ff = par le bord (9 = en bas, f = en haut)
    enter(g, d)
    check(control(g), 'entré ; %d:%02x' % g.where())
    respawn = tuple(g.m[RESPAWN + i] for i in range(6))
    here = g.where()
    before = {a: g.m[a] for a in SAVED if a not in FREE}
    quit_game(g, 2)
    check(boot(g), 'rechargé : Link a la main')
    # (sauvegarder dans le Songe : Link se réveille au même endroit, dans le Réel)
    awake = {0: 1, 2: 3}.get(respawn[0], respawn[0])
    check(g.where() in (respawn[:2], (awake, respawn[1])), 'le fichier rouvre en %d:%02x (sauvé en %d:%02x, retour prévu %d:%02x)' % (g.where() + here + respawn[:2]))
    n = moves(g)
    check(n >= 8, 'après avoir quitté, Link bouge (%d px) en %d:%02x, %s' % ((n,) + g.where() + (g.link(),)))
    lost = [a for a, v in before.items() if g.m[a] != v and a not in (HEALTH, HEALTH + 1)]
    if lost:
        lines.append('     changé : ' + ' '.join('%04x:%02x>%02x' % (a, before[a], g.m[a]) for a in lost[:12]))
    # Mourir
    g.text_through()
    control(g, 200)
    respawn = tuple(g.m[RESPAWN + i] for i in range(6))
    g.m[HEALTH] = 0
    g.w(500)
    g.press('a', 60)
    g.w(120)
    check(control(g), 'mort, Continuer : Link a la main')
    check(g.where() == respawn[:2], 'mort : retour en %d:%02x (prévu %d:%02x)' % (g.where() + respawn[:2]))
    n = moves(g)
    check(n >= 8 and g.m[HEALTH] > 0, 'mort : Link bouge (%d px), vie %d' % (n, g.m[HEALTH]))
    g.stop()
    return bad, lines


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    todo = points()
    if len(sys.argv) > 2:
        todo = [d for d in todo if '%d:%02x' % d[:2] in sys.argv[2:]]
    total = 0
    with cf.ProcessPoolExecutor(8) as ex:
        for bad, lines in ex.map(one, [(d, out) for d in todo]):
            total += bad
            print('\n'.join(l for l in lines if not l.startswith('ok') or len(todo) < 6))
    print('%d points de retour : %s' % (len(todo), 'Tout est bon.' if not total else '%d raté(s)' % total))
    sys.exit(1 if total else 0)


if __name__ == '__main__':
    main()
