"""Chaque air de la liste des musiques (code/ages/balladeMusiques.s, tools/make_musiques.py) reprend bien : il est joué,
par la liste, jusqu'après sa deuxième reprise.

Le moteur du son est lu en mémoire à chaque image (l'adresse que lit chaque canal), et le son est écouté :
- aucun canal ne s'arrête ; chacun revient en arrière (la reprise), deux fois, au même endroit ;
- le deuxième tour lit les mêmes notes que le premier, aux mêmes moments (à deux images près) ;
- autour de la reprise, pas de silence de plus d'une seconde, sauf si le morceau en a d'aussi longs ;
- à la fin, la liste répond encore.
Puis « Marine et Zelda » à l'ocarina : la chanson reprend du début, d'une salle à l'autre.

Usage : python tools/test_boucles.py DOSSIER [n de l'air]...   (ROM=, SYM= : une autre ROM ; une vingtaine de secondes, 12 à la fois)
"""
import concurrent.futures as cf
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import TEXT_ACTIVE  # noqa: E402
from make_musiques import SONGS  # noqa: E402
from test_musiques import CHANNEL_PTRS, CURSOR, ILE, MUSIC, Test, sym  # noqa: E402

VOICES = (0, 1, 4, 6)
LIMIT = 24000           # images (6 minutes 40)
QUIET = 60


