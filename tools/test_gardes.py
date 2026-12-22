"""Les étages gardés de la Tour Sans-Nuit, joués avec leurs VRAIS gardes : un chercheur essaie les
chemins dans le jeu (états sauvegardés de PyBoy ; à chaque pas : une case dans une direction, ou
attendre) et garde les plus rapides où aucun garde ne voit Link. test_prison.py, lui, retire les
gardes de certains étages.

Pour chaque salle : l'arrivée, puis les cases à atteindre dans l'ordre (le coffre, la sortie).
Usage : python tools/test_gardes.py DOSSIER [SALLE...]   (ROM=chemin ; ex. c8 : le labyrinthe)
"""
import concurrent.futures as cf
import heapq
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import GLOBAL_FLAGS, Game

GUARD = 0x54
ROOMS = {   # salle : (nom, l'arrivée, les cases à atteindre)
    0xa1: ('B1, le couloir', (5, 1), [(3, 11), (8, 11)]),
    0xc0: ("1F, l'entrée", (8, 11), [(2, 12), (5, 1)]),
    0xc2: ("2F, l'arrivée", (8, 7), [(2, 7), (5, 13)]),
    0xa2: ('2F, le bout', (5, 1), [(3, 11), (8, 11)]),
    0xc5: ("3F, l'arrivée", (8, 7), [(5, 1)]),
    0xa5: ('3F, le bout', (5, 13), [(3, 3), (8, 3)]),
    0xc8: ('4F, le labyrinthe', (8, 7), [(5, 13)]),
    0xca: ("4F, l'épée", (5, 1), [(6, 12), (8, 7)]),
}
# Toutes les arrivées (escaliers et portes, dans les deux sens) : Link sans bouger n'est pas vu avant
# CALM images
ARRIVALS = {0xa0: [(2, 2), (5, 13)], 0xa1: [(5, 1), (8, 11)], 0xc0: [(8, 11), (5, 1)], 0xc2: [(8, 7), (5, 13)],
            0xa2: [(5, 1), (8, 11)], 0xc5: [(8, 7), (5, 1)], 0xa5: [(5, 13), (8, 3)],
            0xc8: [(8, 3), (8, 7), (5, 13)], 0xca: [(5, 1), (8, 7)]}
CALM = 60
STEP = 16
MOVES = ('up', 'right', 'down', 'left', None)


