"""Les énigmes de blocs des donjons, jouées comme un joueur (Link pousse, marche, vise).

  cube     4:3b  le Coffre à Jouets : le cube qui roule, le bleu dessus -> la carte
  reflet   5:3a  le Récif Murmurant : les statues de couleur, reflet de la gauche -> la boussole
  dalles   4:b2  la Forge Endormie : le cœur gelé, d'un seul trait -> la carte
  diamant  5:7c  la Cathédrale des Échos : le diamant échangé deux fois, sur le bouton -> des rubis
(dans cube et reflet : ni un cube ni une statue ne se pousse dans l'ouverture d'une porte)

Pour chacune : d'abord une mauvaise réponse (rien ne se passe), sortir et revenir (tout est à sa
place), puis la bonne, le coffre, et la salle quand on y revient.

Usage : python tools/test_enigmes.py DOSSIER [noms]   (ROM=chemin)
"""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import Game, sheet

OUT = sys.argv[1]
ONLY = sys.argv[2:]
os.makedirs(OUT, exist_ok=True)
DIRS = {'h': (-1, 0, 'up'), 'b': (1, 0, 'down'), 'g': (0, -1, 'left'), 'd': (0, 1, 'right')}
CUBE_COLOR, CUBE_POS = 0xccad, 0xccae
errors, shots = [], []
g = None


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        print('     ', g.describe())
        g.shot(os.path.join(OUT, 'rate_%02d.png' % len(errors)))
    return ok


def shoot(name, label):
    path = os.path.join(OUT, name + '.png')
    g.shot(path)
    shots.append((path, label))


def cell():
    y, x = g.link()
    return (y + 4) >> 4, x >> 4       # (ses pieds)


def solid(r, c):
    return g.m[0xce00 + r * 16 + c] & 0x0f or g.tile(r * 16 + c) in (0xf3, 0xf4, 0xf5, 0xf6, 0xfa, 0xfc)


def walk(target, avoid=()):
    """Aller à une case par un vrai chemin (sans traverser les blocs)."""
    start = cell()
    prev, queue = {start: None}, collections.deque([start])
    while queue and target not in prev:
        r, c = queue.popleft()
        for dy, dx, _ in DIRS.values():
            n = (r + dy, c + dx)
            if 1 <= n[0] <= 9 and 1 <= n[1] <= 13 and n not in prev and n not in avoid and not solid(*n):
                prev[n] = (r, c)
                queue.append(n)
    if target not in prev:
        return False
    path, n = [], target
    while n:
        path.append(n)
        n = prev[n]
    for r, c in reversed(path):
        g.stand(r, c)
    return cell() == target


def tiles(*values):
    return {(p >> 4, p & 15): g.tile(p) for p in range(0x11, 0xa0) if g.tile(p) in values}


def push(block, d, where):
    """Pousser le bloc (sa case) d'une case. where() = la case du bloc maintenant."""
    dy, dx, key = DIRS[d]
    if not walk((block[0] - dy, block[1] - dx)):
        return False
    goal = (block[0] + dy, block[1] + dx)
    g.pb.button_press(key)
    g.wait_until(lambda: where() != block, 90)
    g.pb.button_release(key)
    g.wait_until(lambda: where() == goal, 60)
    g.w(24)
    return where() == goal


def back_in(room, other, pos):
    """Sortir (téléporté dans une autre salle) et revenir."""
    g.warp(*other)
    g.warp(room[0], room[1], pos)
    g.w(40)
    g.text_through()


