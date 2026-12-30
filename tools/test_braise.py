"""Test de l'île 4, Mont-Braise, par le menu de test caché (tools/debug_menu.py).

- arrivée au ponton (Marine parle), le Bateau-Rondin : aller à la Lagune et revenir ;
- la plage, les lacets, l'atelier : Pinceau ne peint que le volcan, ses couleurs ont séché ;
- dans le Songe, sans les couleurs : pas de tableau ;
- le jaune : le cristal de soufre de la source chaude (1:1b), à la nage ;
- l'orange : le Boomerang dans le foyer de la forge de Brasia (1:2a) ;
- le rouge : la lave du belvédère (1:2c) brûle Link, qui revient sur ses pas ; par le Songe (la lave y dort)
  jusqu'à l'îlot, la Lanterne, la pierre de lave ; retour par le Songe ; la Lanterne ne pose pas Link dans la lave ;
- Pinceau a ses trois couleurs ; dans le Songe, il peint la mer et donne le tableau ;
- le village goron : Brasia voit le tableau, a une idée, donne le Bracelet de force, puis son vinaigre : l'épée au niveau 2 ;
- les rochers du nord du village se soulèvent : les lacets jusqu'au cratère, la porte de la Forge ;
- la mine abandonnée (à pied depuis les lacets ; Roulo, le casse-pierres : test_briques.py), le marché des copies, les Cuivres, le belvédère, la source ;
- la musique : Les Corons sur toute l'île et dans la mine, celle de Mont-Braise dans son Songe.

Usage : python tools/test_braise.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import HEALTH, INV_A, INV_B, TREASURES, Game, sheet

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
TREASURE_HARP, TREASURE_BRACELET, TREASURE_TRADEITEM, TREASURE_BOOMERANG = 0x11, 0x16, 0x41, 0x06
TREASURE_SWORD, TREASURE_VINEGAR = 0x05, 0x10
TRADE_ITEM = 0xc6c0          # wTradeItem
SWORD_LEVEL = 0xc6b2         # wSwordLevel
YELLOW, ORANGE, RED = 0x02, 0x04, 0x80     # les couleurs de Pinceau : drapeaux de 1:19
MUSIC, CORONS, SONGE = 0xcc35, 0x27, 0x26  # wActiveMusic
LAVA, COLD_LAVA = 0xe4, 0x9f               # la brique de la lave, et celle du Songe
errors, shots = [], []


def check(ok, what, g=None):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        if g:
            print('     ', g.describe())
            g.shot(os.path.join(OUT, 'rate_%02d.png' % len(errors)))


def shoot(g, name, label=None):
    path = os.path.join(OUT, name + '.png')
    g.shot(path)
    shots.append((path, label or name))


def obtained(g, t):
    return bool(g.m[TREASURES + t // 8] & (1 << (t % 8)))


def talk(g, row, col, facing='up'):
    g.stand(row, col)
    g.hold(facing, 8)     # un vrai appui : à l'arrivée dans le Songe, un appui bref ne le tourne pas
    g.press('a', 20)
    ok = g.wait_text(60)
    g.w(30)
    return ok


def colors(g):
    return g.room_flags(1, 0x19)


def lantern(g, group):
    """La Lanterne (sur B) : passer dans l'autre monde (même salle, même case)."""
    room = g.where()[1]
    g.press('b', 10)
    g.wait_until(lambda: g.where() == (group, room), 300)
    g.settled()
    g.w(160)   # l'arrivée : le rayon de lumière (Link ne bouge pas avant)
    return g.where() == (group, room) and g.m[MUSIC] == (CORONS if group else SONGE)


def burn(g, direction):
    """Marcher dans la lave : Link y tombe, perd de la vie et reparaît sur du sol, libre de bouger."""
    room, life = g.where(), g.m[HEALTH]
    g.hold(direction, 40)
    if not g.wait_until(lambda: g.m[HEALTH] < life, 200):
        return False
    g.w(60)
    y, x = g.link()
    tile = g.tile((y & 0xf0) | x >> 4)
    g.hold('left' if x >= 0x50 else 'right', 6)
    return g.where() == room and tile != LAVA and g.link()[1] != x


