"""Test du duel contre Dark Link (la Tour Sans-Nuit, 5F, 5:c4 ; code/ages/balladeDarkLink.s).

- immobile : Link reste à côté de lui, de travers, sans bouger : des coups d'épée, jamais de bombe ;
- colle : Link le suit partout ; pareil, et Dark Link n'hésite pas entre deux directions ;
- coin : pareil, Dark Link acculé dans un coin de la salle ;
- loin : Link reste loin : des flèches et des bombes ;
- colere : ses huit derniers coups : il clignote orange et gris, enchaîne les fentes, ne souffle plus ;
- prudent : sans rien tricher (la vraie vie, l'épée de base), un joueur qui s'écarte et ne frappe que
  quand il souffle arrive au bout, au moins une fois sur huit combats : c'est dur, mais on peut gagner ;
- battu, battu3 : avec l'épée de base et la Master Sword, 28 coups (20, puis 8 en berserker). Battu à l'épée, par la vraie porte ; la cage s'ouvre ; on repasse dans la salle plus tard (on
  remonte la tour après être mort) : il n'est pas revenu.

Usage : python tools/test_darklink.py DOSSIER [scenario]   (ROM=chemin pour une autre ROM)
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SCENARIOS = ('immobile', 'colle', 'coin', 'loin', 'colere', 'prudent', 'battu', 'battu3')
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
if len(sys.argv) < 3:
    runs = [(n, subprocess.Popen([sys.executable, os.path.abspath(__file__), OUT, n], stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, text=True, encoding='utf-8')) for n in SCENARIOS]
    bad = 0
    for n, p in runs:
        print('---', n)
        print(p.communicate()[0], end='')
        bad += p.returncode != 0
    print('\nTout est bon.' if not bad else '\nRATÉ : %d scénario(s)' % bad)
    sys.exit(bool(bad))

from debug_menu import Game, TEXT_ACTIVE
name = sys.argv[2]
LINK_MIMIC, ARROW, BOMB = 0x64, 0x1a, 0x47
FLAGS, LIFE, MAX_LIFE = 0xca00 + 0xc4, 0xc6aa, 0xc6ab       # (les drapeaux de la salle 5:c4)
LINK_Y, LINK_X, SWORD_LEVEL = 0xd00b, 0xd00d, 0xc6b2
HITS, BERSERK = 28, 8
GREY = 'ff7f00004a29bf14'         # (blanc, noir, gris, rouge des yeux)
fails = 0
g = Game()
m = g.m


def check(ok, what):
    global fails
    fails += not ok
    print(('ok   ' if ok else 'RATÉ ') + what)


def dark():
    return next((p for p in range(0xd080, 0xe000, 0x100) if m[p] and m[p + 1] == LINK_MIMIC), None)


def gap():
    p = dark()
    return m[LINK_Y] - m[p + 0x0b], m[LINK_X] - m[p + 0x0d]


def palette(n):
    """Une palette de sprites, comme l'écran la lit."""
    out = []
    for i in range(8):
        g.pb.memory[0xff6a] = n * 8 + i
        out.append(g.pb.memory[0xff6b])
    return bytes(out).hex()


def step_to(near):
    """Un pas vers Dark Link, jusqu'à near pixels."""
    dy, dx = gap()
    if max(abs(dy), abs(dx)) < near:
        return False
    g.pb.button(('down' if dy < 0 else 'up') if abs(dy) > abs(dx) else ('right' if dx < 0 else 'left'), 2)
    return True


g.level(8, 'Boss', 'fr')
m[FLAGS] = 0                    # (le menu de test arrive après lui : on remet la salle à zéro)
m[0xc6bf] &= 0x7f

