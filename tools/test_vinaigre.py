"""Test du vinaigre, qui dérouille l'épée (code/ages/balladeVinaigre.s), par le menu de test caché.

- le vieux pêcheur rend l'épée rouillée (niveau 1), Marine parle du vinaigre ;
- Brasia, la forgeronne (1:2a) : après le Bracelet de force, son vinaigre ; elle rappelle comment s'en servir ;
- l'inventaire : l'épée rouillée, le vinaigre (icônes et descriptions) ;
- sans l'épée sur l'autre bouton : rien ne change ; sous l'eau non plus ;
- avec elle : la bouteille est vide, l'épée passe au niveau 2, Marine le lit ; rechargé, c'est gardé ; Brasia
  retourne à ses vagues ; à pleine vie, l'épée lance un rayon ; aucun drapeau de salle n'a changé ;
- avec la Master Sword (niveau 3) : la bouteille gardée, c'est Marine qui la prend (« Tu m'écoutes pas ! »), l'épée reste au
  niveau 3 ; Brasia ne la redonne pas (si elle ne l'a jamais donnée : test_boude.py) ;
- le Bracelet en poche, dehors, Marine y renvoie Link d'elle-même, une seule fois ; pas dans le village de Brasia, ni sans
  le Bracelet, ni avec une épée neuve ou le vinaigre en poche ;
- Marine rappelle Brasia (Select) tant que l'épée est rouillée ;
- le vinaigre ne compte pas dans les 100 % : les comptes de l'écran de progression ne bougent pas.

Usage : python tools/test_vinaigre.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_sauver as ts
from debug_menu import HEALTH, INV_A, INV_B, MAX_HEALTH, TEXT_ACTIVE, TREASURES, Game, sheet

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
SWORD, BRACELET, VINEGAR = 0x05, 0x16, 0x10
SWORD_LEVEL = 0xc6b2         # wSwordLevel
DISABLED = 0xcc8a            # wDisabledObjects
errors, shots = [], []


def check(ok, what, g=None):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        if g:
            print('     ', g.describe(), 'texte %04x' % g.text)
            g.shot(os.path.join(OUT, 'rate_%02d.png' % len(errors)))


def shoot(g, name, label=None):
    path = os.path.join(OUT, name + '.png')
    g.shot(path)
    shots.append((path, label or name))


def read(g, name=None):
    """Lire la boîte ouverte, une image par page ; rend les numéros des textes vus."""
    seen, page = [], 0
    for _ in range(40):
        if not g.m[TEXT_ACTIVE]:
            g.w(24)
            if not g.m[TEXT_ACTIVE]:
                break
        if g.text not in seen:
            seen.append(g.text)
        g.w(100)
        if name:
            page += 1
            shoot(g, '%s_%d' % (name, page))
        g.press('a', 20)
    return seen


def talk(g, row, col, facing='up'):
    g.stand(row, col)
    g.hold(facing, 8)
    g.press('a', 20)
    return g.wait_text(60)


def put(g, a, b):
    """Les objets des boutons ; ce qui y était retourne dans la réserve."""
    slots = [INV_B + i for i in range(18)]
    have = [g.m[s] for s in slots if g.m[s] not in (0, a, b)]
    for s, v in zip(slots, [b, a] + have + [0] * 18):
        g.m[s] = v
    g.m[0xcbe9] = 0xff       # wStatusBarNeedsRefresh
    g.w(10)


def owns(g, item):
    return item in [g.m[INV_B + i] for i in range(18)]


def progress(g):
    """Les nombres de l'écran de progression (comme test_progression.py)."""
    g.press('start', 66)
    for _ in range(2):
        g.press('select', 46)
    g.press('b', 6)
    g.wait_until(lambda: g.m[0xcbcb] == 0x0b and g.m[0xcbcd] == 1, 400)
    got = [g.m[0xcbb3 + i] for i in range(8)]
    g.w(60)
    g.press('a', 8)
    g.wait_until(lambda: not g.m[0xcbcb], 400)
    g.settled()
    g.w(40)
    return got


def flags(g):
    return bytes(g.m[0xc700 + i] for i in range(0x400))


# --- Le vieux pêcheur : l'épée rouillée, et le mot de Marine
g = Game()
g.level(1, 'Plage')
g.text_through()
g.m[SWORD_LEVEL] = 0
g.m[TREASURES] = g.m[TREASURES] & ~(1 << SWORD)
for i in range(18):
    if g.m[INV_B + i] == SWORD:
        g.m[INV_B + i] = 0
g.warp(1, 0xab, 0x45)
g.text_through()
check(talk(g, 4, 5), 'le vieux pêcheur parle', g)
seen = read(g, 'a_pecheur')
g.w(60)
seen += read(g, 'a_marine')
check(g.has(SWORD) and g.m[SWORD_LEVEL] == 1, "l'épée, au niveau 1", g)
check(0x5a2e in seen, 'Marine parle de la rouille et du vinaigre (TX_5a2e)', g)
g.stop()