def door(g, direction, room):
    """Passer par le passage d'un côté (nord / sud colonnes 4-5, est / ouest lignes 3-4)."""
    row, col = {'up': (1, 4), 'down': (6, 4), 'left': (4, 1), 'right': (4, 8)}[direction]
    # vers l'est ou l'ouest : d'abord sur la ligne du passage (des rochers dans les coins)
    g.stand(row, col, y_first=direction in ('left', 'right'))
    return g.go(direction, room)


g = Game()
g.level(4, 'Plage')
g.m[INV_A], g.m[INV_B] = 0x00, TREASURE_HARP
check(g.where() == (1, 0x38), 'le ponton de Mont-Braise (1:38)', g)
check(g.wait_text(200), 'Marine parle en arrivant', g)
g.w(60)
shoot(g, 'b01_arrivee', 'Arrivée au ponton')
g.text_through()

# Le Bateau-Rondin (y $68, x $58) : Link au bout des planches (ligne 6, colonne 4), vers l'est
g.stand(6, 4)
g.face('right')
g.press('a', 20)
g.travel_menu(3)
g.w(30)
g.settled()
g.w(60)
check(g.where() == (1, 0x24), 'le Bateau-Rondin mène à la Lagune', g)
g.text_through()     # Marine, la première fois à la Lagune
g.goto(0x38, 0x30)
g.face('left')
g.press('a', 20)
g.travel_menu(4)
g.w(30)
g.settled()
g.w(60)
check(g.where() == (1, 0x38), 'et ramène à Mont-Braise', g)

# La plage, les lacets de l'ouest, l'atelier
check(door(g, 'right', (1, 0x39)), 'la plage noire (1:39)', g)
check(door(g, 'up', (1, 0x29)), "les lacets de l'ouest (1:29)", g)
check(door(g, 'up', (1, 0x19)), "l'atelier des peintres (1:19)", g)
check(talk(g, 4, 5), 'Pinceau : ses couleurs ont séché', g)
shoot(g, 'b02_pinceau', 'Pinceau')
g.text_through()

# La Lanterne : dans le Songe, Pinceau voit la mer, mais sa palette est vide
check(lantern(g, 0), 'la Lanterne : le Songe (0:19)', g)
check(talk(g, 4, 5), 'Pinceau voit la mer', g)
g.text_through()
g.w(60)
g.text_through()
check(not obtained(g, TREASURE_TRADEITEM), 'sans les couleurs, pas de tableau', g)
check(lantern(g, 1), 'retour au Réel', g)

# Le jaune : le cristal de soufre, au milieu de la source chaude (à la nage)
g.warp(1, 0x1b, 0x24)
check(g.where() == (1, 0x1b), 'la source chaude (1:1b)', g)
shoot(g, 'b03_source', 'La source chaude : le soufre')
g.stand(2, 5)
for _ in range(16):     # à la nage, Link avance lentement
    if colors(g) & YELLOW:
        break
    g.hold('down', 10)
g.w(30)
check(colors(g) & YELLOW, 'le cristal de soufre : le jaune', g)
g.text_through()

# L'orange : le Boomerang dans le foyer de la forge de Brasia (ligne 3, colonne 1)
g.warp(1, 0x2a, 0x45)
g.m[INV_A] = TREASURE_BOOMERANG
g.stand(5, 1)
g.face('up')
g.press('a', 30)
g.w(60)
check(colors(g) & ORANGE, "le Boomerang rapporte une braise : l'orange", g)
shoot(g, 'b04_forge', 'La forge de Brasia')
g.text_through()
g.w(60)
g.m[INV_A] = 0x00

