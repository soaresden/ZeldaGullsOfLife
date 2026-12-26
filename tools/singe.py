"""Le singe : il joue au hasard, des heures de jeu en quelques minutes, et signale ce qui casse.

Il part de chaque moment du menu de test (8 îles x 6 moments), marche vers des sorties, des portes et des
cases au hasard, se sert de tous les objets, parle, ouvre les menus, s'endort et se réveille. Il note :
  hors   : une salle qui n'est pas à nous (une porte d'Ages oubliée)
  gel    : le jeu ne tourne plus (le compteur d'images est arrêté)
  main   : Link n'a plus la main depuis plus d'une minute, sans texte
  texte  : une boîte de texte que rien ne ferme
  coin   : Link est enfermé : aucune sortie, aucune porte à portée, et ses objets n'y changent rien
Pour chaque problème : une capture, un état PyBoy et les derniers gestes, dans DOSSIER.

Usage : python tools/singe.py DOSSIER [graines] [images par partie]   (ROM=chemin)
ETATS=dossier d'une partie de tools/aventure.py (même ROM) : il part de ses 21 étapes, pas du menu.
GRAINE=n : la première graine ; PROCS=n : les parties à la fois.
"""
import collections
import concurrent.futures as cf
import faulthandler
import glob
import io
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_ages
from debug_menu import HEALTH, INV_A, INV_B, MAX_HEALTH, STEPS, TEXT_ACTIVE, Game

DOORS = {0: (0xdc, 0xdd, 0xde, 0xdf, 0xed, 0xee, 0xef), 2: (0x34, 0x36, 0x44, 0x45, 0x46, 0x47, 0xaf),
         4: (0x44, 0x45, 0x46, 0x47, 0x4f)}
DIRS = {'up': (-1, 0), 'down': (1, 0), 'left': (0, -1), 'right': (0, 1)}
# l'auberge et le menu de test ; les salles d'Ages où l'on se bat (Pantin, le Récif, le Phare)
KEEP = {(3, 0x9e), (3, 0x9f), (2, 0x9f), (4, 0x2b), (5, 0x2d), (4, 0x11)}


STATES = os.environ.get('ETATS')


