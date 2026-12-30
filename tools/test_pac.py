"""PAC-LINK (code/ages/balladePac.s), la borne d'arcade de Tarkin (3:2b) : l'ouvrir, jouer, perdre, gagner, partir.
Usage : python tools/test_pac.py DOSSIER   (ROM=, SYM= : une autre ROM)"""
import io
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import Game, GLOBAL_FLAGS, sheet  # noqa: E402
import pacman  # noqa: E402

logging.disable(50)
OUT = os.path.abspath(sys.argv[1])
os.makedirs(OUT, exist_ok=True)
ROM = os.environ.get('ROM')
FIN, RUPEES, HEALTH, MENU, MUSIC, LEFT = 0x5d, 0xc6ad, 0xc6aa, 0xcbcb, 0xcc46, pacman.BASE + pacman.LEFT
errors, shots = [], []
g = Game(ROM) if ROM else Game()
m = g.pb.memory


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)


def shot(name):
    path = os.path.join(OUT, 'pac_%02d.png' % len(shots))
    g.shot(path)
    shots.append((path, name))


def purse():
    return int('%x%02x' % (g.m[RUPEES + 1], g.m[RUPEES]))


def screen():
    """Ce qu'on voit de la salle, sans la barre"""
    top = 0 if g.m[0x3ff0] else 16
    im = g.pb.screen.image.convert('RGB').crop((0, top, 160, top + 128))
    im.paste((0, 0, 0), (92, 56, 116, 84))      # (sans Tarkin, qui bouge)
    return im.tobytes()


def start():
    """Devant la borne : A, « Jouer »"""
    g.press('up', 6)
    g.press('a', 20)
    ok = g.text == 0x5cd0 and bool(g.m[0xcba0])
    g.choose(0, 2)
    for _ in range(200):
        g.w(1)
        if g.m[MENU] and pac.mode == pacman.READY and m[5, LEFT]:
            break
    g.w(50)
    return ok


def read():
    """Le texte jusqu'au bout, avec B : A rouvrirait la borne"""
    for _ in range(12):
        if not g.m[0xcba0]:
            break
        g.w(30)
        g.press('b', 4)
    g.w(30)


def until(mode, there=True):
    """Jusqu'à ce que le jeu soit dans cet état (ou n'y soit plus)"""
    for _ in range(600):
        if (pac.mode == mode) == there:
            return True
        g.w(1)
    return False


def closed():
    for _ in range(200):
        g.w(1)
        if not g.m[MENU] and g.m[0xcba0]:
            break
    return not g.m[MENU]


pac = pacman.Pac(g)
g.level(1, 'Ville')
for _ in range(5):
    g.text_through()
    g.w(20)
