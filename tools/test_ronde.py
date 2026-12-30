"""La ronde : Link et Marine dans chaque salle du jeu, après la fin, avec un joueur qui fait n'importe quoi.

Dans chaque salle : posé sur une case libre, il court, saute, tape, ouvre le sac, appelle Marine (Select), répond aux questions
au hasard, sort par les bords ; le surveillant (tools/surveillance.py) note ce qui cloche. Les donjons sont faits deux fois :
finis, puis « de zéro » (salles neuves, boss vivants). Link a toujours toute sa vie.

Usage : python tools/test_ronde.py DOSSIER PARTIE.state [G:SS...] [--secondes=25] [--graine=1]
        (PARTIE.state : une partie finie où Marine suit Link : 01_viens.state de tools/avec_marine.py ; ROM=, SYM=)
"""
import collections
import concurrent.futures as cf
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from debug_menu import HEALTH, INV_A, INV_B, MAX_HEALTH, ROOM_FLAGS, ROOT, TEXT_ACTIVE, Game  # noqa: E402

DISABLED, MENU_OFF = 0xcc8a, 0xcc02
SWORD, FEATHER = 0x05, 0x17
WORKERS = 10
# Ce qui ne se refait pas (la Tour, sa salle de Ganon et ses rêves, la Fosse, la salle secrète) : comme on l'a laissé
ONCE = {(5, r) for r in range(0xc0, 0x100)}


def rooms():
    """Toutes les salles dessinées (story/salles) : (groupe, salle)."""
    out, folder = [], os.path.join(ROOT, 'story', 'salles')
    for name in sorted(os.listdir(folder)):
        if name.endswith('.txt'):
            for a, b in re.findall(r'^salle (?:(\d):)?(\w\w) decor', open(os.path.join(folder, name), encoding='utf-8').read(), re.M):
                room = (int(a or 1), int(b, 16))
                if room not in out:
                    out.append(room)
    return out


def spot(g):
    """Une case libre, dans le plus grand morceau de la salle."""
    m, big = g.m, g.m[0xcc2d] >= 4
    h, w = (11, 15) if big else (8, 10)
    free = {(r, c) for r in range(h) for c in range(w)
            if not m[0xce00 + r * 16 + c] and not 0xf3 <= g.tile(r * 16 + c) and g.tile(r * 16 + c) not in (0xe6, 0x44, 0x45, 0x46, 0x47)}
    best, seen = [], set()
    for start in free:
        if start in seen:
            continue
        part, queue = [], collections.deque([start])
        seen.add(start)
        while queue:
            r, c = queue.popleft()
            part.append((r, c))
            for n in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                if n in free and n not in seen:
                    seen.add(n)
                    queue.append(n)
        best = max(best, part, key=len)
    if not best:                             # (la mer : il nage ; un décor de roche : rien à y faire)
        best = [(r, c) for r in range(h) for c in range(w) if g.tile(r * 16 + c) >= 0xfa]
    inside = [p for p in best if 0 < p[0] < h - 1 and 0 < p[1] < w - 1] or best
    return random.choice(inside) if inside else None


def by_the_door(g, group, room):
    """La salle d'un boss : il attend que la porte se referme derrière Link ; y entrer à pied, par la salle d'à côté."""
    m = g.m
    plan = [m[2, 0xdc00 + i] for i in range(0x200)]
    for i in (i for i, r in enumerate(plan) if r == room):
        for way, step, start, door in (('up', 8, 0x17, 0x07), ('down', -8, 0x97, 0xa7), ('left', 1, 0x51, 0x50), ('right', -1, 0x5d, 0x5e)):
            j = i + step
            if not 0 <= j < 0x200 or j >> 6 != i >> 6 or not plan[j] or (step in (1, -1) and j >> 3 != i >> 3):
                continue
            for r in (plan[j], room):                    # (les portes à clé, ouvertes des deux côtés, comme dans le jeu)
                m[ROOM_FLAGS[group] + r] |= 0x0f
            g.warp(group, plan[j], start)
            if g.tile(start) >= 0xf0:                    # (pas de sol devant cette porte)
                continue
            g.text_through(3)
            shut = 0x70 <= g.tile(door) < 0x80
            for _ in range(12):
                if shut and g.where() == (group, plan[j]):   # (son volet, ouvert)
                    m[0xcf00 + door], m[0xce00 + door] = 0xa0, 0
                g.hold(way, 10)
                if g.where() == (group, room):
                    g.w(100)
                    return True
    return False