# Le rouge : la coulée du belvédère ; la lave brûle
g.warp(1, 0x2c, 0x33)
check(g.where() == (1, 0x2c), 'le belvédère (1:2c)', g)
g.stand(3, 3)
shoot(g, 'b05_lave', 'La coulée de lave')
g.pb.button_press('right')
g.w(16)
shoot(g, 'b05_lave_brule', 'Link y tombe')
g.pb.button_release('right')
g.w(150)
g.stand(3, 3)
check(burn(g, 'right'), 'la lave du Réel brûle : Link revient sur ses pas', g)
g.stand(3, 3)
check(lantern(g, 0), 'le Songe du belvédère (0:2c)', g)
g.stand(3, 4)
check(g.tile(0x34) == COLD_LAVA, 'la lave froide du Songe', g)
lantern(g, 1)
g.w(200)
check(g.where() == (0, 0x2c), 'la Lanterne ne pose pas Link dans la lave : il reste dans le Songe', g)
g.stand(3, 5)
check(g.link()[1] >= 0x50, "dans le Songe, la lave dort : on marche jusqu'à l'îlot", g)
shoot(g, 'b06_songe_lave', 'La lave froide du Songe')
check(lantern(g, 1), "la Lanterne : l'îlot, dans le Réel", g)
g.face('right')
g.press('a', 30)
g.w(30)
check(colors(g) & RED, 'la pierre de lave : le rouge', g)
g.text_through()
check(lantern(g, 0), 'retour par le Songe', g)
g.stand(3, 3)
check(lantern(g, 1), 'et le Réel', g)
# Tomber depuis l'îlot : on n'y reste pas coincé
g.stand(3, 3)
lantern(g, 0)
g.stand(3, 5)
lantern(g, 1)
check(burn(g, 'left'), "la lave, depuis l'îlot : Link reparaît sur du sol", g)
print('      Link reparaît en y %02x x %02x' % g.link())
g.warp(1, 0x2c, 0x33)

# Pinceau a ses trois couleurs ; dans le Songe, il peint la mer
g.warp(1, 0x19, 0x75)
check(talk(g, 4, 5), 'Pinceau a les trois couleurs', g)
g.text_through()
check(lantern(g, 0), "le Songe de l'atelier", g)
check(talk(g, 4, 5), 'Pinceau peint la mer au soleil couchant', g)
shoot(g, 'b07_songe', 'Pinceau dans le Songe')
g.text_through()
g.w(60)
g.text_through()
check(obtained(g, TREASURE_TRADEITEM) and g.m[TRADE_ITEM] == 2, "le tableau de la mer (objet d'échange 2)", g)
shoot(g, 'b08_tableau', 'Le tableau de la mer')
check(lantern(g, 1), 'retour au Réel', g)

# Le village goron : Brasia
check(door(g, 'down', (1, 0x29)), 'retour aux lacets', g)
check(door(g, 'right', (1, 0x2a)), 'le village goron (1:2a)', g)
shoot(g, 'b09_village', 'Le village goron')
check(talk(g, 4, 2), 'Brasia voit le tableau', g)
shoot(g, 'b10_brasia', 'Brasia a une idée')
g.text_through()
g.w(60)
g.text_through()
check(obtained(g, TREASURE_BRACELET), 'le Bracelet de force', g)

# Son vinaigre, contre la rouille de l'épée (le reste : test_vinaigre.py)
def swap(g, button, item):
    """L'objet sur le bouton ; ce qui y était prend sa place (seul, ce test a écrit par-dessus l'épée)."""
    slot = next((i for i in range(INV_B, INV_B + 18) if g.m[i] == item), None)
    old = g.m[button]
    if slot != button:
        g.m[button] = item
        if slot:
            g.m[slot] = old
    return old


check(talk(g, 4, 2) and g.text == 0x5cc8, "Brasia voit l'épée rouillée", g)
g.text_through()
g.w(60)
g.text_through()
check(obtained(g, TREASURE_VINEGAR), 'le vinaigre', g)
buttons = swap(g, INV_A, TREASURE_SWORD), swap(g, INV_B, TREASURE_VINEGAR)
g.stand(5, 4)
g.press('b', 20)
check(g.wait_until(lambda: g.m[SWORD_LEVEL] == 2, 400), "l'épée passe au niveau 2", g)
g.wait_text(200)
shoot(g, 'b10_epee', 'Le vinaigre a dérouillé l\'épée')
g.text_through()
g.w(60)
g.text_through()
check(not obtained(g, TREASURE_VINEGAR), 'la bouteille est vide', g)
for key, item in zip((INV_A, INV_B), buttons):
    if item not in (TREASURE_SWORD, TREASURE_VINEGAR) and item:
        swap(g, key, item)