def job(args):
    out, song = args
    import numpy as np
    t = Test(out, 'fr')
    g, m = t.g, t.g.m
    t.open()
    for _ in range(song):
        g.press('down', 5)
    enabled = sym('wChannelsEnabled')[1]
    g.press('a', 1)
    bank, base = sym('musicNumbers')
    number = m[bank, base + song] or ILE
    g.wait_until(lambda: m[MUSIC] == number, 60)
    g.w(4)
    on = [c for c in VOICES if m[enabled + c]]
    was = [None] * 8
    jumps = {c: [] for c in on}         # la reprise de chaque canal : (l'image, d'où, où)
    reads = {c: [] for c in on}         # chaque note lue : (l'image, l'adresse)
    track = {c: [] for c in on}         # l'adresse, à chaque image
    loud, stopped = [], set()
    for f in range(LIMIT):
        g.pb.tick(1, False)
        snd = g.pb.sound.ndarray
        loud.append(int(np.abs(np.diff(snd.astype(np.int16).sum(axis=1))).max()) if len(snd) > 1 else 0)
        for c in on:
            if not m[enabled + c]:
                stopped.add(c)
            at = m[CHANNEL_PTRS + 2 * c] | m[CHANNEL_PTRS + 2 * c + 1] << 8
            # lue entre ses deux octets, au passage d'une page (7dfe, 7d00 au lieu de 7e00) : ce n'est pas une reprise
            if was[c] is not None and at >> 8 == was[c] >> 8 and at & 0xff < 8 and was[c] & 0xff >= 0xf8:
                at += 0x100
            if at != was[c]:
                if was[c] is not None and at < was[c]:
                    jumps[c].append((f, was[c], at))
                reads[c].append((f, at))
                was[c] = at
            track[c].append(at)
        # toutes les voix ont repris deux fois, et la moitié d'un tour de plus
        if f % 60 == 0 and all(len(j) >= 2 for j in jumps.values()) and f > max(j[1][0] + (j[1][0] - j[0][0]) // 2 for j in jumps.values()) + 180:
            break
    lines, name = [], "air %2d ($%02x) %s" % (song + 1, number, SONGS[song][2])

    def check(ok, what):
        lines.append(('ok   ' if ok else 'RATÉ ') + name + ' : ' + what)

    check(on and not stopped and m[MUSIC] == number, 'aucun canal ne s\'arrête (%s)' % ' '.join(map(str, on)) + (' ; arrêtés : %s' % stopped if stopped else ''))
    alone = [c for c in on if len(jumps[c]) < 2]
    check(not alone, 'chaque canal reprend' + (' ; pas %s' % alone if alone else ' (%s)' % ', '.join('%.1f s' % ((j[1][0] - j[0][0]) / 60) for j in jumps.values())))
    # le deuxième tour, note à note : à chaque image, l'adresse lue est celle du premier tour (à deux images près : la
    # mémoire est regardée au hasard dans l'image, parfois au milieu d'une note)
    differ = []
    for c in on:
        if len(jumps[c]) < 2:
            continue
        (a, _, to), (b, _, to2) = jumps[c][:2]
        if abs(to - to2) > 8:
            differ.append(c)
        for x, p in reads[c]:
            if b + 2 <= x < b + (b - a) - 2:
                near = track[c][max(a, x - b + a - 2):x - b + a + 3]
                if not min(near) <= p <= max(near):
                    differ.append(c)
                    break
    check(not differ, 'le tour suivant lit les mêmes notes' + (' ; pas les canaux %s' % differ if differ else ''))

    # les silences (rien ne bouge à la sortie du son)
    def silence(a, b):
        best = run = 0
        for v in loud[max(0, a):b]:
            run = run + 1 if v <= 1 else 0
            best = max(best, run)
        return best

    if not alone:
        ends = sorted({j[k][0] for j in jumps.values() for k in (0, 1)})
        around = max(silence(e - 60, e + 90) for e in ends)
        rest = silence(0, ends[0] - 60)
        check(around <= max(QUIET, rest), 'pas de blanc à la reprise (%d images de silence au plus autour, %d ailleurs)' % (around, rest))
        with open(os.path.join(out, 'air_%02d.txt' % (song + 1)), 'w') as h:
            h.write('%s\n%s\n' % (ends, ' '.join(map(str, loud))))
    was_at = m[CURSOR]
    g.press('down', 8)
    check(m[CURSOR] == (was_at + 1) % len(SONGS), 'la liste répond encore')
    g.stop()
    return lines


def duo(out):
    """« Marine et Zelda », à l'ocarina, la liste refermée : Link se promène d'une salle à l'autre (l'air continue, sans
    recommencer), et il reprend du début, deux fois."""
    from test_ocarina import Ocarina
    t = Ocarina(out, 'fr')
    g, m = t.g, t.g.m
    t.give()
    g.warp(1, 0x9a, 0x55)
    g.text_through()
    g.face('down')
    t.play()
    song = t.pick(next(i for i, s in enumerate(SONGS) if s[0] == 'MUS_BALLADE_DUO'))
    t.leave()
    start = m[CHANNEL_PTRS] | m[CHANNEL_PTRS + 1] << 8
    was, loops = start, []
    for k in range(12000):
        if k % 120 == 0:
            g.pb.button_press('left' if k % 240 else 'right')
        if k % 120 == 14:
            g.pb.button_release('left')
            g.pb.button_release('right')
        if k in (1500, 7000):
            for i, v in enumerate((0x83, 0x9e if k == 1500 else 0x2b, 0, 0x55, 3)):
                m[0xcc47 + i] = v
        if m[TEXT_ACTIVE] and k % 20 == 0:
            g.pb.button('a', 3)
        g.pb.tick(1, False)
        at = m[CHANNEL_PTRS] | m[CHANNEL_PTRS + 1] << 8
        if at < was:
            loops.append((k, at))
        was = at
        if len(loops) == 2:
            break
    t.check(m[MUSIC] == song and len(loops) == 2 and abs(loops[1][0] - loops[0][0] - 5240) < 10,
            "à l'ocarina, « Marine et Zelda » reprend toutes les 87 secondes, dans les maisons aussi (%s, %d:%02x)" % ((loops,) + g.where()))
    t.check(loops and loops[0][1] <= start, 'elle reprend du début (%04x ; en refermant la liste, %04x)' % (loops[0][1], start))
    g.stop()
    return t.lines


def run(args):
    return duo(args[0]) if args[1] is None else job(args)


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    songs = [int(a) - 1 for a in sys.argv[2:]] or [*range(len(SONGS)), None]
    bad = 0
    with cf.ProcessPoolExecutor(12) as pool:
        for lines in pool.map(run, [(out, n) for n in songs]):
            print('\n'.join(lines), flush=True)
            bad += sum(x.startswith('RATÉ') for x in lines)
    print('\nTout est bon.' if not bad else '\n%d problème(s)' % bad)
    sys.exit(bad > 0)


if __name__ == '__main__':
    main()
