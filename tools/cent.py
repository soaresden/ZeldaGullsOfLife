"""Le 100 % pour de vrai, dans la partie finie de tools/aventure.py (20_epilogue.state) : tout ce qui
manque après l'histoire se gagne en jouant (les jeux du forain, les quarts de cœur, les coffres), puis
la bague de Marine, l'écran de progression, la salle secrète et le second générique.

Rien ne s'écrit dans la mémoire (ni objet, ni drapeau, ni vie, ni « gagné »), sauf deux raccourcis :
aller d'un lieu à l'autre (Game.warp) et mettre un objet sur A ou B (un échange, comme au menu) ; et la
Master Sword que lui donne test_prison.py, rendue au départ. Le robot lit où sont les bombes et les monstres du forain.

Chaque étape finit par DOSSIER/<n>_<nom>.state ; on repart de là.

Usage : ROM=... SYM=... python tools/cent.py DOSSIER PARTIE_FINIE.state [ETAPE...]
"""
import collections
import io
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chariot
import debug_menu
from debug_menu import HEALTH, INV_A, INV_B, MAX_HEALTH, ROOM_FLAGS, TEXT_ACTIVE, Game

OUT, START = sys.argv[1], sys.argv[2]
ASKED = sys.argv[3:]
os.makedirs(OUT, exist_ok=True)
sym = lambda name: Game.symbol(name)[1]
SWORD, BOMBS, FLUTE, SHOVEL, SWITCH_HOOK, LANTERN = 0x05, 0x03, 0x0e, 0x15, 0x0a, 0x11
BRACELET, FEATHER = 0x16, 0x17
FORCE, ARMURE, TORNADE, CAMELEON, BAGUE = 0x01, 0x04, 0x16, 0x38, 0x33
CHESTS = [tuple(int(x, 16) for x in r) for r in re.findall(
    r'\.db \$(\w\w), \$(\w\w)\s*$', open(os.path.join(HERE, '..', 'oracles-disasm', 'code', 'ages',
                                                      'balladeTrackerChests.s'), encoding='utf-8').read(), re.M)]
HEARTS = {(5, 0xd2): 0x20, (1, 0x20): 0x20, (0, 0x62): 0x20, (1, 0x74): 0x40, (1, 0x89): 0x40, (1, 0xac): 0x80,
          (5, 0xea): 0x80, (5, 0xee): 0x80, (1, 0xb3): 0x02, (1, 0x3b): 0x20, (5, 0xb2): 0x40}
g, m, errors = None, None, []
GO_ON = False                               # (tools/avec_marine.py : continuer après un raté)


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        print('     ', g.describe(), 'texte %04x' % g.text if m[TEXT_ACTIVE] else '')
        g.shot(os.path.join(OUT, 'rate_%02d.png' % len(errors)))
    return ok


def shoot(name):
    g.shot(os.path.join(OUT, name + '.png'))


def equip(slot, item):
    """Mettre un objet sur A ou B : l'échanger avec sa place dans l'inventaire, comme au menu."""
    slots = [INV_B + i for i in range(18)]
    if m[slot] == item:
        return
    place = next(i for i in slots if m[i] == item)
    m[place], m[slot] = m[slot], item