# Les rochers du nord (ligne 0, colonnes 4-5) : on les soulève et on les jette
g.m[INV_A] = 0x16    # le Bracelet de force sur A
for col in (4, 5):
    g.stand(1, col)
    g.hold('up', 8)
    # le Bracelet : garder le bouton enfoncé face au rocher, et tirer (vers le bas)
    g.pb.button_press('a')
    g.w(10)
    g.hold('down', 16)
    g.pb.button_release('a')
    g.w(40)
    g.press('a', 40)     # on le jette
    g.w(40)
check(g.tile(0x04) != 0xc0 and g.tile(0x05) != 0xc0, 'les rochers sont soulevés', g)
g.m[INV_A] = 0x00
check(door(g, 'up', (1, 0x1a)), 'les lacets du cratère (1:1a)', g)
g.route((5, 4), (5, 2), (3, 2), (3, 7), (1, 7), (1, 4))
check(g.go('up', (1, 0x0a)), 'le cratère (1:0a)', g)
shoot(g, 'b11_cratere', 'Le cratère : la porte de la Forge')
for side in ('left', 'right'):
    g.stand(4, 4 if side == 'left' else 5)
    check(burn(g, side), 'la lave du cratère, ' + {'left': 'à gauche', 'right': 'à droite'}[side], g)
g.stand(4, 4)
check(g.go('up', (4, 0xbb)), 'la chaussée, la porte de la Forge (4:bb)', g)

# La mine abandonnée (1:28, entrée ligne 1, colonne 3)
g.warp(1, 0x29, 0x41)
check(g.go('left', (1, 0x28)), "l'écran de la mine, à pied (1:28)", g)
g.route((4, 8), (4, 6), (2, 6), (2, 3))
shoot(g, 'b13_mine', "L'entrée de la mine")
check(g.go('up', (5, 0xb2)), 'la mine abandonnée (5:b2)', g)
g.w(60)
g.stand(6, 7)
g.hold('up', 12)
g.press('a', 60)
check(g.text == 0x5c9a, 'Roulo, au milieu de la mine (le casse-pierres : test_briques.py)', g)

# Le marché des copies, les Cuivres
g.warp(1, 0x3a, 0x34)
g.w(60)              # (Link ne bouge pas tout de suite en arrivant)
check(talk(g, 3, 4), 'le marchand de copies', g)
shoot(g, 'b12_marchand', 'Le marchand de copies')
g.text_through()
g.warp(1, 0x2a, 0x57)
check(talk(g, 4, 7), 'les Cuivres', g)
g.text_through()

# La musique, écran par écran
for group, music, what in ((1, CORONS, "Les Corons sur toute l'île"), (0, SONGE, 'la musique de Mont-Braise dans son Songe')):
    wrong = []
    for room in (0x0a, 0x19, 0x1a, 0x1b, 0x28, 0x29, 0x2a, 0x2b, 0x2c, 0x38, 0x39, 0x3a, 0x3b):
        if not group:
            g.warp(1, room, 0x44)     # (chaque rêve repart de zéro : au bout de 7 secondes, un noctambule réveille Link)
        g.warp(group, room, 0x44)
        if g.where() != (group, room) or g.m[MUSIC] != music:
            wrong.append('%d:%02x -> %d:%02x, musique %02x' % ((group, room) + g.where() + (g.m[MUSIC],)))
        g.w(40)
        g.text_through()
    check(not wrong, what + (' : ' + ', '.join(wrong) if wrong else ''), g)
g.warp(5, 0xb2, 0x87)
check(g.m[MUSIC] == CORONS, 'Les Corons dans la mine', g)

sheet(shots, os.path.join(OUT, 'planche.png'))
print()
print('Tout est bon.' if not errors else '%d problème(s) : %s' % (len(errors), '; '.join(errors)))
sys.exit(1 if errors else 0)
