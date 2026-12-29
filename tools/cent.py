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
          (5, 0xea): 0x80, (5, 0xee): 0x80, (1, 0xb3): 0x02, (1, 0x3b): 0x20, (1, 0x57): 0x20}
g, m, errors = None, None, []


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
    g.hold(direction, 10)
    g.pb.button_press('a')
    g.w(4)
    g.hold(back, 40)
    g.pb.button_release('a')
    g.w(40)
    g.press('a', 40)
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
    walk((row + 1, col))
    g.open_chest(row, col)
    texts(3)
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
    barker(0, 1)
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
    barker(1, 1)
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


# --- Les Labyrinthes des Lynels : le robot joue vraiment (les flèches, rien d'autre) -------------------
MAZE_STATE, MAZE_LEFT, MAZE_POWER = 0xc5a0, 0xc5a1, 0xc5a2
STEPS4 = {'up': (-1, 0), 'left': (0, -1), 'down': (1, 0), 'right': (0, 1)}


def maze(name, care):
    """Tous les rubis d'un labyrinthe, sans se faire attraper pour de bon ; care : l'avance qu'il garde sur eux
    (en images). Rend vrai si gagné."""
    room = g.where()
    solid = {(r, c) for r in range(11) for c in range(15) if m[0xce00 + r * 16 + c]}
    speed = 7 / 8 if room == (5, 0xee) else 3 / 4
    around = {}
    for r in range(1, 10):
        for c in range(1, 14):
            if (r, c) not in solid and g.tile(r * 16 + c) != 0xa6:
                around[r, c] = [(k, (r + dy, c + dx)) for k, (dy, dx) in STEPS4.items()]
    around = {n: [(k, t) for k, t in v if t in around] for n, v in around.items()}

    def spread(start):
        d, q = {start: 0}, collections.deque([start])
        while q:
            n = q.popleft()
            for _, t in around[n]:
                if t not in d:
                    d[t] = d[n] + 1
                    q.append(t)
        return d

    def danger():
        """L'image où un Lynel peut être sur chaque case, au plus tôt."""
        soon = {}
        for s in range(0xd0, 0xe0):
            b = (s << 8) + 0x80
            if not m[b] or m[b + 1] != 0x0d:
                continue
            y, x, state, scared = m[b + 0x0b], m[b + 0x0d], m[b + 0x30], m[b + 0x32]
            v = 1.0 if m[b + 2] == 3 and m[MAZE_LEFT] < 20 else speed
            late = 0
            if state == 0:
                late, y, x = m[b + 6] * 4 + 32, 0x38, 0x78
            elif state == 1:
                late, y, x = max(0, y - 0x38), 0x38, 0x78
            elif scared:
                late = m[MAZE_POWER] * 2
            cell = (y >> 4, x >> 4)
            if cell not in around:
                cell = min(around, key=lambda n: abs(n[0] * 16 + 8 - y) + abs(n[1] * 16 + 8 - x))
            for n, d in spread(cell).items():
                t = late + max(0, (d * 16 - 8)) / v
                soon[n] = min(soon.get(n, 9e9), t)
        return soon

    caught, frames, last, left = 0, 0, 0, m[MAZE_LEFT]
    life = m[HEALTH]
    while m[MAZE_STATE] == 1 and frames < 18000:
        if m[MAZE_LEFT] != left:
            left, last = m[MAZE_LEFT], frames
        bold = min(1, (frames - last) / 900)          # (rien ramassé depuis longtemps : il ose plus)
        me = (g.link()[0] >> 4, g.link()[1] >> 4)
        soon = danger()
        # tous les chemins sûrs depuis ici : on arrive partout avant eux
        prev, when, q = {me: None}, {me: 0}, collections.deque([me])
        margin = care * (1 - 0.6 * bold)
        while q:
            n = q.popleft()
            for k, t in around.get(n, ()):
                at = when[n] + 17
                if t not in when and at + margin < soon.get(t, 9e9):
                    prev[t], when[t] = (n, k), at
                    q.append(t)
        # le but : un rubis d'où l'on peut encore s'enfuir, le plus proche ; sinon, le large
        room_after = lambda t: soon.get(t, 9e9) - when[t]
        exits = lambda t: sum(1 for _, n in around[t] if soon.get(n, 9e9) > when[t] + 17 + margin)
        gold = [t for t in when if t != me and g.tile(t[0] * 16 + t[1]) in (0xa3, 0xa4, 0xa5) and exits(t) >= (2 if bold < 0.5 else 1)]
        # les gemmes en dernier recours : quand un Lynel est près
        near = soon.get(me, 9e9) < 80 or bold > 0.3
        gems = [t for t in gold if g.tile(t[0] * 16 + t[1]) != 0xa3]
        rubies = [t for t in gold if t not in gems]
        if near and gems:
            goal = min(gems, key=lambda t: when[t])
        elif rubies:
            goal = min(rubies, key=lambda t: when[t] - 0.15 * min(200, room_after(t)))
        else:
            others = [t for t in when if t != me]
            goal = max(others, key=room_after) if others else None
        if goal is None:
            # encerclé : le côté le plus loin d'eux
            goal = max((t for _, t in around[me]), key=lambda t: soon.get(t, 9e9), default=None)
            key = next(k for k, t in around[me] if t == goal)
        else:
            t = goal
            while prev[t][0] != me:
                t = prev[t][0]
            key, goal = prev[t][1], t
        ty, tx = goal[0] * 16 + 8, goal[1] * 16 + 8
        # droit devant, au milieu du couloir
        g.pb.button_press(key)
        for _ in range(40):
            g.w(1)
            frames += 1
            y, x = g.link()
            if m[MAZE_STATE] != 1 or (y == ty if key in ('up', 'down') else x == tx):
                break
        g.pb.button_release(key)
        y, x = g.link()
        if key in ('up', 'down') and abs(x - tx) > 1:
            g.goto(None, tx, 12)
        elif key in ('left', 'right') and abs(y - ty) > 1:
            g.goto(ty, None, 12)
        if m[HEALTH] < life:
            caught += 1
            life = m[HEALTH]
            print('      %s : attrapé, il restait %d rubis' % (name, m[MAZE_LEFT]))
            g.w(30)
    print('      %s : état %d, %d rubis restants, %d images (%d s de jeu), attrapé %d fois' % (
        name, m[MAZE_STATE], m[MAZE_LEFT], frames, frames // 60, caught))
    return m[MAZE_STATE] == 2


def lynels():
    """Perdu : on reprend juste avant le labyrinthe (un joueur reviendrait avec ses cœurs), avec une autre
    prudence (la même donnerait la même partie)."""
    def play(name, where, start=lambda: None):
        before = io.BytesIO()
        g.pb.save_state(before)
        for attempt in range(1, 41):
            before.seek(0)
            g.pb.load_state(before)
            start()
            if g.where() != where:
                break
            if maze(name, 8 + attempt * 13 % 41):
                return attempt
        check(False, '%s : perdu (%d essais)' % (name, attempt))
        return 0

    def enter():
        barker(2)
        answers()

    attempt = play('1er labyrinthe', (5, 0xe9), enter)
    if not attempt:
        return
    texts(4)
    g.w(150)
    check(g.where() == (5, 0xee), "gagné à l'essai %d : le 2e labyrinthe" % attempt)
    answers()
    shoot('lynels2')
    attempt = play('2e labyrinthe', (5, 0xee))
    if not attempt:
        return
    texts(12)
    check(ring(FORCE), "l'Anneau de Force, à l'essai %d" % attempt)
    g.w(200)
    texts(2)
    check(g.where() == (1, 0xac), 'retour chez le forain')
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
    # L'îlot du pont de nuages (1:57) : la Plume, à gauche
    n = quarters()
    visit(1, 0x57, 0x44)
    shoot('ilot')
    equip(INV_A, FEATHER)
    g.goto(0x4c, None)
    g.goto(None, 0x3a)
    jump('left')
    texts()
    shoot('ilot_pris')
    check(quarters() == n + 1 and g.room_flags(1, 0x57) & 0x20, "l'îlot des nuages : le quart de cœur (%d -> %d)" % (n, quarters()))
    g.goto(None, 0x16)
    jump('right')
    y, x = g.link()
    check(x >= 0x30 and g.where() == (1, 0x57), "un saut dans l'autre sens : le retour sur le pont")


# --- La Fosse de Bulle : à la nage, jusqu'à 4 m (les deux trésors de rubis, le quart de cœur) ----------
def fosse():
    def swim(direction, n):
        g.pb.button_press(direction)
        g.w(n)
        g.pb.button_release(direction)
        g.w(2)

    def swim_to(row, col, limit=80):
        for axis, target, minus, plus in ((1, col * 16 + 8, 'left', 'right'), (0, row * 16 + 8, 'up', 'down')):
            for _ in range(limit):
                cur = g.link()[axis]
                if abs(cur - target) <= 3:
                    break
                swim(minus if cur > target else plus, 4 if abs(cur - target) > 10 else 1)

    def down(room):
        for _ in range(40):
            swim('down', 6)
            if g.where() == (5, room):
                break
        g.w(30)
        return check(g.where() == (5, room), 'la Fosse, %d m (il reste %d quarts de souffle)' % (room - 0xcf, m[HEALTH]))

    def jump():
        """Du club, sauter dans le bassin."""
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
        g.settled()
        texts(4)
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
    swim_to(1, 12)
    swim_to(9, 12)
    down(0xd1)
    for c in ((1, 12), (1, 3), (6, 3), (6, 13)):
        swim_to(*c)
    g.w(30)
    texts(2)
    swim_to(8, 12)
    swim_to(9, 2)
    down(0xd2)
    for c in ((1, 2), (1, 11), (6, 11), (6, 2), (8, 2)):
        swim_to(*c)
    g.wait_text(300)
    texts(3)
    check(quarters() == n + 1, '3 m : le quart de cœur (%d -> %d)' % (n, quarters()))
    for c in ((6, 2), (6, 12), (9, 12)):
        swim_to(*c)
    down(0xd3)
    for c in ((1, 12), (1, 3), (4, 3), (4, 2)):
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
    for room, way in ((0xd0, ((1, 12), (9, 12))), (0xd1, ((1, 12), (1, 3), (6, 3), (6, 12), (8, 12), (9, 2))),
                      (0xd2, ((1, 2), (1, 11), (6, 11), (6, 12), (9, 12))), (0xd3, ((1, 12), (7, 12), (7, 7))),
                      (0xd4, ((1, 7), (3, 7), (3, 12), (8, 12), (8, 2))), (0xd5, ((1, 2), (7, 2), (7, 12)))):
        for c in way:
            swim_to(*c)
        if not down(room + 1):
            shoot('fosse_perdu')
            return
    for c in ((1, 12), (8, 12), (9, 9)):
        swim_to(*c)
    g.wait_text(300)
    shoot('fosse_epee')
    check(m[0xc6b2] == 3, 'à 7 m, la Master Sword (il restait %d quarts de souffle sur %d)' % (m[HEALTH], m[MAX_HEALTH]))
    texts(3)
    for _ in range(40):
        g.text_through()
        g.w(30)
        if g.where() == (3, 0x24):
            break
    check(g.where() == (3, 0x24), 'Bulle remonte Link au club')
    texts(3)


# --- Les coffres : les énigmes des donjons, résolues --------------------------------------------------
WAYS = {'h': (-1, 0, 'up'), 'b': (1, 0, 'down'), 'g': (0, -1, 'left'), 'd': (0, 1, 'right')}


def push(d, where):
    """Pousser d'une case ce qui est en where()."""
    dy, dx, key = WAYS[d]
    block = where()
    if not walk((block[0] - dy, block[1] - dx)):
        return False
    goal = (block[0] + dy, block[1] + dx)
    g.pb.button_press(key)
    g.wait_until(lambda: where() != block, 90)
    g.pb.button_release(key)
    g.wait_until(lambda: where() == goal, 60)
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
        for c in ((5, 4), (4, 4), (3, 4), (3, 5), (4, 5), (5, 5), (5, 6), (5, 7), (5, 8), (4, 8), (3, 8), (3, 9), (4, 9),
                  (5, 9), (6, 9), (7, 9), (7, 8), (6, 8), (6, 7), (6, 6), (6, 5), (7, 5), (7, 4), (6, 4)):
            g.stand(*c)
    g.w(60)
    g.route((6, 4), (8, 4), (8, 11))
    chest(4, 0xb2, 5, 11)


def cathedrale():
    visit(5, 0x7c, 0x97)
    texts(2)
    g.stand(5, 7, y_first=True)           # (au bord du trou : le grappin porte à cinq cases)
    equip(INV_B, SWITCH_HOOK)
    g.face('left')
    g.press('b', 120)
    g.stand(5, 3)
    g.w(90)
    g.face('right')
    g.press('b', 160)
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
    """Le lac de glace du Songe (0:c1) : depuis le Réel, la Lanterne (le Songe dure sept secondes)."""
    visit(1, 0xc1, 0x21)
    equip(INV_A, SWORD)
    equip(INV_B, LANTERN)
    g.press('b', 10)
    check(g.wait_until(lambda: g.where()[0] == 0, 900), 'la Lanterne emmène Link dans le Songe, même après la fin')
    g.wait_until(lambda: m[0xd004] == 0x01, 600)
    n = g.rupees()
    for _ in range(6):
        g.pb.button_press('up')
        g.w(8)
        g.pb.button('a', 3)
        g.w(4)
        g.pb.button_release('up')
        g.w(25)
        if m[TEXT_ACTIVE] or g.room_flags(0, 0xc1) & 0x20:
            break
    g.w(30)
    g.text_through()
    check(bool(g.room_flags(0, 0xc1) & 0x20) and g.rupees() == n + 10, 'le coffre du lac de glace, dans le Songe (0:c1)')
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
    g.goto(None, 0x58)
    g.goto(0x40, None)
    g.goto(None, 0x50)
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
MENU, MENU_STATE, COUNTER = 0xcbcb, 0xcbcd, 0xcbab
TEXTS = 0x5c00                              # (le groupe des textes de la salle secrète)


def progress(name):
    """Le menu, 3e page, B : couplets, cœurs, quarts, objets, anneaux, coffres, pour cent."""
    g.press('start', 6)
    g.w(60)
    for _ in range(3):
        if m[sym('wInventorySubmenu')] == 2:
            break
        g.press('select', 6)
        g.w(40)
    g.press('b', 6)
    g.wait_until(lambda: m[MENU] == 0x0b and m[MENU_STATE] == 1, 400)
    got = [m[1, (m[COUNTER] << 8) + 0x70 + i] for i in range(7)] if m[MENU] == 0x0b else None
    g.w(60)
    shoot(name)
    g.press('a', 8)
    g.wait_until(lambda: not m[MENU], 400)
    g.settled()
    g.w(40)
    print('      progression : couplets %s/8, cœurs %s/12, quarts %s/12, objets %s/18, anneaux %s/5, coffres %s/58, %s %%' % tuple(got or '-' * 7))
    return got


def bague():
    got = progress('progression_avant')
    check(got and got[4] == 4 and got[6] < 100, 'avant la bague : pas encore 100 %')
    # L'Arbre-Passage de la Lagune (1:07), jusqu'au Nid de la Mouette
    visit(1, 0x07, 0x52)
    g.face('up')
    g.press('a', 10)
    g.travel_menu(9)
    check(g.wait_until(lambda: g.where() == (1, 0x6c), 400), "l'Arbre-Passage : le Nid de la Mouette")
    g.settled()
    texts(3)
    g.route((3, 4), (1, 4))                  # (sans se battre : A devant l'arbre rouvre le voyage)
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
    texts(5)
    check(ring(BAGUE), 'la bague de Marine')
    got = progress('progression_cent')
    check(got == [8, 12, 12, 18, 5, 58, 100], "l'écran de progression : 100 %")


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
    check(said == [0x5b] + list(range(0x75, 0x83)) + [0x73], "toute l'histoire : %s" % ' '.join('%02x' % t for t in said))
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
    check(g.where() == (5, 0xef) and g.link()[1] == place[1], 'retour à la fête, %s' % g.describe())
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
    check(progress('progression_rechargee') == [8, 12, 12, 18, 5, 58, 100], 'la partie rechargée : 100 %')


def depart():
    # (le test de la prison donne la Master Sword au robot : il la rend, il ira la chercher)
    m[0xc6b2] = 1
    print('      %d quarts de cœur, épée %d, %d rubis' % (quarters(), m[0xc6b2], g.rupees()))


STAGES = [('depart', depart), ('creuse', creuse), ('mamono', mamono), ('lynels', lynels), ('coeurs', coeurs), ('cachettes', cachettes), ('fosse', fosse),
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
        if len(errors) > bad:
            break
        with open(os.path.join(OUT, '%02d_%s.state' % (k, name)), 'wb') as f:
            g.pb.save_state(f)
    print('\nTout est bon.' if not errors else '\n%d problème(s) : %s' % (len(errors), ' ; '.join(errors)), flush=True)
    os._exit(1 if errors else 0)


if __name__ == '__main__':
    main()
