"""Test de la Fosse de Bulle (la plongée), en vue de côté comme les salles sous l'eau
de Link's Awakening DX, et de la Master Sword :
- Bulle (3:24) : la planche de surf, puis « On plonge ? » ; tant que le quart de cœur de 3 m est là,
  Marine le signale (TX_5be5) -> la Fosse (5:d0 = 1 m), les cœurs pleins ;
- sous l'eau, les cœurs se vident (le souffle) ; la barre d'état montre la profondeur (« 1m »...) ;
- on remonte par la surface de 1 m ;
- un labyrinthe : deux trous par salle, un seul est le bon (gauche, droite, droite, gauche, gauche, gauche, droite, droite) ;
  par le mauvais, l'eau devient noire, Bulle remonte Link (TX_5cf4) ;
- avec trois couplets (après le Récif), on descend jusqu'à 3 m : les rubis de 2 m, le quart de cœur
  de 3 m (il scintille) ; à 4 m, « l'eau est noire » (TX_5ae7), l'écran devient noir : Bulle
  remonte Link et se moque de lui au club (TX_5be6), après le tuto du contre parfait ; à bout de souffle, Bulle
  tire sur la corde ;
- avec huit couplets, on saute dans le bassin du club
  et on descend jusqu'au fond (8 m) : la Master Sword, puis Bulle remonte Link ; plus de
  coffre ouvert (case marron) là où étaient les objets ;
- au club, sans l'épée : Marine encourage Link (TX_5ce3, puis TX_5ce4 ; s'il cherche l'épée, elle parle de ce que Bulle lui
  a montré, TX_5cf5) ; avec elle : il la brandit (les éclairs, les
  étincelles dorées et blanches), Marine n'en revient pas (TX_5ce5 à TX_5ce7), et les couleurs de la salle reviennent
  exactement comme avant les éclairs ;
- Bulle entière (la Zora d'Ages, 3 sprites de large : il lui manquait le bout de la tête).
Usage : python tools/test_fosse.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import ESSENCES, GLOBAL_FLAGS, HEALTH, INV_A, MAX_HEALTH, TEXT_ACTIVE, Game, sheet

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
SWORD_LEVEL = 0xc6b2
RATE, BUBULLE, EGARE = 0x71, 0x70, 0x7a      # les drapeaux GLOBALFLAG_BALLADE_...
STORY_HEARTS = 9              # les trois du départ et les six réceptacles : sans un seul quart de cœur
DISABLED, MENU_DISABLED = 0xcc8a, Game.symbol('wMenuDisabled')[1]   # wDisabledObjects
DISABLE_TRANSITIONS = 0xcc91  # wDisableScreenTransitions
errors, shots = [], []
g = Game()


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        print('     ', g.describe())
        g.shot(os.path.join(OUT, 'rate_%02d.png' % len(errors)))


def shoot(name, label):
    path = os.path.join(OUT, name + '.png')
    g.shot(path)
    shots.append((path, label))


def swim(direction, n):
    g.pb.button_press(direction)
    g.w(n)
    g.pb.button_release(direction)
    g.w(2)


def swim_to(row, col, limit=80):
    """Nager jusqu'au centre d'une case (en x, puis en y ; à quelques pixels près : Link glisse). Bloqué par un
    mur, de travers après une glissade : on se recentre sur l'autre axe et on recommence."""
    target, room = {'y': row * 16 + 8, 'x': col * 16 + 8}, g.where()
    keys = {'x': ('left', 'right'), 'y': ('up', 'down')}

    def gap(axis):
        y, x = g.link()
        return {'y': y, 'x': x}[axis] - target[axis]
    for _ in range(4):
        stuck = False
        for axis in 'xy':
            still = 0
            for _ in range(limit):
                d = gap(axis)
                if abs(d) <= 3 or g.where() != room:
                    break
                swim(keys[axis][d < 0], 4 if abs(d) > 10 else 1)
                still = still + 1 if gap(axis) == d else 0
                if still >= 6:
                    stuck = True
                    break
        if not stuck or g.where() != room:
            break


def down_to(room, limit=40):
    """Nager vers le bas jusqu'à la salle suivante."""
    for _ in range(limit):
        swim('down', 6)
        if g.where() == (5, room):
            break
    g.w(30)
    return g.where() == (5, room)


