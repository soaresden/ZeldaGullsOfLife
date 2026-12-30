"""Test du grand huit des Lynels (le 3e jeu du forain, en plein écran, code/ages/balladeChariot.s) : il faut 10 rubis ;
au départ les Lynels attendent ; l'épée touche devant, en haut, derrière et en bas, ceux qui doublent restent à portée, chacun prend quatre coups (deux
tournoyants) avant de dérailler ; ne rien faire : doublé, perdu ; Start : on s'en va ; premier : le grand circuit suit,
puis 20 rubis, le coffre au Lynel et l'Anneau de Force (une seule fois). Au retour, la plage, ses couleurs, sa musique
et les objets de Link sont comme avant ; le jeu ne ralentit pas pendant la course.

Usage : python tools/test_chariot.py DOSSIER_CAPTURES [PARTIE...]   (ROM=chemin pour une autre ROM)
"""
import io
import os
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chariot import DIR, KILLS, MODE, SPIN, SWING, Ride, play
from debug_menu import GLOBAL_FLAGS, HEALTH, INV_A, INV_B, RUPEES, TREASURES, Game, sheet

MENU, LYNELS, FRAME, RINGS = 0xcbcb, 0x69, 0xcc00, 0xc616
PARTS = ('pauvre', 'coups', 'devant', 'perdu', 'quitter', 'gagne')


