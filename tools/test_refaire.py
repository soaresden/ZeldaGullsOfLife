"""Après la fin, à l'entrée d'un donjon : continuer, ou le refaire de zéro (code/ages/balladeRefaire.s).

Pour chaque donjon : tout y est fait (portes, coffres, boss, clés) ; on entre :
- « Continuer » : son nom, rien n'a changé ;
- « De zéro » : on y entre de nouveau, il est comme neuf (salles visitées, le réceptacle et l'essence restent pris),
  son nom s'affiche une seule fois, sans autre question ; ses coffres comptent toujours (wBalladeChestsSeen) ;
- la Tour et la Fosse ne demandent rien ; avant la fin du jeu, aucun donjon.

Usage : python tools/test_refaire.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import BOSS_KEYS, GLOBAL_FLAGS, HEALTH, MAX_HEALTH, ROOM_FLAGS, ROOT, SMALL_KEYS, Game, sheet

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
FIN = 0x5d
SEEN = 0xc5f0                       # wBalladeChestsSeen
QUESTION, AGAIN = 0x5a17, 0x5a51
ENTRANCES = {1: (4, 0x24), 2: (4, 0x39), 3: (5, 0x44), 4: (4, 0xbb), 5: (5, 0xaa), 6: (4, 0x3c), 7: (4, 0x55),
             11: (4, 0xd0)}
KEEP_ITEM = {(4, 0x11), (4, 0x2e), (5, 0x7b)}      # l'essence, hors de la salle du boss
errors, shots = [], []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        g.shot(os.path.join(OUT, 'rate_%02d.png' % len(errors)))


def lines(body):
    return '\n'.join(l.split(';')[0] for l in body.split('\n') if l.strip().startswith('.db'))


def layouts():
    """Le numéro du donjon -> ses salles (data/ages/dungeonData.s, dungeonLayouts.s)"""
    base = os.path.join(ROOT, 'oracles-disasm', 'data', 'ages')
    data = open(os.path.join(base, 'dungeonData.s'), encoding='utf-8').read()
    plans = open(os.path.join(base, 'dungeonLayouts.s'), encoding='utf-8').read()
    out = {}
    for m in re.finditer(r'^dungeonData(\w\w):\n(?:\s*;.*\n)*\s+m_DungeonData >wGroup(\d)RoomFlags, \$\w\w, (\w+)', data, re.M):
        body = plans[re.search(r'^%s:' % m.group(3), plans, re.M).end():]
        body = body[:re.search(r'^\w+:', body, re.M).start()] if re.search(r'^\w+:', body, re.M) else body
        out[int(m.group(1), 16)] = (int(m.group(2)), sorted({int(b, 16) for b in re.findall(r'\$(\w\w)\b', lines(body))} - {0}))
    return out


def bosses():
    """Les salles de boss (le mot « boss » de leur plan, story/salles)"""
    folder = os.path.join(ROOT, 'story', 'salles')
    out = {(4, 0x2b)}               # (celle du Coffre à Jouets n'a pas de plan : la salle d'Ages)
    for name in os.listdir(folder):
        for m in re.finditer(r'^salle (\d):(\w\w) decor \w\w.*\bboss\b', open(os.path.join(folder, name), encoding='utf-8').read(), re.M):
            out.add((int(m.group(1)), int(m.group(2), 16)))
    return out


def shot(name, label):
    path = os.path.join(OUT, name + '.png')
    g.shot(path)
    shots.append((path, label))


def enter(group, room):
    g.text = 0
    for i, v in enumerate((0x80 | group, room, 0x00, 0x87, 0x03)):
        g.m[0xcc47 + i] = v
    g.w(30)
    g.settled()
    return g.wait_text(200)


rooms, boss = layouts(), bosses()
chests = [tuple(int(x, 16) for x in c.split(':')) for c in
          open(os.path.join(ROOT, 'story', 'coffres.txt')).read().split()]
g = Game()
g.level(8, 'Plage')
g.text_through()
g.m[MAX_HEALTH] = g.m[HEALTH] = 0x30


def done(d, group):
    for r in rooms[d][1]:
        g.m[ROOM_FLAGS[group] + r] = 0xf0
    g.m[SMALL_KEYS + d] = 2
    g.m[BOSS_KEYS + d // 8] |= 1 << (d % 8)


# Avant la fin : pas de question
g.m[GLOBAL_FLAGS + FIN // 8] &= ~(1 << (FIN % 8))
done(4, 4)
check(enter(*ENTRANCES[4]) and g.text == 0x0204, 'avant la fin, la Forge ne demande rien (texte %04x)' % g.text)
g.text_through()
g.m[GLOBAL_FLAGS + FIN // 8] |= 1 << (FIN % 8)

for d, (group, room) in ENTRANCES.items():
    done(d, group)
    name = 0x0200 + d
    for i in range(8):
        g.m[SEEN + i] = 0xff
    check(enter(group, room) and g.text == QUESTION, 'donjon %d : la question (texte %04x)' % (d, g.text))
    g.wait_until(lambda: g.options_shown() >= 2, 200)
    if d in (1, 6):
        g.w(20)
        shot('question_%d' % d, 'donjon %d, la question' % d)
    g.choose(0)
    check(g.wait_text(200) and g.text == name, '   « Continuer » : son nom (%04x)' % g.text)
    g.text_through()
    kept = [r for r in rooms[d][1] if g.m[ROOM_FLAGS[group] + r] & 0xf0 != 0xf0]
    check(not kept and g.m[SMALL_KEYS + d] == 2, '   rien n\'a changé')

    enter(group, room)
    g.choose(1)
    check(g.wait_text(200) and g.text == AGAIN, '   « De zéro » : tout revient (%04x)' % g.text)
    if d == 1:
        g.w(60)
        shot('de_zero', 'de zéro')
    g.text_through()
    check(g.wait_text(300) and g.text == name, '   Link y entre de nouveau : son nom (%04x), pas de question' % g.text)
    if d in (1, 2, 5, 7):
        g.w(60)
        shot('neuf_%d' % d, 'donjon %d, comme neuf' % d)
    g.text_through()
    check(g.where() == (group, room) and not g.m[0xcc8a], '   dans l\'entrée, Link a la main (%d:%02x)' % g.where())
    bad = []
    for r in rooms[d][1]:
        want = 0x30 if (group, r) in boss or (group, r) in KEEP_ITEM else 0x10
        if g.m[ROOM_FLAGS[group] + r] & ~0x10 != want & ~0x10:
            bad.append('%02x:%02x' % (r, g.m[ROOM_FLAGS[group] + r]))
    check(not bad, '   ses salles sont comme neuves %s' % bad)
    check(g.m[SMALL_KEYS + d] == 0 and not g.m[BOSS_KEYS + d // 8] & 1 << (d % 8), '   ses clés sont à zéro')
    mine = [i for i, c in enumerate(chests) if c[0] == group and c[1] in rooms[d][1]]
    lost = [chests[i] for i in mine if g.m[SEEN + i // 8] & 1 << (i % 8)]
    check(mine and not lost, '   ses %d coffres comptent toujours %s' % (len(mine), lost))
    check(enter(group, room) and g.text == name, '   comme neuf : plus de question (%04x)' % g.text)
    g.text_through()

done(8, 5)
g.m[0xcc8a] = 0
for d, (group, room) in {9: (5, 0xd0)}.items():
    enter(group, room)
    check(g.text != QUESTION, 'la Fosse ne demande rien (texte %04x)' % g.text)

sheet(shots, os.path.join(OUT, 'planche.png'), 3)
g.stop()
print('%d erreur(s)' % len(errors) if errors else 'Tout est bon')
sys.exit(bool(errors))
