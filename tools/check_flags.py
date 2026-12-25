"""Deux objets d'une même salle ne doivent pas se servir du même drapeau de salle.

Un exemple vrai : Marine parlait en entrant au cimetière (drapeau $40) ; la clé enterrée, au même
endroit, croyait alors qu'on l'avait déjà prise. Les drapeaux sont aussi partagés entre deux
groupes : 0 et 2 (le Songe), 1 et 3 (le Réel).

Pour chaque salle de story/salles/objets.txt, on regarde quels bits (4 à 7) chaque objet à nous
($e7..., INTERAC_BALLADE_OBJECT) lit ou écrit dans le code, plus les coffres (bit 5).

Usage : python tools/check_flags.py        (erreur s'il y a un partage qui n'est pas dans ALLOWED)
"""
import collections
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALLOWED = {
    # (salle, bit) : pourquoi c'est voulu
    ('1:20', 5): 'les jumeaux : un seul lot pour les deux',
    ('0:f7', 5): "une grotte d'Ages qui ne sert pas",
}


def read(path):
    return open(os.path.join(ROOT, path), encoding='utf-8').read()


def code_users():
    """sous-programme de balladeObjects.s -> bits de getThisRoomFlags qu'il touche"""
    lines = read('oracles-disasm/code/ages/balladeObjects.s').split('\n')
    label, use = None, collections.defaultdict(set)
    for i, line in enumerate(lines):
        m = re.match(r'(\w+):', line)
        if m:
            label = m.group(1)
        if 'getThisRoomFlags' in line:
            for k in lines[i + 1:i + 7]:
                if re.match(r'\w+:', k) or 'call ' in k and 'getThisRoomFlags' not in k:
                    break
                m = re.search(r'\b(?:bit|set|res) ([4567]),(?:a|\(hl\))', k)
                if m:
                    use[label].add(int(m.group(1)))
    start = [k for k, l in enumerate(lines) if 'rst_jumpTable' in l][0]
    table = []
    for line in lines[start + 1:]:
        m = re.match(r'\s*\.dw (.*?)(;.*)?$', line)
        if m:
            table += [x.strip() for x in m.group(1).split(',')]
        elif line.strip() and not line.strip().startswith(';'):
            break
    return {k: use[v] for k, v in enumerate(table) if v in use}, dict(enumerate(table)), lines


def talk_rooms(lines):
    """salles où Marine parle avec le drapeau $80 (@otherFlagRooms)"""
    i = [k for k, l in enumerate(lines) if l.startswith('@otherFlagRooms:')][0]
    out = set()
    for l in lines[i + 1:]:
        m = re.match(r'\s*\.db \$(\w\w), \$(\w\w)', l)
        if not m:
            return out
        out.add('%d:%s' % (int(m.group(1), 16), m.group(2)))


def main():
    use, names, lines = code_users()
    other = talk_rooms(lines)
    rooms = collections.defaultdict(list)       # (groupe 0/1/4/5, salle, bit) -> [qui]
    key = lambda g, r: (str(int(g) % 2) if int(g) < 4 else g, r)
    current = None
    for line in read('story/salles/objets.txt').split('\n'):
        if line.startswith('salle '):
            r = line.split()[1]
            current = r if ':' in r else '1:' + r
        elif current:
            m = re.match(r'\s+obj_Interaction INTERAC_BALLADE_OBJECT \$(\w\w)', line)
            if not m:
                continue
            sub = int(m.group(1), 16)
            bits = set(use.get(sub, ()))
            if names.get(sub) == 'arrivalTalk':
                bits = {7} if current in other else {6}
            for b in bits:
                rooms[key(*current.split(':')) + (b,)].append((current, names[sub]))
    group = None
    for line in read('oracles-disasm/data/ages/chestData.s').split('\n'):
        m = re.match(r'chestGroup(\d)Data', line)
        if m:
            group = m.group(1)
        m = re.match(r'\s*m_ChestData \$\w\w, \$(\w\w)', line)
        if m and group in '0123':
            rooms[key(group, m.group(1)) + (5,)].append((group + ':' + m.group(1), 'coffre'))
    bad = 0
    for (g, r, b), who in sorted(rooms.items()):
        if len(who) < 2 or ('%s:%s' % (g, r), b) in ALLOWED:
            continue
        bad += 1
        print('drapeau %d (%s:%s) partagé : %s' % (b, g, r, ', '.join('%s %s' % w for w in who)))
    if bad:
        sys.exit('%d drapeau(x) de salle partagé(s)' % bad)
    print('drapeaux de salle : pas de partage')


if __name__ == '__main__':
    main()