def start_room(room, pos):
    g = Game()
    g.level(8, 'Donjon')
    g.text_through()
    # (prisonnier, et déjà assommé : sinon le BONK de l'histoire se déclenche au 1F)
    g.m[GLOBAL_FLAGS + 0x6a // 8] |= 3 << (0x6a % 8)
    g.warp(5, room, pos[0] * 16 + pos[1])
    g.settled()
    for _ in range(40):
        if not g.m[0xcba0] or any(g.m[b + 4] >= 0x0f for b in g.enemies(GUARD)):
            break
        g.press('a', 4)
        g.w(4)
    return g


def arrival(a):
    """Le nombre d'images avant d'être vu sans bouger (600 au plus)."""
    room, pos = a
    g = start_room(room, pos)
    n = 0
    while n < 600:
        if g.where() != (5, room) or any(g.m[b + 4] >= 0x0f for b in g.enemies(GUARD)):
            break
        if g.m[0xcba0]:            # (un texte fige les gardes : on le passe, sans le compter)
            g.press('a', 4)
            g.w(4)
            continue
        g.pb.tick(1, False)
        n += 1
    g.stop()
    return room, pos, n


def solve(room, out, limit=1500):
    name, start, goals = ROOMS[room]
    g = start_room(room, start)
    pb = g.pb

    def save():
        b = io.BytesIO()
        pb.save_state(b)
        return b.getvalue()

    def load(b):
        pb.load_state(io.BytesIO(b))

    def seen():
        return (g.where() != (5, room) or g.m[0xcba0] or g.m[0xcc8a]
                or any(g.m[b + 4] >= 0x0f for b in g.enemies(GUARD)))

    def cell():
        y, x = g.link()
        return y >> 4, x >> 4

    guards = len(g.enemies(GUARD))
    if seen():
        return room, name, guards, None, 'vu dès l\'arrivée', 0, 0
    # Sans bouger : combien de temps avant d'être vu (10 s au plus) ?
    first = save()
    calm = 0
    while calm < 600 and not seen():
        pb.tick(1, False)
        calm += 1
    load(first)
    # Pas de chemin tout de suite ? Attendre à l'abri, à l'arrivée, que les rondes se décalent
    nodes = spotted = count = best = later = 0
    found = None
    while not found and later < 6:
        load(first)
        pb.tick(1 + 100 * later, False)
        if seen():
            break
        heap = [(0, 0, 0, save(), [None] * (6 * later), cell(), 0)]
        done, stop = set(), nodes + limit
        later += 1
        while heap and nodes < stop and not found:
            _, t, _, st, p, at, stage = heapq.heappop(heap)
            for mv in MOVES:
                load(st)
                y0, x0 = g.link()
                if mv:
                    pb.button_press(mv)
                    pb.tick(STEP, False)
                    pb.button_release(mv)
                    pb.tick(1, False)
                else:
                    pb.tick(STEP + 1, False)
                nodes += 1
                if seen():
                    spotted += 1
                    continue
                y, x = g.link()
                if mv and abs(y - y0) + abs(x - x0) < 8:
                    continue
                c, k = cell(), stage
                if c == goals[k]:
                    k += 1
                    best = max(best, k)
                    if k == len(goals):
                        found = p + [mv]
                        break
                key = (k, c, tuple((g.m[b + 0x0b] >> 3, g.m[b + 0x0d] >> 3, g.m[b + 8]) for b in g.enemies(GUARD)))
                if key in done:
                    continue
                done.add(key)
                count += 1
                stops = [c] + goals[k:]
                h = sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in zip(stops, stops[1:]))
                heapq.heappush(heap, (t + 1 + 3 * h, t + 1, count, save(), p + [mv], c, k))
    still = 'vu en %.1f s sans bouger' % (calm / 60) if calm < 600 else 'arrivée tranquille'
    if not found:
        return room, name, guards, None, "pas de chemin jusqu'à %s ; %s" % (goals[best], still), nodes, spotted
    waits = sum(1 for p in found if p is None)
    text = '%d pas, %d attentes, %.0f s ; %s' % (len(found) - waits, waits, len(found) * 17 / 60, still)
    return room, name, guards, found, text, nodes, spotted


def job(a):
    return solve(*a)


if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    rooms = [int(a, 16) for a in sys.argv[2:]] or list(ROOMS)
    bad = 0
    with cf.ProcessPoolExecutor(8) as ex:
        for room, name, guards, path, text, nodes, spotted in ex.map(job, [(r, out) for r in rooms]):
            bad += path is None
            print('\n%s 5:%02x %-20s %d garde(s) : %s (%d essais, vu %d fois)'
                  % ('RATÉ ' if path is None else 'ok   ', room, name, guards, text, nodes, spotted), flush=True)
            if path:
                print('        ' + ' '.join({'up': 'H', 'down': 'B', 'left': 'G', 'right': 'D', None: '.'}[p] for p in path))
        for room, pos, n in ex.map(arrival, [(r, p) for r in ARRIVALS if r in rooms or len(rooms) == len(ROOMS) for p in ARRIVALS[r]]):
            bad += n < CALM
            print('\n%s 5:%02x arrivée en %s : %s' % ('RATÉ ' if n < CALM else 'ok   ', room, pos,
                  'jamais vu en 10 s' if n >= 600 else 'vu en %.1f s sans bouger' % (n / 60)), flush=True)
    sys.exit(1 if bad else 0)
