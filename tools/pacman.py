"""PAC-LINK (code/ages/balladePac.s) : lire la partie, et un robot qui y joue comme quelqu'un (il voit les Lynels un peu
en retard, calcule plus ou moins loin, et par moments ne les regarde plus). Pour test_pac.py."""
import random
from collections import deque

BASE, MAP = 0xda00, 0xd000          # w5Chariot et la carte de l'écran, banque 5
MODE, TIMER, LEVEL, LIVES, LEFT, RUPEES, POWER, PIECES = 0x60, 0x61, 0x62, 0x63, 0x64, 0x65, 0x67, 0x69
READY, PLAY, POINTS, CAUGHT, CLEARED, FADE, NEXT, LEAVING = range(8)
WAIT, LEAVE, ROAM, EYES, ENTER = range(5)
W, H, TUNNEL = 19, 17, 9
KEYS = ('up', 'right', 'down', 'left')
STEP = ((-1, 0), (0, 1), (1, 0), (0, -1))
# réflexes (images), les cases qu'il voit d'avance, oublis (chance par seconde de ne plus regarder les Lynels)
PLAYERS = {'adroit': (6, 13, 0), 'moyen': (12, 9, .05), 'lent': (18, 6, .10), 'débutant': (24, 4, .16)}


class Pac:
    def __init__(self, game):
        self.g, self.m = game, game.pb.memory

    def b(self, k):
        return self.m[5, BASE + k]

    @property
    def mode(self):
        return self.b(MODE)

    def rupees(self):
        return int('%x%02x' % (self.b(RUPEES + 1), self.b(RUPEES)))

    def actor(self, i):
        """x, y, direction, mode, il a peur"""
        x, y, d = self.m[5, BASE + i * 16:BASE + i * 16 + 3]
        return x, y, d, self.b(i * 16 + 5), self.b(i * 16 + 6)

    def cell(self, i):
        x, y = self.m[5, BASE + i * 16:BASE + i * 16 + 2]
        return y // 8, (x // 8 if x < W * 8 else 0 if x > 200 else W - 1)

    def maze(self):
        """Les 17 rangées de tuiles : 0 rien, 1 un rubis, 2 un morceau, 3 et plus un mur"""
        return [list(self.m[5, MAP + r * 32:MAP + r * 32 + W]) for r in range(H)]


class Maze:
    """Les couloirs d'un labyrinthe (ils ne changent pas) : near[case] = [(direction, case d'à côté)], une case = rangée * 19 + colonne"""
    def __init__(self, rows):
        way = {(r, c) for r in range(H) for c in range(W) if rows[r][c] < 3}
        self.near = {}
        for r, c in way:
            out = []
            for d, (dy, dx) in enumerate(STEP):
                n = (r + dy, (c + dx) % W)
                if n in way and (0 <= c + dx < W or r == TUNNEL):
                    out.append((d, n[0] * W + n[1]))
            self.near[r * W + c] = out

    def to_dots(self, dots):
        """La distance de chaque case au rubis le plus proche"""
        dist, todo = dict.fromkeys(dots, 0), deque(dots)
        while todo:
            at = todo.popleft()
            for _, n in self.near[at]:
                if n not in dist:
                    dist[n] = dist[at] + 1
                    todo.append(n)
        return dist


