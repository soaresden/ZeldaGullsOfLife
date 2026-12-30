"""Test du boss du Terrier en rythme (code/ages/balladeTerrier.s, rex : la danse sur le mégamedley),
directement dans l'arène (4:d7) avec 64 âmes :

- la machine sort de l'ombre ; Marine explique (TX_5c40) ; Link figé face à elle, les quatre cibles ;
- la première chanson, parfaite : le titre dans la barre d'état, puis les cœurs reviennent ; la jauge
  (quatre briques à droite) monte jusqu'en haut ; la suivante arrive sans un silence ni un texte ;
- une faute : la jauge baisse de 4, le thème se tait (NR51) jusqu'au prochain coup juste ;
- rien, ou la mauvaise direction : la jauge se vide, Link perd un cœur, la chanson reprend à son début ;
- une flèche sur trois ratée ne passe pas, une sur six passe ;
- Gerudo : quatre notes serrées, la première oubliée : une seule faute, les trois autres sont justes ;
- les chansons suivantes : l'horloge ne revient jamais en arrière ; au bouquet elle explose, plus de
  flèches, de cibles ni de jauge ; le Bracelet des Âmes, et Link est libre.

Usage : python tools/test_danse.py DOSSIER_CAPTURES juste|fautes   (ROM=chemin ; les deux parties en même temps)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import INV_A, INV_B, Game, sheet
from danse_bot import BUTTONS, CHARTS_DATA, NR51, now, play_song, ram, rex_var

OUT = sys.argv[1]
PART = sys.argv[2]
os.makedirs(OUT, exist_ok=True)
SOULS, SOUL_STATE = 0xc6c4, 0xc6c5
HEALTH, MAX_HEALTH = 0xc6aa, 0xc6ab
INTERAC, TEXT = 0xeb, 0xcba0
NO_STATUS_BAR = Game.symbol('wDontUpdateStatusBar')[1]
CAMERA_Y, CAMERA_X = 0xffaa, 0xffac   # hCameraY, hCameraX
NAMES = ['la Berceuse', 'la Déesse', 'les Tempêtes', 'Gerudo', 'Lorule']
errors, shots = [], []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        print('     ', g.describe())
        g.shot(os.path.join(OUT, 'rate_%s%02d.png' % (PART, len(errors))))


def objects(subid):
    return [s for s in range(0xd0, 0xe0)
            if ram(g, (s << 8) + 0x40) and ram(g, (s << 8) + 0x41) == INTERAC and ram(g, (s << 8) + 0x42) == subid]


def path(name):
    return os.path.join(OUT, name)


def shot(name, label):
    g.shot(path(name))
    shots.append((path(name), label))


def gauge():
    return rex_var(g, b, 0x37)


def bricks():
    return [g.tile(0x4b + 16 * i) for i in range(4)]


def dancing():
    """Jusqu'à ce que la chanson (re)commence."""
    for _ in range(400):
        if rex_var(g, b, 0x32) == 2:
            break
        g.w(1)


g = Game()
g.level(5, 'Ville')
g.m[INV_A], g.m[INV_B] = 0x05, 0x00
g.text_through()
g.m[SOUL_STATE] = 0x01 | 0x08     # le gantelet ; le texte de l'arène déjà dit
g.m[SOULS] = 64
g.warp(4, 0xd7, 0x97)
g.settled()
g.w(30)
check(g.wait_text(200), 'le boss apparaît : Marine')
g.text_through()
boss = objects(0x0c)
check(len(boss) == 1, 'la machine possédée')
b = boss[0]
g.w(60)
check(g.wait_text(200), 'Marine explique la danse (TX_5c40)')
if PART == 'fautes':
    g.m[1, (b << 8) + 0x70] = 4       # (à partir de la deuxième chanson)
g.text_through()
dancing()
g.w(4)
check(ram(g, 0xd00b) == 0x78 and ram(g, 0xd00d) == 0x78, 'Link figé face à la machine')
check((g.m[CAMERA_Y], g.m[CAMERA_X]) == (8, 0x28), "l'écran montre la machine en entier")
check(g.m[0xcc8a] & 1 == 1 and g.m[0xcc02] == 1, 'Link et le menu bloqués')
check(len(objects(0x28)) == 1, 'les quatre cibles')
check(bricks() == [0xe3, 0xe4, 0xe5, 0xe6] and gauge() == 10, 'la jauge, à moitié pleine')
check(g.m[NO_STATUS_BAR] == 1, 'le titre dans la barre')
g.w(30)


def perfect(n, more):
    """La chanson n, parfaite."""
    log = []
    before = gauge()
    pics = {t: path('%s_%d.png' % (PART, n * 1000 + t)) for t in more}
    hits, judged = play_song(g, b, log=log, shots=pics)
    shots.extend((p, 'Chanson %d : %s' % (n + 1, NAMES[n])) for p in pics.values())
    total = len(CHARTS_DATA[n])
    check(hits == judged == total, 'chanson %d (%s) : toutes justes (%d/%d)' % (n + 1, NAMES[n], hits, judged))
    check(gauge() == min(20, before + total), 'la jauge monte (%d -> %d)' % (before, gauge()))
    check(not any(x[3] for x in log), 'pas un texte')
    back = [(x[0], y[0]) for x, y in zip(log, log[1:]) if not x[0] <= y[0] <= x[0] + 8]
    check(not back, "la musique continue d'une traite %s" % back)
    check(all(x[2] == 0xff for x in log[5:]), "le thème s'entend tout du long")
    check(rex_var(g, b, 0x30) == 4 - n, 'il reste %d chanson(s)' % (4 - n))