# Le chemin de chaque salle (ligne, colonne ; story/salles/fosse.txt) jusqu'au bon trou
ROUTE = {0xd0: [(1, 2), (5, 2), (5, 5), (8, 5), (8, 2), (9, 2)],
         0xd1: [(1, 2), (1, 5), (4, 5), (4, 8), (1, 8), (1, 12), (9, 12)],
         0xd2: [(1, 12), (1, 8), (4, 8), (4, 12), (9, 12)],
         0xd3: [(4, 12), (4, 8), (1, 8), (1, 2), (9, 2)],
         0xd4: [(4, 2), (4, 5), (1, 5), (1, 8), (8, 8), (8, 2), (9, 2)],
         0xd5: [(1, 2), (1, 12), (4, 12), (4, 2), (9, 2)],
         0xd6: [(4, 2), (4, 5), (1, 5), (1, 8), (8, 8), (8, 12), (9, 12)],
         0xd7: [(1, 12), (1, 5), (4, 5), (4, 8), (8, 8), (8, 11)]}


def cross(room):
    for cell in ROUTE[room]:
        swim_to(*cell)
        if g.where() != (5, room):
            return False
    return True


def bulle():
    """Parler à Bulle (3:24) jusqu'à « On plonge ? » ; renvoie l'octet bas du numéro du texte."""
    g.stand(5, 3)
    g.face('up')
    g.press('a', 20)
    index = (g.text & 0xff)
    for _ in range(40):
        g.w(10)
        if g.options_shown():
            break
        if g.m[TEXT_ACTIVE]:
            g.press('a', 4)
    return index if g.options_shown() else None


def breathe():
    """Au club, Link reprend son souffle : un cœur par seconde."""
    return g.wait_until(lambda: g.m[HEALTH] == g.m[MAX_HEALTH], 1500)


def dive(hearts):
    g.m[MAX_HEALTH] = hearts * 4
    g.m[HEALTH] = 4
    g.warp(3, 0x24, 0x53)
    g.w(40)
    g.text_through()
    breathe()
    index = bulle()
    if index is None:
        return None
    g.choose(0, 2)
    g.w(60)
    g.settled()
    g.w(40)
    return index


def surface():
    """Faire défiler les textes jusqu'au retour au club."""
    for _ in range(40):
        g.text_through()
        g.w(30)
        if g.where() == (3, 0x24):
            break
    g.settled()
    g.w(20)
    return g.where() == (3, 0x24)


g.level(3, 'Fin')
g.m[INV_A] = 0x05
for _ in range(10):
    g.text_through()
    g.w(20)
check(bin(g.m[ESSENCES]).count('1') == 3, 'après le Récif : trois couplets')
# (la planche de surf d'abord : la 1re fois, Bulle la donne)
g.warp(3, 0x24, 0x53)
g.w(40)
g.text_through()
g.stand(5, 3)
g.face('up')
g.press('a', 20)
for _ in range(10):
    g.text_through()
    g.w(30)
g.stand(6, 4)
g.w(10)
shoot('f00_club', 'Le club : Bulle (la tête entière) et son bassin')
# (les sprites autour de Bulle, en $48 $38 : la Zora d'Ages en a trois, nos villageois deux)
oam = [(g.pb.memory[0xfe00 + i * 4] - 16, g.pb.memory[0xfe01 + i * 4] - 8) for i in range(40)]
near = [o for o in oam if 0x38 <= o[0] <= 0x50 and 0x28 <= o[1] <= 0x50]
check(len(near) >= 3, 'Bulle : trois sprites, la Zora en entier (%d)' % len(near))

# --- La surface de 1 m ---
check(dive(8) == 0xe5, 'Bulle propose la plongée ; Marine signale le quart de cœur (TX_5be5)')
check(g.where() == (5, 0xd0), 'la Fosse : 1 m (5:d0)')
check(g.m[HEALTH] == 32, 'on part le souffle plein (8 cœurs)')
shoot('f01_1m', 'La Fosse, vue de côté : 1 m')
h0 = g.m[HEALTH]
g.w(120)
check(g.m[HEALTH] < h0, "sous l'eau, les cœurs se vident (%d -> %d quarts)" % (h0, g.m[HEALTH]))
swim_to(1, 7)
for _ in range(20):
    swim('up', 6)
    if g.where() != (5, 0xd0):
        break
check(surface(), 'par la surface de 1 m, on remonte au club')
check(g.m[DISABLE_TRANSITIONS] == 0, "au club, les transitions d'écran marchent")

# --- Trois couplets : jusqu'à 3 m ---
check(dive(8) == 0xe5, 'on replonge')
check(cross(0xd0) and down_to(0xd1), '1 m -> 2 m (on nage vers le bas)')
shoot('f02_2m', '2 m : les rubis flottent')
rupees = g.rupees()
for cell in ((1, 2), (1, 5), (4, 5), (4, 8), (8, 8), (8, 6)):
    swim_to(*cell)
g.w(30)
g.text_through()
check(g.rupees() > rupees, 'les rubis de 2 m (%d -> %d)' % (rupees, g.rupees()))
for cell in ((8, 8), (1, 8), (1, 12), (9, 12)):
    swim_to(*cell)