if name in ('battu', 'battu3'):
    m[SWORD_LEVEL] = 3 if name == 'battu3' else 1
    g.warp(5, 0xcb, 0x57)
    g.w(60)
    g.text_through()
    g.route((5, 7), (5, 1))
    check(g.go('left', (5, 0xc4)), 'entré par la porte (5:c4)')
    g.w(60)
    g.text_through()
    check(dark() is not None, 'Dark Link est là')
    n, hits, life, angry, colors, grey = 0, 0, m[dark() + 0x29], None, set(), set()
    check(life == HITS, '%d coups à donner' % life)
    while dark() and n < 9000:
        m[LIFE] = m[MAX_LIFE]
        p = dark()
        hits, life = hits + (m[p + 0x29] < life), m[p + 0x29]
        if m[p + 0x38]:
            if angry is None:
                angry = hits, n
            if n - angry[1] in (3, 7, 30, 200, 260, 330):
                g.shot(os.path.join(OUT, '%s_colere%03d.png' % (name, n - angry[1])))
            colors.add(m[p + 0x1c] & 7)
        if n % 20 == 0:
            grey.add(palette(7))
        if not step_to(14) and n % 16 == 0:
            g.pb.button('b', 3)
        g.w(1)
        n += 1
    check(n < 9000, "battu à l'épée en %.0f s" % (n / 60))
    check(angry and angry[0] == HITS - BERSERK, 'en colère au %s (à %.0f s)' % (
        '%de coup' % angry[0] if angry else '?', angry[1] / 60 if angry else 0))
    check(hits in (HITS - 1, HITS), 'battu en %d coups (épée de niveau %d)' % (HITS, m[SWORD_LEVEL]))
    check(colors >= {3, 7} and grey == {GREY}, 'il clignote orange et gris (sa couleur ne change pas, même si Link pousse une statue)')
    for _ in range(24):
        g.text_through()
        g.w(30)
    check(m[FLAGS] & 0x80, 'la cage est ouverte')
    g.shot(os.path.join(OUT, 'battu_1_cage.png'))
    # assez de salles pour que le jeu oublie les ennemis tués, puis le retour
    for room in (0xcb, 0xc0, 0xc1, 0xc2, 0xc3, 0xc5, 0xc6, 0xc8, 0xc9, 0xcb):
        g.warp(5, room, 0x57)
        g.w(40)
        g.text_through()
    g.warp(5, 0xc4, 0x5c)
    seen = 0
    for _ in range(180):
        seen += dark() is not None and _ > 60
        g.w(1)
    g.shot(os.path.join(OUT, 'battu_2_retour.png'))
    check(not seen, "de retour dans la salle : il n'est pas revenu")
    check(g.tile(0x57) == 0x45, "l'escalier est toujours là")
    sys.stdout.flush()
    os._exit(bool(fails))

