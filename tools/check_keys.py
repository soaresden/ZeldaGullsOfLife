"""Les petites clés de chaque donjon, dans le PIRE ordre : Link ne peut jamais se retrouver sans clé devant
des portes fermées, avec les clés qui restent derrière.

Le donjon est un graphe lu dans les plans (dungeonXXLayout..., story/salles/*.txt) : deux salles
voisines sont reliées si leurs deux ouvertures le sont ; $70-$73 = porte à petite clé, $74-$77 =
porte du boss. On essaie tous les ordres d'ouverture. Les clés : les coffres (chestData.s) et celles
que des ennemis font tomber (DROPPED) ; NEEDS : une clé qui demande un objet trouvé dans ce donjon.
Une clé en trop (jamais utile) est signalée aussi (Denis : « ce mécanisme ne sert à rien du tout ! »).

Usage : python tools/check_keys.py       (erreur si un ordre bloque ; lancé par build.sh)
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISASM = os.path.join(ROOT, 'oracles-disasm')
DUNGEONS = [(1, 4, 'dungeon01LayoutPhare', 'le Phare Éteint'), (2, 4, 'dungeon02LayoutCoffre', 'le Coffre à Jouets'),
            (3, 5, 'dungeon03LayoutRecif', 'le Récif Murmurant'), (4, 4, 'dungeon04LayoutForge', 'la Forge Endormie'),
            (5, 5, 'dungeon05LayoutCathedrale', 'la Cathédrale des Échos'), (6, 4, 'dungeon06LayoutSpirale', 'la Spirale Céleste'),
            (7, 4, 'dungeon07LayoutPalais', 'le Palais Givré')]
DROPPED = {'4:37': 1, '5:3e': 1, '4:bd': 1}
# une clé, un coffre -> la salle dont il faut d'abord l'objet
NEEDS = {'4:17': '4:15',                        # les torches de la tour : la Lanterne
         '5:80': '5:8d'}                        # le bout ouest : le Grappin-Écho
# les passages qui ne sont pas des portes : l'eau du Récif (on plonge, on remonte)
EXTRA = {3: [('5:35', '5:3b'), ('5:30', '5:37'), ('5:2e', '5:36'), ('5:35', '5:39')]}
# un bloc à serrure ($1e) au milieu d'une salle : le passage vers la salle d'après compte comme une porte
LOCKS = {('4:17', '4:18')}                      # la tour du Phare


def rooms():
    out = {}
    for f in glob.glob(os.path.join(ROOT, 'story', 'salles', '*.txt')):
        s = open(f, encoding='utf-8').read()
        for m in re.finditer(r'^salle ([45]:[0-9a-f]{2})[^\n]*\n((?:[0-9a-f]{2}[^\n]*\n){11})', s, re.M):
            out[m.group(1)] = [[int(v, 16) for v in l.split()[:15]] for l in m.group(2).strip().split('\n')]
    return out


def chests():
    """Nos coffres sont les lignes commentées (les autres sont des restes d'Ages : make_tracker.py)."""
    s = open(os.path.join(DISASM, 'data', 'ages', 'chestData.s'), encoding='utf-8').read()
    out = {}
    for g, body in re.findall(r'^chestGroup(\d)Data:\n(.*?)(?=^chestGroup|\Z)', s, re.M | re.S):
        for r, t in re.findall(r'm_ChestData \$.., \$(..), TREASURE_OBJECT_(\w+)\s*;', body):
            out.setdefault(g + ':' + r, t)
    return out


def layout(label):
    s = open(os.path.join(DISASM, 'data', 'ages', 'dungeonLayouts.s'), encoding='utf-8').read()
    s = s[s.index(label + ':'):].split('\n')[1:]
    grid = []
    for line in s:
        m = re.match(r'\s*\.db ((?:\$[0-9a-f]{2} ?)+)', line)
        if m:
            grid.append([int(x[1:], 16) for x in m.group(1).split()])
        elif re.match(r'\w+:', line):
            break
    return grid


WALLS = set(range(0xb0, 0xbc))


def edges(grid, group, plans):
    """(salle, salle, 'libre' / 'cle' / 'boss') pour chaque ouverture commune."""
    out = []
    for r, row in enumerate(grid):
        for c, v in enumerate(row):
            if not v:
                continue
            for dr, dc, mine, theirs in ((0, 1, (5, 14), (5, 0)), (1, 0, (10, 7), (0, 7))):
                if (r % 8) + dr > 7 or c + dc > 7 or r + dr >= len(grid) or not grid[r + dr][c + dc]:
                    continue
                a, b = '%d:%02x' % (group, v), '%d:%02x' % (group, grid[r + dr][c + dc])
                if a not in plans or b not in plans:
                    continue
                ta, tb = plans[a][mine[0]][mine[1]], plans[b][theirs[0]][theirs[1]]
                if ta in WALLS and tb in WALLS:
                    continue
                kind = 'libre'
                for t in (ta, tb):
                    if 0x70 <= t <= 0x73:
                        kind = 'cle'
                    elif 0x74 <= t <= 0x77:
                        kind = 'boss'
                if kind == 'libre' and (ta in WALLS) != (tb in WALLS):
                    continue
                out.append((a, b, 'cle' if (a, b) in LOCKS else kind))
    return out


def reach(start, links, opened, boss_key):
    seen, todo = {start}, [start]
    while todo:
        a = todo.pop()
        for x, y, kind in links:
            if kind == 'cle' and (x, y) not in opened or kind == 'boss' and not boss_key:
                continue
            for p, q in ((x, y), (y, x)):
                if p == a and q not in seen:
                    seen.add(q)
                    todo.append(q)
    return seen


def main():
    plans, items, bad = rooms(), chests(), 0
    data = open(os.path.join(DISASM, 'data', 'ages', 'dungeonData.s'), encoding='utf-8').read()
    for number, group, label, name in DUNGEONS:
        entrance = '%d:%s' % (group, re.search(r'\$(..), %s,' % label, data).group(1))
        links = edges(layout(label), group, plans) + [(a, b, 'libre') for a, b in EXTRA.get(number, [])]
        every = {r for a, b, _ in links for r in (a, b)}
        doors = [(a, b) for a, b, k in links if k == 'cle']
        keys = {r: DROPPED.get(r, 0) + (items.get(r, '').startswith('SMALL_KEY')) for r in every}
        boss_room = [r for r in every if items.get(r, '').startswith('BOSS_KEY')]

        def state(opened):
            boss = False
            while True:
                seen = reach(entrance, links, opened, boss)
                ok = {r for r in seen if r not in NEEDS or NEEDS[r] in seen}
                if boss or not any(r in ok for r in boss_room):
                    return seen, ok
                boss = True
        stuck, done, todo = set(), set(), [frozenset()]
        while todo:
            opened = todo.pop()
            if opened in done:
                continue
            done.add(opened)
            seen, ok = state(opened)
            left = sum(keys[r] for r in ok) - len(opened)
            choices = [d for d in doors if d not in opened and (d[0] in seen or d[1] in seen)]
            if left > 0:
                todo += [opened | {d} for d in choices]
            elif len(seen) < len(every):
                stuck.add((tuple(sorted(opened)), tuple(sorted(every - seen))))
        total = sum(keys.values())
        print('donjon %d, %s : %d salles, %d petites clés, %d portes à clé, %d ordres' % (
            number, name, len(every), total, len(doors), len(done)))
        far = every - state(frozenset(doors))[0]
        if far:
            bad += 1
            print('   jamais atteintes, même toutes portes ouvertes :', ' '.join(sorted(far)))
        for opened, rest in stuck:
            bad += 1
            print('   BLOQUÉ après', ', '.join('%s-%s' % d for d in opened) or 'rien', '; il manque', ' '.join(rest))
        if total != len(doors):
            bad += 1
            print('   %d clés pour %d portes' % (total, len(doors)))
    print('%d problème(s)' % bad if bad else 'ok')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
