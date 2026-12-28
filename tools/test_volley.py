"""Test du volley contre Marine (code/ages/balladeFin.s, l'écran 3:2c), en français et en anglais :

- gratuit ; l'écran du match ; rien que la plume ; les deux joueurs se font toujours face ; Zelda sur sa
  chaise d'arbitre suit le ballon des yeux (et la chaise est vide si on ne l'a pas invitée) ;
- Link renvoie le ballon ; deux touches de suite : le point est pour Marine, qui se moque ;
- le ballon dans le camp de Marine : le point est pour Link ; il gagne : le double bisou, sa vie remonte ;
- retour sur la plage, ses objets rendus ; Marine gagne : pas de bisou.

Usage : python tools/test_volley.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import GLOBAL_FLAGS, INV_A, INV_B, Game

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
STATE, LINK, MARINE = 0xc5ac, 0xc5ad, 0xc5ae
HEALTH, TEXT, FEATHER_LEVEL = 0xc6aa, 0xcba0, 0xc6f8
errors = []


def check(ok, what):
    print(('ok    ' if ok else 'ECHEC ') + what)
    if not ok:
        errors.append(what)


def run(lang):
    g = Game()
    m = g.m

    def objects(subid):
        return [p for p in range(0xd240, 0xe000, 0x100) if m[p] and m[p + 1] == 0xeb and m[p + 2] == subid]

    def shot(name):
        g.shot(os.path.join(OUT, '%s_%s.png' % (lang, name)))

    def ball():
        return objects(0x17)[0]

    def start():
        p = objects(0x14)[0]
        m[0xd00b], m[0xd00d] = m[p + 0xb] + 14, m[p + 0xd]
        g.w(4)
        g.face('up')
        g.press('a', 40)
        for _ in range(40):
            if m[STATE] == 4:
                return
            g.text_through(20)
            g.w(12)

    def state(value, limit=400):
        return g.wait_until(lambda: m[STATE] == value, limit)

    g.level(1, 'Ville', lang)
    g.text_through()
    for flag in (0x5d, 0x66):       # la fin vue, Zelda invitée
        m[GLOBAL_FLAGS + flag // 8] |= 1 << (flag % 8)
    m[FEATHER_LEVEL] = 1
    g.warp(1, 0x5c, 0x55)
    g.settled()
    g.w(40)
    g.text_through()
    items = m[INV_A], m[INV_B]
    m[HEALTH] = 4
    rupees = g.rupees()
    start()
    check(g.where() == (3, 0x2c) and m[STATE] == 4, "l'écran du volley, la partie commence")
    check(g.rupees() == rupees, 'le volley est gratuit')
    check((m[INV_A], m[INV_B]) == (0x17, 0), 'rien que la plume')
    check(len(objects(0x2d)) == 1 and len(objects(0x18)) == 1 and len(objects(0x2e)) == 2,
          'Marine, Zelda arbitre, les deux scores')
    shot('match')

    # Link renvoie le ballon ; Zelda le suit des yeux ; Link regarde toujours Marine
    looks, faces = set(), set()
    zelda = objects(0x2d)[0]
    g.wait_until(lambda: m[ball() + 0x35] == 1, 300)
    check(m[ball() + 0x35] == 1, 'Link renvoie le ballon')
    for key in ('left', 'up', 'down', 'right'):
        g.pb.button_press(key)
        for i in range(20):
            g.w(1)
            faces.add(m[0xd008])
            looks.add((m[zelda + 0x3e], m[zelda + 0x3f]))
        g.pb.button_release(key)
    check(faces == {1}, 'Link regarde toujours Marine')
    for _ in range(100):
        g.w(1)
        looks.add((m[zelda + 0x3e], m[zelda + 0x3f]))
    check(len(looks) >= 2, 'Zelda suit le ballon des yeux')

    # deux touches de suite
    state(4, 900)
    g.wait_until(lambda: m[STATE] == 5, 1500)
    while m[STATE] != 4:
        g.w(5)
        if m[TEXT]:
            g.text_through(20)
    m[LINK] = m[MARINE] = 0
    b = ball()
    m[b + 0x35], m[b + 0x3b], m[b + 0x39] = 1, 0, 0     # Link vient de le toucher
    m[b + 0x33] = m[b + 0x34] = 0
    for _ in range(300):
        m[0xd00d] = 0x28
        m[b + 0x0d] = 0x28
        g.w(1)
        if m[STATE] == 5:
            break
    check((m[LINK], m[MARINE]) == (0, 1) and m[b + 0x31] > 2, 'deux touches de suite : point pour Marine')
    g.wait_until(lambda: m[TEXT], 120)
    check(m[TEXT] != 0, 'Marine se moque')
    g.w(40)
    shot('moquerie')
    g.text_through()

    # Link gagne : le double bisou
    state(4)
    m[LINK] = 4
    for _ in range(500):
        m[0xd00d] = 0x14
        if m[STATE] == 4 and m[ball() + 0x39] == 0:
            m[ball() + 0x0d] = 0x5c
            m[ball() + 0x33] = m[ball() + 0x34] = 0
            m[ball() + 0x35] = 2        # (Marine vient de le toucher : sa deuxième touche)
        g.w(1)
        if m[STATE] == 5:
            break
    check(m[LINK] == 5, 'le ballon tombe chez Marine : point pour Link')
    state(6)
    g.w(40)
    g.text_through()
    state(8)
    hearts = 0
    for i in range(230):
        g.w(1)
        hearts = max(hearts, len(objects(0x2f)))
        if i == 150:
            shot('bisou')
    check(hearts == 2, 'le double bisou')
    check(m[HEALTH] == 12, 'sa vie remonte')
    g.wait_until(lambda: g.where() == (1, 0x5c), 300)
    g.settled()
    g.w(30)
    check(g.where() == (1, 0x5c) and (m[INV_A], m[INV_B]) == items and len(objects(0x14)) == 1,
          'retour sur la plage, ses objets rendus')
    check(m[0xcc60] & 0x80 == 0, 'Link peut de nouveau se tourner')

    # Marine gagne, sans arbitre
    m[GLOBAL_FLAGS + 0x66 // 8] &= 255 - (1 << (0x66 % 8))
    start()
    check(m[STATE] == 4 and not objects(0x2d), "sans Zelda : la chaise est vide")
    m[MARINE] = 4
    for _ in range(900):
        m[0xd00d] = 0x40
        if m[STATE] == 4 and m[ball() + 0x39] == 0:
            m[ball() + 0x0d] = 0x14
        g.w(1)
        if m[STATE] == 6:
            break
    check(m[MARINE] == 5, 'le ballon tombe chez Link : Marine gagne')
    g.w(40)
    shot('perdu')
    g.text_through()
    kiss = False
    for _ in range(300):
        g.w(1)
        kiss |= m[STATE] == 8
        if g.where() == (1, 0x5c):
            break
    g.settled()
    check(g.where() == (1, 0x5c) and not kiss and (m[INV_A], m[INV_B]) == items, 'pas de bisou, retour sur la plage')
    g.stop()


for language in ('fr', 'en'):
    print('---', language)
    run(language)
print('%d échec(s)' % len(errors))
sys.exit(1 if errors else 0)