g.warp(5, 0xc4, 0x67)
g.w(90)
g.text_through()
g.w(30)
if name == 'prudent':
    # Pas de triche : la vie baisse pour de vrai. Le combat a sa part de hasard : jusqu'à huit essais, partis plus ou moins tard
    ready = os.path.join(OUT, 'prudent.state')
    with open(ready, 'wb') as f:
        g.pb.save_state(f)
    for late in (0, 7, 13, 22, 31, 44, 58, 75):
        with open(ready, 'rb') as f:
            g.pb.load_state(f)
        g.w(late)
        m[LIFE], m[SWORD_LEVEL], n, reach = m[MAX_LIFE], 1, 0, None
        while dark() and m[LIFE] and n < 60 * 400:
            p = dark()
            dy, dx = gap()
            if m[p + 0x38] and reach is None:
                reach = n, m[LIFE]
            phase, far = m[p + 0x31], abs(dy) + abs(dx)
            if phase == 3:
                if not step_to(15) and n % 10 == 0:
                    g.pb.button('b', 3)
            elif phase in (0, 4) and far > 40:
                step_to(15)             # (l'attirer : il se fend quand on est près)
            elif phase in (1, 2):
                # s'écarter de sa ligne, du côté où il y a de la place
                if abs(dy) > abs(dx):
                    g.pb.button('right' if m[LINK_X] < 0x78 else 'left', 2)
                else:
                    g.pb.button('down' if m[LINK_Y] < 0x58 else 'up', 2)
            g.w(1)
            n += 1
        won = dark() is None and m[LIFE] > 0
        print('     il lui reste %d coups ; colère à %s ; fini à %d s, %.1f cœurs sur %d' % (
            m[dark() + 0x29] if dark() else 0,
            '%d s avec %.1f cœurs' % (reach[0] // 60, reach[1] / 4) if reach else '?', n // 60, m[LIFE] / 4, m[MAX_LIFE] // 4), flush=True)
        if won:
            break
    check(won, 'un joueur prudent le bat, sans tricher')
    sys.stdout.flush()
    os._exit(bool(fails))
events, phase, last_turn, quick, still, longest, last = [], 0, -99, 0, 0, 0, None
face = None
spot = None


def shots():
    return {(q, m[q + 1]) for q in range(0xd0c0, 0xe000, 0x100) if m[q] and m[q + 1] in (ARROW, BOMB)}


before = shots()                # (ce qu'il a lancé pendant qu'on se plaçait ne compte pas)
for f in range(3600):
    p = dark()
    if not p:
        break
    m[LIFE] = m[MAX_LIFE]
    m[p + 0x29] = BERSERK if name == 'colere' else HITS
    if name == 'immobile':
        # de travers, à une case de lui (remis là quand il s'est éloigné : on le suit)
        dy, dx = gap()
        if f % 240 == 0:
            spot = 14 if m[p + 0x0b] < 0x60 else -14, 14 if m[p + 0x0d] < 0x78 else -14
            m[LINK_Y], m[LINK_X] = m[p + 0x0b] + spot[0], m[p + 0x0d] + spot[1]
    elif name == 'loin':
        # à l'autre bout de la salle
        if f % 60 == 0:
            m[LINK_Y], m[LINK_X] = 0x78, 0xc8 if m[p + 0x0d] < 0x78 else 0x28
    else:
        if name == 'coin' and f % 600 == 0:
            m[p + 0x0b], m[p + 0x0d], m[LINK_Y], m[LINK_X] = 0x1c, 0x18, 0x2c, 0x28
        step_to(14)
    dy, dx = gap()
    far = abs(dy) + abs(dx)
    now = shots()
    if name == 'immobile' and f % 240 < 2:
        before = now            # (Link vient d'être posé à côté de lui : lancé quand il était loin)
    events += [({ARROW: 'flèche', BOMB: 'bombe'}[i], far) for q, i in now - before]
    before = now
    if m[p + 0x31] != phase:
        phase = m[p + 0x31]
        if phase == 2:
            events.append(('épée', far))
            if len(events) < 3:
                g.shot(os.path.join(OUT, '%s_epee%d.png' % (name, len(events))))
    if m[p + 0x30] != face:
        quick += f - last_turn <= 4
        face, last_turn = m[p + 0x30], f
    at = m[p + 0x0b], m[p + 0x0d]
    still = still + 1 if at == last else 0
    longest, last = max(longest, still), at
    if f in (300, 900, 1800):
        g.shot(os.path.join(OUT, '%s_%04d.png' % (name, f)))
    g.w(1)

count = {n: [d for k, d in events if k == n] for n in ('épée', 'flèche', 'bombe')}
print('     en %d s : %s ; demi-tours en moins de 5 images : %d ; planté au plus %.1f s' % (
    f // 60, ', '.join('%s %d' % (k, len(v)) for k, v in count.items()), quick, longest / 60))
close = [d for k in ('flèche', 'bombe') for d in count[k] if d < 40]
check(not close, "jamais de bombe ni de flèche à moins de deux cases et demie (%d)" % len(close))
check(longest < 150, 'il ne reste jamais planté')
if name == 'loin':
    check(len(count['flèche']) >= 5 and len(count['bombe']) >= 5, 'de loin : des flèches et des bombes')
else:
    check(len(count['épée']) >= (30 if name == 'colere' else 12), "à côté de lui : des coups d'épée")
    check(quick <= 8, "il n'hésite pas entre deux directions")
sys.stdout.flush()
os._exit(bool(fails))
