"""Test de la Tour Sans-Nuit, Link prisonnier (code/ages/balladePrison.s),
depuis le menu de test caché (8. Plage) :
- la porte de la tour : Marine chante les sept couplets ; passé l'arche, elle vole devant, une cage lui tombe dessus et
  l'emporte ; Link court, le sol se fissure, il tombe ; il se réveille au cachot (5:a0), sans aucun objet ;
- le bloc de la cellule se pousse ; B1 le couloir : un garde le voit, retour au cachot ; le coffre
  du bouclier, l'escalier ;
- 1F l'entrée : la herse sous l'arche, le trou (y tomber ramène au sous-sol), le coffre des graines ; la Lune qui tombe ;
- 2F le coffre du Boomerang, des bombes et de la Cape ; pris par un garde : le passage du cachot
  ramène à l'arrivée du 2F ; Select avec une bombe : Marine ne vient pas ; la lave, le coffre de la Canne...
- 3F, 4F : les coffres, l'épée en dernier ;
- jusque-là, Marine ne dit rien (elle est prisonnière), et la musique est la même dans tout un étage ;
- 5F Dark Link, Marine en cage : battu, la cage remonte, elle le remercie, la 8e essence (Link reste dans la tour) ;
- 6F l'Insomnis (son test : tools/test_rythme.py ; ici son étape mise à 3), la porte de Ganon ;
  Ganon sans la Master Sword : chaque coup reçu prend la moitié des cœurs ; au premier, Marine crie, casse le 4e mur
  (Sauvegarder et Quitter), puis Link a deux secondes de répit ; on quitte, on recharge : l'entrée, elle le félicite ;
  ou le deuxième coup l'achève : Continuer, l'entrée, Marine soulagée ; l'escalier de l'entrée redescend au cachot, on
  refait les étages ;
- avec la Master Sword : Marine l'emporte au 6F, demande ce que faisait Ganon ; il est couvert de boue ; au premier coup
  reçu, le conseil du Sablier, une fois ; le Sablier fige Ganon, les coups portent ; il tombe.

Triches : les gardes retirés une fois qu'on a vu qu'ils attrapent, les ennemis des cauchemars
retirés (leur vie mise à zéro), la vie de Link pleine.

Usage : python tools/test_prison.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import io
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etage_noir as noir
from debug_menu import HEALTH, INV_A, INV_B, MAX_HEALTH, MENU_TYPE, TEXT_ACTIVE, Game, sheet
from test_sauver import quit_game

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
TREASURE_CANE, TREASURE_SWITCH_HOOK, TREASURE_FLUTE, TREASURE_SHOOTER, TREASURE_FEATHER = 0x04, 0x0a, 0x0e, 0x0f, 0x17
ITEM_SHIELD, ITEM_SWORD, ITEM_BOOMERANG = 0x01, 0x05, 0x06
DISABLED_OBJECTS = 0xcc8a
GROUP5_FLAGS = 0xca00          # wGroup5RoomFlags
INVENTORY = 0xc688             # wInventoryB, wInventoryA, wInventoryStorage (16)
BACKUP = GROUP5_FLAGS + 0xd7   # PRISON_BACKUP
CHECKPOINT = GROUP5_FLAGS + 0xa9
RESPAWN = 0xc62b               # wDeathRespawnBuffer
SWORD_LEVEL = 0xc6b2
RHYTHM_STAGE = 0xcdec          # wBalladeRhythmStage
FLAG_PRISON, FLAG_ASSOMME, FLAG_BOUE, FLAG_PORC, FLAG_TEMPS = 0x6a, 0x6b, 0x76, 0x77, 0x78
AMBI_GUARD, LINK_MIMIC, GANON = 0x54, 0x64, 0x04
MARINE, CREUSE, CAGE, PORTAL = 0xe7, 0xeb, 0x09, 0x7e          # INTERAC_MARINE, INTERAC_BALLADE_CREUSE et sa cage, INTERAC_MINIBOSS_PORTAL
MUSIC, ROOM_MUSIC = Game.symbol('wActiveMusic')[1], Game.symbol('wActiveMusic2')[1]
GRAB_STATE = Game.symbol('wLinkGrabState')[1]
MENU_DISABLED = Game.symbol('wMenuDisabled')[1]
LINK_INVINCIBILITY = 0xd02b
ITEM_BOMB, TREASURE_SABLIER = 0x03, 0x14
# Une musique par étage : B1 et 1F, 2F, 3F, 4F
FLOOR_MUSIC = {0x47: (0xa0, 0xa1, 0xc0, 0xc1), 0x49: (0xc2, 0xc3, 0xa2), 0x4b: (0xc5, 0xc6, 0xa5),
               0x37: (0xc8, 0xc9, 0xca)}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, 'story', 'textes.yaml'), encoding='utf-8') as f:
    MARINE_TEXTS = {int(n, 16) for n in re.findall(r'name: TX_(\w{4})\n[^\n]*\n\s+text: \|-\n\s+\\col\(1\)Marine', f.read())}
errors, shots = [], []


class Tower(Game):
    """Le jeu, avec ce qui se dit pendant que Marine est prisonnière, et la musique de chaque salle."""
    said, heard = [], {}

    def text_shown(self, _):
        super().text_shown(_)
        if self.global_flag(FLAG_PRISON):
            self.said.append((self.where()[1], self.text))

    def settled(self, limit=600):
        ok = super().settled(limit)
        # (en arrivant, elle change quelques images après)
        self.wait_until(lambda: self.m[MUSIC] == self.m[ROOM_MUSIC], 30)
        self.heard.setdefault(self.where(), set()).add(self.m[MUSIC])
        return ok


g = Tower()


def save(name):
    """Un état PyBoy (pour reprendre un essai : tools/test_prison.py n'en relit pas)."""
    with open(os.path.join(OUT, name + '.state'), 'wb') as f:
        g.pb.save_state(f)


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        print('     ', g.describe())
        g.shot(os.path.join(OUT, 'rate_%02d.png' % len(errors)))
        if len(errors) >= 4:      # (la suite ne voudrait plus rien dire)
            print('%d problème(s) : %s' % (len(errors), '; '.join(errors)))
            sys.exit(1)


def shoot(name, label):
    path = os.path.join(OUT, name + '.png')
    g.shot(path)
    shots.append((path, label))


def full_life():
    g.m[HEALTH] = g.m[MAX_HEALTH]


def items():
    return [g.m[INVENTORY + i] for i in range(18) if g.m[INVENTORY + i]]


def owns(item):
    return item in items()


def at(row, col, tol=8):
    y, x = g.link()
    return abs(y - (row * 16 + 8)) <= tol and abs(x - (col * 16 + 8)) <= tol


def wait_intro():
    for _ in range(60):
        g.text_through()
        g.w(10)
        if not g.m[DISABLED_OBJECTS] and not g.m[TEXT_ACTIVE]:
            return True
    return False


def use(item, facing, wait=40):
    g.m[INV_B] = item
    g.face(facing)
    g.press('b', 10)
    g.w(wait)


def jump(row, col, direction, double=False, back=0, run=2):
    g.stand(row, col)
    g.m[INV_B] = TREASURE_FEATHER
    if back:
        g.hold({'left': 'right', 'right': 'left', 'up': 'down', 'down': 'up'}[direction], back)
    g.pb.button_press(direction)
    g.w(run + back)
    g.pb.button('b', 3)
    g.w(3)
    if double:
        g.w(19)
        g.pb.button('b', 3)
        g.w(3)
    for i in range(70):
        g.w(1)
        if i > (30 if double else 4) and g.m[0xd00f] == 0:
            break
    g.pb.button_release(direction)
    g.w(20)


def stairs(row, col, room, side='left'):
    """L'escalier (row, col) : on marche dessus (depuis la case de gauche, ou de droite)."""
    if side == 'left':
        g.stand(row, col - 1)
        g.hold('right', 30)
    else:
        g.stand(row, col + 1)
        g.hold('left', 30)
    g.settled()
    g.w(40)
    return g.where() == room


def remove(b):
    """Retirer un ennemi comme le jeu (tout l'objet à zéro : un ennemi créé ensuite à sa place
    hériterait sinon de son état, et le jeu planterait)."""
    for k in range(0x40):
        g.m[b + k] = 0


def no_guards():
    for b in g.enemies(AMBI_GUARD):
        remove(b)
    g.w(2)


def chest(row, col, label, name, y_first=False):
    """Un coffre des objets confisqués : on l'ouvre (par en dessous), le texte, l'escalier."""
    no_guards()
    g.stand(row + 1, col, y_first)
    g.hold('up', 12)
    g.press('a', 30)
    ok = g.wait_text(200)
    g.w(20)
    shoot(name, label)
    g.text_through()
    g.w(60)
    return ok and g.tile(row * 16 + col) == 0xf0


def nightmare(flag_room):
    wait_intro()
    full_life()
    hit = set()
    for _ in range(40):
        for b in g.enemies():
            if b not in hit and g.m[b + 1] != 0x01:
                g.m[b + 0x29] = 0
                hit.add(b)
        full_life()
        g.text_through()
        g.w(60)
        if g.m[GROUP5_FLAGS + flag_room] & 0x80:
            break
    return bool(g.m[GROUP5_FLAGS + flag_room] & 0x80)


def interactions(ident, subid):
    return [(d << 8) + 0x40 for d in range(0xd0, 0xe0)
            if g.m[(d << 8) + 0x40] and g.m[(d << 8) + 0x41] == ident and g.m[(d << 8) + 0x42] == subid]


def watch(until, limit, answers=None, shoots=None):
    """Regarder une scène et lire ses textes (A quand la page est écrite) ; answers = {texte : n-ième choix},
    shoots = {texte : (nom, légende)} ; rend les textes, dans l'ordre."""
    seen, open_for = [], 0
    for _ in range(limit):
        if until():
            break
        g.w(1)
        if not g.m[TEXT_ACTIVE]:
            open_for = 0
            continue
        open_for += 1
        if g.text not in seen:
            seen.append(g.text)
        if open_for % 70 == 0:
            if shoots and g.text in shoots:
                shoot(*shoots.pop(g.text))
            if answers and g.text in answers and g.options_shown():
                g.choose(answers[g.text], 4 if g.text == 0x5cea else 2)
            else:
                g.press('a', 1)
    return seen


def ganon():
    return next(iter(g.enemies(GANON)), None)


def bump(limit=3000):
    """Aller contre Ganon jusqu'à perdre des cœurs ; rend la vie d'avant."""
    life = g.m[HEALTH]
    for _ in range(limit):
        if g.m[HEALTH] < life:
            break
        if ganon() and not g.m[DISABLED_OBJECTS] and not g.m[TEXT_ACTIVE]:
            (y, x), gy, gx = g.link(), g.m[ganon() + 0x0b], g.m[ganon() + 0x0d]
            g.pb.button(('down' if gy > y else 'up') if abs(gy - y) > abs(gx - x) else ('right' if gx > x else 'left'), 2)
        g.w(1)
    return life


def caught_by_guard():
    """Link se met devant un garde (sans les boîtes, sans bouger) : vu, retour au cachot."""
    guards = g.enemies(AMBI_GUARD)
    if not guards:
        return False
    if not g.wait_text(900):
        return False
    g.w(20)
    shoot('p_vu_%02x' % g.where()[1], 'Vu : « AU CACHOT! »')
    g.text_through()
    ok = g.wait_until(lambda: g.where() == (5, 0xa0), 600)
    g.settled()
    g.w(30)
    return ok


# --- L'île, la porte de la tour (comme tools/test_tour.py)
g.level(8, 'Plage')
g.m[INV_A] = ITEM_SWORD
# (le menu de test ne donne pas le bouclier de bois : dans le jeu, Link l'a depuis le début)
if ITEM_SHIELD not in [g.m[INVENTORY + i] for i in range(18)]:
    g.m[INVENTORY + 2 + [g.m[INVENTORY + 2 + i] for i in range(16)].index(0)] = ITEM_SHIELD
full_life()
check(g.where() == (1, 0xd9), "le ponton de l'Œil de l'Insomnis (1:d9)")
g.wait_text(200)
g.text_through()
g.m[0xc800 + 0xc8] |= 0x40
g.m[0xc700 + 0xca] |= 0x40
g.route((4, 4))
check(g.go('up', (1, 0xc9)), 'le parvis de la tour (1:c9)')
g.route((6, 4))
# (tools/aventure.py : tools/test_oeil.py a déjà ouvert la porte dans la même partie)
check(g.tile(0x44) == 0xdf or g.wait_text(200), 'Marine : sept marques, sept couplets')
for _ in range(10):
    g.text_through()
    g.w(30)
check(g.tile(0x44) == 0xdf, 'la porte de la tour est ouverte')
before = items()
g.route((5, 4))
g.hold('up', 40)
g.settled()
check(g.where() == (5, 0xc0), "l'entrée de la Tour Sans-Nuit (5:c0)")
for _ in range(6):
    g.text_through()
    g.w(20)

# --- L'enlèvement : Marine vole devant, la cage, Link court, le sol s'écroule
for _ in range(10):
    g.hold('up', 10)
    if g.m[DISABLED_OBJECTS]:
        break
check(g.m[DISABLED_OBJECTS] and g.link()[0] > 0x60, 'quelques pas : Marine sort de la tunique')
g.w(20)
check(interactions(MARINE, 0x0b), 'la mouette vole devant Link')
seen = watch(lambda: interactions(CREUSE, CAGE), 900, shoots={0x5cdb: ('p01_marine', 'Marine va voir là-haut')})
check(seen == [0x5cdb] and interactions(CREUSE, CAGE), 'une cage lui tombe dessus (%s)' % [hex(t) for t in seen])
seen = watch(lambda: g.tile(0x47) == 0xf4, 1500, shoots={0x5c35: ('p02_cage', 'Marine en cage appelle Link')})
check(seen == [0x5c35], '« Lâchez-moi ! » (%s)' % [hex(t) for t in seen])
check([g.tile(p) for p in (0x36, 0x37, 0x38, 0x46, 0x47, 0x48)] == [0xf5, 0xf5, 0xf5, 0xf6, 0xf4, 0xf7]
      and g.link()[0] == 0x48, "Link court vers elle, le sol s'écroule sous lui")
g.w(20)
shoot('p02b_trou', 'Le sol s\'écroule')
check(g.wait_until(lambda: g.where() == (5, 0xa0), 600), 'il tombe : le cachot (5:a0)')
check(g.global_flag(FLAG_PRISON) and g.global_flag(FLAG_ASSOMME), 'Link prisonnier (les drapeaux)')
check(items() == [], 'plus rien : ses objets confisqués (%s)' % items())
check(sorted(g.m[BACKUP + i] for i in range(18) if g.m[BACKUP + i]) == sorted(before),
      'ses objets gardés dans la sauvegarde (%d)' % len(before))
check(g.wait_text(400) and g.text == 0x5c36, "le réveil : « Aïe... Quelle chute! »")
g.w(20)
shoot('p03_cachot', 'Le réveil au cachot, sans rien')
g.text_through()
check(at(2, 2), 'dans la cellule')
check(bytes(g.m[RESPAWN + i] for i in range(2)) == b'\x05\xa0', 'le point de retour : le cachot')

# La cellule : la statue du mur (2,4) se pousse, deux fois
def out_of_cell():
    g.wait_no_text()
    g.w(30)
    g.stand(2, 3)
    g.hold('right', 120)
    g.w(20)
    ok = g.tile(0x24) == 0xa0 and g.tile(0x25) == 0xa0 and g.link()[1] >= 0x50
    g.route((2, 5), (5, 5), (5, 13))
    return ok


check(out_of_cell(), 'la statue de la cellule poussée : dehors')
check(g.go('right', (5, 0xa1)), 'B1 : le couloir (5:a1)')

# Un garde voit Link : retour au cachot
g.w(30)
guards = g.enemies(AMBI_GUARD)
check(len(guards) == 1, 'un garde dans le couloir (%d)' % len(guards))
check(all(g.m[b + 0x1b] & 7 == 6 for b in guards), 'en fantôme (la palette 6)')
shoot('p04_garde', 'B1 : un garde')
g.stand(5, 9)
check(caught_by_guard(), 'vu par le garde : « Hé! Le prisonnier! AU CACHOT! », le cachot')
g.text_through()
check(g.m[CHECKPOINT] == 0, 'pris au sous-sol : pas de passage (%d)' % g.m[CHECKPOINT])
g.w(60)
out_of_cell()                  # (la salle est revenue : la statue aussi)
check(g.go('right', (5, 0xa1)), 'de nouveau le couloir')
check(chest(2, 11, 'B1 : le bouclier', 'p05_bouclier'), 'le coffre du bouclier')
check(owns(ITEM_SHIELD) and len(items()) == 1, 'le bouclier rendu, seul (%s)' % items())
check(g.tile(0x8b) == 0x45, "l'escalier")
check(stairs(8, 11, (5, 0xc0)), "l'escalier : 1F, l'entrée (5:c0)")

# --- 1F
g.w(30)
check(g.tile(0x97) == 0x1d, "la herse sous l'arche")
check(g.tile(0x47) == 0xf4, "le trou de l'entrée est resté")
g.stand(2, 7)
g.hold('down', 40)
check(g.wait_until(lambda: g.where() == (5, 0xa1), 300), "y tomber : l'étage du dessous (5:a1)")
g.settled()
no_guards()
g.w(60)
no_guards()
check(at(4, 7, 12), 'sous le trou')
check(stairs(8, 11, (5, 0xc0)), "l'escalier, de nouveau : 1F (5:c0)")
g.w(30)
check(chest(1, 12, '1F : les graines', 'p06_graines'), 'le coffre des graines')
check(owns(TREASURE_SHOOTER), 'le Lance-Graines rendu')
g.route((5, 12), (5, 7), (5, 1))
check(g.go('left', (5, 0xc1)), '1F : la Lune qui tombe (5:c1)')
g.text_through()
g.route((5, 12), (4, 12), (4, 7), (5, 7))
g.m[INV_B] = TREASURE_SHOOTER
# Deux graines de feu seulement : il en faut quatre, et rien ici n'en donne ; la sacoche se remplit
EMBER_SEEDS = 0xc6b9
g.m[EMBER_SEEDS] = 0x02
for facing in ('up', 'right', 'down', 'left'):
    g.face(facing)
    g.press('b', 4)
    g.w(14)
g.w(40)
for _ in range(12):
    g.text_through()
    g.w(20)
check(g.tile(0x87) == 0x45, "les quatre feux : le Sablier, l'escalier")
check(g.has(0x14) and owns(0x14), "le Sablier dans la poche (%s)" % items())
check(g.m[EMBER_SEEDS] >= 0x10, 'à court de graines : la sacoche remplie (%02x)' % g.m[EMBER_SEEDS])
check(stairs(8, 7, (5, 0xc2)), "l'escalier : 2F (5:c2)")

# --- 2F : pris, le passage du cachot ramène ici
g.w(30)
check(len(g.enemies(AMBI_GUARD)) == 2, 'deux gardes au 2F')
g.stand(5, 7)
check(caught_by_guard(), 'vu au 2F : le cachot')
g.text_through()
check(g.m[CHECKPOINT] == 2, "l'étage retenu : 2F (%d)" % g.m[CHECKPOINT])
g.w(60)
check(interactions(PORTAL, 0x02) and g.tile(0x11) == g.tile(0x21), 'le téléporteur au fond de la cellule, posé sur le sol')
shoot('p07_passage', 'Le passage de la cellule')
g.stand(1, 1)
g.w(20)
shoot('p07b_teleporte', 'Il tourne dans le téléporteur')
g.wait_until(lambda: g.where() == (5, 0xc2), 400)
g.settled()
g.w(30)
check(g.where() == (5, 0xc2) and at(8, 7), "le téléporteur : l'arrivée du 2F")
check(chest(1, 7, '2F : le Boomerang, les bombes, la Cape', 'p08_boomerang'), 'le coffre du Boomerang')
check(owns(ITEM_BOOMERANG) and owns(TREASURE_FEATHER), 'le Boomerang et la Cape rendus')
# Le pouvoir de Marine (Select avec une bombe) : elle est en cage
g.stand(5, 7)
g.m[INV_B] = ITEM_BOMB
g.tap('b', 26)
check(g.global_flag(0x58) and g.m[GRAB_STATE] & 7 == 3, 'Link tient une bombe')
g.press('select', 12, 2)
check(not interactions(MARINE, 0x06) and g.m[GRAB_STATE] & 7 == 3, "Select : personne ne vient l'emporter")
g.w(90)
if g.m[MENU_TYPE]:              # (l'appui court a ouvert la carte)
    g.press('select', 90, 2)
g.press('b', 200)
full_life()
g.route((5, 7), (5, 13))
save('c2')
check(g.go('right', (5, 0xc3)), '2F : la lave, le cristal (5:c3)')
g.stand(2, 4)
for _ in range(3):              # (la chauve-souris peut prendre la graine au vol)
    if g.tile(0x5e) == 0x79:
        use(TREASURE_SHOOTER, 'right', 60)
check(g.tile(0x5e) != 0x79, "le cristal frappé : le volet de l'est ouvert")
g.route((5, 4), (5, 6))
jump(5, 6, 'right', double=True, back=6)
check(g.link()[1] > 9 * 16, 'la lave sautée (la Cape)')
g.route((5, 13))
check(g.go('right', (5, 0xa2)), '2F : le coffre du bout (5:a2)')
check(chest(2, 11, '2F : la Canne, le Grappin...', 'p09_canne'), 'le coffre de la Canne')
check(owns(TREASURE_CANE) and owns(TREASURE_SWITCH_HOOK), 'la Canne et le Grappin rendus')
check(stairs(8, 11, (5, 0xc5)), "l'escalier : 3F (5:c5)")

# --- 3F
save('c5')
no_guards()
g.route((5, 7), (5, 1))
check(g.go('left', (5, 0xc6)), "3F : le bouton de l'îlot (5:c6)")
g.route((9, 13), (9, 2), (5, 2))
use(TREASURE_SWITCH_HOOK, 'right', 120)
check(at(5, 6), "le Grappin-Écho : sur l'îlot")
use(TREASURE_CANE, 'right', 40)
check(g.tile(0x50) != 0x7b, "un bloc de la Canne sur le bouton : le volet de l'ouest")
use(TREASURE_SWITCH_HOOK, 'left', 120)
g.route((5, 1))
check(g.go('left', (5, 0xa5)), '3F : le coffre du bout (5:a5)')
check(chest(2, 3, '3F : la Clochette, le reste', 'p10_reste'), 'le coffre du reste')
check(owns(TREASURE_FLUTE), "la Clochette d'Aube rendue")
check(not owns(ITEM_SWORD), "pas encore l'épée")
check(stairs(8, 3, (5, 0xc8), side='right'), "l'escalier : 4F (5:c8)")

# --- 4F, l'étage dans le noir (en détail : tools/test_noir.py)
g.wait_text(120)
g.text_through()
noir.labyrinth(g, check, shoot)
noir.to_door(g, check)
check(g.go('right', (5, 0xc9)), '4F : le gouffre dans le noir (5:c9)')
g.wait_text(120)
g.text_through()
noir.chasm(g, check, jump)
check(g.go('right', (5, 0xca)), "4F : l'épée (5:ca)")
noir.to_sword(g)
g.route((5, 11), (6, 11))
check(chest(5, 12, "4F : l'épée", 'p11_epee', y_first=True), "le coffre de l'épée")
check(g.wait_text(400), 'la lumière revient')
g.text_through()
check(owns(ITEM_SWORD) and all(not g.m[BACKUP + i] for i in range(18)), 'tout est rendu (%s)' % items())
g.route((6, 11), (7, 11), (9, 11), (9, 7))
g.hold('up', 30)
g.settled()
g.w(40)
check(g.where() == (5, 0xcb), "l'escalier : 5F (5:cb)")

# --- 5F : Dark Link, Marine en cage
save('cb')
g.route((5, 7), (5, 1))
check(g.go('left', (5, 0xc4)), '5F : Dark Link, Marine en cage (5:c4)')
check(g.wait_text(300), 'Marine : « Link! Je suis là, dans la cage! »')
g.w(20)
shoot('p12_cage', 'Marine en cage encourage Link')
# (« Bulle t'en a parlé ! », ou ce qu'il faut faire si Link n'a pas appris le contre parfait)
check(g.text == (0x5c3e if g.global_flag(0x61) else 0x5c41), 'elle est là, en cage (TX_%04x)' % g.text)
g.text_through()
spoken = [(room, text) for room, text in g.said if text in MARINE_TEXTS and room != 0xc4]
check(len(MARINE_TEXTS) > 100 and not spoken, 'prisonnière, Marine n\'a rien dit avant (%s)' % ', '.join('5:%02x TX_%04x' % t for t in spoken))
wrong = {'5:%02x' % r: ['%02x' % i for i in g.heard.get((5, r), ())] for n, rooms in FLOOR_MUSIC.items() for r in rooms
         if g.heard.get((5, r)) != {n}}
check(not wrong, 'une musique par étage, dans toutes ses salles %s' % (wrong or ''))
check(g.m[MUSIC] == 0x2c, 'la musique du duel ($2c ; %02x)' % g.m[MUSIC])
check(len(g.enemies(LINK_MIMIC)) == 1, 'Dark Link')
check(interactions(CREUSE, CAGE) and g.m[0xce27] == 0x0f, 'la cage, solide')
check(nightmare(0xc4), 'Dark Link vaincu')
seen = watch(lambda: g.text == 0x5cdc and not g.m[TEXT_ACTIVE], 1500,
             shoots={0x5c3f: ('p13_libre', 'La cage remonte'), 0x5cdc: ('p13b_merci', 'Elle le remercie')})
check(seen[-2:] == [0x5c3f, 0x5cdc], "« Tu l'as eu! », puis « Merci d'être venu me libérer! » (%s)" % [hex(t) for t in seen])
check(not interactions(CREUSE, CAGE) and not g.m[0xce27], 'la cage est remontée, la place est libre')
check(not g.global_flag(FLAG_PRISON), 'Link libre')
check(bytes(g.m[RESPAWN + i] for i in range(2)) == b'\x05\xc0', "le point de retour : l'entrée")
essence = g.wait_until(lambda: any(g.m[(d << 8) + 0x41] == 0x7f for d in range(0xd2, 0xe0) if g.m[(d << 8) + 0x40]), 300)
check(essence, 'la 8e essence apparaît')
g.w(60)
shoot('p14_essence', 'La 8e essence')
g.route((7, 10), (9, 10), (9, 7))       # (sous l'essence, par en dessous : elle tombe vers Link ; pas par l'escalier du milieu)
g.hold('up', 40)
for _ in range(30):
    g.text_through()
    g.w(30)
    if g.where() != (5, 0xc4) or (g.m[0xc6bf] & 0x80 and not g.m[DISABLED_OBJECTS] and not g.m[TEXT_ACTIVE]):
        break
check(g.where() == (5, 0xc4), "l'essence prise : Link reste dans la tour")
check(g.m[0xc6bf] & 0x80, 'la 8e essence (bit 7)')
shoot('p14b_essence_prise', 'Le huitième couplet')
check(g.tile(0x57) == 0x45, "l'escalier")
check(stairs(5, 7, (5, 0xcc)), "l'escalier : 6F, l'Insomnis (5:cc)")

# --- 6F : l'Insomnis, la porte de Ganon
save('cc')
g.w(200)
check(g.tile(0x50) == 0xb3, "la porte de l'ouest murée")
g.m[RHYTHM_STAGE] = 3
g.w(60)
check(g.tile(0x50) == 0xa0, "l'Insomnis battu : la porte de l'ouest")
for _ in range(6):
    g.text_through()
    g.w(20)
full_life()
g.route((5, 7), (5, 1))
check(g.go('left', (5, 0xc7)), '6F : Ganon (5:c7)')
for _ in range(40):
    g.text_through()
    g.w(20)
    if any(g.m[b + 1] == 0x04 and g.m[b + 4] >= 0x08 for b in g.enemies()):
        break
check(ganon(), 'Ganon est là')
check(g.m[MUSIC] == 0x2e, 'sa musique, le thème du jeu ($2e ; %02x)' % g.m[MUSIC])
full_life()
life = bump()
g.w(2)
check(life == g.m[MAX_HEALTH] and g.m[HEALTH] == 2, 'un coup de Ganon : un demi-cœur (%d -> %d quarts sur %d)' % (life, g.m[HEALTH], g.m[MAX_HEALTH]))
seen = watch(lambda: g.text == 0x5ae5 and not g.m[TEXT_ACTIVE], 1500,
             shoots={0x5cf1: ('p15_vite', 'Marine : il faut partir'), 0x5ae5: ('p15b_mur', 'Marine casse le 4e mur')})
check(seen == [0x5cf1, 0x5ae5], 'Marine crie, puis « Sauvegarder et Quitter » (%s)' % [hex(t) for t in seen])
check(g.m[GROUP5_FLAGS + 0xc7] & 0x20, 'la tour retient l\'essai (bit 5 de 5:c7)')
g.w(2)
check(0x70 <= g.m[LINK_INVINCIBILITY] < 0x80, 'le texte lu : deux secondes de répit, Link clignote (%d)' % g.m[LINK_INVINCIBILITY])
# Sauvegarder et Quitter, recharger ; puis revenir devant Ganon, à cet instant
moment = io.BytesIO()
g.pb.save_state(moment)
quit_game(g, 2)
g.w(900)
g.press('start', 150)
g.press('start', 60)
g.press('a', 60)
g.press('a', 10)
seen = watch(lambda: g.text == 0x5cdd and not g.m[TEXT_ACTIVE], 1500, shoots={0x5cdd: ('p15f_equipe', 'Quitté, rechargé : une super équipe')})
check(g.where() == (5, 0xc0) and 0x5cdd in seen and 0x5cf2 not in seen, "quitté, rechargé : l'entrée, « C'est bien, tu m'écoutes! » (%s)" % [hex(t) for t in seen])
check(not g.m[DISABLED_OBJECTS] and not g.m[MENU_DISABLED], 'Link a la main')
moment.seek(0)
g.pb.load_state(moment)
left, frames = g.m[HEALTH], 0
while g.m[HEALTH] == left and frames < 100:      # (collé à Ganon)
    g.m[0xd00b], g.m[0xd00d] = g.m[ganon() + 0x0b], g.m[ganon() + 0x0d]
    g.w(1)
    frames += 1
    if frames == 10:
        shoot('p15c_repit', 'Le répit : Link clignote')
check(frames == 100, 'contre Ganon, plus un cœur de perdu pendant ce temps (%d images)' % frames)
bump()
g.w(2)
check(g.m[HEALTH] == 0, 'le deuxième coup achève Link (%d)' % g.m[HEALTH])
g.w(500)
shoot('p15d_mort', 'Fin de partie')
g.press('a', 10)                # « Continuer »
seen = watch(lambda: g.text == 0x5cf2 and not g.m[TEXT_ACTIVE], 1200, shoots={0x5cf2: ('p15e_respire', 'Marine soulagée')})
check(g.where() == (5, 0xc0) and 0x5cf2 in seen, "Continuer : l'entrée, « Tu respires! » (%s)" % [hex(t) for t in seen])
g.w(30)
g.text_through()

# L'escalier du milieu : le cachot, pour refaire les étages
check(g.tile(0x57) == 0x45, "l'entrée : l'escalier du cachot")
check(g.tile(0x97) != 0x1d, 'la herse levée')
shoot('p16_escalier', "L'escalier du cachot")
g.route((8, 7), (8, 9), (5, 9))
g.stand(5, 8)
g.hold('left', 30)
g.settled()
g.w(40)
check(g.where() == (5, 0xa0) and not g.m[TEXT_ACTIVE] and not g.m[DISABLED_OBJECTS] and not g.m[MENU_DISABLED], "l'escalier : le cachot (5:a0)")
shoot('p16b_cachot', 'Le cachot, plus tard')
check(not g.enemies(0x54), 'plus de gardes')
check(out_of_cell(), 'la statue se pousse encore : dehors')
check(g.go('right', (5, 0xa1)), 'B1 : le couloir')
check(stairs(8, 11, (5, 0xc0)), "l'escalier du sous-sol : 1F")
g.w(60)
g.route((2, 2), (5, 2), (5, 1))         # (le trou et l'escalier au milieu)
check(not g.m[TEXT_ACTIVE] and g.go('left', (5, 0xc1)), 'puis les étages')
g.w(60)
check(not g.m[TEXT_ACTIVE], "1F : Marine ne redit pas l'indice d'une salle finie")
g.text_through()
g.route((5, 12), (4, 12), (4, 7), (5, 7))
check(g.tile(0x87) == 0x45 and stairs(8, 7, (5, 0xc2)), "1F : l'escalier est toujours là : 2F")

# --- Avec la Master Sword : Marine l'emporte au 6F, la question, la boue
g.m[SWORD_LEVEL] = 3
g.warp(5, 0xc0, 0x97)
seen = watch(lambda: g.where() == (5, 0xcc), 1500, shoots={0x5ce8: ('p17_envol', 'Accroche-toi à moi !')})
check(g.where() == (5, 0xcc) and 0x5ce8 in seen and 0x5ce9 not in seen, "Marine l'emporte au 6F, d'office (%s)" % [hex(t) for t in seen])
check(g.tile(0x50) == 0xa0, "la porte de Ganon reste ouverte")
seen = watch(lambda: g.text == 0x5cee and not g.m[TEXT_ACTIVE], 1500, answers={0x5cea: 3},
             shoots={0x5cea: ('p17b_question', 'Que faisait Ganon ?')})
check(seen == [0x5cea, 0x5cee] and g.global_flag(FLAG_PORC), 'elle demande ce que faisait Ganon : « Bain de boue » (%s)' % [hex(t) for t in seen])
g.w(20)
check(not g.m[MENU_DISABLED], "Link a de nouveau le menu (sans lui, rien ne le blesse et Ganon ne meurt pas)")

# Les fois d'après, elle demande : Non, il reste en bas ; Oui, ils montent, sans reposer la question sur Ganon
g.warp(5, 0xc0, 0x97)
seen = watch(lambda: g.text == 0x5ce9 and not g.m[TEXT_ACTIVE] and not g.m[MENU_DISABLED], 1500, answers={0x5ce9: 1}, shoots={0x5ce9: ('p17e_monter', 'On monte ?')})
g.w(60)
check(seen == [0x208, 0x5ce9] and g.where() == (5, 0xc0), 'on monte ? Non : il reste en bas (%s)' % [hex(t) for t in seen])
check(not g.m[DISABLED_OBJECTS] and not g.m[MENU_DISABLED] and g.tile(0x57) == 0x45, "Link a la main, le menu, et l'escalier")
g.warp(5, 0xc0, 0x97)
seen = watch(lambda: g.where() == (5, 0xcc), 1500, answers={0x5ce9: 0})
g.settled()
g.w(120)
check(seen == [0x208, 0x5ce9] and g.where() == (5, 0xcc), 'Oui : le 6F (%s)' % [hex(t) for t in seen])
check(not g.m[TEXT_ACTIVE] and not g.m[DISABLED_OBJECTS] and not g.m[MENU_DISABLED], 'Link a la main et le menu, sans autre question')
full_life()
check(g.go('left', (5, 0xc7)), '6F : Ganon, avec la Master Sword')
seen = watch(lambda: ganon() and g.m[ganon() + 4] == 6, 1500)
g.w(30)
check(g.m[ganon() + 0x1c] & 7 == 6, 'Ganon est couvert de boue (sa palette %d)' % (g.m[ganon() + 0x1c] & 7))
shoot('p17c_boue', 'Ganon couvert de boue')
seen = watch(lambda: ganon() and g.m[ganon() + 4] >= 8, 3000, shoots={0x5ced: ('p17d_go', 'ALLEZ, GO !')})
check(seen == [0x5cec, 0x2f0d, 0x5ced], '« Comment tu savais?! », Ganon, « ALLEZ, GO! » (%s)' % [hex(t) for t in seen])
check(g.m[ganon() + 0x1c] & 7 == 1 and not g.global_flag(FLAG_BOUE), "il s'est secoué : plus de boue")
check(g.m[MUSIC] == 0x2e, 'la musique du combat ($2e ; %02x)' % g.m[MUSIC])

# Le Sablier : le conseil de Marine, une fois ; Ganon figé, les coups portent
full_life()
life = bump()
g.w(4)
check(g.m[TEXT_ACTIVE] and g.text == 0x5cf0 and g.m[HEALTH] > 2, 'un coup reçu : Marine parle du temps (TX_%04x ; %d -> %d)' % (g.text, life, g.m[HEALTH]))
watch(lambda: not g.m[TEXT_ACTIVE], 900, shoots={0x5cf0: ('p18_temps', 'Le temps est avec toi')})
full_life()
bump()
g.w(4)
check(not g.m[TEXT_ACTIVE] and g.global_flag(FLAG_TEMPS), 'une seule fois')
full_life()
g.m[INV_A], g.m[INV_B] = ITEM_SWORD, TREASURE_SABLIER
check(g.wait_until(lambda: g.m[ganon() + 0x1a] & 0x80 and g.m[ganon() + 0x24] == 0x84 and not g.m[LINK_INVINCIBILITY], 3000), 'Ganon se montre')
life, spot = g.m[ganon() + 0x29], (g.m[ganon() + 0x0b], g.m[ganon() + 0x0d])
g.press('b', 20)
check(g.m[DISABLED_OBJECTS] & 0x0c == 0x0c, 'le Sablier : le temps est arrêté')
full_life()
g.m[0xd00b], g.m[0xd00d] = spot[0] + 20, spot[1]
g.face('up')
for _ in range(4):
    g.press('a', 30)
shoot('p18b_sablier', 'Le Sablier : Ganon figé')
check((g.m[ganon() + 0x0b], g.m[ganon() + 0x0d]) == spot and g.m[HEALTH] == g.m[MAX_HEALTH], 'Ganon est figé, il ne blesse pas Link')
g.wait_until(lambda: not g.m[DISABLED_OBJECTS] & 0x0c, 400)
g.w(4)
check(g.m[ganon() + 0x29] <= life - 10, 'les coups portent (%d -> %d)' % (life, g.m[ganon() + 0x29]))
check(nightmare(0xc7), "Ganon vaincu")
shoot('p19_fin', 'Ganon vaincu : la fin')

sheet(shots, os.path.join(OUT, 'planche.png'))
print()
print('Tout est bon.' if not errors else '%d problème(s) : %s' % (len(errors), '; '.join(errors)))
sys.exit(1 if errors else 0)
