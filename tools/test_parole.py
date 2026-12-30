"""Ce que dit Marine en plus de l'histoire (code/ages/balladeParole.s), et les graines du marchand.

- Select gardé enfoncé devant des torches éteintes : la Lanterne les allume sans graine ;
- après la fin : ses vannes d'humaine, puis « Viens sur mon île ! », ou, l'île vue, ce qui clignote sur la carte ;
- quand elle suit Link, dehors ou dans un donjon, elle parle toute seule, et la bulle se ferme sans bouton ; à deux cœurs, elle
  s'inquiète une fois ; elle se tait ailleurs et pendant un jeu ;
- chez elle, A devant ses meubles : elle râle de loin, une phrase après l'autre ;
- les deux boutiques vendent 10 graines de feu (10 rubis), pas sans la sacoche, ni quand elle est pleine.

Usage : python tools/test_parole.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import GLOBAL_FLAGS, HEALTH, MAX_HEALTH, ROOM_FLAGS, RUPEES, TREASURES, Game, sheet

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
FIN, CHANTE, FOLLOW, TIMER = 0x5d, 0x6e, 0xc4bf, 0xcd3e
SEEDS, SATCHEL, SWORD = 0xc6b9, 0xc6b4, 0xc6b2
HUMAN = {0x5b0a, 0x5b0b, 0x5b0c, 0x5b0d, 0x5b0e, 0x5b0f, 0x5bed, 0x5bee, 0x5bf0, 0x5bf2, 0x5bf4}
GULL = set(range(0x5beb, 0x5bf5)) | {0x5ccf}
OUTSIDE = {0x5b4b, 0x5b4c, 0x5b4d, 0x5b7e, 0x5b7f, 0x5c71, 0x5cc0, 0x5cc1}
DUNGEON = {0x5cc2, 0x5cc3, 0x5cc4, 0x5cc5}
errors, shots = [], []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        g.shot(os.path.join(OUT, 'rate_%02d.png' % len(errors)))


def shot(name, label):
    path = os.path.join(OUT, name + '.png')
    g.shot(path)
    shots.append((path, label))


def flag(n, on=True):
    a, b = GLOBAL_FLAGS + n // 8, 1 << (n % 8)
    g.m[a] = g.m[a] | b if on else g.m[a] & ~b


def treasure(n, on=True):
    a, b = TREASURES + n // 8, 1 << (n % 8)
    g.m[a] = g.m[a] | b if on else g.m[a] & ~b


def select():
    """Select gardé enfoncé : tous les textes de Marine, l'un après l'autre"""
    g.text = 0
    g.pb.button_press('select')
    g.wait_text(80)
    g.pb.button_release('select')
    out = []
    for _ in range(40):
        if g.m[0xcba0]:
            if not out or out[-1] != g.text:
                out.append(g.text)
            g.press('a', 12)
        else:
            g.w(25)
            if not g.m[0xcba0]:
                break
    return out


g = Game()
g.level(8, 'Plage')
g.text_through()
g.m[MAX_HEALTH] = g.m[HEALTH] = 0x30
treasure(0x11)

# Les torches
g.warp(4, 0x14, 0x87)
g.text_through()
g.clear_enemies()
said = select()
check(said == [0x5a52], 'devant des torches éteintes, Select : la Lanterne (%s)' % ['%04x' % t for t in said])
flag(FIN, False)
g.warp(1, 0x9b, 0x45)
g.text_through()
g.m[ROOM_FLAGS[1] + 0x9d] |= 0x10
g.warp(1, 0x99, 0x55)
g.text_through()
said = select()
check(said and said[0] in GULL and said[-1] in (set(range(0x5bf5, 0x5bfd)) | {0x5cd8}), 'avant la fin : %s' % ['%04x' % t for t in said])

# Après la fin (l'épée n'est plus rouillée, la chanson est chantée)
flag(FIN)
flag(CHANTE)
g.m[SWORD] = 3
g.m[FOLLOW] = 1
g.m[TIMER] = 0xff
g.m[ROOM_FLAGS[1] + 0x5c] = 0
g.warp(1, 0x9a, 0x55)
g.text_through()
heard = set()
for k in range(6):
    said = select()
    heard |= set(said)
check(said and said[0] in HUMAN and not heard - HUMAN - {0x5bfd} and 0x5bfd in heard, 'après la fin, elle parle en humaine (%s)' % sorted('%04x' % t for t in heard))
g.m[ROOM_FLAGS[1] + 0x5c] = 0x10
said = select()
check(said and said[-1] == 0x5b17, 'l\'île vue : ce qui clignote sur la carte (%s)' % ['%04x' % t for t in said])

# Elle parle toute seule, et la bulle se ferme sans bouton
for (group, room, pos), texts, name in (((1, 0x9a, 0x55), OUTSIDE, 'dehors'), ((4, 0x24, 0x67), DUNGEON, 'dans un donjon')):
    for r in range(256):
        g.m[ROOM_FLAGS[4] + r] = 0x10
    g.warp(group, room, pos)
    g.w(60)
    g.text_through()
    found = set()
    for k in range(5):
        g.m[TIMER] = 1
        g.text = 0
        if not g.wait_text(400):
            break
        found.add(g.text)
        if k == 0:
            g.wait_until(lambda: False, 110)
            shot('seule_%s' % name.split()[-1], 'toute seule, %s' % name)
        closed = g.wait_no_text(600)
        if not closed:
            break
        g.w(20)
    check(k == 4 and found <= texts and closed, 'elle parle toute seule %s, sans bouton (%s)' % (name, sorted('%04x' % t for t in found)))

# Ni dans une maison, ni dans une grotte ou une salle de jeu, ni dans la Fosse, ni pendant un jeu du forain
LOADOUT = 0xc5ba
for group, room, name, game in ((3, 0x2b, 'chez Tarkin', 0), (5, 0xb2, 'chez les Gorons', 0), (5, 0xd0, 'dans la Fosse', 0),
                                (1, 0x9a, 'pendant un jeu', 1)):
    g.warp(group, room, 0x55)
    g.w(60)
    g.text_through()
    g.m[LOADOUT] = game
    g.m[HEALTH] = 8
    g.m[TIMER] = 1
    g.text = 0
    g.w(300)
    check(not g.text, 'elle se tait %s (%04x)' % (name, g.text))
    g.m[LOADOUT] = 0
    g.m[HEALTH] = 0x30

g.warp(1, 0x9a, 0x55)
g.text_through()
g.m[TIMER] = 0xff
g.m[HEALTH] = 8
g.text = 0
check(g.wait_text(200) and g.text == 0x5b18, 'à deux cœurs, elle s\'inquiète (%04x)' % g.text)
g.wait_no_text()
g.text = 0
g.w(300)
check(g.text == 0, 'une seule fois')
g.m[HEALTH] = 0x30
g.w(130)
g.m[HEALTH] = 8
check(g.wait_text(200) and g.text == 0x5b18, 'et de nouveau s\'il va mieux, puis plus mal')
g.wait_no_text()
g.m[HEALTH] = 0x30

# Sa chambre
g.m[FOLLOW] = 0
g.warp(3, 0x2a, 0x65)
g.text_through()
expected = [0x5cb9, 0x5cba, 0x5cbb, 0x5cbc, 0x5cbd, 0x5cbb]
for k, (cell, look, text) in enumerate((((2, 7), 'up', 0x5be7), ((2, 8), 'up', 0x5be9), ((4, 2), 'down', 0x5bea),
                                        ((2, 2), 'left', 0x5cc6), ((3, 6), 'left', 0x5cc7), ((6, 7), 'right', 0x5cc7))):
    g.route((4, 6), (4, cell[1]), cell) if cell != (6, 7) else g.route((4, 6), (6, 6), (6, 7))
    g.hold(look, 10)
    g.text = 0
    g.press('a', 10)
    first = g.text
    g.wait_text(30)
    if k in (0, 1):
        g.w(60)
        shot('meuble_%d' % k, 'le meuble')
    for _ in range(12):
        g.press('a', 14)
        if g.text != first:
            break
    second = g.text
    if k < 2:
        g.w(80)
        shot('voix_%d' % k, 'sa voix')
    g.text_through()
    check(first == text and second == expected[k], 'A devant son meuble (%04x) : %04x' % (first, second))

# Elle est là : elle le dit
g.m[FOLLOW] = 1
g.warp(3, 0x2a, 0x65)
g.text_through()
g.route((4, 6), (4, 7), (2, 7))
g.hold('up', 10)
g.press('a', 10)
first = g.text
for _ in range(12):
    g.press('a', 14)
    if g.text != first:
        break
check(first == 0x5be7 and g.text == 0x5cbe, 'elle est dans la pièce : %04x' % g.text)
g.text_through()
g.m[FOLLOW] = 0

# Les graines
for room, name in ((0x5e, 'Port-Veille'), (0x20, 'Pépin')):
    treasure(0x19, False)
    g.warp(3, room, 0x65)
    g.text_through()
    there = lambda: any(g.m[(s << 8) + 0x40] and g.m[(s << 8) + 0x41] == 0x47 and g.m[(s << 8) + 0x42] == 0x0b for s in range(0xd0, 0xe0))
    check(not there(), '%s : pas de graines sans la sacoche' % name)
    treasure(0x19)
    g.m[SATCHEL] = max(1, g.m[SATCHEL])
    g.m[SATCHEL] = 1
    g.m[SEEDS] = 0x05
    g.m[RUPEES], g.m[RUPEES + 1] = 0x50, 0x00
    for want, seeds, money in ((True, 0x15, 40), (True, 0x20, 30), (False, 0x20, 30)):
        g.warp(3, room, 0x65)
        g.text_through()
        check(there(), '%s : des graines' % name)
        if want and seeds == 0x15:
            shot('boutique_%02x' % room, name)
        g.route((5, 6), (3, 6), (3, 2))
        g.goto(None, 0x20)
        g.hold('up', 14)
        g.press('a', 40)
        g.goto(0x3c, 0x70)
        g.goto(0x58, 0x70)
        g.face('right')
        g.press('a', 10)
        g.wait_text(60)
        g.w(60)
        if want and seeds == 0x15:
            shot('achat_%02x' % room, 'combien ?')
        g.choose(0)
        g.w(60)
        if want and seeds == 0x15:
            shot('achete_%02x' % room, 'acheté')
        g.text_through()
        check(g.m[SEEDS] == seeds and g.rupees() == money, '   %02x graines, %d rubis' % (g.m[SEEDS], g.rupees()))

sheet(shots, os.path.join(OUT, 'planche.png'), 4)
g.stop()
print('%d erreur(s)' % len(errors) if errors else 'Tout est bon')
sys.exit(bool(errors))