check(down_to(0xd2), '2 m -> 3 m')
check(g.global_flag(0x62), 'à 3 m, Link a trouvé le calme (le contre parfait sera appris)')
swim_to(1, 12)
swim_to(1, 2)
g.w(12)
shoot('f03_3m', '3 m : le quart de cœur scintille dans son trou')
swim_to(5, 2)
for _ in range(60):
    g.w(5)
    if g.m[TEXT_ACTIVE]:
        break
shoot('f04_quart', 'Le quart de cœur')
check(g.m[TEXT_ACTIVE] != 0, 'le quart de cœur : son texte')
g.text_through()
check(g.room_flags(5, 0xd2) & 0x20, 'le quart de cœur est pris (drapeau $20 de 5:d2)')
# Plus bas que 3 m (trois couplets) : l'écran noir, une syncope ; Bulle remonte Link et s'en moque
swim_to(1, 2)
cross(0xd2)
for _ in range(40):
    swim('down', 6)
    if g.m[TEXT_ACTIVE]:
        break
g.w(40)
check(g.where() == (5, 0xd3) and g.m[TEXT_ACTIVE], "4 m avec trois couplets : « l'eau est noire » (TX_5ae7)")
shoot('f05_noire', "Trois couplets, à 4 m : « l'eau est noire »")
g.text_through()
g.w(45)
shoot('f05b_noir', "L'écran devient noir")
check(surface(), 'une syncope : Bulle remonte Link au club')
check(1 <= g.m[HEALTH] <= 8, 'il se réveille avec un demi-cœur (%d quarts, deux secondes après au plus)' % g.m[HEALTH])
check(g.m[DISABLE_TRANSITIONS] == 0, "les transitions d'écran remarchent")
check(g.wait_text(120) and (g.text & 0xff) == 0x34, 'Bulle apprend le contre parfait')
# (le tuto lui-même : tools/test_tuto_contre.py ; ici, on l'arrête)
check(g.leave_tuto() and g.wait_text(200) and (g.text & 0xff) == 0x4a, 'le tuto, puis « Tu as appris le contre parfait ! »')
# (la moquerie suit aussitôt le contre parfait : on avance le texte jusqu'à elle)
mocked = False
for _ in range(40):
    g.press('a', 20)
    if g.m[TEXT_ACTIVE] and (g.text & 0xff) == 0xe6:
        mocked = True
        break
check(g.global_flag(0x61), 'le contre parfait est appris')
check(mocked, "Bulle se moque : « T'es pas un vrai Bubulle ! » (TX_5be6)")
g.w(30)
shoot('f05c_bubulle', "Au club : « T'es pas un vrai Bubulle ! »")
g.text_through()
check(not g.global_flag(0x65), 'la moquerie, une seule fois')
g.m[HEALTH] = 2
g.w(300)
check(16 <= g.m[HEALTH] <= 24, 'au club, il reprend son souffle : un cœur par seconde (2 -> %d quarts en 5 secondes)' % g.m[HEALTH])

# À bout de souffle
check(dive(8) == 0xe6, 'le contre appris : « On replonge ? » Oui, Non (TX_5ae6)')
for _ in range(1500):
    g.w(5)
    if g.m[TEXT_ACTIVE]:
        break
g.w(30)     # (le numéro du texte s'écrit quand la boîte s'ouvre)
shoot('f05d_souffle', 'À bout de souffle')
check(g.m[TEXT_ACTIVE] and g.m[HEALTH] <= 2, "à bout de souffle : Bulle tire sur la corde (« Plus d'air ! »)")
check(surface(), 'retour au club (3:24)')
check(g.wait_text(200) and g.text in (0x5ce3, 0x5ce4), "pas de moquerie (ce n'était pas une syncope) : Marine l'encourage")
g.text_through()
g.w(100)
check(not g.m[DISABLED] and not g.m[MENU_DISABLED], 'Marine rentrée, Link est libre')

# --- Le mauvais trou : la même eau noire, et Bulle parle du chemin ---
g.m[ESSENCES] = 0xff
dive(12)
for cell in ((1, 12), (5, 12), (5, 9), (8, 9), (8, 12), (9, 12)):
    swim_to(*cell)
for _ in range(40):
    swim('down', 6)
    if g.m[TEXT_ACTIVE]:
        break
g.w(40)
check(g.where() == (5, 0xd1) and g.m[TEXT_ACTIVE] and g.global_flag(EGARE), "à droite à 1 m : « l'eau est noire »")
check(surface(), 'le mauvais trou : Bulle remonte Link au club')
told = []
for _ in range(120):
    g.press('a', 10)
    if g.m[TEXT_ACTIVE] and g.text not in told:
        told.append(g.text)
    if not g.m[TEXT_ACTIVE] and not g.m[DISABLED] and len(told) > 1:
        break
