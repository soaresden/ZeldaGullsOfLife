"""Test du duel contre Dark Link (la Tour Sans-Nuit, 5F, 5:c4 ; code/ages/balladeDarkLink.s).

Seul le contre parfait (l'épée au dernier moment, pendant sa fente) le blesse.
- immobile : Link reste à côté de lui, de travers, sans bouger : des coups d'épée, jamais de bombe ;
- colle : Link le suit partout ; pareil, et Dark Link n'hésite pas entre deux directions ;
- coin : pareil, Dark Link acculé dans un coin de la salle ;
- loin : Link reste loin : des flèches et des bombes ;
- colere : ses derniers contres : il clignote orange et gris, enchaîne les fentes ;
- objets : épée hors de sa fente, bombes, graines, boomerang, grappin : rien ne le blesse, ni ne l'arrête ;
- bon, moyen, maladroit : un joueur simulé (ses coups tombent à 3, 5 ou 7 images près) le bat, sans tricher sur sa vie ;
- tape : un joueur qui frappe sans arrêt ne lui fait rien ; Marine lui redit quoi faire (TX_5c42) ;
- battu, battu3 : par la vraie porte, avec l'épée de base sans la leçon de Bulle (Marine : TX_5c41), et la Master Sword
  avec elle (TX_5c3e) ; sept contres ; la cage s'ouvre ; on repasse dans la salle plus tard (on remonte la tour après
  être mort) : il n'est pas revenu.

Usage : python tools/test_darklink.py DOSSIER [scenario]   (ROM=chemin pour une autre ROM)
"""
import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SCENARIOS = ('immobile', 'colle', 'coin', 'loin', 'colere', 'objets', 'bon', 'moyen', 'maladroit', 'tape', 'battu', 'battu3')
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
PARRIES, BERSERK = 7, 3
LESSON = 0xc6d0 + 0x61 // 8, 1 << 0x61 % 8         # (la leçon de Bulle : GLOBALFLAG_BALLADE_CONTRE)
INV_B, INV_A = 0xc688, 0xc689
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


def duel(error, seed=1, limit=60 * 100, mash=False, cheat=False, each=None):
    """Le duel, joué par un humain simulé : il attend la garde de Dark Link, et frappe juste avant le choc, à « error »
    images près (écart type). Rend (images, contres, vie perdue en quarts, textes vus)."""
    rnd = random.Random(seed)
    n, parries, lost, said, press, phase = 0, 0, 0, [], None, 0
    hp, life = m[dark() + 0x29], m[LIFE]
    while dark() and m[LIFE] and n < limit:
        p = dark()
        dy, dx = gap()
        far = max(abs(dy), abs(dx))
        lost += max(0, life - m[LIFE])
        if cheat and m[LIFE] < 8:
            m[LIFE] = m[MAX_LIFE]
        life = m[LIFE]
        parries, hp = parries + (m[p + 0x29] < hp), m[p + 0x29]
        if m[p + 0x31] != phase:
            phase = m[p + 0x31]
            if phase == 1 and not mash:
                press = n + m[p + 6] + max(0, (far - 15) / 3) - 4 + rnd.gauss(0, error)
        if mash and n % 17 == 0 or press is not None and n >= press:
            g.pb.button('b', 3)
            press = None
        if phase in (0, 3, 4) and press is None:
            step_to(30)
        if m[TEXT_ACTIVE]:
            said.append(g.text)
            g.text_through()
        if each:
            each(n, p)
        g.w(1)
        n += 1
    return n, parries + (hp and not dark()), lost, said


g.level(8, 'Boss', 'fr')
m[FLAGS] = 0                    # (le menu de test arrive après lui : on remet la salle à zéro)
m[0xc6bf] &= 0x7f