def ring(r):
    return bool(m[0xc616 + r // 8] >> (r % 8) & 1)


def quarters():
    return m[MAX_HEALTH] + m[0xc6ac]


def missing():
    chests = ['%d:%02x' % r for r in CHESTS if not g.room_flags(*r) & 0x20]
    hearts = ['%d:%02x' % r for r, f in HEARTS.items() if not g.room_flags(*r) & f]
    return chests, hearts


def lift(pos, direction):
    """Soulever le rocher devant Link (A, puis tirer vers soi), et le jeter."""
    back = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}[direction]
    before = g.tile(pos)
    for _ in range(3):                       # (Marine lui parle à ce moment-là : on recommence)
        g.text_through()
        g.hold(direction, 10)
        g.pb.button_press('a')
        g.w(4)
        g.hold(back, 40)
        g.pb.button_release('a')
        g.w(40)
        if m[TEXT_ACTIVE]:
            continue
        g.press('a', 40)
        if g.tile(pos) != before:
            break
    return check(g.tile(pos) != before, 'le rocher est soulevé (%02x -> %02x)' % (before, g.tile(pos)))


def jump(*keys):
    """Un saut avec la Plume (en A), en poussant dans une direction."""
    for k in keys:
        g.pb.button_press(k)
    g.w(2)
    g.pb.button_press('a')
    g.w(4)
    g.pb.button_release('a')
    g.w(28)
    for k in keys:
        g.pb.button_release(k)
    g.w(60)


def texts(times=8):
    """Lire tous les textes qui s'enchaînent."""
    for _ in range(times):
        g.text_through()
        g.w(30)


def answers(*choices):
    """Lire, en répondant aux boîtes à choix dans l'ordre."""
    choices = list(choices)
    for _ in range(60):
        if not m[TEXT_ACTIVE]:
            g.w(20)
            if not m[TEXT_ACTIVE]:
                return
        if m[0xcba1] == 1 and choices:
            g.w(40)
            for _ in range(choices.pop(0)):
                g.hold('right', 6)
                g.w(16)
            g.press('a', 20)
            g.w(20)
            continue
        g.press('a', 20)


def visit(group, room, pos):
    g.warp(group, room, pos)
    g.settled()
    g.w(40)
    g.text_through()


def walk(target, avoid=()):
    """Aller à une case (ligne, colonne) en contournant les murs."""
    solid = lambda r, c: m[0xce00 + r * 16 + c] & 0x0f or g.tile(r * 16 + c) in (0xf3, 0xf4, 0xf5, 0xf6, 0xfa, 0xfc)
    cell = lambda: ((g.link()[0] + 4) >> 4, g.link()[1] >> 4)
    start = cell()
    big = m[0xcc2d] >= 4
    prev, queue = {start: None}, collections.deque([start])
    while queue and target not in prev:
        r, c = queue.popleft()
        for n in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            inside = 0 <= n[0] <= (10 if big else 7) and 0 <= n[1] <= (14 if big else 9)
            if inside and n not in prev and n not in avoid and not solid(*n):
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


def chest(group, room, row, col):
    """Le coffre (ligne, colonne) de la salle : par en dessous."""
    for _ in range(3):                       # (un monstre l'a bousculé : on y retourne)
        walk((row + 1, col))
        g.open_chest(row, col)
        texts(3)
        if g.room_flags(group, room) & 0x20:
            break
    return check(bool(g.room_flags(group, room) & 0x20), 'le coffre de %d:%02x' % (group, room))


# --- Le forain (1:ac) : l'arène du Creuse-Rubis et du Mamono (5:ea) -------------------------------------
ROWS, COLS = 8, 13
PLAYING, LEFT, FLOOD, SHOWN, HURT, MY_LEVEL = 0xc584, 0xc583, 0xc59a, 0xc585, 0xc599, 0xc580
pos = lambda i: ((i // COLS + 2) << 4) | (i % COLS + 1)
dug = lambda i: g.tile(pos(i)) != 0x12


def barker(*choices):
    """Parler au forain : (jeu, niveau)."""
    visit(1, 0xac, 0x27)
    g.goto(0x28, None)
    g.goto(None, 0x78)
    g.goto(0x28, None)
    g.face('down')
    g.press('a', 30)
    before = g.rupees()
    answers(*choices)
    g.w(250)
    print('      le forain : %d -> %d rubis, %s' % (before, g.rupees(), g.describe()))


def levels():
    return [(m[0xcfc0 + i // 2] >> 4) if i & 1 else (m[0xcfc0 + i // 2] & 15) for i in range(ROWS * COLS)]


def dig(i):
    g.wait_until(lambda: not m[FLOOD], 300)
    row, col = i // COLS + 2, i % COLS + 1
    g.goto(None, col * 16 + 8)
    g.goto((row - 1) * 16 + 8, None)
    g.goto(None, col * 16 + 8)
    g.face('down')
    g.press('a', 30)
    for _ in range(40):
        if not m[SHOWN] and not m[TEXT_ACTIVE]:
            break
        g.text_through()
        g.w(10)


def leave_arena():
    g.goto(None, 0x78)
    g.goto(0x18, None)
    for _ in range(10):
        g.hold('up', 8)
        if g.where() == (1, 0xac):
            break
    g.w(200)
    texts(3)
    return check(g.where() == (1, 0xac), 'retour chez le forain')


def barker_chest(x, where, flag, what):
    """Le coffre du forain, en x : en passant par la gauche."""
    before = quarters()
    g.goto(0x28, None)
    g.goto(None, 0x18)
    g.goto(0x68, None)
    g.goto(None, x)
    g.goto(0x58, None)
    g.face('up')
    g.press('a', 30)
    texts(6)
    check(quarters() == before + 1 and g.room_flags(*where) & flag, '%s : le quart de cœur (%d -> %d)' % (what, before, quarters()))


def creuse():
    barker(0, 2)
    check(g.where() == (5, 0xea) and m[0xcdf6] == 1 and m[0xc590] == 0, 'le Creuse-Rubis, en Difficile')
    answers()
    dig(3 * COLS + 6)
    lv = levels()
    check(sum(map(bool, lv)) == 20, '20 bombes')
    for i in range(ROWS * COLS):
        if not lv[i] and not dug(i) and m[PLAYING] == 1:
            dig(i)
    g.w(30)
    check(m[PLAYING] == 2 and m[LEFT] == 0, 'toutes les cases sûres : gagné')
    texts()
    shoot('creuse')
    check(ring(CAMELEON), "l'Anneau Caméléon")
    leave_arena()
    barker_chest(0x28, (1, 0xac), 0x80, 'le coffre à la bombe')


def mamono():
    barker(1, 2)
    check(g.where() == (5, 0xea) and m[0xcdf6] == 1, 'le Mamono, en Difficile')
    answers()
    dig(3 * COLS + 6)
    lv = levels()
    print('      monstres par niveau :', [lv.count(k) for k in range(1, 6)])
    for i in range(ROWS * COLS):
        if not lv[i] and not dug(i):
            dig(i)
    # du plus faible au plus fort, jamais au-dessus du niveau de Link
    todo = sorted((v, i) for i, v in enumerate(lv) if v)
    for v, i in todo:
        if m[PLAYING] != 1:
            break
        dig(i)
        if m[HURT]:
            print('      blessé par un niveau %d (Link niveau %d)' % (v, m[MY_LEVEL]))
            break
    g.w(30)
    check(m[PLAYING] == 2 and m[LEFT] == 0 and not m[HURT], 'tous les monstres, sans une égratignure (Link niveau %d)' % m[MY_LEVEL])
    texts()
    shoot('mamono')
    check(ring(TORNADE), "l'Anneau Tornade")
    leave_arena()
    barker_chest(0x48, (5, 0xea), 0x80, 'le coffre au monstre')


# --- Le grand huit des Lynels : le robot joue vraiment (les flèches et l'épée) --------------------------
def lynels():
    """Perdu : on reprend juste avant la course, avec un autre départ (le même donnerait la même course)."""
    course = chariot.Ride(g)

    def race(name):
        for _ in range(400):
            if m[MENU]:
                break
            g.w(1)
        g.w(30)
        check(m[MENU] and course.mode < 2, "%s : l'écran s'ouvre" % name)
        before = io.BytesIO()
        g.pb.save_state(before)
        for attempt in range(1, 40):
            before.seek(0)
            g.pb.load_state(before)
            g.w(attempt * 7)
            place, kills, hurt = chariot.play(g, 14, 6, .06, attempt)
            if place == 1:
                print("      %s : premier, %d Lynels déraillés, %d coups reçus, à l'essai %d" % (name, kills, hurt, attempt))
                break
        check(place == 1, '%s : premier' % name)
        for _ in range(500):
            if m[0xcba0]:
                break
            g.w(1)
        return place == 1

    barker(2)
    answers()
    if not race('le 1er circuit'):
        return
    texts(4)
    if not race('le grand circuit'):
        return
    texts(12)
    check(ring(FORCE), "l'Anneau de Force")
    texts(2)
    check(g.where() == (1, 0xac), 'chez le forain')
    barker_chest(0x68, (5, 0xee), 0x80, 'le coffre au Lynel')


# --- Les cœurs qui restent -----------------------------------------------------------------------------
def coeurs():
    # La chanteuse du Grand Sommeil : la Clochette d'Aube la réveille
    n = quarters()
    visit(3, 0x29, 0x65)
    g.goto(None, 0x58)
    g.goto(0x58, None)
    equip(INV_B, FLUTE)
    g.press('b', 10)
    g.w(240)
    g.text_through()
    g.face('up')
    g.press('a', 20)
    texts()
    check(quarters() == n + 1 and g.room_flags(1, 0xb3) & 2, 'la chanteuse : le quart de cœur (%d -> %d)' % (n, quarters()))
    # Enterré au milieu du motif (1:89) : la Pelle
    n = quarters()
    visit(1, 0x89, 0x56)
    shoot('motif')
    equip(INV_A, SHOVEL)
    check(walk((3, 4)) or walk((5, 4)) or walk((4, 3)) or walk((4, 5)), 'à côté du tas de terre')
    y, x = g.link()
    g.face('down' if (y + 4) >> 4 < 4 else 'up' if (y + 4) >> 4 > 4 else 'right' if x >> 4 < 4 else 'left')
    g.press('a', 60)
    shoot('motif_creuse')
    g.stand(4, 4)
    g.w(60)
    texts()
    check(quarters() == n + 1 and g.room_flags(1, 0x89) & 0x40, 'enterré en 1:89 : le quart de cœur (%d -> %d)' % (n, quarters()))
    # La carte au trésor : le facteur, puis dix secondes sous l'eau de la crique (1:74)
    n = quarters()
    visit(1, 0x35, 0x48)
    g.stand(3, 6)
    g.hold('up', 8)
    g.press('a', 20)
    check(g.wait_text(60), 'le facteur donne la carte au trésor')
    texts(3)
    visit(1, 0x74, 0x44)
    g.goto(None, 0x48)
    g.goto(0x68, None)
    g.goto(None, 0x48)
    g.w(20)
    equip(INV_B, BOMBS) if m[INV_B] == 0 else None
    g.press('b', 10)
    check(bool(m[0xcc5d] & 0x80), 'Link plonge dans la crique')
    g.w(720)
    texts()
    check(quarters() == n + 1 and g.room_flags(1, 0x74) & 0x40, 'le trésor de la carte : le quart de cœur (%d -> %d)' % (n, quarters()))


def cachettes():
    # La plage noire de l'est (1:3b) : le Bracelet soulève les trois rochers du coin
    n = quarters()
    visit(1, 0x3b, 0x36)
    shoot('plage_noire')
    check(not walk((1, 8)), 'le coin de la plage noire est fermé par les rochers')
    equip(INV_A, BRACELET)
    g.stand(1, 6)
    lift(0x17, 'right')
    walk((1, 8))                             # (le cœur, ramassé en chemin, arrête Link)
    g.w(60)
    texts()
    shoot('plage_noire_prise')
    check(quarters() == n + 1 and g.room_flags(1, 0x3b) & 0x20, 'la plage noire : le quart de cœur (%d -> %d)' % (n, quarters()))
    # L'îlot du pont de nuages (1:57) : la Plume, à gauche ; un coffre, 20 rubis
    visit(1, 0x57, 0x44)
    shoot('ilot')
    equip(INV_A, FEATHER)
    g.goto(0x4c, None)
    g.goto(None, 0x3a)
    jump('left')
    y, x = g.link()
    check(x < 0x20 and g.where() == (1, 0x57), "un saut : sur l'îlot (%d, %d)" % (y, x))
    n = g.rupees()
    g.hold('up', 40)
    g.press('a', 60)
    texts()
    shoot('ilot_pris')
    check(g.rupees() == n + 20 and g.room_flags(1, 0x57) & 0x20, "l'îlot des nuages : le coffre, 20 rubis (%d -> %d)" % (n, g.rupees()))
    g.hold('down', 20)
    g.goto(None, 0x16)
    jump('right')
    y, x = g.link()
    check(x >= 0x30 and g.where() == (1, 0x57), "un saut dans l'autre sens : le retour sur le pont")


# --- Le casse-pierres des Gorons (5:b2, l'écran 3:2d) : le joueur automatique de test_briques.py ----------
def briques():
    import test_briques as b
    b.g, b.m = g, m
    n = quarters()
    visit(5, 0xb2, 0x87)
    for tries in range(8):
        if g.rupees() < 10:
            b.rupees(50)
        b.talk(0)
        if not check(b.arrived((3, 0x2d)), 'la partie commence, 10 rubis'):
            return
        shoot('briques')
        b.play()
        if b.result() == 0x5ca0:
            break
        g.text_through()
    texts()
    shoot('briques_gagne')
    check(quarters() == n + 1 and g.room_flags(5, 0xb2) & 0x40, 'le casse-pierres : le quart de cœur (%d -> %d, %d essai(s))' % (
        n, quarters(), tries + 1))


# --- La Fosse de Bulle : à la nage, jusqu'à 4 m (les deux trésors de rubis, le quart de cœur) ----------
# Le bon trou de chaque salle : gauche, droite, droite, gauche, gauche, gauche, droite ; l'épée, au fond, à droite
FOSSE = {0xd0: ((1, 2), (5, 2), (5, 5), (8, 5), (8, 2), (9, 2)),
         0xd1: ((1, 2), (1, 5), (4, 5), (4, 8), (1, 8), (1, 12), (9, 12)),
         0xd2: ((1, 12), (1, 8), (4, 8), (4, 12), (9, 12)),
         0xd3: ((4, 12), (4, 8), (1, 8), (1, 2), (9, 2)),
         0xd4: ((4, 2), (4, 5), (1, 5), (1, 8), (8, 8), (8, 2), (9, 2)),
         0xd5: ((1, 2), (1, 12), (4, 12), (4, 2), (9, 2)),
         0xd6: ((4, 2), (4, 5), (1, 5), (1, 8), (8, 8), (8, 12), (9, 12)),
         0xd7: ((1, 12), (1, 5), (4, 5), (4, 8), (8, 8), (8, 11), (9, 12))}


def fosse():
    def swim(direction, n):
        g.pb.button_press(direction)
        g.w(n)
        g.pb.button_release(direction)
        g.w(2)

    def swim_to(row, col, limit=80):
        for axis, target, minus, plus in ((1, col * 16 + 8, 'left', 'right'), (0, row * 16 + 8, 'up', 'down')):
            best, stuck, side = 999, 0, 0
            for _ in range(limit):
                cur = g.link()[axis]
                if abs(cur - target) <= 3:
                    break
                stuck = 0 if abs(cur - target) < best - 1 else stuck + 1
                best = min(best, abs(cur - target))
                if stuck == 4:          # il n'avance plus, contre un coin de mur : se décaler, d'un côté puis de l'autre
                    swim((('up', 'down') if axis else ('left', 'right'))[side % 2], 3 + side)
                    stuck, side = 0, side + 1
                swim(minus if cur > target else plus, 4 if abs(cur - target) > 10 else 1)

    def down(room):
        for _ in range(40):
            swim('down', 6)
            if g.where() == (5, room):
                break
        g.w(30)
        return check(g.where() == (5, room), 'la Fosse, %d m (il reste %d quarts de souffle)' % (room - 0xcf, m[HEALTH]))

    def jump():
        """Du club, le souffle repris (un cœur par seconde), sauter dans le bassin."""
        g.wait_until(lambda: m[HEALTH] == m[MAX_HEALTH], 1500)
        g.stand(6, 4)
        g.stand(4, 4)
        g.face('right')
        for _ in range(30):
            swim('right', 4)
            if g.where() != (3, 0x24):
                break
        g.settled()
        g.w(40)
        return check(g.where() == (5, 0xd0), 'Link saute dans le bassin du club (%d quarts de souffle)' % m[HEALTH])

    def marine():
        """Au club, Marine sort de la tunique (elle l'encourage, ou découvre l'épée) : attendre que Link ait la main."""
        menu, free = g.symbol('wMenuDisabled')[1], 0
        for _ in range(600):
            texts(1)
            free = 0 if m[TEXT_ACTIVE] or m[0xcc8a] or m[menu] else free + 1
            if free > 3:
                break

    def club():
        """Attendre que Bulle remonte Link."""
        for _ in range(2500):
            g.w(5)
            if m[TEXT_ACTIVE]:
                break
        for _ in range(40):
            g.text_through()
            g.w(30)
            if g.where() == (3, 0x24):
                break
        g.leave_tuto()                          # (de 3 m et plus, la première fois : le tuto du contre parfait)
        g.settled()
        marine()
        return check(g.where() == (3, 0x24) and m[HEALTH] > 0, 'Bulle remonte Link au club')

    # Bulle donne d'abord sa planche
    visit(3, 0x24, 0x53)
    g.stand(5, 3)
    g.face('up')
    g.press('a', 20)
    texts()
    check(g.global_flag(0x5a), 'Bulle donne sa planche de surf')
    # La 1re plongée : les trois trésors, jusqu'à 4 m
    n = quarters()
    if not jump():
        return
    for c in FOSSE[0xd0]:
        swim_to(*c)
    down(0xd1)
    for c in ((1, 2), (1, 5), (4, 5), (4, 8), (8, 8), (8, 6)):
        swim_to(*c)
    g.w(30)
    texts(2)
    for c in ((8, 8), (1, 8), (1, 12), (9, 12)):
        swim_to(*c)
    down(0xd2)
    for c in ((1, 12), (1, 2), (5, 2)):
        swim_to(*c)
    for _ in range(6):                       # (l'eau le décale d'une case : revenir au-dessus du quart de cœur)
        if m[TEXT_ACTIVE]:
            break
        swim_to(5, 2)
        g.w(10)
    g.wait_text(300)
    texts(3)
    check(quarters() == n + 1, '3 m : le quart de cœur (%d -> %d)' % (n, quarters()))
    swim_to(1, 2)
    for c in FOSSE[0xd2]:
        swim_to(*c)
    down(0xd3)
    for c in ((4, 12), (4, 8), (1, 8), (1, 2), (4, 2), (4, 5), (8, 6)):
        swim_to(*c)
    g.w(30)
    texts(3)
    shoot('fosse_4m')
    for r in (0xd1, 0xd2, 0xd3):
        check(bool(g.room_flags(5, r) & 0x20), 'le trésor flottant de %d m' % (r - 0xcf))
    club()
    # La 2e : tout droit jusqu'au fond, avec le souffle qu'on a vraiment
    if not jump():
        return
    for room in range(0xd0, 0xd7):
        for c in FOSSE[room]:
            swim_to(*c)
        if not down(room + 1):
            shoot('fosse_perdu')
            return
    for c in FOSSE[0xd7]:
        swim_to(*c)
    g.wait_text(300)
    shoot('fosse_epee')
    check(m[0xc6b2] == 3, 'à 8 m, la Master Sword (il restait %d quarts de souffle sur %d)' % (m[HEALTH], m[MAX_HEALTH]))
    texts(3)
    for _ in range(40):
        g.text_through()
        g.w(30)
        if g.where() == (3, 0x24):
            break
    check(g.where() == (3, 0x24), 'Bulle remonte Link au club')
    marine()


# --- Les coffres : les énigmes des donjons, résolues --------------------------------------------------
WAYS = {'h': (-1, 0, 'up'), 'b': (1, 0, 'down'), 'g': (0, -1, 'left'), 'd': (0, 1, 'right')}


def push(d, where):
    """Pousser d'une case ce qui est en where()."""
    dy, dx, key = WAYS[d]
    block = where()
    if not walk((block[0] - dy, block[1] - dx)):
        return False
    goal = (block[0] + dy, block[1] + dx)
    for _ in range(3):                       # (Marine peut parler à ce moment-là : lire, et pousser encore)
        g.text_through()
        g.pb.button_press(key)
        g.wait_until(lambda: where() != block or m[TEXT_ACTIVE], 90)
        g.pb.button_release(key)
        if where() != block:
            break
    for _ in range(4):                       # (elle glisse encore ; une phrase de Marine arrête tout)
        if g.wait_until(lambda: where() == goal, 60):
            break
        g.text_through()
    g.w(24)
    return where() == goal


def fight(limit=40):
    """À l'épée, jusqu'au dernier ennemi."""
    equip(INV_A, SWORD)
    for _ in range(limit * 6):
        foes = [(m[b + 0x0b], m[b + 0x0d]) for b in g.enemies()]
        if not foes:
            return True
        y, x = g.link()
        fy, fx = min(foes, key=lambda f: abs(f[0] - y) + abs(f[1] - x))
        dy, dx = fy - y, fx - x
        key = ('down' if dy > 0 else 'up') if abs(dy) > abs(dx) else ('right' if dx > 0 else 'left')
        if abs(dy) + abs(dx) < 28 and min(abs(dy), abs(dx)) < 10:
            g.face(key)
            g.press('a', 16)
        else:
            g.hold(key, 6)
    return not g.enemies()


def coffre_de_lila():
    visit(4, 0x3a, 0x81)
    chest(4, 0x3a, 5, 7)
    visit(4, 0x3b, 0x51)
    where = lambda: (m[0xccae] >> 4, m[0xccae] & 15)
    check(all([push(d, where) for d in 'hhhdbddddddbb']), 'le cube roulé sur sa case')
    g.w(60)
    chest(4, 0x3b, 2, 7)


def recif():
    visit(5, 0x3a, 0x5d)
    tile = lambda t: (lambda: next((((p >> 4), p & 15) for p in range(0x11, 0xa0) if g.tile(p) == t and p & 15 > 7), None))
    stones = {'R': 0x2c, 'J': 0x2d, 'B': 0x2e}
    check(all([push(s[1], tile(stones[s[0]])) for s in 'Rd Rh Rg Jd Jb Jb Jb Jb Bd'.split()]), 'le reflet')
    g.w(60)
    chest(5, 0x3a, 2, 13)


def forge():
    visit(4, 0xb2, 0x51)
    texts(2)
    fight(5)
    if any(g.tile(p) == 0x9f for p in range(0x11, 0xa0)):
        g.route((8, 1), (8, 6))              # (le cœur : on part de la pointe)
        for c in ((7, 6), (7, 7), (6, 7), (5, 7), (5, 6), (6, 6), (6, 5), (5, 5), (5, 4), (4, 4), (4, 3),
                  (3, 3), (3, 4), (2, 4), (2, 5), (3, 5), (4, 5), (4, 6), (3, 6), (3, 7), (4, 7), (4, 8),
                  (3, 8), (2, 8), (2, 9), (3, 9), (3, 10), (4, 10), (4, 9), (5, 9), (5, 8), (6, 8)):
            g.stand(*c)
    g.w(60)
    g.route((8, 8), (8, 11))
    chest(4, 0xb2, 5, 11)


def hook(way):
    """Le grappin échange Link et ce qu'il touche ; encore une fois si Marine a parlé juste à ce moment-là."""
    x = g.link()[1]
    for _ in range(3):
        g.wait_no_text()
        g.face(way)
        g.press('b', 160)
        if abs(g.link()[1] - x) > 8:
            break


def cathedrale():
    visit(5, 0x7c, 0x97)
    texts(2)
    g.stand(5, 7, y_first=True)           # (au bord du trou : le grappin porte à cinq cases)
    equip(INV_B, SWITCH_HOOK)
    hook('left')
    g.stand(5, 3)
    g.w(90)
    hook('right')
    check(g.tile(0x53) == 0xdb, 'le diamant est sur le bouton')
    chest(5, 0x7c, 3, 11)
    visit(5, 0x93, 0x52)
    check(fight(), 'les Stalfos battus (%d quarts de vie)' % m[HEALTH])
    g.w(120)
    chest(5, 0x93, 5, 7)
    visit(5, 0x8e, 0x97)
    chest(5, 0x8e, 3, 7)


def terrier():
    visit(4, 0xd3, 0x97)
    shoot('terrier_d3')
    fight()
    where = lambda: next((((p >> 4), p & 15) for p in range(0x11, 0xa0) if g.tile(p) == 0x2a), None)
    done = True
    for d in 'h' * 3 + 'd' * 6:
        done = done and push(d, where)
        if not done:
            break
    check(done, 'la statue poussée sur le bouton')
    g.w(80)
    shoot('terrier_statue')
    chest(4, 0xd3, 2, 12)
    visit(4, 0xd6, 0x51)
    chest(4, 0xd6, 8, 13)


def songe():
    """Le lac de glace du Songe (0:c1) : son coffre, vidé dans le Réel, est déjà ouvert (le Songe dure sept secondes)."""
    visit(1, 0xc1, 0x21)
    equip(INV_A, SWORD)
    equip(INV_B, LANTERN)
    g.press('b', 10)
    check(g.wait_until(lambda: g.where()[0] == 0, 900), 'la Lanterne emmène Link dans le Songe, même après la fin')
    g.wait_until(lambda: m[0xd004] == 0x01, 600)
    n = g.rupees()
    check(g.tile(0x11) == 0xf0, 'le coffre du lac est déjà ouvert dans le Songe (0:c1)')
    for _ in range(3):
        g.pb.button_press('up')
        g.w(8)
        g.pb.button('a', 3)
        g.w(4)
        g.pb.button_release('up')
        g.w(25)
    check(not g.room_flags(0, 0xc1) & 0x20 and g.rupees() == n, '... et ne donne rien')
    for _ in range(30):                   # (Marine prévient ; puis il se réveille)
        g.w(30)
        g.text_through()
        if g.where()[0] == 1:
            break
    texts(2)
    check(g.where() == (1, 0xc1), 'il se réveille dans le Réel')


def pepin():
    """Le dernier quart de cœur se vend : 300 rubis, dans la boutique de Pépin (3:20)."""
    n, money = quarters(), g.rupees()
    visit(3, 0x20, 0x64)
    m[HEALTH] = m[MAX_HEALTH]                # (en pleine forme : il se vend quand même)
    g.goto(None, 0x58)
    g.goto(0x40, None)
    g.goto(None, 0x40)
    g.hold('up', 8)
    g.press('a', 30)
    g.goto(None, 0x88)
    g.goto(0x48, None)
    g.face('down')
    g.press('a', 40)
    answers(0)
    texts(4)
    check(quarters() == n + 1 and g.rupees() == money - 300, 'chez Pépin : le quart de cœur pour 300 rubis (%d -> %d)' % (n, quarters()))


# --- La bague de Marine, l'écran de progression --------------------------------------------------------
MENU, MENU_STATE, COUNTS = 0xcbcb, 0xcbcd, 0xcbb3   # wOpenedMenuType, wMenuActiveState, wTmpcbb3
TEXTS = 0x5c00                              # (le groupe des textes de la salle secrète)


def progress(name):
    """Le menu, 3e page, B : couplets, cœurs, quarts, objets, anneaux, coffres, chanson, pour cent."""
    g.press('start', 6)
    g.w(60)
    for _ in range(3):
        if m[sym('wInventorySubmenu')] == 2:
            break
        g.press('select', 6)
        g.w(40)
    g.press('b', 6)
    g.wait_until(lambda: m[MENU] == 0x0b and m[MENU_STATE] == 1, 400)
    got = [m[COUNTS + i] for i in range(8)] if m[MENU] == 0x0b else None
    g.w(60)
    shoot(name)
    g.press('a', 8)
    g.wait_until(lambda: not m[MENU], 400)
    g.settled()
    g.w(40)
    print('      progression : couplets %s/8, cœurs %s/12, quarts %s/12, objets %s/18, anneaux %s/5, coffres %s/57, chanson %s/1, %s %%' % tuple(got or '-' * 8))
    return got


def bague():
    if m[0xc4bf] and ring(BAGUE):            # (elle suivait Link : elle l'a donnée en arrivant sur sa plage)
        return ring_got()
    got = progress('progression_avant')
    check(got and got[4] == 4 and got[7] < 100, 'avant la bague : pas encore 100 %')
    # L'Arbre-Passage de la Lagune (1:07), jusqu'au Nid de la Mouette
    visit(1, 0x07, 0x52)
    g.face('up')
    g.press('a', 10)
    g.travel_menu(9)
    check(g.wait_until(lambda: g.where() == (1, 0x6c), 400), "l'Arbre-Passage : le Nid de la Mouette")
    g.settled()
    if g.wait_text(60):
        g.text_through()
    g.route((2, 4), (1, 4))                  # (sans se battre : A devant l'arbre rouvre le voyage)
    check(g.go('up', (1, 0x5c)), "la plage de Marine, à pied")
    texts(2)
    y, x = next((m[b + 0x4b], m[b + 0x4d]) for b in range(0xd000, 0xe000, 0x100)
                if m[b + 0x40] and m[b + 0x42] == 0x14 and m[b + 0x44])
    walk(((y >> 4) + 1, x >> 4))
    g.face('up')
    g.press('a', 20)
    check(g.wait_text(60) and g.text == 0x5b72, 'Marine a une surprise (%04x)' % g.text)
    g.w(40)
    shoot('bague')
    ring_got()


def ring_got():
    texts(5)
    check(ring(BAGUE), 'la bague de Marine')
    got = progress('progression_cent')
    check(got == [8, 12, 12, 18, 5, 57, 1, 100], "l'écran de progression : 100 %")


# --- La salle secrète, le second générique -------------------------------------------------------------
def through(way):
    """Pousser la porte tournante."""
    g.face(way)
    g.pb.button_press(way)
    g.w(72)
    g.pb.button_release(way)
    g.w(60)
    g.settled()
    g.w(40)


def read(limit=170):
    seen, quiet = [], 0
    while quiet < limit:
        g.w(1)
        quiet += 1
        if m[TEXT_ACTIVE]:
            quiet = 0
            if not seen or seen[-1] != g.text - TEXTS:
                seen.append(g.text - TEXTS)
            g.press('a', 8)
    return seen


def salle():
    # La bague au doigt, dans le menu : 2e page, la boîte à anneaux
    box = [m[0xc6c6 + i] for i in range(5)]
    g.press('start', 6)
    g.w(60)
    for _ in range(3):
        if m[sym('wInventorySubmenu')] == 1:
            break
        g.press('select', 6)
        g.w(60)
    cursor = sym('wInventorySubmenu1CursorPos')     # ($10-$14 : les cinq anneaux de la boîte)
    for _ in range(12):
        if m[cursor] == 0x10 + box.index(BAGUE):
            break
        g.press('down' if m[cursor] < 0x10 else 'right', 4)
        g.w(10)
    g.press('a', 4)
    g.w(40)
    shoot('menu_bague')
    g.press('start', 6)
    g.wait_until(lambda: not m[MENU], 400)
    g.w(60)
    check(m[0xc6cb] == BAGUE, 'la bague au doigt, par le menu (boîte %s)' % ' '.join('%02x' % r for r in box))
    # Chez Marine (3:2a) : le miroir est devenu une porte
    visit(3, 0x2a, 0x36)
    g.w(120)
    g.stand(2, 6)
    shoot('miroir')
    through('up')
    check(g.where() == (5, 0xef), 'le miroir : la salle secrète (5:ef)')
    check(g.wait_text(900) and g.text == TEXTS + 0x5b, 'le premier texte (%04x)' % g.text)
    g.w(60)
    shoot('bravo')
    said = read()
    done = m[sym('wBalladePicross')] >= 20
    # (le dernier mot : plus rien à voir ; s'il reste des picross, Zelda le rappelle)
    check(said == [0x5b] + list(range(0x75, 0x83)) + [0x72 if done else 0x73], "toute l'histoire : %s" % ' '.join('%02x' % t for t in said))
    shoot('fete')


def generique():
    wram = lambda name: m[sym(name)]
    g.goto(None, 0x60)                      # (en faisant le tour du feu)
    g.goto(0x58, None)
    g.goto(None, 0x78)
    g.face('up')
    g.press('a', 6)
    check(g.wait_text(60) and g.text == TEXTS + 0x5c, 'Marine pose sa question (%04x)' % g.text)
    place = g.link()
    g.choose(0)
    read(60)
    check(g.wait_until(lambda: wram('wActiveMusic') == 0x29, 600), 'le second générique')
    check(g.wait_until(lambda: wram('wCutsceneState') == 5, 6000), "jusqu'à la dernière image")
    for name, frames in (('photo', 60), ('merci', 400), ('fin', 380)):
        g.w(frames)
        shoot('generique_' + name)
    g.w(60)
    g.press('a', 10)
    g.wait_until(lambda: wram('wActiveMusic') == 0x24, 400)
    g.settled()
    g.w(120)
    check(g.where() == (5, 0xef) and abs(g.link()[1] - place[1]) <= 4, 'retour à la fête, %s' % g.describe())
    y = g.link()[0]
    g.hold('down', 20)
    check(g.link()[0] > y, 'Link a la main')
    walk((9, 12))
    g.goto(None, 0xc8)
    g.goto(0x98, None)
    through('down')
    check(g.where() == (3, 0x2a), 'la porte du retour : chez Marine')


def relire():
    """Sauvegarder, quitter, recharger : toujours 100 %."""
    argv, sys.argv = sys.argv, ['test_sauver.py', OUT]
    import test_sauver as ts
    sys.argv = argv
    for slot in (INV_A, INV_B):             # (les mains vides : le robot appuie sur A)
        free = [INV_B + i for i in range(2, 18) if not m[INV_B + i]]
        if m[slot] and free:
            m[free[0]], m[slot] = m[slot], 0
    ts.quit_game(g, 2)
    check(ts.boot(g), 'sauvegardé, quitté, rechargé : %s' % g.describe())
    check(progress('progression_rechargee') == [8, 12, 12, 18, 5, 57, 1, 100], 'la partie rechargée : 100 %')


def depart():
    # (le test de la prison donne la Master Sword au robot : il la rend, il ira la chercher)
    m[0xc6b2] = 1
    print('      %d quarts de cœur, épée %d, %d rubis' % (quarters(), m[0xc6b2], g.rupees()))


STAGES = [('depart', depart), ('creuse', creuse), ('mamono', mamono), ('lynels', lynels), ('coeurs', coeurs), ('briques', briques), ('cachettes', cachettes), ('fosse', fosse),
          ('coffre_de_lila', coffre_de_lila), ('recif', recif), ('forge', forge), ('cathedrale', cathedrale),
          ('terrier', terrier), ('songe', songe), ('pepin', pepin), ('bague', bague),
          ('salle', salle), ('generique', generique), ('relire', relire)]


def main():
    global g, m
    g = Game()
    m = g.m
    g.w(2)
    names = [n for n, _ in STAGES]
    todo = ASKED or names
    first = names.index(todo[0])
    state = os.path.join(OUT, '%02d_%s.state' % (first - 1, names[first - 1])) if first and not os.environ.get('SEUL') else START
    with open(state, 'rb') as f:
        g.pb.load_state(f)
    g.w(10)
    for name in todo:
        k, t, bad = names.index(name), time.time(), len(errors)
        print('\n=== %s' % name, flush=True)
        try:
            STAGES[k][1]()
        except Exception as e:                    # (on garde la capture, et on s'arrête là)
            import traceback
            traceback.print_exc()
            check(False, '%s : %s' % (name, e))
        chests, hearts = missing()
        print('=== %s : %s (%d s) ; manque : coffres %s ; cœurs %s' % (
            name, 'bon' if len(errors) == bad else 'RATÉ', time.time() - t, ' '.join(chests) or '-', ' '.join(hearts) or '-'), flush=True)
        if len(errors) > bad and not GO_ON:
            break
        with open(os.path.join(OUT, '%02d_%s.state' % (k, name)), 'wb') as f:
            g.pb.save_state(f)
    print('\nTout est bon.' if not errors else '\n%d problème(s) : %s' % (len(errors), ' ; '.join(errors)), flush=True)
    os._exit(1 if errors else 0)


if __name__ == '__main__':
    main()