if PART == 'juste':
    shot('d02_titre.png', 'Le titre de la chanson')
    g.w(170)
    check(g.m[NO_STATUS_BAR] == 0, 'les cœurs reviennent')
    for n in range(5):
        perfect(n, {0: (400, 700), 1: (60, 500), 2: (60, 700), 3: (60, 600), 4: (60, 700)}[n])
        g.w(2)
    check(rex_var(g, b, 0x04) >= 3, 'le bouquet : elle explose')
    check(g.m[0xcc8a] & 1 == 1, 'Link la regarde')
    g.w(10)
    check(not objects(0x27) and not objects(0x28), 'plus de flèches ni de cibles')
    check(bricks() == [0xa0] * 4 and g.m[NO_STATUS_BAR] == 0, 'plus de jauge ni de titre')
    g.w(20)
    shot('d10_explose.png', 'Elle explose')
    for _ in range(400):
        g.w(1)
        if g.m[SOUL_STATE] & 2:
            break
    check(g.m[SOUL_STATE] & 2 == 2, 'le gantelet absorbe son âme : le Bracelet des Âmes')
    check(g.m[0xcc8a] & 1 == 0 and g.m[0xcc02] == 0, 'Link libre')

else:
    # Une faute au milieu : la jauge tombe, le thème se tait ; un coup juste : il revient
    log = []
    hits, judged = play_song(g, b, count=4, log=log)
    check((hits, judged, gauge()) == (4, 4, 14), 'quatre coups justes : la jauge à 14 (%d)' % gauge())
    hits, judged = play_song(g, b, miss_every=1, count=1)
    check((hits, gauge()) == (0, 10), 'une faute : la jauge à 10 (%d)' % gauge())
    g.w(2)
    check(g.m[NR51] == 0xff ^ 0x22, 'le thème se tait (NR51 %02x)' % g.m[NR51])
    shot('f1_faute.png', 'Une faute')
    hits, judged = play_song(g, b, count=1)
    g.w(2)
    check(g.m[NR51] == 0xff, 'un coup juste : il revient')
    # Rien : perdu
    g.m[HEALTH] = g.m[MAX_HEALTH]
    health = g.m[HEALTH]
    start = now(g, b)
    hits, judged = play_song(g, b, miss_every=1)
    check(hits == 0 and rex_var(g, b, 0x32) == 3, 'plus rien : la jauge se vide (après %d fautes)' % judged)
    check(g.m[HEALTH] == health - 4, 'Link perd un cœur (%d -> %d)' % (health, g.m[HEALTH]))
    g.w(25)
    shot('f2_perdu.png', 'Perdu')
    check(not objects(0x27) and not g.m[TEXT], 'plus de flèches ; pas de texte')
    dancing()
    g.w(3)
    check(rex_var(g, b, 0x30) == 4 and now(g, b) < 0x4b0 + 12 and gauge() == 10,
          'la chanson reprend à son début (%04x), la jauge à moitié' % now(g, b))
    g.w(30)
    shot('f3_reprise.png', 'La chanson reprend')
    # La mauvaise direction ; une sur trois ratée : perdu aussi
    hits, judged = play_song(g, b, wrong=True)
    check(hits == 0 and rex_var(g, b, 0x32) == 3, 'la mauvaise direction : perdu (%d fautes)' % judged)
    dancing()
    hits, judged = play_song(g, b, miss_every=3)
    check(rex_var(g, b, 0x32) == 3, 'une flèche sur trois ratée : perdu (%d/%d)' % (hits, judged))
    # Le dernier quart de cœur ne part jamais
    dancing()
    g.m[HEALTH] = 4
    g.w(5)
    for _ in range(900):
        g.w(1)
        if rex_var(g, b, 0x32) == 3:
            break
    check(g.m[HEALTH] == 1, 'à un cœur : il reste un quart (%d)' % g.m[HEALTH])
    dancing()
    hits, judged = play_song(g, b, miss_every=6)
    check(rex_var(g, b, 0x30) == 3, 'une sur six ratée : la chanson passe (%d/%d)' % (hits, judged))
    # Gerudo : des notes à 7 images l'une de l'autre, plus serrées que la marge
    g.m[1, (b << 8) + 0x70] = 2
    g.m[1, (b << 8) + 0x72] = 1
    dancing()
    times = [t for t, _ in CHARTS_DATA[3]]
    check(min(y - x for x, y in zip(times, times[1:])) == 7, 'Gerudo : les notes du thème, une par une (%d)' % len(times))
    hits, judged = play_song(g, b, count=4)
    for _ in range(200):
        if times[5] - now(g, b) <= 1:
            break
        g.w(1)
    for lane in (1, 3, 2):
        g.pb.button(BUTTONS[lane], 4)
        g.w(7)
    check(gauge() == 10 + 4 - 3 + 3, 'la première des quatre oubliée : une faute, trois coups justes (la jauge à %d)' % gauge())
sheet(shots, path('planche_%s.png' % PART))
print('\nTout est bon.' if not errors else '\n%d problème(s)' % len(errors))