if name in ('battu', 'battu3'):
    m[SWORD_LEVEL] = 3 if name == 'battu3' else 1
    m[LESSON[0]] = m[LESSON[0]] | LESSON[1] if name == 'battu3' else m[LESSON[0]] & ~LESSON[1]
    m[INV_B], m[INV_A] = 5, 0
    g.warp(5, 0xcb, 0x57)
    g.w(60)
    g.text_through()
    g.route((5, 7), (5, 1))
    check(g.go('left', (5, 0xc4)), 'entré par la porte (5:c4)')
    g.wait_text(200)
    check(g.text == (0x5c3e if name == 'battu3' else 0x5c41), 'Marine dit comment le battre (TX_%04x)' % g.text)
    g.w(60)
    g.text_through()
    check(dark() is not None, 'Dark Link est là')
    check(m[dark() + 0x29] == PARRIES, '%d contres à donner' % m[dark() + 0x29])
    angry, colors, grey = [], set(), set()

    def look(n, p):
        if m[p + 0x38]:
            if not angry:
                angry.append((n, m[p + 0x29]))
            if n - angry[0][0] in (3, 7, 30, 200):
                g.shot(os.path.join(OUT, '%s_colere%03d.png' % (name, n - angry[0][0])))
            colors.add(m[p + 0x1c] & 7)
        if n % 20 == 0:
            grey.add(palette(7))
    n, parries, lost, said = duel(4, seed=3, cheat=True, each=look)
    check(not dark(), "battu à l'épée en %.0f s" % (n / 60))
    check(angry and angry[0][1] == BERSERK, 'en colère quand il en reste %d (à %.0f s)' % (
        angry[0][1] if angry else -1, angry[0][0] / 60 if angry else 0))
    check(parries == PARRIES, 'battu en %d contres (épée de niveau %d)' % (parries, m[SWORD_LEVEL]))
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
if name in ('bon', 'moyen', 'maladroit', 'tape'):
    # Pas de triche : la vie baisse pour de vrai. Le combat a sa part de hasard : quatre combats, partis plus ou moins tard
    ready = os.path.join(OUT, name + '.state')
    with open(ready, 'wb') as f:
        g.pb.save_state(f)
    won = 0
    for seed, late in enumerate((0, 13, 31, 58) if name != 'tape' else (0, 31)):
        with open(ready, 'rb') as f:
            g.pb.load_state(f)
        g.w(late)
        m[LIFE], m[SWORD_LEVEL], m[INV_B], m[INV_A] = m[MAX_LIFE], 1, 5, 0
        n, parries, lost, said = duel({'bon': 3, 'moyen': 5, 'maladroit': 7}.get(name), seed, 60 * (40 if name == 'tape' else 100), name == 'tape')
        won += dark() is None and m[LIFE] > 0
        print('     %s en %d s : %d contres, %.1f cœurs perdus sur %d' % (
            'gagné' if not dark() else 'perdu' if not m[LIFE] else 'pas fini', n // 60, parries, lost / 4, m[MAX_LIFE] // 4), flush=True)
        if name == 'tape':
            check(not parries and dark(), 'frapper sans arrêt : pas un contre')
            check(0x5c42 in said, 'Marine lui redit quoi faire (%s)' % ' '.join('%04x' % t for t in said))
    if name != 'tape':
        need = {'bon': 4, 'moyen': 3, 'maladroit': 2}[name]
        check(won >= need, '%d combats gagnés sur 4 (au moins %d)' % (won, need))
    sys.stdout.flush()
    os._exit(bool(fails))
if name == 'objets':
    # (objet, graine choisie, nom) ; Link à côté de lui ; chacun trois fois
    m[LESSON[0]] |= LESSON[1]
    TOOLS = [(0x05, None, 'épée'), (0x03, None, 'bombe'), (0x06, None, 'boomerang'), (0x0a, None, 'grappin')]
    TOOLS += [(0x19, s, 'graine %d' % s) for s in range(5)] + [(0x0f, s, 'lance-graines %d' % s) for s in range(5)]
    for item, seed, label in TOOLS:
        slow, touched = 0, 0
        for _ in range(3):
            for k in range(300):        # (jamais pendant sa fente : ce serait un contre)
                p = dark()
                if m[p + 0x31] == 3 and m[p + 6] > 20:
                    break
                step_to(20)
                g.w(1)
            dy, dx = gap()
            m[INV_B], m[INV_A] = item, 0
            m[g.symbol('wNumBombs')[1]] = 0x10
            for i in range(5):
                m[g.symbol('wNumEmberSeeds')[1] + i] = 0x20
            if seed is not None:
                m[g.symbol('wSatchelSelectedSeeds')[1]] = m[g.symbol('wShooterSelectedSeeds')[1]] = seed
            m[p + 0x0b], m[p + 0x0d] = 0x50, 0x78
            m[LINK_Y], m[LINK_X] = 0x50 + 18, 0x78
            g.face('up')
            for k in range(90):
                if k % 20 == 0:
                    g.pb.button('b', 6)
                m[LIFE] = m[MAX_LIFE]
                p = dark()
                if not p:
                    break
                touched += m[p + 0x2b] != 0
                slow = max(slow, m[p + 0x2e])       # (Enemy.stunCounter)
                g.w(1)
            if not dark():
                break
            if m[TEXT_ACTIVE]:
                g.text_through()
        p = dark()
        alive = p is not None and m[p + 0x29] == PARRIES and not slow
        check(alive, '%s : rien (vie %s, étourdi %d ; touché pendant %d images)' % (label, m[p + 0x29] if p else 'mort', slow, touched))
        if not p:
            break
        m[p + 0x29] = PARRIES
        g.w(30)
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
    m[p + 0x29] = BERSERK if name == 'colere' else PARRIES
    if m[TEXT_ACTIVE]:
        g.text_through()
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