class Monkey:
    def __init__(self, args):
        self.out, self.island, self.step, self.seed, self.frames = args
        self.rng = random.Random('%d %d %d' % (self.island, self.step, self.seed))
        self.g = Game()
        states = sorted(glob.glob(os.path.join(STATES, '*.state'))) if STATES else []
        if states:                          # une étape de la vraie partie (tools/aventure.py)
            with open(states[(self.island - 1) * 6 + self.step], 'rb') as f:
                self.g.pb.load_state(f)
        else:
            self.g.level(self.island, STEPS[self.step], self.rng.choice(('fr', 'en')))
        self.m = self.g.m
        self.t, self.last_control, self.last_text, self.counter = 0, 0, 0, (-1, 0)
        self.rooms, self.entered, self.where = collections.Counter(), 0, None
        self.log, self.found = collections.deque(maxlen=60), {}
        self.still = [-1, 0]

    # --- jouer ---
    def w(self, n):
        for _ in range(0, n, 4):
            self.g.w(4)
            self.t += 4
        self.watch()

    def hold(self, b, n):
        self.g.pb.button_press(b)
        self.w(n)
        self.g.pb.button_release(b)

    def tap(self, b, n=8):
        self.log.append('%d %s' % (self.t, b))
        self.g.pb.button(b, 3)
        self.w(n)

    def size(self):
        return (11, 15) if self.g.where()[0] >= 4 else (8, 10)

    def cell(self):
        y, x = self.g.link()
        return min(y >> 4, 15), min(x >> 4, 15)

    def solid(self, y, x):
        return self.m[0xce00 + y * 16 + x] & 0x0f == 0x0f

    def reach(self):
        """Les cases que Link atteint en marchant -> le chemin (la case d'avant)."""
        h, w = self.size()
        start = self.cell()
        prev, todo = {start: None}, collections.deque([start])
        while todo:
            y, x = todo.popleft()
            for name, (dy, dx) in DIRS.items():
                n = (y + dy, x + dx)
                if 0 <= n[0] < h and 0 <= n[1] < w and n not in prev and not self.solid(*n):
                    prev[n] = ((y, x), name)
                    todo.append(n)
        return prev

    def exits(self, cells):
        h, w = self.size()
        group = min(self.g.where()[0] & 6, 4)
        out = []
        for y, x in cells:
            for name, (dy, dx) in DIRS.items():
                if not (0 <= y + dy < h and 0 <= x + dx < w):
                    out.append(((y, x), name))
                elif self.m[0xcf00 + (y + dy) * 16 + x + dx] in DOORS[group]:
                    out.append(((y, x), name))
        return out

    def go(self, prev, target):
        path = []
        while prev[target]:
            target, name = prev[target]
            path.append(name)
        room = self.g.where()
        for name in reversed(path[-40:]):
            before = self.cell()
            for _ in range(5):
                self.hold(name, 8)
                if self.g.where() != room or self.m[TEXT_ACTIVE]:
                    return False
                if self.cell() != before:
                    break
            if self.rng.random() < 0.06:
                self.tap(self.rng.choice('ab'), 12)
        return True

    def act(self):
        rng, g = self.rng, self.g
        if self.m[TEXT_ACTIVE]:
            self.tap(rng.choice(('a', 'a', 'a', 'b', 'down', 'right')), 12)
            return
        if self.m[0xcc00] == self.still[0]:
            self.still[1] += 1
        else:
            self.still = [self.m[0xcc00], 0]
        if self.still[1] > 40:              # fin de partie, écran titre, choix du fichier : continuer
            self.tap(rng.choice(('a', 'start', 'a')), 60)
            return
        if self.m[0xcbcb]:                  # un menu ouvert
            for _ in range(rng.randint(0, 6)):
                self.tap(rng.choice(('up', 'down', 'left', 'right', 'a', 'b', 'select')), 10)
            self.tap(rng.choice(('start', 'b')), 40)
            return
        if not self.free():
            self.w(16)
            if rng.random() < 0.1:
                self.tap(rng.choice(('a', 'left', 'right', 'up', 'down')), 8)
            return
        k = rng.random()
        if k < 0.62:
            prev = self.reach()
            exits = self.exits(prev)
            cells = list(prev)
            if exits and rng.random() < 0.6:
                target, name = rng.choice(exits)
                self.log.append('%d vers la sortie %s %s' % (self.t, target, name))
                if self.go(prev, target):
                    self.hold(name, 40)
            else:
                target = rng.choice(cells)
                self.log.append('%d vers %s' % (self.t, target))
                if self.go(prev, target):
                    self.hold(rng.choice(list(DIRS)), 6)
                    self.tap(rng.choice('ab'), 16)
        elif k < 0.75:
            b = rng.choice(list(DIRS))
            self.log.append('%d %s tenu' % (self.t, b))
            self.hold(b, rng.randint(8, 90))
        elif k < 0.88:
            for _ in range(rng.randint(1, 4)):
                self.tap(rng.choice('ab'), rng.randint(6, 30))
        elif k < 0.94:
            # un autre objet en main (échangé, comme dans le menu)
            hand, slot = rng.choice((INV_A, INV_B)), INV_B + rng.randint(2, 17)
            self.m[hand], self.m[slot] = self.m[slot], self.m[hand]
            self.log.append('%d objets %02x %02x' % (self.t, self.m[INV_B], self.m[INV_A]))
        elif k < 0.97:
            self.tap('select', 40)
        else:
            self.tap('start', 60)

    # --- surveiller ---
    def free(self):
        # ($81 : Link est arrêté ; les autres bits : les ennemis, les objets)
        return not (self.m[0xcc8a] & 0x81 or self.m[TEXT_ACTIVE] or self.m[0xcbcb]) and self.m[0xcd00] & 1

    def note(self, kind, text):
        room = self.g.where()
        key = (kind, room)
        if key in self.found:
            return
        name = '%s_%d_%02x_i%dm%dg%d' % ((kind,) + room + (self.island, self.step, self.seed))
        self.found[key] = '%s %d:%02x : %s   [%s]' % ((kind,) + room + (text, name))
        self.g.shot(os.path.join(self.out, name + '.png'))
        with open(os.path.join(self.out, name + '.state'), 'wb') as f:
            self.g.pb.save_state(f)
        with open(os.path.join(self.out, name + '.txt'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(self.log))

    def watch(self):
        m, t = self.m, self.t
        room = self.g.where()
        if room != self.where:
            self.where, self.entered = room, t
            self.rooms[room] += 1
            self.log.append('%d salle %d:%02x' % ((t,) + room))
        real = (room[0] - 2 if room[0] >= 6 else room[0], room[1])
        if real not in ROOMS and self.free():
            self.note('hors', 'une salle qui n\'est pas à nous, Link en %s' % (self.g.link(),))
            return self.restart()
        count = m[0xcc00]
        if count != self.counter[0]:
            self.counter = (count, t)
        elif t - self.counter[1] > 6000 and not m[0xcbcb]:
            self.note('gel', 'le compteur d\'images est arrêté depuis %d images' % (t - self.counter[1]))
            return self.restart()
        if not m[TEXT_ACTIVE]:
            self.last_text = t
        elif t - self.last_text > 9000:
            self.note('texte', 'une boîte ouverte depuis %d images' % (t - self.last_text))
            return self.restart()
        if self.free() or m[TEXT_ACTIVE] or m[0xcbcb]:
            self.last_control = t
        elif t - self.last_control > 4000:
            self.note('main', 'pas la main depuis %d images (dis %02x, scroll %02x, état %02x)' % (t - self.last_control, m[0xcc8a], m[0xcd00], m[0xd004]))
            return self.restart()
        # la vie remonte (sauf une partie sur quatre : il meurt, et recommence)
        if self.seed % 4 and t % 64 == 0 and m[HEALTH]:
            m[HEALTH] = m[MAX_HEALTH]
        if t - self.entered > 6000 and self.free():
            self.entered = t
            prev = self.reach()
            if not self.exits(prev) and len(prev) <= 30 and room != (5, 0xa0):   # (le cachot de la Tour)
                self.note('coin', '%d cases à portée, aucune sortie, depuis 100 s ; Link en %s' % (len(prev), self.g.link()))
                self.restart()

    def restart(self):
        self.g.pb.load_state(io.BytesIO(self.start))
        self.where = None
        self.entered = self.last_control = self.last_text = self.t
        self.counter = (-1, self.t)

    def play(self):
        # quelques bombes, graines, rubis : tout essayer
        buf = io.BytesIO()
        self.g.pb.save_state(buf)
        self.start = buf.getvalue()
        begin = time.time()
        while self.t < self.frames and time.time() - begin < LIMIT:
            self.act()
        self.g.stop()
        return list(self.found.values()), dict(self.rooms), self.t


ROOMS = set()
LIMIT = 240             # secondes, au plus, par partie


def play(args):
    global ROOMS
    if not ROOMS:
        ROOMS = check_ages.our_rooms() | KEEP
    faulthandler.dump_traceback_later(LIMIT + 60, exit=False, file=open(os.path.join(args[0], 'bloque_%d_%d_%d.txt' % args[1:4]), 'w'))
    try:
        return Monkey(args).play()
    except Exception as e:                    # (une erreur du robot, pas du jeu)
        return ['robot %s : %s %s' % (args[1:4], type(e).__name__, e)], {}, 0
    finally:
        faulthandler.cancel_dump_traceback_later()


def main():
    out = sys.argv[1]
    seeds = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    first = int(os.environ.get('GRAINE', 0))
    frames = int(sys.argv[3]) if len(sys.argv) > 3 else 60000
    os.makedirs(out, exist_ok=True)
    starts = [(i, s) for i in range(1, 9) for s in range(6)]
    if STATES:
        starts = starts[:len(glob.glob(os.path.join(STATES, '*.state')))]
    jobs = [(out, i, s, first + n, frames) for n in range(seeds) for i, s in starts]
    found, rooms, total = {}, collections.Counter(), 0
    with cf.ProcessPoolExecutor(int(os.environ.get('PROCS', 8))) as ex:
        for done in cf.as_completed([ex.submit(play, j) for j in jobs]):
            f, r, t = done.result()
            for line in f:
                print('.', line, flush=True)
                found.setdefault(' '.join(line.split()[:2]), []).append(line)
            rooms.update(r)
            total += t
    for key in sorted(found):
        print('%dx %s' % (len(found[key]), found[key][0]))
    print('%.1f heures de jeu, %d salles vues sur %d, %d problème(s)' % (total / 60 / 3600, len(rooms), len(check_ages.our_rooms() | KEEP), len(found)))
    missing = sorted((check_ages.our_rooms() | KEEP) - set(rooms))
    print('jamais vues : ' + ' '.join('%d:%02x' % r for r in missing))


if __name__ == '__main__':
    main()