check(told == [0x5cf4, 0x5ce4], "Bulle : « Tu t'es trompé de trou ! » ; Marine l'encourage (%s)" % ' '.join('%04x' % x for x in told))
g.w(30)

# --- Il cherche la Master Sword : Marine le met sur la piste (le tuto fait : TX_5cf5) ---
for flag in (BUBULLE, RATE):
    g.m[GLOBAL_FLAGS + flag // 8] |= 1 << flag % 8
g.warp(3, 0x24, 0x53)
check(g.wait_text(300) and g.text == 0x5cf5, "Marine : « Bulle t'a appris à être calme... » (%04x)" % g.text)
g.w(90)
shoot('f05e_piste', 'Marine met Link sur la piste')
for _ in range(20):
    g.text_through()
    g.w(20)
    if not g.m[DISABLED] and not g.m[TEXT_ACTIVE]:
        break

# --- Huit couplets : on saute dans le bassin, jusqu'au fond, avec les cœurs de l'histoire seulement ---
g.m[MAX_HEALTH] = STORY_HEARTS * 4
g.m[HEALTH] = 4
check(breathe(), 'il reprend son souffle')
g.stand(4, 4)
g.face('right')
for _ in range(30):
    swim('right', 4)
    if g.where() != (3, 0x24):
        break
g.settled()
g.w(40)
check(g.where() == (5, 0xd0), 'huit couplets : on saute dans le bassin, la Fosse (5:d0)')
check(g.m[HEALTH] == STORY_HEARTS * 4, 'le souffle plein (%d cœurs)' % STORY_HEARTS)
left = {}
for room in range(0xd0, 0xd7):
    left['%d m' % (room - 0xcf)] = g.m[HEALTH]
    if room in (0xd1, 0xd2, 0xd3):
        pos = {0xd1: 0x86, 0xd2: 0x52, 0xd3: 0x86}[room]
        check(g.tile(pos) == 0x1b, "5:%02x : l'objet pris, de l'eau à sa place (pas de case marron)" % room)
    if not (cross(room) and down_to(room + 1)):
        check(False, 'descendre de 5:%02x' % room)
        break
    if room + 1 == 0xd3:
        shoot('f06_4m', '4 m')
    if room + 1 == 0xd5:
        shoot('f07_6m', '6 m')
print('   souffle (quarts) en arrivant à chaque mètre :', left, flush=True)
check(g.where() == (5, 0xd7), 'le fond : 8 m (5:d7)')
cross(0xd7)
g.w(8)
shoot('f08_8m', "8 m : la Master Sword, plantée dans le sable")
swim_to(9, 12)
for _ in range(60):
    g.w(5)
    if g.m[TEXT_ACTIVE]:
        break
g.w(30)
shoot('f09_epee', "La Master Sword")
check(g.m[SWORD_LEVEL] == 3, "la Master Sword (l'épée niveau 3), il restait %d quarts" % g.m[HEALTH])
check(surface(), 'Bulle remonte Link au club')

# --- Au club : Link brandit la Master Sword ---
corner = lambda: g.pb.screen.ndarray[24, 8, :3].tolist()     # un point du mur, sous la barre d'état
SPARKLE, GOLD, WHITE = 0x84, 6, 7
before, seen, white, texts = corner(), set(), False, []
for k in range(1500):
    g.w(1)
    if k == 135:
        shoot('f10_lumiere', 'La lumière converge vers la lame')
    if k == 257:
        shoot('f11_eclats', 'Les éclairs, les éclats')
    if k == 325:
        shoot('f12_rayons', 'Les derniers rayons')
    white |= min(corner()) > 0xe0
    for h in range(0xd2, 0xe0):
        if g.m[h << 8 | 0x40] and g.m[h << 8 | 0x41] == SPARKLE:
            seen.add(g.m[h << 8 | 0x5c] & 7)
    if g.m[TEXT_ACTIVE]:
        if g.text not in texts:
            texts.append(g.text)
            check(corner() == before, 'TX_%04x : les couleurs exactes de la salle' % g.text)
        if k % 30 == 0:
            g.pb.button('a', 3)
    elif texts and texts[-1] == 0x5ce7 and g.m[DISABLED] == 0:
        break
check(white, "l'écran a blanchi (les éclairs)")
check({GOLD, WHITE} <= seen <= {0, GOLD, WHITE}, 'des étincelles dorées et des blanches (palettes %s)' % sorted(seen))
check(texts == [0x5ce5, 0x5ce6, 0x5ce7], 'Marine : %s' % ' '.join('%04x' % t for t in texts))
check(not g.m[DISABLED] and not g.m[MENU_DISABLED], 'Link est libre')

sheet(shots, os.path.join(OUT, 'fosse.png'))
print()
print('Tout est bon.' if not errors else '%d problème(s) : %s' % (len(errors), '; '.join(errors)))
sys.exit(1 if errors else 0)