def part(args):
    name, out = args
    lines, shots, bad = [], [], []

    def check(ok, what):
        lines.append('%s %s : %s' % ('ok  ' if ok else 'RATÉ', name, what))
        if not ok:
            bad.append(what)
            shoot('raté')

    def shoot(label):
        path = os.path.join(out, '%s_%02d.png' % (name, len(shots)))
        g.shot(path)
        shots.append((path, '%s %s' % (name, label)))

    def flag():
        return g.m[GLOBAL_FLAGS + LYNELS // 8] >> LYNELS % 8 & 1

    def beach():
        """les palettes de l'écran, le décor et la musique"""
        g.w(20)
        colors = []
        for index, data in ((0xff68, 0xff69), (0xff6a, 0xff6b)):
            keep = g.m[index]
            for i in range(64):
                g.m[index] = i
                colors.append(g.m[data])
            g.m[index] = keep
        plan = bytes(g.m[b, 0x9800 + r * 32 + c] for b in (0, 1) for r in range(16) for c in range(20))
        return colors, plan, g.m[g.symbol('wActiveMusic')[1]]

    def talk(rupees):
        """parler au forain et choisir les Lynels"""
        g.m[RUPEES] = rupees
        for _ in range(5):             # (on arrive juste au-dessus de lui)
            g.press('down', 4)
            g.press('a', 30)
            if g.m[0xcba0]:
                g.choose(2, 4)
                g.w(30)
                return
        check(False, 'le forain ne répond pas')

    def opened():
        for _ in range(200):
            if g.m[MENU]:
                g.w(60)
                return True
            g.w(1)
        return False

    def back(text):
        """revenu chez le forain, qui dit ce texte"""
        for _ in range(500):
            if g.m[0xcba0]:
                break
            g.w(1)
        g.w(90)
        shoot('TX %04x' % g.text)
        check(not g.m[MENU] and g.where() == (1, 0xac) and g.text == text, 'le forain dit TX_%04x (%04x)' % (text, g.text))

    def win(level, seeds=30):
        """gagner, en recommençant au besoin depuis le départ"""
        before = io.BytesIO()
        g.pb.save_state(before)
        for seed in range(1, seeds):
            before.seek(0)
            g.pb.load_state(before)
            g.w(seed * 7)
            place, kills, hurt = play(g, 13, 5, .04, seed)
            if place == 1:
                lines.append('      %s : gagné à la partie %d (%d Lynels déraillés, %d coups reçus)' % (level, seed, kills, hurt))
                return True
        check(False, '%s : jamais premier' % level)
        return False

    g = Game()
    ride = Ride(g)
    g.level(1, 'Ville')
    for _ in range(5):
        g.text_through()
        g.w(20)
    g.m[TREASURES] |= 1 << 5
    g.m[0xc6b2] = 1
    g.m[INV_A], g.m[INV_B], g.m[RUPEES + 1] = 5, 3, 0
    g.warp(1, 0xac, 0x27)
    g.w(30)

    if name == 'pauvre':
        talk(0x09)
        shoot("l'offre")
        check(g.text == 0x5a4c, "l'offre")
        g.choose(0, 2)
        g.w(40)
        check(g.text == 0x5a45 and not g.m[MENU] and g.m[RUPEES] == 9, 'neuf rubis : pas assez')
        g.text_through()
        talk(0x50)
        g.choose(1, 2)
        g.w(60)
        check(not g.m[0xcba0] and not g.m[MENU] and g.m[RUPEES] == 0x50, 'Non : rien')
        return lines, shots, bad

    before, life = beach(), g.m[HEALTH]
    talk(0x50)
    g.choose(0, 2)
    check(opened() and g.m[RUPEES] == 0x40, "l'écran s'ouvre, 10 rubis payés")
    shoot('le départ')
    start = ride.lynels()
    g.w(40)
    check(ride.mode == 0 and ride.lynels() == start and ride.pos == 152, 'le compte à rebours : tout le monde attend')

    if name == 'coups':
        for _ in range(400):
            if ride.mode == 1:
                break
            g.w(1)
        hits, sides, seen, slow, frames = {}, set(), {}, 0, 0
        spun, kills, last = 0, 0, g.m[FRAME]
        g.w(1)

        def watch(r, t):
            nonlocal slow, frames, last, spun, kills
            if ride.mode == 1:
                frames += 1
                slow += g.m[FRAME] == last
            last = g.m[FRAME]
            now = {l[0]: l for l in ride.lynels()}
            for k, l in seen.items():
                if k in now and now[k][4] < l[4]:
                    sides.add((ride.b(DIR), l[1]) if ride.b(SWING) else 'tour')
                    hits.setdefault(l[4] - now[k][4], 0)
                    hits[l[4] - now[k][4]] += 1
                elif k not in now and ride.b(KILLS) != kills:
                    # il déraille : c'était son dernier coup (ou un double)
                    check(l[4] <= (2 if ride.b(SPIN) else 1), 'déraillé avec %d coup(s) de reste' % l[4])
            kills = ride.b(KILLS)
            seen.clear()
            seen.update(now)
            if t % 200 == 100:
                shoot('%d' % t)
        play(g, 13, 5, .04, 2, each=watch)
        check({(1, 0), (2, 1), (3, 2)} <= sides, "l'épée touche en haut, derrière et en bas")
        check(set(hits) == {1}, 'chaque coup compte un')
        check(slow <= frames // 50, 'le jeu ne ralentit pas (%d images perdues sur %d)' % (slow, frames))
        return lines, shots, bad

    if name == 'devant':
        # se laisser doubler, puis frapper devant soi
        done = 0
        for _ in range(2400):
            ahead = [l for l in ride.lynels() if l[1] != 1 and 13 <= l[2] <= 21 and l[3] == 3]
            if ahead and ride.mode == 1 and not ride.b(SWING) and not ride.b(0xbe):
                hp = {l[0]: l for l in ahead}
                way = ride.direction(0)
                g.pb.button_press(way)
                g.w(2)
                g.pb.button('b', 3)
                g.w(9)
                shoot('devant')
                g.w(6)
                g.pb.button_release(way)
                now = {l[0]: l for l in ride.lynels()}
                hit = [k for k in hp if k not in now or now[k][4] < hp[k][4]]
                back_ = [k for k in hit if k in now and now[k][2] < hp[k][2]]
                check(hit, "l'épée touche devant (%s)" % [(l[1], l[2]) for l in ahead])
                check(len(back_) + sum(k not in now for k in hit) == len(hit), 'et le fait reculer')
                done += 1
                if done == 3:
                    break
            g.w(1)
        check(done == 3, 'trois coups devant')
        return lines, shots, bad

    if name == 'quitter':
        for _ in range(400):
            if ride.mode == 1:
                break
            g.w(1)
        # le coup tournoyant : gardé, puis lâché
        g.pb.button_press('b')
        g.w(60)
        g.pb.button_release('b')
        hp = {l[0]: l[4] for l in ride.lynels()}
        g.w(3)
        check(ride.b(SPIN) > 0, 'le coup tournoyant')
        shoot('le coup tournoyant')
        g.w(20)
        lost = [hp[l[0]] - l[4] for l in ride.lynels() if l[0] in hp and hp[l[0]] != l[4]]
        check(all(v == 2 for v in lost), 'il compte double (%s)' % lost)
        g.press('start', 10)
        for _ in range(200):
            if not g.m[MENU]:
                break
            g.w(1)
        g.w(60)
        check(not g.m[MENU] and not g.m[0xcba0] and g.m[RUPEES] == 0x40 and not flag(), "Start : on s'en va, sans rien gagner")
    elif name == 'perdu':
        lead = []

        def watch(r, t):
            if t % 300 == 200:
                shoot('%d' % t)
            if r.mode == 1:
                lead.append(max(l[2] for l in r.lynels()))
        place, kills, hurt = play(g, idle=True, each=watch)
        far = sum(d > 24 for d in lead)
        check(far <= len(lead) // 5 and max(lead) < 36, "ceux de devant restent à portée d'épée (hors de portée %d images sur %d, %d pas au plus)" % (far, len(lead), max(lead)))
        check(place > 1 and hurt > 2 and not kills, 'sans rien faire : %de, %d coups reçus' % (place, hurt))
        back(0x5a4f)
        g.text_through()
        check(g.m[RUPEES] == 0x40 and not flag(), 'rien gagné')
    else:
        if not win('le 1er circuit'):
            return lines, shots, bad
        shoot("l'arrivée")
        back(0x5b40)
        check(not flag() and g.m[RUPEES] == 0x40, 'rien encore')
        for _ in range(12):
            if g.m[MENU]:
                break
            g.press('a', 40)
        check(opened() and ride.mode == 0 and ride.b(0xb5) == 1, 'le grand circuit suit')
        shoot('le grand circuit')
        if not win('le grand circuit'):
            return lines, shots, bad
        shoot("l'arrivée")
        back(0x5c33)
        check(flag(), 'le coffre au Lynel est ouvert')
        for _ in range(12):
            if g.text >> 8 != 0x5c:
                break
            g.press('a', 40)
        g.w(60)
        shoot("l'anneau")
        check(g.text >> 8 == 0 and g.m[0xcba0], "l'Anneau de Force (TX_%04x)" % g.text)
        g.text_through()
        g.w(60)
        g.text_through()
        check(g.m[RUPEES] == 0x60, '20 rubis')
        # une deuxième fois : 20 rubis, pas d'anneau
        g.w(60)
        talk(0x50)
        g.choose(0, 2)
        opened()
        if win('le 1er circuit, encore'):
            back(0x5b40)
            for _ in range(12):
                if g.m[MENU]:
                    break
                g.press('a', 40)
            opened()
            if win('le grand circuit, encore'):
                back(0x5a4e)
                g.text_through()
                g.w(90)
                check(not g.m[0xcba0] and g.m[RUPEES] == 0x60, "20 rubis, pas de 2e anneau")
    after = beach()
    check(after[0] == before[0], 'les couleurs de la plage sont comme avant')
    differ = [(i // 320, i // 20 % 16, i % 20, before[1][i], after[1][i]) for i in range(640) if before[1][i] != after[1][i]]
    check(not differ, 'le décor est comme avant %s' % (differ[:9],))
    check(after[2] == before[2], 'la musique de la plage')
    check((g.m[INV_A], g.m[INV_B], g.m[HEALTH]) == (5, 3, life), 'Link a ses objets et ses cœurs %s' % ((g.m[INV_A], g.m[INV_B], g.m[HEALTH], life),))
    row = g.link()
    for b in ('down', 'left', 'up', 'right'):
        g.hold(b, 12)
        if g.link() != row:
            break
    check(g.link() != row, 'Link marche')
    shoot('la plage')
    return lines, shots, bad


if __name__ == '__main__':
    OUT = sys.argv[1]
    os.makedirs(OUT, exist_ok=True)
    names, bad, shots = sys.argv[2:] or PARTS, [], []
    with ProcessPoolExecutor() as ex:
        for lines, s, b in ex.map(part, [(n, OUT) for n in names]):
            print('\n'.join(lines), flush=True)
            shots += s
            bad += b
    sheet(shots, os.path.join(OUT, 'planche.png'))
    print('RATÉ : %d' % len(bad) if bad else 'Tout est bon.')
    sys.exit(bool(bad))
