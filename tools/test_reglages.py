"""Test de la page des options du menu (balladeReglages.s) : la barre d'état en haut ou en bas, la langue du jeu.

Dans une ROM où elle est en haut et une où elle est en bas (tools/options.py) : la page s'ouvre après la progression,
le cadre est sur le bon petit écran, Droite et Gauche changent la barre ; de retour au jeu elle est au bon endroit,
dans la salle, la suivante, le menu ; le choix tient après Sauvegarder et Quitter et une ROM rallumée.
La langue : Haut, les cinq drapeaux un à un (le titre change, un dialogue aussi), puis une ROM rallumée la garde.

Usage : python tools/test_reglages.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import Game, sheet
from test_sauver import boot, quit_game

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = os.environ.get('ROM') or os.path.join(ROOT, 'out', 'gulls_of_life.gbc')
MENU, STATE, PAGE, HUD, CHOICE = 0xcbcb, 0xcbcd, 0xcbcf, 0xc593, 0xc6df
LANG = Game.symbol('wActiveLanguage')[1]
RESPAWN = Game.symbol('wDeathRespawnBuffer')[1]
CODES = ['en', 'fr', 'pt', 'de', 'es']           # wActiveLanguage = 0 à 4
errors, shots = [], []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)


def leave(g):
    """Passer dans l'écran voisin, et y mettre le point de reprise (la salle du menu de test redemanderait la langue)"""
    room = g.where()
    for way in ('down', 'left', 'right', 'up'):
        g.hold(way, 150)
        g.settled()
        if g.where() != room:
            break
    g.w(30)
    for i, v in enumerate(g.where() + (0, 0) + g.link()):
        g.m[RESPAWN + i] = v


def play(default):
    rom = os.path.join(OUT, default + '.gbc')
    subprocess.check_call([sys.executable, os.path.join(ROOT, 'tools', 'options.py'), ROM, 'hud=' + default, rom],
                          stdout=subprocess.DEVNULL)
    g = Game(rom)

    def shoot(name, label):
        path = os.path.join(OUT, '%s_%s.png' % (default, name))
        g.shot(path)
        shots.append((path, 'ROM %s : %s' % (default, label)))

    def bar():
        return {0: 'haut', 1: 'bas', 2: 'bas'}[g.m[HUD]]

    def open_page():
        g.press('start', 6)
        g.w(50)
        for _ in range(4):
            g.press('select', 6)
            g.w(50)
        g.wait_until(lambda: g.m[MENU] == 0x0d and g.m[STATE] == 1, 200)
        g.w(30)
        check(g.m[MENU] == 0x0d, 'ROM %s : quatre fois Select : la page des options' % default)

    def frame():
        """Le petit écran dans le cadre : x du premier coin (l'OAM de la console)."""
        return {14: 'haut', 14 + 72: 'bas'}.get(g.m[0xfe01] - 8, '? %d' % g.m[0xfe01])

    def close():
        g.press('b', 6)
        g.wait_until(lambda: not g.m[MENU], 300)
        g.settled()
        g.w(40)

    other = 'bas' if default == 'haut' else 'haut'
    g.level(1, 'Ville', 'fr')
    g.w(30)
    check(bar() == default, 'ROM %s : la barre au départ : %s' % (default, bar()))
    open_page()
    check(frame() == default, 'le cadre : %s' % frame())
    shoot('1_page', "la page des options")
    before = g.m[CHOICE]
    g.press('left' if default == 'haut' else 'right', 4)
    g.w(10)
    check(g.m[CHOICE] == before, 'déjà de ce côté : rien ne change')
    g.press('left' if other == 'haut' else 'right', 4)
    g.w(10)
    check(frame() == other, 'le cadre passe sur : %s' % frame())
    shoot('2_change', 'la barre en %s' % other)
    close()
    check(bar() == other, 'de retour au jeu, la barre : %s' % bar())
    shoot('3_jeu', 'de retour au jeu')
    room = g.where()
    leave(g)
    check(g.where() != room and bar() == other, "l'écran voisin : %s (%d:%02x)" % ((bar(),) + g.where()))
    shoot('4_voisin', "l'écran voisin")
    g.press('start', 6)
    g.w(60)
    check(bar() == other, "l'inventaire : %s" % bar())
    shoot('5_inventaire', "l'inventaire")
    g.press('start', 6)
    g.wait_until(lambda: not g.m[MENU], 300)
    g.settled()
    g.w(40)
    # La page, et Select : la première page du menu
    open_page()
    check(frame() == other, 'la page rouverte : le cadre sur %s' % frame())
    g.press('select', 6)
    g.w(60)
    check(g.m[MENU] == 1 and g.m[PAGE] == 0, 'Select : la première page')
    g.press('start', 6)
    g.wait_until(lambda: not g.m[MENU], 300)
    g.settled()
    quit_game(g, 2)
    check(boot(g), 'la partie reprise : Link a la main')
    g.w(60)
    check(bar() == other, 'Sauvegarder et Quitter, la partie reprise : %s' % bar())
    shoot('6_reprise', 'la partie reprise')
    open_page()
    g.press('left' if default == 'haut' else 'right', 4)
    g.w(10)
    close()
    check(bar() == default, 'remise comme avant : %s' % bar())
    shoot('7_remise', 'remise comme avant')
    g.stop()


