"""Les restes d'Ages sur nos salles : le jeu d'origine a des tables rangées par numéro de salle (changer
une brique, lancer un code, brouiller les chemins...). Quand on réutilise un numéro, elles agissent
encore : une rangée de lianes, un mur au milieu de la lave, une autre salle à la place. Ce programme croise nos salles (story/salles/*.txt, et leurs
copies du Songe) avec ces tables.

    python tools/check_ages.py          la liste ; code 1 s'il y en a
    python tools/check_ages.py --fix    les met en commentaire (« ;.db ... ; BALLADE: »)
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_rooms

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISASM = os.path.join(ROOT, 'oracles-disasm')
# (fichier, l'étiquette d'une table de groupe)
TABLES = [
    ('code/ages/roomSpecificTileChanges.s', r'roomTileChangerCodeGroup(\d)Data:'),
    ('data/ages/singleTileChanges.s', r'singleTileChangeGroup(\d)Data:'),
    ('code/ages/roomSpecificCode.s', r'roomSpecificCodeGroup(\d)Table:'),
    ('code/bank1.s', r'\s*mapTransitionGroup(\d)Data:'),
]
# Ce qui est à nous, ou voulu
KEEP = {('code/ages/roomSpecificTileChanges.s', 5, 0xf5), ('data/ages/singleTileChanges.s', 5, 0xf5),
        ('data/ages/singleTileChanges.s', 5, 0xc8),   # (le 4F dans le noir : ses torches)
        ('data/ages/singleTileChanges.s', 1, 0xb2),   # (la porte du Palais Givré)
        ('code/ages/roomSpecificTileChanges.s', 5, 0xc0),   # (l'entrée de la Tour : le trou, la herse, l'escalier)
        ('code/ages/roomSpecificTileChanges.s', 4, 0xb2)}   # (le cœur de la Forge reste rouge)


def our_rooms():
    plans, decors = make_rooms.read_plans()
    return {p['key'] for p in plans} | set(decors)


def leftovers(fix=False):
    rooms, found = our_rooms(), []
    for name, label in TABLES:
        path = os.path.join(DISASM, name)
        lines = open(path, encoding='utf-8', newline='').read().split('\n')
        groups, data = [], False
        for i, line in enumerate(lines):
            if line.startswith('.else; ROM_SEASONS') and data:
                break           # (la suite est celle de Seasons)
            m = re.match(label, line)
            if m:
                groups = [int(m.group(1))] if data or not groups else groups + [int(m.group(1))]
                data = False
                continue
            m = re.match(r'(\s*)(\.db \$([0-9a-f]{2}) \$.*?)(\r?)$', line)
            if not m or not groups:
                if line.strip() and not line.strip().startswith(';'):
                    if re.match(r'\S', line):
                        groups = []
                continue
            data = True
            room = int(m.group(3), 16)
            if room == 0 and re.match(r'\.db \$00 \$00\s*$', m.group(2)):
                continue
            hit = [g for g in groups if (g, room) in rooms and (name, g, room) not in KEEP]
            if hit:
                found.append('%s:%d  %d:%02x  %s' % (name, i + 1, hit[0], room, m.group(2)))
                if fix:
                    lines[i] = "%s;%s ; BALLADE: salle à nous (tools/check_ages.py)%s" % (m.group(1), m.group(2), m.group(4))
        if fix:
            open(path, 'w', encoding='utf-8', newline='').write('\n'.join(lines))
    return found


if __name__ == '__main__':
    out = leftovers('--fix' in sys.argv)
    print('\n'.join(out))
    print('%d reste(s) d\'Ages sur nos salles%s' % (len(out), ' : en commentaire' if out and '--fix' in sys.argv else ''))
    sys.exit(1 if out and '--fix' not in sys.argv else 0)