def think(maze, me, now, foes, dots, gems, depth, pace):
    """La direction à prendre : il essaie tous ses chemins sur « depth » cases, les Lynels (case, direction) venant tout
    droit vers lui, « pace » cases quand il en fait une. foes : ceux qu'il faut fuir ; dots, gems : ce qui reste"""
    if me not in maze.near:
        return now
    far = maze.to_dots(dots or gems)
    best = (-1e9, now)

    def walk(at, d0, foes, steps, score, eaten, first):
        nonlocal best
        if steps == depth or not foes and steps >= 6:
            left = far.get(at, 30)
            room = min((abs(f // W - at // W) + abs(f % W - at % W) for f, _, _ in foes), default=9)
            total = score - .35 * left + .12 * min(room, 9) - 1.2 * max(0, 5 - room)
            if total > best[0]:
                best = (total, first)
            return
        for d, n in maze.near[at]:
            if d0 is not None and d == d0 ^ 2 and steps:
                continue
            s, power = score - (.3 if not steps and d != now else 0), False
            if n in dots and n not in eaten:
                s += .97 ** steps
            elif n in gems and n not in eaten:
                close = any(abs(f // W - at // W) + abs(f % W - at % W) < 6 for f, _, _ in foes)
                s += 6 if close or not dots else -2
                power = True
            moved, dead = [], False
            if not power:
                for f, fd, acc in foes:
                    acc += pace
                    while acc >= 1:
                        acc -= 1
                        if f == n or f == at:
                            break
                        # vers Link, sans demi-tour
                        ways = [(k, m) for k, m in maze.near[f] if fd is None or k != fd ^ 2]
                        if len(ways) > 1:
                            ways.sort(key=lambda e: (e[1] // W - n // W) ** 2 + (e[1] % W - n % W) ** 2)
                        if ways:
                            fd, f = ways[0]
                    if f == n or (abs(f // W - n // W) + abs(f % W - n % W) == 1 and acc > .6 and fd is not None and dict(maze.near[f]).get(fd) == n):
                        dead = True
                        break
                    moved.append((f, fd, acc))
            if dead:
                total = -100 + 3 * steps + s
                if total > best[0]:
                    best = (total, d if first is None else first)
                continue
            if any(abs(f // W - n // W) + abs(f % W - n % W) == 1 for f, _, _ in moved):
                s -= 4 * .9 ** steps       # (il les frôle)
            walk(n, d, moved, steps + 1, s, eaten | {n}, d if first is None else first)
    walk(me, now, [(c, d, .9) for c, d in foes if c in maze.near], 0, 0, frozenset(), None)
    return best[1]


def play(game, who='moyen', seed=1, each=None, limit=60 * 420, endless=False):
    """Joue une partie ; endless : ses cœurs ne s'épuisent pas. Rend (le résultat 1 gagné, 2 perdu, 0 sinon, les cœurs perdus
    par labyrinthe, les images passées dans chacun, les rubis)"""
    react, depth, slip = PLAYERS[who] if isinstance(who, str) else who
    pac, rnd, pb = Pac(game), random.Random(seed), game.pb
    lost, spent, held, seen, blind, old, mazes = [0, 0, 0], [0, 0, 0], None, [], 0, None, {}
    game.m[0xff94], game.m[0xff95] = rnd.randrange(256), rnd.randrange(256)
    for t in range(limit):
        mode = pac.mode
        if mode == LEAVING:
            break
        lev = min(pac.b(LEVEL), 2)
        if mode == CAUGHT and old != CAUGHT:
            lost[lev] += 1
            if endless:
                game.m[(5, BASE + LIVES)] = 3
        old = mode
        spent[lev] += mode == PLAY
        if each:
            each(pac, t)
        if mode in (READY, PLAY, POINTS) and t % 4 == 0:
            actors = [pac.actor(i) + (pac.cell(i),) for i in range(1, 5)]
            seen.append(actors)
            if len(seen) > react // 4 + 1:
                seen.pop(0)
            if blind:
                blind -= 1
            elif rnd.random() < slip / 15:
                blind = rnd.randrange(6, 15)
            foes = [(cell[0] * W + cell[1], d) for x, y, d, m, scared, cell in seen[0] if m == ROAM and not scared and not blind]
            foes += [(7 * W + 9, None) for a in seen[0] if a[3] == LEAVE and not a[4] and not blind]
            tiles = pac.maze()
            if lev not in mazes:
                mazes[lev] = Maze(tiles)
            dots, gems = ({r * W + c for r in range(H) for c in range(W) if tiles[r][c] == k} for k in (1, 2))
            me = pac.cell(0)
            d = think(mazes[lev], me[0] * W + me[1], pac.actor(0)[2], foes, dots, gems, depth, pac.b(0x79) / max(pac.b(0x78), 1))
            if d is not None and KEYS[d] != held:
                if held:
                    pb.button_release(held)
                held = KEYS[d]
                pb.button_press(held)
        pb.tick(1, False)
    if held:
        pb.button_release(held)
    link = pac.b(LIVES)
    won = pac.mode == LEAVING and lost and pac.b(LEVEL) == 2 and pac.b(LEFT) == 0 and link > 0
    return (1 if won else 2 if link == 0 else 0), lost, spent, pac.rupees()
