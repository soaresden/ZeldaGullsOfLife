"""Mourir, ou ouvrir le menu, en plein mini-jeu : Link y a perdu ses objets (la Pelle, le drapeau ou
l'épée seuls) ; il doit les retrouver, pouvoir changer d'écran, et l'inventaire doit se rouvrir.

Les Lynels (5:e9, 5:ee), le démineur et le Mamono (5:ea), les masques (5:ec), la plongée (5:d0), la
partie de l'étage dans le noir (la Tour, 5:c8)... : chaque salle à part des groupes 4 et 5 où un jeu commence.
Pour chacune : y entrer, laisser commencer, mourir (« Continuer »), contrôler ; puis pareil en
essayant de sauvegarder et quitter.

Usage : python tools/test_mort_jeux.py DOSSIER_CAPTURES   (ROM=chemin)
"""
import concurrent.futures as cf
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import HEALTH, INV_A, INV_B, TEXT_ACTIVE, Game
from test_sauver import boot, control, enter, moves, quit_game

# salle, case d'arrivée, ce que c'est
GAMES = [((5, 0xe9), 0x77, 'les Lynels'), ((5, 0xee), 0x77, 'les Lynels, 2e labyrinthe'),
         ((5, 0xea), 0x17, 'le démineur / le Mamono'), ((5, 0xec), 0x77, 'les masques'),
         ((5, 0xeb), 0x77, 'le Songe de la fée'), ((5, 0xed), 0x77, 'le Songe de Zelda'),
         ((5, 0xd0), 0x17, 'la plongée'), ((5, 0xef), 0x77, 'la salle secrète'),
         ((5, 0xc8), 0x77, "l'étage noir"), ((1, 0xac), 0x44, 'le forain'), ((1, 0x74), 0x44, 'la carte au trésor')]
SWORD, BOMBS = 0x05, 0x03
NO_EXIT, NO_WARP, LOADOUT = 0xcc91, 0xcc92, 0xc5ba


def one(args):
    (group, room), pos, what, how, out = args
    lines, bad = [], 0
    name = '%d:%02x %s, %s' % (group, room, what, how)

    def check(ok, text):
        nonlocal bad
        if not ok:
            bad += 1
            g.shot(os.path.join(out, '%d_%02x_%s_%d.png' % (group, room, how[:4], bad)))
        lines.append('%s %s : %s' % ('ok  ' if ok else 'RATÉ', name, text))
    g = Game()
    g.level(8, 'Ville')
    g.text_through()
    g.m[INV_A] = g.m[INV_B] = 0
    enter(g, (1, 0x9a, 0x45))
    control(g)
    g.m[INV_A], g.m[INV_B] = SWORD, BOMBS
    for i in range(2, 18):                  # (ils ne sont plus dans le sac)
        if g.m[INV_B + i] in (SWORD, BOMBS):
            g.m[INV_B + i] = 0
    before = sorted(g.m[INV_B + i] for i in range(18))
    g.warp(group, room, pos)
    for _ in range(4):
        g.text_through()
        g.w(120)
    inside = (g.m[INV_A], g.m[INV_B], g.m[LOADOUT])
    lines.append('     %s : en jeu, A %02x B %02x (jeu %d), salle %d:%02x' % ((name,) + inside + g.where()))
    if how == 'mourir':
        g.m[HEALTH] = 0
        g.w(500)
        g.press('a', 60)
        g.w(120)
        check(control(g), 'Continuer : Link a la main')
    else:
        quit_game(g, 2)
        if g.m[0xcbcb] == 2:                # (pas d'inventaire ici : Select ouvre la carte)
            g.press('b', 90)
            check(not g.m[0xcbcb], 'la carte se referme')
            lines.append('     %s : (on ne sauvegarde pas pendant ce jeu)' % name)
            g.stop()
            return bad, lines
        if g.m[0xcbcb] or g.where() == (0, 0):
            check(boot(g), 'le fichier rouvre : Link a la main')
        else:
            lines.append('     %s : (pas de menu pendant ce jeu)' % name)
            g.stop()
            return bad, lines
    check((g.m[INV_A], g.m[INV_B]) == (SWORD, BOMBS), 'ses objets : A %02x B %02x' % (g.m[INV_A], g.m[INV_B]))
    check(not g.m[LOADOUT], 'plus de jeu en cours')
    check(moves(g) >= 8, 'Link bouge, en %d:%02x' % g.where())
    g.text_through()
    control(g, 200)
    g.press('start', 60)
    check(g.m[0xcbcb] == 1, "l'inventaire s'ouvre")
    g.press('start', 80)
    after = sorted(g.m[INV_B + i] for i in range(18))
    check(before == after, 'le sac est complet (%s)' % ' '.join('%02x' % v for v in after if v))
    g.stop()
    return bad, lines


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    total = 0
    jobs = [g + (how, out) for g in GAMES for how in ('mourir', 'sauvegarder')]
    with cf.ProcessPoolExecutor(8) as ex:
        for bad, lines in ex.map(one, jobs):
            total += bad
            print('\n'.join(lines), flush=True)
    print('Tout est bon.' if not total else '%d raté(s)' % total)
    sys.exit(1 if total else 0)


if __name__ == '__main__':
    main()
