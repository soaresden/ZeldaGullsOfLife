"""Les bords de chaque salle : sortir par là, à pied ou à la nage, ne doit jamais mener dans une salle
qui n'est pas à nous (une salle d'Ages oubliée, d'où l'on ne revient pas).

Par exemple la mer autour de l'arène du forain (5:ea) : avec les Écailles, Link y nage, et le bord
mènerait dans une salle d'Ages.

Link a tous les objets (le menu de test, 7. Plage). Dans chaque salle, à chaque morceau de bord qui
n'est pas un mur, il pousse vers dehors ; on note où il arrive. Les salles des groupes 2 à 7 sont des
intérieurs : une sortie À LA NAGE (la mer, sans porte) y est un trou aussi, même vers une de nos salles.

En biais : dehors, les sorties du haut et du bas sont reprises en tenant aussi la gauche puis la droite ; on doit
arriver dans la salle du haut ou du bas, pas dans celle d'à côté, et l'écran doit défiler d'un seul côté.

Usage : python tools/test_bords.py DOSSIER [G:SS...]   (ROM=chemin ; PROCS=n ; ETAT=partie de aventure.py)
"""
import concurrent.futures as cf
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_ages
import singe
from debug_menu import HEALTH, MAX_HEALTH, Game

SCROLL = 0xcd00
LARGE, TILESET, COLLISIONS, LAYOUT = 0xcc2e, 0xcc34, 0xce00, 0xcf00
SEA = (0xfa, 0xfc, 0xfe, 0xff)


def borders(m):
    """Les morceaux de bord où l'on peut être : (direction, y, x, la brique), au milieu de chacun."""
    rows, cols = (11, 15) if m[LARGE] else (8, 10)
    lines = {'up': [(0, x) for x in range(cols)], 'down': [(rows - 1, x) for x in range(cols)],
             'left': [(y, 0) for y in range(rows)], 'right': [(y, cols - 1) for y in range(rows)]}
    for direction, cells in lines.items():
        run = []
        for cell in cells + [None]:
            tile = cell and m[LAYOUT + cell[0] * 16 + cell[1]]
            ok = cell and m[COLLISIONS + cell[0] * 16 + cell[1]] in (0x00, 0x10)
            if ok and (not run or run[-1][1] == tile):
                run.append((cell, tile))
                continue
            if run:
                (y, x), t = run[len(run) // 2]
                yield direction, y * 16 + 8, x * 16 + 8, t
            run = [(cell, tile)] if ok else []


def try_rooms(rooms):
    g = Game()
    g.level(7, 'Plage')
    g.text_through()
    m, first, out = g.m, io.BytesIO(), []
    g.pb.save_state(first)
    for group, room in rooms:
        first.seek(0)
        g.pb.load_state(first)
        g.warp(group, room, 0x55)
        g.text_through()
        if g.where() != (group, room):
            out.append((group, room, 'arrivée', 0, 0, 0, g.where()))
            continue
        if (group, room) == (5, 0xea):     # la partie du forain finie : la sortie s'ouvre
            m[Game.symbol('wBalladeMamonoState')[1]] = 2
            g.w(10)
        here = io.BytesIO()
        g.pb.save_state(here)
        for direction, y, x, tile in list(borders(m)):
            here.seek(0)
            g.pb.load_state(here)
            m[HEALTH] = m[MAX_HEALTH]
            m[0xd00b], m[0xd00d] = y, x
            g.w(4)
            for _ in range(16):         # (par à-coups : aux Écailles, on nage un coup de croix à la fois)
                g.pb.button_press(direction)
                g.w(7)
                g.pb.button_release(direction)
                g.w(1)
                if g.where() != (group, room):
                    break
            if g.where() != (group, room):
                out.append((group, room, direction, y, x, tile, g.where()))
            if group > 1 or direction not in ('up', 'down'):
                continue
            beyond = (group, room + (0x10 if direction == 'down' else -0x10) & 0xff)
            for side in ('left', 'right'):
                here.seek(0)
                g.pb.load_state(here)
                m[HEALTH] = m[MAX_HEALTH]
                m[0xd00b], m[0xd00d] = y, x
                g.w(4)
                g.pb.button_press(direction)
                g.pb.button_press(side)
                for _ in range(40):
                    g.w(1)
                    if m[SCROLL] == 4 or g.where() != (group, room):
                        break
                g.pb.button_release(direction)
                g.pb.button_release(side)
                at_side = m[0xd00d] < 0x0a or m[0xd00d] > 0x96     # (sorti par le côté pour de bon)
                g.w(80)
                if g.where() not in ((group, room), beyond) and not at_side:
                    out.append((group, room, 'biais ' + direction + ' ' + side, y, x, tile, g.where()))
    g.stop()
    return out


def main():
    ours = check_ages.our_rooms() | singe.KEEP
    todo = [tuple(int(v, 16) for v in a.split(':')) for a in sys.argv[2:]] or sorted(ours)
    os.makedirs(sys.argv[1], exist_ok=True)
    n = int(os.environ.get('PROCS', 8))
    found, exits = [], 0
    with cf.ProcessPoolExecutor(n) as ex:
        for part in ex.map(try_rooms, [todo[k::n * 3] for k in range(n * 3) if todo[k::n * 3]]):
            for group, room, direction, y, x, tile, to in part:
                exits += 1
                line = '%d:%02x %-8s y %02x x %02x brique %02x -> %d:%02x' % (group, room, direction, y, x, tile, *to)
                if direction.startswith('biais'):
                    found.append('RATÉ en biais : ' + line)
                elif to not in ours:
                    found.append('RATÉ pas à nous : ' + line)
                elif (group, room, to) == (5, 0xea, (1, 0xac)):
                    pass                # le haut de l'arène : la vraie sortie, chez le forain
                elif group > 1 and tile in SEA and direction != 'arrivée':
                    found.append('RATÉ à la nage : ' + line)
    print('\n'.join(sorted(found)))
    print('%d salles, %d sorties essayées, %d trou(s)' % (len(todo), exits, len(found)))
    sys.exit(bool(found))


if __name__ == '__main__':
    main()
