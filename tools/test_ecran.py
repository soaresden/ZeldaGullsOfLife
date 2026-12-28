"""Ouvrir puis refermer la carte (Select) et l'inventaire (Start) dans CHAQUE salle du jeu : le plan de
fond, les tuiles et les palettes doivent revenir comme avant (ni salle abîmée, ni menu qui reste).

Usage : python tools/test_ecran.py DOSSIER_CAPTURES [G:SS...]   (ROM=chemin)
"""
import concurrent.futures as cf
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_ages
from debug_menu import HEALTH, INV_A, INV_B, MAX_HEALTH, Game
from test_sauver import control

MENU = 0xcbcb
DARK = {(5, 0xc8), (5, 0xc9), (5, 0xca)}            # l'étage noir de la Tour
ALIVE = {(5, 0xe9), (5, 0xee), (4, 0x54)}           # les Lynels (attrapé : retour au forain), Façade


def free_cell(m, group):
    """La case libre la plus proche du milieu de la salle."""
    w, h = (15, 11) if group >= 4 else (10, 8)
    cells = [(abs(y - h // 2) + abs(x - w // 2), y * 16 + x) for y in range(1, h - 1) for x in range(1, w - 1)
             if m[0xce00 + y * 16 + x] == 0]
    return min(cells)[1] if cells else 0x44


def picture(g):
    """Ce que le fond dessine vraiment : pour chaque case du plan affiché, ses attributs et les 16
    octets de sa tuile ; et les 8 palettes du fond (lues dans la mémoire de l'écran)."""
    m = g.m
    base = 0x9c00 if m[0xff40] & 0x08 else 0x9800
    signed = not m[0xff40] & 0x10
    cells = []
    for i in range(0x400):
        t, a = m[0, base + i], m[1, base + i]
        at = 0x9000 + ((t ^ 0x80) - 0x80) * 16 if signed else 0x8000 + t * 16
        cells.append((a, bytes(m[a >> 3 & 1, at:at + 16])))
    return cells


def moving(g):
    """Les cases qui bougent toutes seules (l'eau, le feu...), sur deux secondes."""
    first, out = picture(g), set()
    for _ in range(12):
        g.w(10)
        out |= {i for i, (a, b) in enumerate(zip(first, picture(g))) if a != b}
    return out


def job(args):
    out, rooms = args
    res = []
    g = Game()
    g.level(8, 'Ville')
    g.text_through()
    g.m[INV_A] = g.m[INV_B] = 0
    start = io.BytesIO()
    g.pb.save_state(start)
    for group, room in rooms:
        name = '%d:%02x' % (group, room)

        def arrive(pos):
            start.seek(0)
            g.pb.load_state(start)
            g.warp(group, room, pos)
        arrive(0x44)
        arrive(free_cell(g.m, group))
        if not control(g, 900) or g.where() != (group, room):
            res.append((name, 'note', 'pas de main ici, ou ailleurs (%d:%02x)' % g.where()))
            continue
        for key, close in (('select', 'b'), ('start', 'start')):
            g.m[HEALTH] = g.m[MAX_HEALTH]
            alive = moving(g)
            if g.m[MENU] or not control(g, 300):
                break
            eyes = bytes(g.m[1, 0x9390:0x93a0])
            before, shot = picture(g), g.pb.screen.image.convert('RGB').copy()
            g.press(key, 90)
            if not g.m[MENU]:
                res.append((name, 'note', '%s : pas de menu ici' % key))
                continue
            for _ in range(8):
                g.press(close, 70)
                if not g.m[MENU]:
                    break
            if g.m[MENU]:
                res.append((name, 'RATÉ', '%s : le menu %d ne se referme pas' % (key, g.m[MENU])))
                g.shot(os.path.join(out, '%d_%02x_%s.png' % (group, room, key)))
                break
            control(g, 300)                 # (dans le Songe, Marine peut parler à ce moment-là)
            after = picture(g)
            wrong = [k for k, (a, b) in enumerate(zip(before, after)) if a != b and k not in alive]
            if (group, room) in DARK:       # (la lumière et les yeux bougent : la tuile des yeux, elle, reste)
                wrong = [] if bytes(g.m[1, 0x9390:0x93a0]) == eyes else [0] * 16
            if len(wrong) > 4 and (group, room) not in ALIVE:
                path = os.path.join(out, '%d_%02x_%s' % (group, room, key))
                shot.save(path + '_avant.png')
                g.pb.screen.image.convert('RGB').save(path + '_apres.png')
                res.append((name, 'différent', '%s : %d cases dessinées autrement' % (key, len(wrong))))
    g.stop()
    return res


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    rooms = sorted(check_ages.our_rooms())
    if len(sys.argv) > 2:
        rooms = [r for r in rooms if '%d:%02x' % r in sys.argv[2:]]
    n = int(os.environ.get('PROCS', 8))
    res = []
    with cf.ProcessPoolExecutor(n) as ex:
        for r in ex.map(job, [(out, rooms[i::n * 3]) for i in range(n * 3) if rooms[i::n * 3]]):
            res += r
    for r in sorted(res):
        print(*r)
    bad = sum(r[1] != 'note' for r in res)
    print('%d salles : %s' % (len(rooms), '%d à regarder' % bad if bad else 'Tout est bon.'))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