g.m[GLOBAL_FLAGS + FIN // 8] |= 1 << FIN % 8
g.warp(3, 0x2b, 0x55)
g.w(60)
g.route((2, 5), (2, 6))              # (Tarkin est en dessous : on le contourne)
g.hold('up', 20)
g.w(20)
shot('la borne')
before, items, link = screen(), bytes(m[0xc688:0xc68a]), g.link()
music, hearts = g.m[MUSIC], g.m[HEALTH]

# Ouvrir : la question, le compte à rebours ; personne ne bouge
check(start(), 'A devant la borne : elle propose une partie')
shot('trois, deux, un')
check([pac.b(k) for k in (pacman.LEVEL, pacman.LIVES, pacman.LEFT)] == [0, 3, 145], 'le premier labyrinthe, trois cœurs, 145 à ramasser')
place = [pac.actor(i)[:2] for i in range(5)]
g.w(30)
check([pac.actor(i)[:2] for i in range(5)] == place, 'pendant le compte à rebours, personne ne bouge')
until(pacman.PLAY)
fresh = io.BytesIO()
g.pb.save_state(fresh)


def again():
    fresh.seek(0)
    g.pb.load_state(fresh)


# Link marche tout seul, sans toucher à rien, et s'arrête contre un mur
x0 = pac.actor(0)[0]
g.w(20)
x1 = pac.actor(0)[0]
g.w(20)
check(x0 > x1 > pac.actor(0)[0], 'Link marche tout seul (%d, %d, %d)' % (x0, x1, pac.actor(0)[0]))
g.press('right', 2)
g.w(6)
check(pac.actor(0)[2] == 1, 'demi-tour tout de suite')
g.press('up', 2)            # (contre un mur : gardé jusqu'au prochain croisement)
g.w(2)
check(pac.actor(0)[2] == 1, 'une direction bouchée : il continue')
for _ in range(80):
    g.w(1)
    if pac.actor(0)[2] == 0:
        break
check(pac.actor(0)[2] == 0, 'au croisement, il tourne')

# Un rubis
again()
n, r = pac.b(pacman.LEFT), pac.rupees()
g.w(40)
check(n - pac.b(pacman.LEFT) == pac.rupees() - r > 0, 'chaque rubis ramassé compte')

# Un Lynel le touche : un cœur
again()
g.w(40)
for k in range(1, 5):
    g.m[(5, pacman.BASE + k * 16 + 5)] = 0      # (dans l'enclos)
g.m[(5, pacman.BASE + 16 + 5)] = 2
x, y = pac.actor(0)[:2]
g.m[(5, pacman.BASE + 16)], g.m[(5, pacman.BASE + 17)] = x, y
g.w(3)
check(pac.mode == pacman.CAUGHT, 'un Lynel le touche')
g.w(60)
shot('attrapé')
g.w(90)
check(pac.b(pacman.LIVES) == 2 and pac.mode == pacman.READY, 'un cœur de moins, on repart')
left = pac.b(pacman.LEFT)
check(left < 145, 'les rubis déjà pris ne reviennent pas')

# Le morceau de Triforce : ils ont peur, Link les bat, leurs yeux rentrent
again()
for k in range(1, 5):
    g.m[(5, pacman.BASE + k * 16 + 5)] = 0
g.m[(5, pacman.BASE)], g.m[(5, pacman.BASE + 1)], g.m[(5, pacman.BASE + 2)], g.m[(5, pacman.BASE + 3)] = 2 * 8 + 4, 15 * 8 + 4, 3, 0xff
for _ in range(40):
    g.w(1)
    if pac.b(pacman.PIECES):
        break
check(pac.b(pacman.PIECES) == 1 and pac.b(pacman.POWER) > 200, 'un morceau de Triforce : ils ont peur')
check(all(pac.actor(i)[4] for i in range(1, 5)), 'tous les quatre')
g.w(10)
shot('ils ont peur')
r = pac.rupees()
for i, gain in ((1, 5), (2, 10), (3, 20), (4, 50)):
    x, y = pac.actor(0)[:2]
    g.m[(5, pacman.BASE + i * 16 + 5)] = 2
    g.m[(5, pacman.BASE + i * 16)], g.m[(5, pacman.BASE + i * 16 + 1)] = x, y
    was = pac.rupees()
    g.w(2)
    if i == 2:
        g.w(6)
        shot('battu')
    got = pac.rupees() - was
    check(gain <= got <= gain + 1 and pac.actor(i)[3] == pacman.EYES, 'Lynel battu : %d rubis' % gain)
    g.w(45)
g.w(20)
shot('leurs yeux')
for _ in range(900):
    g.w(1)
    if all(pac.actor(i)[3] != pacman.EYES for i in range(1, 5)):
        break
check(all(pac.actor(i)[3] != pacman.EYES and not pac.actor(i)[4] for i in range(1, 5)), "leurs yeux rentrent à l'enclos ; ils en ressortent sans peur")

# Les couloirs : ni Link ni un Lynel ne passe dans un mur ; le jeu ne ralentit pas
again()
walls, slow, tick = [], [], [None]
rows = {}


def watch(p, t):
    if p.mode != pacman.PLAY:
        tick[0] = None
        return
    lev = p.b(pacman.LEVEL)
    if lev not in rows:
        rows[lev] = p.maze()
        g.w(2)
        shot('labyrinthe %d' % (lev + 1))
    for i in range(5):
        r, c = p.cell(i)
        if p.actor(i)[3] in (pacman.ROAM, pacman.EYES) and rows[lev][r][c] >= 3 or i == 0 and rows[lev][r][c] >= 3:
            walls.append((lev, i, r, c))
    f = g.m[0xcc00]
    if tick[0] is not None:
        slow.append(1 - ((f - tick[0]) & 255))      # (0, ou 1 puis -1 : le compteur avance à la limite de deux images)
    tick[0] = f


had = purse()
result, lost, spent, rupees = pacman.play(g, 'adroit', 2, watch, endless=True)
check(result == 1, 'un joueur adroit finit les trois labyrinthes (%s cœurs perdus, %d s)' % (sum(lost), sum(spent) // 60))
check(not walls, 'personne ne passe dans les murs %s' % walls[:3])
check(sum(slow) < len(slow) / 500, 'le jeu ne ralentit pas (%d images de retard sur %d)' % (sum(slow), len(slow)))
check(sorted(rows) == [0, 1, 2], 'trois labyrinthes différents')
check(closed(), 'fini : retour chez Tarkin')
check(g.text == 0x5cd2, 'la borne félicite')
g.w(60)
shot('gagné')
read()
g.w(60)
check(purse() == min(999, had + rupees), 'les rubis dans la bourse (%d)' % rupees)
shot('la maison')
check(screen() == before, 'la maison comme avant')
now, was = (bytes(m[0xc688:0xc68a]), g.link(), g.m[MUSIC], g.m[HEALTH]), (items, link, music, hearts)
check(now == was, 'les objets, Link, la musique et les cœurs aussi (%s, %s)' % (was, now))

# Perdre
check(start(), 'une autre partie')
for _ in range(3):
    until(pacman.PLAY)
    g.m[(5, pacman.BASE + 16 + 5)] = 2
    x, y = pac.actor(0)[:2]
    g.m[(5, pacman.BASE + 16)], g.m[(5, pacman.BASE + 17)] = x, y
    until(pacman.CAUGHT)
    until(pacman.CAUGHT, False)
check(closed() and g.text == 0x5cd1, 'trois cœurs perdus : la borne le dit')
g.w(60)
shot('perdu')
read()
g.w(30)

# Partir avec Start, puis marcher
start()
until(pacman.PLAY)
g.w(30)
had, got = purse(), pac.rupees()
g.press('start', 4)
for _ in range(120):
    g.w(1)
    if not g.m[MENU]:
        break
g.w(60)
check(not g.m[MENU] and not g.m[0xcba0], 'Start : on s\'en va')
check(purse() == min(999, had + got), 'avec les rubis déjà ramassés (%d + %d)' % (had, got))
g.hold('down', 20)
check(g.link()[0] > link[0], 'Link peut marcher')
shot('sorti')
sheet(shots, os.path.join(OUT, 'pac.png'))
print('\nTout est bon.' if not errors else '\n%d problème(s)' % len(errors))