def cube():
    global g
    g = Game()
    g.level(2, 'Donjon')
    g.text_through()
    g.warp(4, 0x3b, 0x51)
    check(g.wait_text(240), 'cube : Marine explique')
    shoot('cube1', 'Le cube qui roule')
    g.text_through()
    g.w(20)
    shoot('cube2', 'La salle du cube')
    where = lambda: (g.m[CUBE_POS] >> 4, g.m[CUBE_POS] & 15)
    check(where() == (5, 3) and g.m[CUBE_COLOR] & 0x7f == 2, 'cube : posé en (5,3), le bleu dessus')

    def play(moves):
        for d in moves:
            if not push(where(), d, where):
                return False
        return True
    check(play('hhdddddddbb'), 'cube : le chemin direct (%s)' % (where(),))
    check(where() == (5, 10), 'cube : sur sa case')
    shoot('cube3', 'Le mauvais côté : pas de coffre')
    check(g.tile(0x27) == 0xa0, 'cube : pas de coffre (couleur %02x)' % g.m[CUBE_COLOR])
    back_in((4, 0x3b), (4, 0x3a, 0x5c), 0x51)
    check(where() == (5, 3), 'cube : revenu à sa place')
    # contre la porte de gauche : jamais dedans
    for d in 'hhggbb':
        push(where(), d, where)
    check(where() == (5, 1), 'cube : devant la porte %s' % (where(),))
    check(not push(where(), 'g', where), "cube : il n'entre pas dans la porte")
    back_in((4, 0x3b), (4, 0x3a, 0x5c), 0x51)
    check(play('hhhdbddddddbb'), 'cube : le détour par le haut')
    g.w(60)
    shoot('cube4', 'Le bleu dessus : la carte !')
    check(g.tile(0x27) == 0xf1, 'cube : le coffre apparaît')
    check(walk((3, 7)) and g.open_chest(2, 7), 'cube : la carte')
    back_in((4, 0x3b), (4, 0x3a, 0x5c), 0x51)
    check(g.tile(0x27) == 0xf0, 'cube : le coffre reste ouvert')
    g.stop()


def reflet():
    global g
    g = Game()
    g.level(3, 'Donjon')
    g.text_through()
    g.warp(5, 0x3a, 0x5d)
    shoot('reflet1', 'Le reflet')
    names = {'R': 0x2c, 'J': 0x2d, 'B': 0x2e}
    where = lambda t: (lambda: next((k for k in tiles(t) if k[1] > 7), None))
    # la pancarte
    walk((8, 13))
    g.hold('up', 14)
    g.press('a', 20)
    check(g.m[0xcba0] != 0, 'reflet : la pancarte')
    g.w(60)
    shoot('reflet2', 'La pancarte')
    g.text_through()

    def play(moves):
        for m in moves.split():
            w = where(names[m[0]])
            if not push(w(), m[1], w):
                print('      poussée ratée', m, w())
                return False
        return True
    # le modèle, à gauche de l'eau : on y nage, mais il ne bouge pas
    back_in((5, 0x3a), (5, 0x3b, 0x51), 0x91)
    for name, block, moves in (('rouge', (3, 3), 'hb'), ('jaune', (6, 2), 'dg'), ('bleue', (5, 4), 'dh')):
        value = g.tile(block[0] * 16 + block[1])
        for d in moves:
            here = lambda: block if g.tile(block[0] * 16 + block[1]) == value else None
            check(not push(block, d, here) and here() == block, 'reflet : la %s du modèle ne bouge pas (%s)' % (name, d))
    back_in((5, 0x3a), (5, 0x3b, 0x51), 0x5d)
    # devant la porte : jamais dedans
    check(play('Jd Jd Jb Jb Jb'), 'reflet : la jaune vers la porte')
    check(where(0x2d)() == (5, 13), 'reflet : devant la porte %s' % (where(0x2d)(),))
    check(not play('Jd'), "reflet : elle n'entre pas dans la porte")
    back_in((5, 0x3a), (5, 0x3b, 0x51), 0x5d)
    check(where(0x2d)() == (2, 11), 'reflet : revenue à sa place')
    check(play('Rd Rh Rg Jd Jb Jb Jb Jb'), 'reflet : la rouge, puis la jaune')
    check(g.tile(0x2d) == 0xa0, 'reflet : pas encore de coffre')
    check(play('Bd'), 'reflet : la bleue')
    g.w(60)
    shoot('reflet3', 'Le reflet est juste')
    check(g.tile(0x2d) == 0xf1, 'reflet : le coffre apparaît')
    check(walk((3, 13)) and g.open_chest(2, 13), 'reflet : la boussole')
    back_in((5, 0x3a), (5, 0x3b, 0x51), 0x5d)
    check(g.tile(0x2d) == 0xf0, 'reflet : le coffre reste ouvert')
    g.stop()