def languages():
    """La rangée des drapeaux"""
    g = Game(ROM)

    def shoot(name, label):
        path = os.path.join(OUT, 'langue_%s.png' % name)
        g.shot(path)
        shots.append((path, label))

    def open_page():
        g.press('start', 6)
        g.w(50)
        for _ in range(4):
            g.press('select', 6)
            g.w(50)
        g.wait_until(lambda: g.m[MENU] == 0x0d and g.m[STATE] == 1, 200)
        g.w(30)

    def title():
        """Les deux rangées du titre, à l'écran"""
        return tuple(g.m[0x9840 + i] for i in range(64))

    def flag():
        """Le drapeau dans le cadre ; sa couleur (0 : l'or, on est sur cette rangée)"""
        return (g.m[0xfe11] - 8) // 32, g.m[0xfe13] & 7

    def close():
        g.press('b', 6)
        g.wait_until(lambda: not g.m[MENU], 300)
        g.settled()
        g.w(40)

    g.level(1, 'Ville', 'fr')
    g.w(30)
    open_page()
    check(flag() == (1, 1) and g.m[0xfe03] & 7 == 0, 'le français, son cadre est gris ; on est sur la barre : %s' % (flag(),))
    g.press('up', 4)
    g.w(10)
    check(flag() == (1, 0) and g.m[0xfe03] & 7 == 1, 'Haut : les drapeaux, le cadre en or')
    bar, seen = g.m[CHOICE], {}
    for way, order in (('right', (2, 3, 4, 0, 1)), ('left', (0, 4, 3, 2, 1))):
        for n in order:
            g.press(way, 4)
            g.w(12)
            check(g.m[LANG] == n and flag() == (n, 0), '%s : %s' % (way, CODES[n]))
            check(seen.setdefault(n, title()) == title(), 'le titre est le sien')
            if way == 'right':
                shoot(CODES[n], CODES[n])
    check(len({seen[n] for n in (1, 2, 3, 4)}) == 4 and seen[0] == seen[1], 'quatre titres (le même en anglais et en français)')
    check(g.m[CHOICE] == bar, "la barre d'état n'a pas bougé")
    g.press('down', 4)
    g.w(10)
    check(flag() == (1, 1), 'Bas : la barre')
    g.press('down', 4)
    g.press('left', 4)
    g.press('left', 4)
    g.w(12)
    check(g.m[LANG] == 4, "l'espagnol")
    close()
    g.press('start', 6)
    g.w(60)
    shoot('menu', "l'inventaire, en espagnol")
    g.press('start', 6)
    g.wait_until(lambda: not g.m[MENU], 300)
    g.settled()
    leave(g)
    quit_game(g, 2)
    check(boot(g), 'la partie reprise : Link a la main')
    check(g.m[LANG] == 4, "l'espagnol tient après Sauvegarder et Quitter et une ROM rallumée")
    open_page()
    check(flag()[0] == 4, 'le cadre est sur son drapeau')
    g.stop()


for rom in ('haut', 'bas'):
    play(rom)
languages()
sheet(shots, os.path.join(OUT, 'planche.png'), 7)
print()
print('Tout est bon.' if not errors else 'RATÉ :\n  ' + '\n  '.join(errors))
sys.exit(bool(errors))