# --- Brasia donne le vinaigre
g = Game()
g.level(4, 'Ville')
g.text_through()
g.m[TREASURES + BRACELET // 8] |= 1 << BRACELET % 8
g.m[SWORD_LEVEL] = g.m[g.symbol('wBraceletLevel')[1]] = 1
if not owns(g, BRACELET):
    g.m[next(INV_B + 2 + i for i in range(16) if not g.m[INV_B + 2 + i])] = BRACELET
put(g, SWORD, BRACELET)

# Marine y pense toute seule, une fois, dehors
HINT = 0x7b               # GLOBALFLAG_BALLADE_VINAIGRE


def hinted(room, sword=1, bracelet=True, vinegar=False):
    """Arriver dehors avec ces objets-là : Marine renvoie-t-elle Link chez Brasia (TX_5c43) ?"""
    for item, have in ((BRACELET, bracelet), (VINEGAR, vinegar)):
        g.m[TREASURES + item // 8] = g.m[TREASURES + item // 8] & ~(1 << item % 8) | have << item % 8
    g.m[SWORD_LEVEL], g.text = sword, 0
    g.warp(1, room, 0x55)
    for _ in range(12):
        if g.m[TEXT_ACTIVE] and g.text == 0x5c43:
            return True
        g.text_through()
        g.w(20)
    return False


g.text_through()
g.m[0xc6d0 + HINT // 8] &= ~(1 << HINT % 8)
OUTSIDE = 0x48
check(not hinted(OUTSIDE, bracelet=False), 'sans le Bracelet : elle ne dit rien', g)
check(not hinted(OUTSIDE, sword=2), "l'épée neuve : elle ne dit rien", g)
check(not hinted(OUTSIDE, vinegar=True), 'le vinaigre en poche : elle ne dit rien', g)
check(not hinted(0x2a), 'chez Brasia : elle ne dit rien', g)
check(hinted(OUTSIDE), 'dehors, le Bracelet en poche : « Et ton épée? » (TX_5c43)', g)
read(g, 'b_pense')
check(not hinted(OUTSIDE), 'une seule fois', g)

# Marine (Select) rappelle Brasia, une fois sur deux
def select_talk():
    g.hold('select', 40)
    g.wait_text(120)
    return g.text


said = set()
for _ in range(16):
    said.add(select_talk())
    if said >= {0x5ccf} and len(said) > 1:
        break
    if g.text == 0x5ccf:
        read(g, 'b_indice')
    g.text_through()
g.text_through()
check(0x5ccf in said and len(said) > 1, 'Select : Marine parle de Brasia, et dit encore ses vannes', g)

g.warp(1, 0x2a, 0x42)
g.text_through()
check(talk(g, 4, 2), 'Brasia voit la rouille', g)
check(g.text == 0x5cc8, 'son texte (TX_5cc8)', g)
read(g, 'c_brasia')
g.w(60)
check(g.has(VINEGAR) and owns(g, VINEGAR), "le vinaigre est dans l'inventaire", g)
g.text_through()
check(g.m[SWORD_LEVEL] == 1, "l'épée n'a pas changé", g)
check(talk(g, 4, 2) and g.text == 0x5cc9, "Brasia rappelle comment s'en servir", g)
read(g, 'c_rappel')

# L'inventaire : les deux icônes, les deux descriptions
put(g, SWORD, VINEGAR)
g.w(30)
shoot(g, 'd_barre', "Les boutons : l'épée et le vinaigre")
put(g, 0, 0)
g.press('start', 90)
shoot(g, 'd_inventaire', "L'inventaire")
for k in range(16):
    here = g.m[INV_B + 2 + k]
    if here in (SWORD, VINEGAR):
        g.w(260)
        shoot(g, 'd_menu_%02x' % here, "L'inventaire")
    g.press('right', 12)
g.press('start', 90)

# Sans l'épée sur l'autre bouton
put(g, BRACELET, VINEGAR)
g.stand(5, 4)
g.press('b', 20)
check(g.wait_text(60) and g.text == 0x5cca, "sans l'épée : « et l'épée ? »", g)
read(g, 'e_sans')
check(g.m[SWORD_LEVEL] == 1 and owns(g, VINEGAR), "rien n'a changé", g)
g.w(30)
counts = progress(g)
ready = io.BytesIO()
g.pb.save_state(ready)

# Sous l'eau : le Récif Murmurant, la Fosse de Bulle (sur A : dans le Récif, B sert à nager plus vite)
for room, pos in ((0x30, 0x57), (0xd2, 0x44)):
    g.warp(5, room, pos)
    g.text_through()
    put(g, VINEGAR, SWORD)
    g.text = 0
    g.press('a', 8)
    g.wait_text(60)
    check(g.text == 0x5cce, "sous l'eau (5:%02x) : non" % room, g)
    read(g, 'e_eau')
    check(g.m[SWORD_LEVEL] == 1 and owns(g, VINEGAR), "rien n'a changé", g)

# Avec l'épée (sur A, puis, dans l'autre sens, sur B)
ready.seek(0)
g.pb.load_state(ready)
before = flags(g)
for a, b, key in ((SWORD, VINEGAR, 'b'), (VINEGAR, SWORD, 'a')):
    ready.seek(0)
    g.pb.load_state(ready)
    put(g, a, b)
    g.m[HEALTH] = g.m[MAX_HEALTH]
    g.w(20)
    g.press(key, 24)
    shoot(g, 'f_bouteille', 'La bouteille')
    check(g.m[DISABLED] != 0, 'Link ne bouge plus', g)
    g.w(30)
    shoot(g, 'f_verse', 'Il la verse')
    g.w(40)
    shoot(g, 'f_frotte1', 'Il frotte')
    g.w(8)
    shoot(g, 'f_frotte2', 'Il frotte encore')
    g.wait_until(lambda: g.m[SWORD_LEVEL] == 2, 200)
    check(g.m[SWORD_LEVEL] == 2, "l'épée passe au niveau 2", g)
    for k in range(3):
        g.w(16)
        shoot(g, 'f_tourne%d' % k, 'Le coup tournoyant')
    check(g.wait_text(200) and g.text == 0x5ccb, 'le texte (TX_5ccb)', g)
    seen = read(g, 'g_brille')
    g.w(60)
    seen += read(g, 'g_marine')
    check(0x5ccc in seen, 'Marine lit « niveau 2 » (TX_5ccc)', g)
    g.w(30)
    check(not owns(g, VINEGAR) and not g.has(VINEGAR), 'la bouteille est vide', g)
    check(owns(g, SWORD) and g.m[INV_A if a == SWORD else INV_B] == SWORD, "l'épée est toujours sur son bouton", g)
    check(g.m[DISABLED] == 0 and g.m[g.symbol('wDisableLinkCollisionsAndMenu')[1]] == 0, 'Link est libre', g)
    y, x = g.link()
    g.hold('down', 20)
    check(g.link() != (y, x), 'il marche', g)
check(flags(g) == before, "aucun drapeau de salle n'a changé", g)

now = progress(g)
check(now == counts and 0 < now[7] < 100, 'les 100 %% : %s avant, %s après' % (counts, now), g)

# Le rayon de l'épée, à pleine vie
put(g, SWORD, 0)
g.stand(5, 5)
g.hold('right', 8)
g.m[HEALTH] = g.m[MAX_HEALTH]
g.press('a', 14)
beam = [d for d in range(0xd6, 0xdc) if g.m[(d << 8)] and g.m[(d << 8) + 1] == 0x27]
shoot(g, 'h_rayon', "À pleine vie, l'épée lance un rayon")
check(bool(beam), 'le rayon', g)
g.w(60)

g.warp(1, 0x2a, 0x42)
check(select_talk() != 0x5ccf, 'Marine ne parle plus de rouille', g)
g.text_through()
check(talk(g, 4, 2) and g.text == 0x5a83, 'Brasia est retournée à ses vagues', g)
g.text_through()
put(g, 0, 0)
g.press('start', 90)
for k in range(16):
    if g.m[INV_B + 2 + k] == SWORD:
        g.w(260)
        shoot(g, 'i_menu_epee2', "L'épée brillante")
    g.press('right', 12)
g.press('start', 90)

# Sauvegarder et Quitter, recharger
ts.quit_game(g, 2)
check(ts.boot(g) and g.m[SWORD_LEVEL] == 2 and not g.has(VINEGAR), 'rechargé : le niveau 2 est gardé', g)

# --- Déjà la Master Sword : la bouteille gardée ne sert plus, Marine la prend
ready.seek(0)
g.pb.load_state(ready)
g.m[SWORD_LEVEL] = 3
put(g, SWORD, VINEGAR)
g.press('b', 20)
check(g.wait_text(60) and g.text == 0x5308, 'avec la Master Sword : « Tu m\'écoutes pas ! » (TX_5308)', g)
read(g, 'j_trop_tard')
check(g.m[SWORD_LEVEL] == 3 and not owns(g, VINEGAR) and not g.has(VINEGAR), 'elle reste au niveau 3, la bouteille est vide', g)
g.warp(1, 0x2a, 0x42)
check(talk(g, 4, 2) and g.text == 0x5a83, 'Brasia ne donne plus de vinaigre', g)
g.text_through()

g.stop()

sheet(shots, os.path.join(OUT, 'planche.png'))
print('%d raté(s)' % len(errors) if errors else 'tout est bon')
sys.exit(1 if errors else 0)
