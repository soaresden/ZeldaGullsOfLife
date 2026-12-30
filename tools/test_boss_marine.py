"""Les boss et les mini-boss avec Marine et sans elle : les mêmes combats, au hasard, « de zéro » ; ce que le boss fait (ses
états), sa vie. Un état que le boss prend quand Link est seul et jamais quand Marine est là : elle l'empêche de jouer
(il faut l'avoir vu dans la moitié des combats de Link seul : un coup de chance ne compte pas).

Usage : python tools/test_boss_marine.py DOSSIER PARTIE.state [--secondes=40] [--graines=3] [--salles=42c,464]
        (PARTIE.state : une partie finie où Marine suit Link : 01_viens.state de tools/avec_marine.py)
"""
import collections
import multiprocessing
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import HEALTH, INV_A, INV_B, MAX_HEALTH, ROOM_FLAGS, TEXT_ACTIVE, Game  # noqa: E402
import test_ronde  # noqa: E402

FOLLOW = 0xc4bf
NAMES = dict(enumerate('VERAN VERAN VERAN GANON 05 06 RAMROCK'.split(), 1)) | dict(zip(range(0x70, 0x80), 'GIANT_GHINI SWOOPER SUBTERROR ARMOS_WARRIOR SMASHER VIRE ANGLER_FISH BLUE_STALFOS PUMPKIN_HEAD '
                 'HEAD_THWOMP SHADOW_HAG EYESOAR SMOG OCTOGON PLASMARINE RAMROCK'.split()))
ROOMS = [(4, 0x18), (4, 0x13), (4, 0x80), (4, 0x2b), (4, 0x2c), (5, 0x12), (5, 0x36), (4, 0x47), (4, 0xbf), (4, 0xb1),
         (4, 0xb4), (5, 0x78), (4, 0x54), (4, 0x64), (5, 0x83)]

def job(args):
    out, state, group, room, follow, seconds, seed = args
    random.seed('%d:%02x:%d' % (group, room, seed))
    g = Game()
    m = g.m
    with open(state, 'rb') as f:
        g.pb.load_state(f)
    g.w(4)
    m[FOLLOW] = follow
    for r in range(256):                     # (« de zéro » : tout son étage)
        m[ROOM_FLAGS[group] + r] &= 0x10
    for slot, item in ((INV_A, test_ronde.SWORD), (INV_B, test_ronde.FEATHER)):
        place = next((i for i in range(INV_B, INV_B + 18) if m[i] == item), None)
        if place:
            m[place], m[slot] = m[slot], item
    g.warp(group, room, 0x45)                # (le plan de ce donjon, pour trouver la porte)
    g.text_through(3)
    if not test_ronde.by_the_door(g, group, room):
        g.warp(group, room, 0x45)
        cell = test_ronde.spot(g)
        if cell is None:
            return args, {}, {}, 0, 0
        g.warp(group, room, cell[0] * 16 + cell[1])
        g.w(90)
    states, life, frames, dead = collections.defaultdict(collections.Counter), {}, 0, 0
    tick = g.pb.tick

    def watched(count=1, render=True, *a):
        nonlocal frames, dead
        for _ in range(count):
            tick(1, render, *a)
            m[HEALTH] = m[MAX_HEALTH]
            if g.where() != (group, room) or m[TEXT_ACTIVE]:
                continue
            frames += 1
            for b in range(0xd080, 0xe080, 0x100):
                if m[b] and m[b + 1] in NAMES:
                    key = m[b + 1], m[b + 2]
                    # (les premiers numéros : tout se passe dans leur sous-état)
                    states[key][m[b + 4] << 8 | m[b + 5] if m[b + 1] < 0x70 else m[b + 4]] += 1
                    life.setdefault(key, []).append(m[b + 0x29]) if not life.get(key) or life[key][-1] != m[b + 0x29] else None
        return True

    g.pb = type('Watched', (), {'tick': staticmethod(watched), '__getattr__': lambda s, n, real=g.pb: getattr(real, n)})()
    end = frames + seconds * 60
    loops = 0
    while frames < end and loops < 40 and g.where() == (group, room):
        test_ronde.play(g, 240)
        loops += 1
    if follow and seed == 0:
        g.shot(os.path.join(out, '%d%02x.png' % (group, room)))
    return args, {k: dict(v) for k, v in states.items()}, life, frames, g.where() != (group, room)


def main():
    options = dict(a[2:].split('=') for a in sys.argv[1:] if a.startswith('--'))
    out, state = [a for a in sys.argv[1:] if not a.startswith('--')]
    os.makedirs(out, exist_ok=True)
    seconds, seeds = int(options.get('secondes', 40)), int(options.get('graines', 3))
    rooms = [(int(v[0]), int(v[1:], 16)) for v in options['salles'].split(',')] if 'salles' in options else ROOMS
    jobs = [(out, state, gr, r, f, seconds, s) for gr, r in rooms for f in (1, 0) for s in range(seeds)]
    seen = collections.defaultdict(lambda: [collections.defaultdict(collections.Counter), collections.defaultdict(list), 0, collections.Counter()])
    with multiprocessing.Pool(int(options.get('coeurs', 14))) as pool:
        for args, states, life, frames, left in pool.imap_unordered(job, jobs):
            s = seen[args[2], args[3], args[4]]
            s[2] += frames
            for k, v in states.items():
                s[0][k].update(v)
                s[3].update((k, x) for x in v)
                s[1][k].append(min(life[k]) if life.get(k) else None)
    bad = 0
    for gr, r in rooms:
        with_, alone = seen[gr, r, 1], seen[gr, r, 0]
        keys = sorted(set(with_[0]) | set(alone[0]))
        if not keys:
            print('--   %d:%02x : pas de boss vu' % (gr, r))
        for k in keys:
            a, b = with_[0][k], alone[0][k]
            missing = [x for x in b if b[x] >= 20 and not a[x] and alone[3][k, x] * 2 >= seeds]
            bad += bool(missing)
            show = lambda c: ' '.join('%02x:%d%%' % (x, 100 * c[x] / max(1, sum(c.values()))) for x in sorted(c))
            print('%s %d:%02x %s/%02x%s' % ('RATÉ' if missing else 'ok  ', gr, r, NAMES[k[0]], k[1],
                                            ' : jamais avec Marine : ' + ' '.join('%02x' % x for x in missing) if missing else ''))
            print('       avec elle  %s | vie la plus basse %s' % (show(a), with_[1][k]))
            print('       seul       %s | vie la plus basse %s' % (show(b), alone[1][k]))
    print('%d état(s) perdu(s)' % bad if bad else 'Tout est bon')
    sys.exit(bool(bad))


if __name__ == '__main__':
    main()
