"""Les portes de nos salles : chaque passage (warpSources.s) d'une salle à nous doit mener dans une
salle à nous (sinon c'est un reste d'Ages : Link sortirait dans un monde qui n'existe pas), sur une
case où l'on peut se tenir. Lancé par build.sh ; tools/test_sauver.py se sert de la même liste pour
sauvegarder, quitter et mourir à chaque point de retour.

    python tools/check_warps.py [--liste]     code 1 s'il y a un problème
    python tools/check_warps.py --fix         met les restes en commentaire (« ;m_... ; BALLADE: »)
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_ages

DATA = os.path.join(check_ages.DISASM, 'data', 'ages')
# Les salles d'Ages gardées telles quelles (sans plan chez nous) : l'auberge de Port-Veille
KEEP = {(3, 0x9e)}


def number(v):
    return int(v.strip().lstrip('$'), 16)


def tables(path, label):
    """Les lignes (sans commentaires) de chaque table : nom -> [(macro, [paramètres])]."""
    out, cur = {}, None
    for line in open(os.path.join(DATA, path), encoding='utf-8'):
        line = line.split(';')[0].rstrip()
        m = re.match(r'(\w+):', line)
        if m:
            cur = out.setdefault(m.group(1), [])
            continue
        m = re.match(r'\s+(m_\w+)\s*(.*)', line)
        if m and cur is not None:
            cur.append((m.group(1), m.group(2).split()))
    return out


def destinations():
    """(groupe, indice) -> (groupe, salle, position, paramètre, transition)."""
    t = tables('warpDestinations.s', '')
    out = {}
    for g in range(8):
        for i, (_, p) in enumerate(t['group%dWarpDestTable' % g]):
            out[g, i] = (g,) + tuple(number(v) for v in p[:4])
    return out


def sources():
    """[(groupe, salle, position ou None, bord, (groupe, indice) de l'arrivée, transition)]"""
    t = tables('warpSources.s', '')
    out = []
    for g in range(8):
        for macro, p in t['group%dWarpSources' % g]:
            if macro == 'm_StandardWarp':
                edge, room, index, dest, kind = (number(v) for v in p)
                out.append((g, room, None, edge, (dest, index), kind))
            elif macro == 'm_PointerWarp':
                for macro2, q in t[p[1]]:
                    if macro2 == 'm_PositionWarp':
                        pos, index, dest, kind = (number(v) for v in q)
                        out.append((g, number(p[0]), pos, 0, (dest, index), kind))
    return out


def real(group):
    """Le groupe d'une salle : 6 et 7 sont les salles vues de côté (4 et 5)."""
    return group - 2 if group >= 6 else group


def ours():
    """[(source, arrivée)] pour nos salles, et les restes d'Ages."""
    rooms, dest = check_ages.our_rooms(), destinations()
    good, left = [], []
    for s in sources():
        if (real(s[0]), s[1]) not in rooms:
            continue
        d = dest.get(s[4])
        ok = d and ((real(d[0]), d[1]) in rooms or d[:2] in KEEP)
        (good if ok else left).append((s, d))
    return good, left


def fix(left):
    """Mettre en commentaire les lignes de ces portes dans warpSources.s."""
    path = os.path.join(DATA, 'warpSources.s')
    lines = open(path, encoding='utf-8', newline='').read().split('\n')
    lists = tables('warpSources.s', '')
    group, done = None, 0
    for i, line in enumerate(lines):
        m = re.match(r'group(\d)WarpSources:', line)
        if m:
            group = int(m.group(1))
        elif re.match(r'\w', line):
            group = None
        m = re.match(r'(\s*)(m_(Standard|Pointer)Warp\s+[^;\r]*?)\s*(\r?)$', line.split(';')[0].rstrip(' \t'))
        if group is None or not m:
            continue
        p = m.group(2).split()[1:]
        if m.group(3) == 'Standard':
            hit = any(s[:2] == (group, number(p[1])) and s[2] is None and s[3] == number(p[0]) and s[4] == (number(p[3]), number(p[2]))
                      for s, _ in left)
        else:
            places = [number(q[0]) for macro, q in lists[p[1]] if macro == 'm_PositionWarp']
            gone = [s[2] for s, _ in left if s[:2] == (group, number(p[0])) and s[2] is not None]
            hit = bool(places) and set(places) <= set(gone)
        if hit:
            lines[i] = "%s;%s ; BALLADE: salle à nous (tools/check_warps.py)%s" % (m.group(1), m.group(2), '\r' if line.endswith('\r') else '')
            done += 1
    open(path, 'w', encoding='utf-8', newline='').write('\n'.join(lines))
    return done


if __name__ == '__main__':
    good, left = ours()
    if '--fix' in sys.argv:
        print('%d ligne(s) en commentaire' % fix(left))
        good, left = ours()
    if '--liste' in sys.argv:
        for s, d in good:
            print('%d:%02x %s -> %d:%02x pos %02x param %x transition %x' % (s[0], s[1], 'xx' if s[2] is None else '%02x' % s[2], *d))
    for s, d in left:
        print("reste d'Ages : %d:%02x %s bord %x -> %s" % (s[0], s[1], 'xx' if s[2] is None else '%02x' % s[2], s[3], '%d:%02x' % d[:2] if d else '?'))
    print('%d portes à nous, %d reste(s) d\'Ages' % (len(good), len(left)))
    sys.exit(1 if left else 0)
