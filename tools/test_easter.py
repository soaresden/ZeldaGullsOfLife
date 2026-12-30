"""Test de l'Easter Egg (code/ages/balladeObjects.s easterMirror...) :

- la bague mise au doigt devant le miroir : le bruit d'énigme résolue, et il devient la porte à sens
  unique de DX (sa flèche) ; bague retirée, un miroir ; salle déjà vue : la porte tout de suite ;
- la bague Easter Egg portée, on fonce dans le miroir de la maison de Marine (3:2a) : la salle secrète
  (5:ef) ; sans elle, ce n'est qu'un miroir ;
- la 1re fois : Link va près du feu, l'acclamation (« BRAVO! 100 %! »), l'histoire, le dernier
  mot ; pas la 2e ; la musique de la fête ;
- tout le monde parle (la foule du décor, Marine, Zelda, Tarkin), le panneau, le sound test ;
- la question de Marine : non, elle « efface » la sauvegarde sur une musique de boss (RIEN n'y touche) ; oui,
  le second générique, et retour à la même place ;
- la porte du retour, poussée vers le bas : chez Marine.

Usage : python tools/test_easter.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import GLOBAL_FLAGS, MENU_ACTIVE_STATE, MENU_TYPE, PALETTE_THREAD, Game

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
RINGS, BOX, ACTIVE = 0xc616, 0xc6c6, 0xc6cb
EASTER = 0x33
GLOBALFLAG_BALLADE_FIN = 0x5d
HEALTH = 0xc6aa
errors = []
shots = []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        print('     ', g.describe())
        g.shot(os.path.join(OUT, 'rate_%02d.png' % len(errors)))


SOLVE, BRAVO = 0x4d, 0x97
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 0x5c00
heard = []
DOOR = (1, 1, 0x18)         # le miroir devenu la porte : sa silhouette


def mirror():
    """Le miroir : (son état, la porte ?, l'image montrée)."""
    p = next(p for p in range(0xd040, 0xe000, 0x100) if g.m[p] and g.m[p + 1] == 0xed and g.m[p + 2] == 0x48)
    return g.m[p + 4], g.m[p + 0x33], g.m[p + 0x32]


def shoot(name):
    p = os.path.join(OUT, name + '.png')
    g.shot(p)
    shots.append(p)


def push_up(frames=50):
    g.face('up')
    g.hold('up', frames)
    g.settled()
    g.w(40)


def through(name=None):
    """Pousser le miroir avec la bague : il tourne avec Link (la porte tournante de DX, 7 poses de
    8 images), puis le passage."""
    g.face('up')
    g.pb.button_press('up')
    # jusqu'à ce que le panneau tourne (l'objet $48 à l'état 2 ; Link fait d'abord un ou deux pas)
    g.wait_until(lambda: any(g.m[1, (s << 8) + 0x42] == 0x48 and g.m[1, (s << 8) + 0x44] == 2
                             for s in range(0xd2, 0xe0) if g.m[1, (s << 8) + 0x40]), 90)
    g.pb.button_release('up')
    for k in range(7):
        g.w(8)
        if name:
            shoot('%s_%d' % (name, k))
    g.w(30)
    g.settled()
    g.w(40)


g = Game()
g.level(5, 'Ville')
g.text_through()
bank, play = Game.symbol('playSound')
g.pb.hook_register(bank, play, lambda _: heard.append(g.pb.register_file.A), None)
g.m[GLOBAL_FLAGS + GLOBALFLAG_BALLADE_FIN // 8] |= 1 << (GLOBALFLAG_BALLADE_FIN % 8)

# Sans la bague : rien (le miroir est contre le mur du haut, à côté de la commode : (1,6))
g.warp(3, 0x2a, 0x26)
g.settled()
g.w(40)
g.text_through()
push_up()
check(g.where() == (3, 0x2a), 'sans la bague : le miroir n\'est qu\'un miroir')
shoot('e01_miroir')

# Avec la bague
g.m[RINGS + EASTER // 8] |= 1 << (EASTER % 8)
g.m[BOX] = EASTER
check(mirror() == (1, 0, 0) and SOLVE not in heard, 'un miroir : %s' % (mirror(),))
g.m[ACTIVE] = EASTER
for k in range(6):
    g.w(8)
    shoot('e01a_bague_%d' % k)
g.w(20)
check(heard.count(SOLVE) == 1, "la bague au doigt : le bruit d'énigme résolue, une fois (%d)" % heard.count(SOLVE))
g.w(60)
check(mirror() == DOOR, 'le miroir est la porte de DX : %s' % (mirror(),))
g.m[ACTIVE] = 0xff
g.w(90)
check(mirror() == (1, 0, 0) and g.where() == (3, 0x2a), 'la bague retirée : un miroir')
# on entre, la bague déjà au doigt, la salle secrète jamais vue : le bruit, une fois arrivé
g.warp(3, 0x9e, 0x57)
g.settled()
g.text_through()
g.m[ACTIVE] = EASTER
heard.clear()
g.warp(3, 0x2a, 0x26)
g.settled()
g.w(120)
check(heard.count(SOLVE) == 1 and mirror() == DOOR, 'entrer avec la bague : le bruit et la porte %s' % (mirror(),))
heard.clear()
g.stand(2, 6)
through('e01b_tour')
check(g.where() == (5, 0xef), 'la bague portée : le miroir tourne avec Link, la salle secrète (5:ef)')


def link():
    return g.m[0xd00b], g.m[0xd00d]


def wram(name):
    return g.m[Game.symbol(name)[1]]


FETE, BOSS, CREDITS = 0x24, 0x45, 0x29
STORY = [0x5b] + list(range(0x75, 0x83)) + [0x73]       # l'acclamation, l'histoire, le dernier mot (et les picross)


def read(limit=170):
    """Lit tous les textes, jusqu'à ce que plus rien ne s'ouvre ; les numéros, dans l'ordre."""
    seen, quiet = [], 0
    while quiet < limit:
        g.w(1)
        quiet += 1
        if g.m[0xcba0]:
            quiet = 0
            if not seen or seen[-1] != g.text - BASE:
                seen.append(g.text - BASE)
            g.press('a', 8)
    return seen


def sram():
    return bytes(g.pb.memory[0, a] for a in range(0xa000, 0xc000))


# L'arrivée, l'acclamation, l'histoire
check(g.wait_text(900) and g.text == BASE + 0x5b, 'le texte : « BRAVO! » (%04x)' % g.text)
check(BRAVO in heard, 'les bravos')
check(link() == (0x78, 0x78), 'Link est près du feu : %s' % (link(),))
g.w(60)
shoot('e02_bravo')
said = read()
check(said == STORY, "l'histoire, le dernier mot : %s" % ' '.join('%02x' % t for t in said))
check(wram('wTextNumberSubstitution') == 0x20, 'il reste 20 picross à Zelda (%02x)' % wram('wTextNumberSubstitution'))
check(wram('wDisabledObjects') == 0 and wram('wBalladeTerrierTmp') == 0, 'elle est finie : Link bouge')
check(wram('wActiveMusic') == FETE == wram('wActiveMusic2'), 'la musique de la fête (%02x)' % wram('wActiveMusic'))
check(SOLVE not in heard, "la salle secrète : pas de bruit d'énigme")
shoot('e02b_fini')


def talk(y, x, way):
    g.m[0xd00b], g.m[0xd00d] = y, x
    g.w(2)
    g.face(way)
    g.w(4)
    g.press('a', 6)
    return g.text - BASE if g.wait_text(60) else None


# Tout le monde parle
CELLS = [(int(a, 16), int(b, 16), c) for a, b, c in re.findall(r'\.db \$(\w\w) \$(\w\w) ; (\w+)', open(os.path.join(
    ROOT, 'oracles-disasm', 'code', 'ages', 'balladeFouleData.s'), encoding='utf-8').read())]
said = {}
for yx, n, name in CELLS:
    said[name] = talk((yx >> 4) * 16 + 21, (yx & 15) * 16 + 8, 'up')
    g.text_through()
    g.w(6)
wrong = [c for _, n, c in CELLS if said[c] != 0x60 + n]
check(len(CELLS) == 18 and not wrong, 'les %d de la plage parlent, chacun sa réplique %s' % (len(CELLS), wrong))
check(talk(0x58, 0x88, 'up') == 0x5e, 'Tarkin parle (%04x)' % g.text)
g.text_through()
# Zelda, 13 picross finis : il en reste 7 ; les 20 : elle ne les réclame plus
for done, want, left in ((0, 0x74, 0x20), (13, 0x74, 7), (20, 0x5d, None), (39, 0x5d, None)):
    g.m[Game.symbol('wBalladePicross')[1]] = done
    check(talk(0x58, 0x68, 'up') == want and left in (None, wram('wTextNumberSubstitution')),
          'Zelda, %d picross finis (%04x)' % (done, g.text))
    g.text_through()
    g.w(10)

# Le panneau, le sound test : à pied, depuis la porte
def walk(row, col, what):
    """Link va se mettre devant, sans être posé là par le test."""
    g.stand(row, col)
    here = abs(link()[0] - row * 16 - 8) <= 2 and abs(link()[1] - col * 16 - 8) <= 2
    check(here, 'on peut aller à pied devant %s : %s' % (what, link()))
    g.face('up')
    g.press('a', 10)


g.m[0xd00b], g.m[0xd00d] = 0x98, 0xc8       # (là où l'on arrive)
g.w(4)
walk(9, 13, 'le panneau')
check(g.wait_text(60), 'le panneau : les remerciements')
shoot('e03_merci')
read(60)
for col, what in ((8, 'les bruitages'), (6, 'les musiques')):
    walk(9, col, what)
    check(g.wait_until(lambda: g.m[MENU_ACTIVE_STATE] == 1 and not g.m[PALETTE_THREAD], 200), "%s : le sound test s'ouvre (test_sons.py)" % what)
    g.w(20)
    check(g.m[0xcbb3] == (col == 8), 'dans sa colonne')
    shoot('e03_sons%d' % col)
    g.press('b', 10)
    check(g.wait_until(lambda: not g.m[MENU_TYPE] and not g.m[PALETTE_THREAD], 200), 'il se ferme')
    g.w(30)
shoot('e03_coquillages')

# La question : non (la sauvegarde ne bouge pas), puis oui
before = sram()
heard.clear()
check(talk(0x58, 0x78, 'up') == 0x5c, 'Marine pose sa question (%04x)' % g.text)
g.choose(1)
said = read()
check(said == list(range(0x83, 0x8b)), 'non : elle blague : %s' % ' '.join('%02x' % t for t in said))
tunes = [a for a in heard if a < 0x4c]
check(tunes == [BOSS, FETE], 'la musique du boss, puis la fête : %s' % ' '.join('%02x' % a for a in tunes))
check(sram() == before, 'la sauvegarde est intacte')
check(talk(0x58, 0x78, 'up') == 0x5c, 'elle la repose (%04x)' % g.text)
place = link()
g.choose(0)
said = read(60)
check(said == [0x8b, 0x8c], 'oui : %s' % ' '.join('%02x' % t for t in said))
check(g.wait_until(lambda: wram('wActiveMusic') == CREDITS, 600), 'le second générique, sa musique')
check(g.wait_until(lambda: wram('wCutsceneState') == 5, 6000), 'la photo de famille')
for name, frames in (('haut', 60), ('merci', 400), ('fin', 380)):
    g.w(frames)
    shoot('e04_photo_%s' % name)
g.w(60)
g.press('a', 10)
check(g.wait_until(lambda: wram('wActiveMusic') == FETE, 400), 'un bouton : la fête reprend')
g.settled()
g.w(120)
check(g.where() == (5, 0xef) and abs(link()[0] - place[0]) < 8 and link()[1] == place[1] and wram('wDisabledObjects') == 0,
      'retour sur la plage, à la même place, Link bouge : %s' % (link(),))
shoot('e04b_plage')

# Le retour : la porte, poussée vers le bas
heard.clear()
g.m[0xd00b], g.m[0xd00d] = 0x98, 0xc8
g.w(4)
g.face('down')
g.pb.button_press('down')
g.w(72)
g.pb.button_release('down')
g.w(40)
g.settled()
g.w(40)
check(g.where() == (3, 0x2a), 'la porte du retour : chez Marine')
g.w(80)
shoot('e05_retour')
check(mirror() == DOOR and SOLVE not in heard, 'chez Marine : la porte est là, plus de bruit %s' % (mirror(),))
# La 2e fois : plus d'acclamation, et la porte s'ouvre bague au doigt
g.stand(2, 6)
heard.clear()
through()
g.w(150)
check(g.where() == (5, 0xef) and link()[1] == 0xc8 and BRAVO not in heard and wram('wDisabledObjects') == 0,
      "la 2e fois : en bas à droite, sans l'acclamation %s %s" % (g.where(), link()))
print('\nTout est bon.' if not errors else '\n%d problème(s)' % len(errors))
