"""Test du casse-pierres des Gorons (code/ages/balladeBriques.s) : la mine de Mont-Braise (5:b2), l'écran 3:2d.

- Roulo : « Non », la partie payée 10 rubis, pas assez de rubis ;
- une chance de moins quand Roulo tombe, perdu à la troisième, retour dans la mine, les objets revenus ;
- les trois tableaux joués jusqu'au bout (un joueur automatique met la poutre sous Roulo), le compte des pierres
  comparé à l'écran, les rubis des dorées ;
- gagné : le quart de cœur une seule fois, puis 20 rubis.

Usage : python tools/test_briques.py [DOSSIER]    (ROM= : la ROM ; SYM= : ses symboles)
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image  # noqa: E402
from debug_menu import ROOM_FLAGS, Game  # noqa: E402

STATE, LEFT, LEVEL, CHANCES, BALL = [Game.symbol('wBriques' + n)[1] for n in ('State', 'Left', 'Level', 'Chances', 'Ball')]
HEALTH, QUARTERS, OPTION = 0xc6ab, 0xc6ac, 0xcba1
g = m = None        # (tools/cent.py y met sa partie à lui)
OUT = 'out/test_briques'
errors, shots = [], []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        g.shot(os.path.join(OUT, 'rate_%02d.png' % len(errors)))


def shoot():
    shots.append(g.pb.screen.image.convert('RGB').copy())


def talk(answer):
    """Parler à Roulo et répondre (0 oui, 1 non)."""
    g.stand(6, 7)
    g.hold('up', 8)
    g.press('a', 40)
    text = g.text
    for _ in range(40):
        if m[OPTION] == 1:
            break
        g.press('a', 20)
    g.w(40)
    if answer:
        g.hold('right', 6)
        g.w(16)
    g.press('a', 20)
    return text


def arrived(where):
    for _ in range(60):
        if g.where() == where:
            break
        g.w(5)
    g.w(40)
    return g.where() == where


def result():
    """De retour dans la mine : le texte de Roulo, une fois l'écran revenu."""
    ok = arrived((5, 0xb2))
    for _ in range(60):
        if m[0xcba0]:
            break
        g.w(5)
    g.w(20)
    return g.text if ok else 0


def objects(sub):
    """Les objets $eb du sous-type sub : leur page."""
    return [p for p in range(0xd0, 0xe0) if m[p * 256 + 0x40] and m[p * 256 + 0x41] == 0xeb and m[p * 256 + 0x42] == sub]


def stones():
    n = 0
    for r in range(1, 5):
        for c in range(1, 9):
            b = m[0xcf00 + r * 16 + c] - 0x40
            n += (b & 3 != 0) + (b >> 2 != 0) if 0 <= b < 16 else 0
    return n


def play(lose=False, frames=60 * 60 * 4):
    """Jouer jusqu'au retour dans la mine ; rend les images de chaque tableau."""
    held, aim, times, level, start, still, seen = None, 0, [], 0, 0, 0, None
    for f in range(frames):
        if g.where() != (3, 0x2d):
            break
        if m[LEVEL] != level:
            times.append(f - start)
            level, start = m[LEVEL], f
        if g.m[0xcba0]:
            if held:
                g.pb.button_release(held)
                held = None
            if f % 24 == 0:
                g.pb.button('a')
            g.pb.tick(1, True)
            continue
        want = None
        ball = objects(0x36)
        if ball and m[STATE] == 2:
            p = ball[0] * 256
            if m[BALL] == 0 and f % 30 == 0:
                g.pb.button('a')
                aim = random.randint(-15, 15)
            elif m[BALL] == 1 and not lose:
                y, x, vy = m[p + 0x4b], m[p + 0x4d], m[p + 0x73]
                if vy >= 0x80 and random.random() < .1:
                    aim = random.randint(-15, 15)
                link = m[0xd00d]
                goal = max(0x20, min(0x80, x + aim))
                want = 'left' if goal < link - 2 else 'right' if goal > link + 2 else None
            seen = (m[LEFT], stones())
            still = still + 1 if seen[0] != seen[1] else 0
            if still == 8:
                check(False, 'le compte des pierres (%d, à l\'écran %d)' % seen)
        if want != held:
            if held:
                g.pb.button_release(held)
            if want:
                g.pb.button_press(want)
            held = want
        g.pb.tick(1, True)
        if f % 240 == 200:
            shoot()
    if held:
        g.pb.button_release(held)
    times.append(f - start)
    return times


