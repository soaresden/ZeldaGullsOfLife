"""Test du volley contre Marine (code/ages/balladeFin.s, l'écran 3:2c), dans deux langues :

- la plage (1:5c) : le terrain vu d'en haut, son filet ; on ne le traverse pas, on en fait le tour des deux côtés ;
- sans Zelda, pas d'arbitre : « Va l'appeler ! » (TX_5c50), pas de partie ; Zelda invitée : les règles (TX_5b11) ;
- gratuit ; l'écran du match ; rien que la plume ; les deux joueurs se font toujours face ; Zelda sur sa
  chaise d'arbitre suit le ballon des yeux ;
- Link renvoie le ballon ; deux touches de suite : le point est pour Marine, qui se moque ;
- le ballon dans le camp de Marine : le point est pour Link, et Marine râle (TX_5aa8, TX_5aa9, puis une autre) ; il gagne : le double bisou, sa vie remonte ;
- le ballon reste toujours à l'écran : renvoyé par Marine du fond de son camp, il part bien à gauche ; au bord, il
  rebondit ; pendant de vraies parties, il ne saute jamais d'un côté à l'autre, et le point est pour le bon camp ;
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
COMPLAINTS = [0x5aa8, 0x5aa9, 0x5aaa, 0x5aab, 0x5aac, 0x5ade, 0x5c25, 0x5c26, 0x5c27, 0x5cbf, 0x5cf7, 0x5cf8]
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

    def ask():
        """Marine : « On fait quoi ? » -> « Volley » (le premier choix) ; rend les textes lus."""
        p = objects(0x14)[0]
        m[0xd00b], m[0xd00d] = m[p + 0xb] + 14, m[p + 0xd]
        g.w(4)
        g.face('up')
        g.press('a', 40)
        seen, quiet = [], 0
        while quiet < 60 and m[STATE] != 4 and len(seen) < 200:
            if m[TEXT]:
                quiet = 0
                seen.append(g.text)
                g.press('a', 20)
            else:
                quiet += 1
                g.w(1)
        return set(seen)

    def start():
        seen = ask()
        state(4)
        return seen

    def walk(y, x, key, frames=60):
        """Link posé là, une touche tenue : où il arrive."""
        m[0xd00b], m[0xd00d] = y, x
        g.w(4)
        g.hold(key, frames)
        return m[0xd00b], m[0xd00d]

    def state(value, limit=400):
        return g.wait_until(lambda: m[STATE] == value, limit)

    def fall(x, last, away):
        """Le ballon tombe au sol à ce x (last : le dernier qui l'a touché) ; Link attend au x away."""
        state(4)
        for _ in range(500):
            m[0xd00d] = away
            if m[STATE] == 4 and m[ball() + 0x39] == 0:
                m[ball() + 0x0d] = x
                m[ball() + 0x33] = m[ball() + 0x34] = 0
                m[ball() + 0x35] = last
            g.w(1)
            if m[STATE] == 5:
                return

    def complaint(name):
        """Après un point : (la réplique, l'attente sans elle)."""
        said = frames = reading = 0
        while m[STATE] == 5:
            g.w(1)
            frames += not m[TEXT]
            if m[TEXT] and not said:
                said = g.text
                g.w(50)
                shot(name)
            if m[TEXT]:                                 # A, pour la suite, image par image
                (g.pb.button_press if reading % 16 == 0 else g.pb.button_release)('a')
                reading += 1
        g.pb.button_release('a')
        return said, frames

    g.level(1, 'Ville', lang)
    g.text_through()
    m[GLOBAL_FLAGS + 0x5d // 8] |= 1 << (0x5d % 8)      # la fin vue
    m[GLOBAL_FLAGS + 0x66 // 8] &= 255 - (1 << (0x66 % 8))
    m[FEATHER_LEVEL] = 1
    g.warp(1, 0x5c, 0x67)
    g.settled()
    g.w(40)
    g.text_through()
    shot('plage')

    # Le terrain : le filet arrête Link des deux côtés, on passe à gauche et à droite, on marche sur les lignes
    check(walk(0x38, 0x48, 'down')[0] < 0x50, 'derrière le filet : on ne passe pas')
    shot('plage_derriere')
    check(walk(0x78, 0x48, 'up')[0] > 0x5a, 'devant le filet : on ne passe pas')
    shot('plage_devant')
    check(walk(0x48, 0x10, 'right', 110)[1] > 0x74, "de la maison à Marine, tout droit derrière le filet")
    check(walk(0x7a, 0x78, 'up', 70)[0] < 0x48, 'à droite du filet : on passe')
    check(walk(0x68, 0x14, 'right', 110)[1] > 0x74, 'devant le filet : on marche sur les lignes')

    # Sans Zelda : pas d'arbitre, pas de partie
    seen = ask()
    check(0x5c50 in seen and 0x5b11 not in seen, "sans Zelda : « Va l'appeler ! » (%s)" % sorted(map(hex, seen)))
    check(g.where() == (1, 0x5c) and m[STATE] == 0, 'sans Zelda : pas de partie')
    m[GLOBAL_FLAGS + 0x66 // 8] |= 1 << (0x66 % 8)

    items = m[INV_A], m[INV_B]
    m[HEALTH] = 4
    rupees = g.rupees()
    seen = start()
    check(0x5b11 in seen and 0x5c50 not in seen, 'Zelda invitée : les règles (%s)' % sorted(map(hex, seen)))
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

    # Du fond de son camp, Marine le renvoie toujours vers Link (elle vise au hasard : plusieurs fois)
    def track(frames, move=None):
        """Suivre le ballon : ses x, ses sauts (plus de 8 pixels en une image, hors service), les mauvais points."""
        xs, jumps, wrong, last, score, side = [], [], [], None, (m[LINK], m[MARINE]), None
        for i in range(frames):
            if move:
                move(i)
            g.w(1)
            if m[TEXT]:
                g.text_through(16)
                last = None
                continue
            if m[STATE] not in (4, 5) or not objects(0x17):
                last = None
                continue
            b = ball()
            x = m[b + 0x0d]
            if m[b + 0x39] or m[b + 4] == 0:
                last = None
                continue
            xs.append(x)
            if last is not None and abs(x - last) > 8 and not (abs(x - 0x50) == 10):
                jumps.append((last, x))
            now = m[LINK], m[MARINE]
            if now != score:
                if m[b + 0x31] < 3 and (now[0] > score[0]) != (x >= 0x50):
                    wrong.append((x, score, now))
                score = now
                if max(now) > 3:
                    m[LINK] = m[MARINE] = 0
                    score = 0, 0
            last = x
        return xs, jumps, wrong

    state(4, 900)
    back = []
    for n in range(14):
        state(4, 900)
        g.wait_until(lambda: m[STATE] == 4 and m[ball() + 0x39] == 0, 300)
        b, me = ball(), objects(0x18)[0]
        m[LINK] = m[MARINE] = 0
        m[me + 0x0d], m[me + 0x33] = 0x96, 0x96             # (elle est tout au fond, le ballon aussi)
        m[b + 0x0d], m[b + 0x31], m[b + 0x32], m[b + 0x35] = 0x98, 30, 0xf0, 1
        m[b + 0x33] = m[b + 0x34] = 0
        g.wait_until(lambda: m[b + 0x35] == 2, 60)
        if m[b + 0x35] == 2:
            back.append(m[b + 0x34] >= 0x80)
        m[0xd00d] = 0x28
        g.w(70)
        if m[TEXT]:
            g.text_through(16)
    check(len(back) >= 8 and all(back), 'du fond, Marine renvoie toujours le ballon vers Link (%d sur %d)' % (sum(back), len(back)))

    # De vraies parties : Link court sous le ballon, avec un peu de retard, et saute parfois
    def follow(i):
        if m[STATE] != 4 or not objects(0x17):
            return
        b = ball()
        aim = m[b + 0x36] if m[b + 0x35] == 2 else 0x28
        key = 'right' if m[0xd00d] < aim - 3 else 'left' if m[0xd00d] > aim + 3 else None
        if key and i % 5:
            g.pb.button(key, 1)
        if i % 97 == 0:
            g.pb.button('a', 12)
    xs, jumps, wrong = track(3600, follow)
    check(xs and 8 <= min(xs) and max(xs) <= 0x98, "le ballon reste à l'écran (de %d à %d)" % (min(xs), max(xs)))
    check(not jumps, 'il ne saute jamais (%s)' % jumps[:4])
    check(not wrong, 'le point est pour le bon camp (%s)' % wrong[:4])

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

    # Link marque : Marine râle (au premier point, au deuxième, puis au hasard), sans que l'attente soit plus longue
    state(4)
    last = 0
    for n in range(4):
        fall(0x5c, 2, 0x14)
        said, frames = complaint('rale_%d' % (n + 1))
        check(m[LINK] == n + 1, 'le ballon tombe chez Marine : point pour Link (%d)' % m[LINK])
        check(said in COMPLAINTS[2:] and said != last if n > 1 else said == COMPLAINTS[n], 'elle râle : %x' % said)
        check(frames <= 56, "l'attente, la réplique à part : %d images" % frames)
        last = said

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
    check(m[HEALTH] == m[HEALTH + 1], 'sa vie remonte')
    g.wait_until(lambda: g.where() == (1, 0x5c), 300)
    g.settled()
    g.w(30)
    check(g.where() == (1, 0x5c) and (m[INV_A], m[INV_B]) == items and len(objects(0x14)) == 1,
          'retour sur la plage, ses objets rendus')
    check(m[0xcc60] & 0x80 == 0, 'Link peut de nouveau se tourner')

    # Marine gagne
    start()
    check(m[STATE] == 4 and len(objects(0x2d)) == 1, 'une autre partie, Zelda toujours arbitre')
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