def dalles():
    global g
    g = Game()
    g.level(4, 'Donjon')
    g.text_through()
    g.warp(4, 0xb2, 0x51)
    check(g.wait_text(240), 'dalles : Marine explique')
    g.text_through()
    g.w(20)
    shoot('dalles1', 'Le cœur gelé')
    check(g.tile(0x76) == 0x9e, 'dalles : on part de la jaune, la pointe du cœur')
    good = [(7, 6), (7, 7), (6, 7), (5, 7), (5, 6), (6, 6), (6, 5), (5, 5), (5, 4), (4, 4), (4, 3), (3, 3),
            (3, 4), (2, 4), (2, 5), (3, 5), (4, 5), (4, 6), (3, 6), (3, 7), (4, 7), (4, 8), (3, 8), (2, 8),
            (2, 9), (3, 9), (3, 10), (4, 10), (4, 9), (5, 9), (5, 8), (6, 8)]
    g.route((8, 1), (8, 6))
    for r, c in good[:4] + [(4, 7), (3, 7), (3, 6), (4, 6)]:
        g.stand(r, c)
    shoot('dalles2', 'Un mauvais tracé')
    check(g.tile(0x5b) != 0xf1, 'dalles : mauvais tracé, pas de coffre')
    back_in((4, 0xb2), (4, 0xb1, 0x59), 0x51)
    g.clear_enemies()
    check(len(tiles(0x9f)) == 31, 'dalles : refroidies (%d bleues)' % len(tiles(0x9f)))
    g.route((8, 1), (8, 6))
    for r, c in good:
        g.stand(r, c)
    g.w(60)
    shoot('dalles3', "Le cœur réchauffé d'un seul trait")
    check(len(tiles(0x9d)) == 32, 'dalles : le cœur est tout rouge (%d)' % len(tiles(0x9d)))
    check(g.tile(0x5b) == 0xf1, 'dalles : le coffre apparaît')
    g.route((8, 8), (8, 11))
    check(g.open_chest(5, 11), 'dalles : la carte')
    back_in((4, 0xb2), (4, 0xb1, 0x59), 0x51)
    shoot('dalles4', 'Au retour, il est toujours rouge')
    check(len(tiles(0x9d)) == 32 and not tiles(0x9e) and g.tile(0x5b) == 0xf0, 'dalles : au retour, le cœur est rouge, le coffre ouvert')
    g.stop()


def diamant():
    global g
    g = Game()
    g.level(5, 'Donjon')
    g.text_through()
    g.warp(5, 0x7c, 0x97)
    check(g.wait_text(240), 'diamant : Marine explique')
    g.text_through()
    g.w(20)
    shoot('diamant1', 'Le bouton et le diamant')

    def hook(direction):
        g.face(direction)
        g.m[0xc688] = 0x0a
        g.press('b', 10)
        g.w(110)
    g.m[Game.symbol('wSwitchHookLevel')[1]] = 1    # (celui du jeu : il porte à cinq cases)
    g.stand(5, 8, y_first=True)
    hook('left')
    check(cell() == (5, 4), "diamant : le Grappin-Écho échange (Link en %s)" % (cell(),))
    g.stand(5, 3)
    g.w(20)
    shoot('diamant2', 'Link sur le bouton')
    check(g.tile(0x3b) == 0xf1, 'diamant : Link sur le bouton, le coffre est là')
    g.stand(5, 4)
    g.w(60)
    check(g.tile(0x3b) != 0xf1, 'diamant : il descend, plus de coffre')
    g.stand(5, 3)
    hook('right')
    g.w(40)
    shoot('diamant3', 'Le diamant sur le bouton')
    check(cell()[1] >= 8, 'diamant : Link est revenu (%s)' % (cell(),))
    check(g.tile(0x53) == 0xdb, 'diamant : posé sur le bouton (%02x)' % g.tile(0x53))
    check(g.tile(0x3b) == 0xf1, 'diamant : le coffre reste')
    check(g.open_chest(3, 11), 'diamant : les rubis')
    g.stop()


TESTS = (cube, reflet, dalles, diamant)
unknown = set(ONLY) - {f.__name__ for f in TESTS}
if unknown:
    sys.exit('Énigme inconnue : ' + ', '.join(sorted(unknown)))
for f in TESTS:
    if not ONLY or f.__name__ in ONLY:
        f()
sheet(shots, os.path.join(OUT, 'planche.png'))
print('\n%d erreur(s)' % len(errors) if errors else '\nTout est bon.')
sys.exit(1 if errors else 0)