def rupees(n):
    a = Game.symbol('wNumRupees')[1]
    m[a], m[a + 1] = int(str(n % 100), 16), int(str(n // 100), 16)


def items():
    return m[0xc688], m[0xc689]


def main():
    global g, m, OUT
    OUT = sys.argv[1] if len(sys.argv) > 1 else OUT
    os.makedirs(OUT, exist_ok=True)
    random.seed(int(os.environ.get('GRAINE', '3')))
    g = Game()
    g.level(4, 2)
    m = g.m
    g.warp(5, 0xb2, 0x87)
    g.w(60)
    shoot()
    check(g.where() == (5, 0xb2) and g.tile(0x1b) == 0xef, 'la mine : plus de coffre au fond')
    rupees(100)
    check(talk(1) == 0x5c9a, 'Roulo se présente (TX_5c9a)')
    g.w(60)
    check(g.where() == (5, 0xb2) and g.rupees() == 100, '« Non » : on ne paie pas, on reste')
    rupees(9)
    check(talk(0) == 0x5c9b, 'la fois suivante, plus court (TX_5c9b)')
    g.w(20)
    check(g.text == 0x5ca3 and g.where() == (5, 0xb2) and g.rupees() == 9, '9 rubis : pas assez (TX_5ca3)')
    g.text_through()
    rupees(100)
    bag = items()

    # Perdu : on ne rattrape rien
    talk(0)
    check(arrived((3, 0x2d)) and g.rupees() == 90, "l'écran de la partie, 10 rubis payés")
    check(items() == (0, 0), 'les mains vides')
    g.w(60)
    check(m[LEFT] == stones() == 24 and m[CHANCES] == 3, 'le premier tableau : 24 pierres, trois chances')
    shoot()
    play(lose=True)
    check(result() == 0x5c9f, 'trois chutes : perdu (TX_5c9f), dans la mine')
    shoot()
    g.text_through()
    check(items() == bag, 'ses objets revenus')
    check(not g.room_flags(5, 0xb2) & 0x40, 'pas de quart de cœur')
    g.w(30)
    y, x = g.link()
    g.hold('down', 20)
    check(g.link()[0] > y, 'Link peut marcher')

    # Les chances ne reviennent pas d'un tableau à l'autre
    rupees(100)
    talk(0)
    arrived((3, 0x2d))
    left = []
    for level in (0, 1, 2):
        for _ in range(60):
            g.press('a', 10)
            if m[STATE] == 2 and m[LEVEL] == level and m[BALL] == 1:
                break
        for _ in range(100):
            if m[BALL] == 2:
                break
            for p in objects(0x36):      # (Link sous un bord, Roulo de l'autre côté : il tombe)
                m[0xd00d] = 0x20 if m[p * 256 + 0x4d] > 80 else 0x80
            g.w(4)
        left.append(m[CHANCES])
        if level < 2:
            g.w(100)
            m[LEFT] = 0
            g.w(100)
            left.append(m[CHANCES])
    check(left == [2, 2, 1, 1, 0], 'trois chances pour les trois tableaux : %s' % left)
    check(result() == 0x5c9f, 'la troisième chute, au dernier tableau : perdu')
    g.text_through()
    g.w(30)

    # Gagné, deux fois
    for turn in (1, 2):
        rupees(100)
        heart = m[HEALTH] + m[QUARTERS]
        tries = 0
        while tries < 6:
            tries += 1
            before = g.rupees()
            talk(0)
            if not arrived((3, 0x2d)):
                check(False, 'la partie %d ne démarre pas' % turn)
                break
            times = play()
            if result() != 0x5c9f:
                break
            g.text_through()
            rupees(100)
        shoot()
        won = before - 10
        check(g.text == (0x5ca0 if turn == 1 else 0x5ca1), 'gagné, partie %d (TX_%04x ; %d essai(s) ; tableaux en %s s)' % (
            turn, g.text, tries, ' '.join('%d' % (t / 60) for t in times)))
        gems = g.rupees() - won
        check(gems % 5 == 0 and 0 <= gems <= 60, 'les rubis des pierres dorées : %d' % gems)
        n = g.rupees()
        g.text_through()
        g.w(60)
        g.text_through()
        g.w(90)
        g.text_through()
        if turn == 1:
            check(m[HEALTH] + m[QUARTERS] == heart + 1, 'un quart de cœur (%d -> %d)' % (heart, m[HEALTH] + m[QUARTERS]))
            check(g.room_flags(5, 0xb2) & 0x40, 'son drapeau ($40 de 5:b2)')
        else:
            check(m[HEALTH] + m[QUARTERS] == heart, 'pas de second quart de cœur')
            check(g.rupees() == n + 20, '20 rubis (%d -> %d)' % (n, g.rupees()))
        shoot()
    # Une partie qui a déjà ses douze cœurs : des rubis à la place du quart (le tableau est fini d'un coup, ici)
    m[ROOM_FLAGS[5] + 0xb2] &= ~0x40
    m[HEALTH], m[QUARTERS] = 0x30, 0
    rupees(100)
    talk(0)
    arrived((3, 0x2d))
    m[LEVEL] = 2
    for _ in range(30):
        g.w(20)
        g.press('a', 5)
        if m[STATE] == 2:
            break
    m[LEFT] = 0
    text, n = result(), g.rupees()
    g.text_through()
    g.w(60)
    check(text == 0x5ca0 and (m[HEALTH], m[QUARTERS]) == (0x30, 0) and g.rupees() == n + 20 and g.room_flags(5, 0xb2) & 0x40,
          'douze cœurs déjà : 20 rubis (%d -> %d)' % (n, g.rupees()))
    check(talk(1) == 0x5ca2, 'Roulo, après (TX_5ca2)')
    g.w(30)
    check(items() == bag, 'ses objets revenus')
    g.stand(8, 7)
    check(g.go('down', (1, 0x28)), 'on ressort de la mine')

    sheet = Image.new('RGB', (164 * 6, 148 * (len(shots) // 6 + 1)))
    for k, im in enumerate(shots):
        sheet.paste(im, (164 * (k % 6), 148 * (k // 6)))
    sheet.save(os.path.join(OUT, 'planche.png'))
    print('\nTout est bon.' if not errors else '\n%d problème(s) : %s' % (len(errors), '; '.join(errors)))
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