def play(g, frames):
    m, left = g.m, frames
    while left > 0:
        m[HEALTH] = m[MAX_HEALTH]
        what = random.random()
        if m[TEXT_ACTIVE]:
            if g.options_shown() and what < .5:
                g.press(random.choice(('right', 'down')), 4)
            g.press('a' if what < .9 else 'b', 12)
            left -= 14
        elif what < .62:
            n = random.randint(8, 70)
            g.hold(random.choice(('up', 'down', 'left', 'right')), n)
            left -= n + 4
        elif what < .78:
            g.press('a', random.randint(6, 30))
            left -= 20
        elif what < .94:
            way = random.choice(('up', 'down', 'left', 'right'))
            g.pb.button_press(way)
            g.w(4)
            g.press('b', 40)
            g.pb.button_release(way)
            left -= 44
        elif what < .97:
            g.press('select', 30)
            left -= 30
        elif what < .98:
            g.press('start', 60)
            g.press('start', 60)
            left -= 120
        else:
            n = random.randint(60, 200)      # (il attend)
            g.w(n)
            left -= n


def job(args):
    out, state, group, room, fresh, seconds, seed = args
    from surveillance import Surveillance
    random.seed('%d:%02x:%d:%d' % (group, room, fresh, seed))
    name = '%d%02x%s' % (group, room, 'z' if fresh else '')
    g = Game()
    m = g.m
    with open(state, 'rb') as f:
        g.pb.load_state(f)
    g.w(4)
    g.no_room.clear()
    if fresh:
        for r in range(256):                 # (« de zéro » : tout son étage)
            m[ROOM_FLAGS[group] + r] &= 0x10
    for slot, item in ((INV_A, SWORD), (INV_B, FEATHER)):
        place = next((i for i in range(INV_B, INV_B + 18) if m[i] == item), None)
        if place:
            m[place], m[slot] = m[slot], item
    veille = Surveillance(g, out, name)
    try:
        g.warp(group, room, 0x45)
        cell = spot(g)
        if cell is None:
            return name, [], {}, [], 0, 0
        g.text_through(3)
        g.warp(group, room, cell[0] * 16 + cell[1])
        g.w(90)
        if fresh and m[DISABLED] & 1 and m[MENU_OFF] and not m[TEXT_ACTIVE]:
            if not by_the_door(g, group, room):
                return name, ['SANS PORTE %d:%02x' % (group, room)], {}, [], 0, 0
        veille.reset()
        veille.lines, veille.known = [], set()
        play(g, seconds * 60)
    except Exception as e:                   # (un arrêt net se voit aussi)
        veille.report('ARRÊT', repr(e))
    return name, veille.lines, {'%04x' % k: v for k, v in veille.texts.items()}, ['%d:%02x' % r for r in veille.rooms], sum(veille.rooms.values()), veille.seen


def main():
    options = dict(a[2:].split('=') for a in sys.argv[1:] if a.startswith('--'))
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out, state = args[0], args[1]
    os.makedirs(out, exist_ok=True)
    todo = [(int(a[0]), int(a[2:], 16)) for a in args[2:]] or rooms()
    seconds, seed = int(options.get('secondes', 25)), int(options.get('graine', 1))
    jobs = [(out, state, gr, r, fresh, seconds, seed) for gr, r in todo for fresh in ((False, True) if gr in (4, 5) and (gr, r) not in ONCE else (False,))]
    lines, texts, been, total, seen = [], {}, set(), 0, 0
    with cf.ProcessPoolExecutor(WORKERS) as ex:
        for name, found, said, places, frames, there in ex.map(job, jobs, chunksize=4):
            been |= set(places)
            total, seen = total + frames, seen + there
            lines += [(name, l) for l in found]
            for k, v in said.items():
                texts.setdefault(k, v)
    for name, l in lines:
        print('RATÉ %s : %s' % (name, l))
    print('salles jamais vues : %s' % ' '.join('%d:%02x' % r for r in rooms() if '%d:%02x' % r not in been and r[0]))
    json.dump(texts, open(os.path.join(out, 'textes.json'), 'w'))
    print('%d parties, %d salles vues, %d minutes de jeu avec Marine (là %d %% du temps), %d textes ; %s' % (
        len(jobs), len(been), total // 3600, 100 * seen // max(1, total), len(texts), '%d anomalie(s)' % len(lines) if lines else 'Tout est bon'))
    sys.exit(bool(lines))


if __name__ == '__main__':
    main()
