"""Après la fin, avec Marine : la partie d'un joueur qui a fini le jeu en oubliant un coffre dans chaque donjon.

Part de la partie finie de tools/aventure.py (20_epilogue.state : l'histoire jouée du début à la fin, sans les à-côtés). Là où
le robot de l'histoire a tout ouvert, un coffre est refermé (son drapeau, ses rubis : comme s'il était passé devant).
Puis, comme un joueur : aller chercher Marine sur sa plage (« Viens! »), les quarts de cœur et les jeux du forain, entrer
dans chaque donjon par sa porte (« Continuer ») et prendre les coffres oubliés, inviter Zelda, ses vingt picross, l'ocarina,
la bague de Marine, 100 %, la salle secrète, le second générique, sauver et recharger.

Les étapes de tools/cent.py, avec Marine qui suit Link, et le surveillant (tools/surveillance.py) sans arrêt.

Usage : ROM=... SYM=... python tools/avec_marine.py DOSSIER PARTIE_FINIE.state [ETAPE...]
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cent
import langue
import make_picross as P
from cent import SWORD, answers, check, equip, fight, shoot, texts, visit, walk
from debug_menu import GLOBAL_FLAGS, INV_A, INV_B, MENU_ACTIVE_STATE, MENU_TYPE, MENU_VOYAGE, PALETTE_THREAD, ROOM_FLAGS, ROOT, TEXT_ACTIVE, Game
from surveillance import Surveillance

FOLLOW, FIN, ZELDA = 0xc4bf, 0x5d, 0x66
QUESTION = 0x5a17
# Le coffre oublié là où le robot de l'histoire les ouvre tous : le Phare, la Spirale, le Palais, la Tour ; ses rubis
FORGOTTEN = {(4, 0x1a): 30, (4, 0x43): 0, (4, 0x5c): 0, (5, 0xc8): 100}
DOORS = {1: (4, 0x24), 2: (4, 0x39), 3: (5, 0x44), 4: (4, 0xbb), 5: (5, 0xaa), 6: (4, 0x3c), 7: (4, 0x55), 11: (4, 0xd0)}
g = m = veille = None


def follows():
    return [o for o in range(0xd000, 0xe000, 0x100) if m[o + 0x40] and m[o + 0x41] == 0xeb and m[o + 0x42] in (0x19, 0x3f)]


def oubli():
    cent.depart()
    for (group, room), money in FORGOTTEN.items():
        flags = ROOM_FLAGS[group] + room
        check(bool(m[flags] & 0x20), 'le coffre de %d:%02x était ouvert : on le referme' % (group, room))
        m[flags] &= ~0x20
    print('      coffres oubliés : %s' % ' '.join(cent.missing()[0]))


def viens():
    """Marine, sur sa plage (1:5c), par l'Arbre-Passage et à pied."""
    visit(1, 0x07, 0x52)
    g.face('up')
    g.press('a', 10)
    g.travel_menu(9)
    check(g.wait_until(lambda: g.where() == (1, 0x6c), 400), "l'Arbre-Passage : le Nid de la Mouette")
    g.settled()
    if g.wait_text(60):
        g.text_through()
    check(g.go('up', (1, 0x5c)) or g.route((2, 4), (1, 4)) or g.go('up', (1, 0x5c)), 'la plage de Marine, à pied')
    texts(2)
    fetch()
    shoot('viens')


def fetch():
    """Lui parler, « Viens! »."""
    if g.where() != (1, 0x5c):
        visit(1, 0x5c, 0x67)
    if follows():
        return
    y, x = next((m[b + 0x4b], m[b + 0x4d]) for b in range(0xd000, 0xe000, 0x100)
                if m[b + 0x40] and m[b + 0x41] == 0xeb and m[b + 0x42] == 0x14)
    walk(((y >> 4) + 1, x >> 4))
    g.face('up')
    g.press('a', 30)
    check(g.wait_text(60) and g.text == 0x5b10, 'Marine : « On fait quoi? » (%04x)' % g.text)
    g.choose(2, 5)
    texts(2)
    check(m[FOLLOW] == 1 and len(follows()) == 1, 'Marine vient avec Link')


def with_marine(stage):
    """Une étape de cent.py, avec elle du début à la fin."""
    def run():
        if not m[FOLLOW]:
            fetch()
        stage()
        g.w(60)
        check(m[FOLLOW] == 1, 'Marine est toujours avec Link')
    return run


def door(number):
    """Entrer dans un donjon par sa porte : « Continuer » (rien, la première fois)."""
    group, room = DOORS[number]
    g.text = 0
    for i, v in enumerate((0x80 | group, room, 0x00, 0x87, 0x03)):
        m[0xcc47 + i] = v
    g.w(30)
    g.settled()
    if not any(m[ROOM_FLAGS[group] + r] & 0xef for r in {11: range(0xd1, 0xd8)}.get(number, ())) and number == 11:
        check(g.wait_text(200) and g.text == 0x020b, 'le Terrier, jamais visité : pas de question')
        ok = False
    else:
        ok = g.wait_text(200) and g.text == QUESTION
        check(ok, 'donjon %d : « Continuer, ou de zéro ? » (%04x)' % (number, g.text))
    if ok:
        g.choose(0)
    texts(3)
    g.w(120)
    check(g.where() == (group, room) and len(follows()) == 1, "dans l'entrée, avec Marine (%d:%02x)" % g.where())


def phare():
    door(1)
    visit(4, 0x1a, 0x51)
    fight()
    g.route((5, 11), (2, 11))
    for _ in range(2):                      # (le bloc)
        g.hold('right', 40)
        g.w(16)
    cent.chest(4, 0x1a, 1, 12)


def dungeon(number, stage):
    def run():
        door(number)
        stage()
    return run


def spirale():
    door(6)
    visit(4, 0x43, 0x97)
    fight()
    g.w(120)
    cent.chest(4, 0x43, 8, 5)


def palais():
    door(7)
    visit(4, 0x5c, 0x17)

    def slide(direction):                   # (la glace : jusqu'à l'arrêt, puis lâcher)
        g.pb.button_press(direction)
        last, still = None, 0
        for _ in range(75):
            g.w(4)
            still, last = (still + 1 if g.link() == last else 0), g.link()
            if still >= 3:
                break
        g.pb.button_release(direction)
        g.w(40)
    slide('down')
    slide('left')
    cent.chest(4, 0x5c, 7, 2)


def tour():
    visit(5, 0xc8, 0x3b)
    cent.chest(5, 0xc8, 2, 11)


# --- Zelda : le téléphone, le bateau, le hamac, ses vingt grilles ---------------------------------------------
def zelda():
    visit(1, 0x5b, 0x45)
    texts(2)
    walk((4, 3))
    g.face('down')
    g.press('a', 30)
    check(g.wait_text(60), 'le téléphone (%04x)' % g.text)
    come = lambda: next((b for b in range(0xd000, 0xe000, 0x100) if m[b + 0x40] and m[b + 0x41] == 0xeb and m[b + 0x42] == 0x24), 0)
    heard = set()
    for _ in range(1500):                   # (oui à tout : l'appeler, la laisser venir ; son bateau, son bonjour)
        if m[TEXT_ACTIVE]:
            heard.add(g.text)
            g.press('a', 8)
        else:
            g.w(4)
        if come() and 0x5cef in heard and not m[TEXT_ACTIVE] and not m[come() + 0x43]:
            break
    g.w(30)
    shoot('zelda_arrive')
    check(g.global_flag(ZELDA) and not m[0xcc8a], 'Zelda est venue')
    check(g.go('right', (1, 0x5c)) and len(follows()) == 1, 'la plage du volley, avec Marine')
    # (les quatre anneaux des jeux sont là, et elle suit Link : elle donne sa bague en arrivant sur sa plage)
    for _ in range(80):                      # (le nom de l'île, ou une phrase qui lui passe par la tête, d'abord)
        if m[TEXT_ACTIVE] and g.text == 0x5b72:
            break
        if m[TEXT_ACTIVE]:
            g.press('a', 8)
        else:
            g.w(8)
    check(g.text == 0x5b72, 'Marine, qui suit Link, a une surprise (%04x)' % g.text)
    g.w(40)
    shoot('bague')
    texts(5)
    check(cent.ring(cent.BAGUE), 'la bague de Marine')
    shoot('hamac')


MODE, LEVEL, ALBUM = None, None, None


def picross():
    """Ses vingt grilles, noircies à la main, en passant par le carnet."""
    argv, sys.argv = sys.argv, ['test_picross.py', cent.OUT]
    import test_picross as T
    sys.argv = argv
    t = object.__new__(T.Picross)
    t.g, t.lines, t.shots, t.out, t.lang = g, [], [], cent.OUT, os.environ.get('LANGUE', 'fr')
    t.zelda_art, t.pale, t.cards = T.M.portrait(), 0, None
    if g.where() != (1, 0x5c):
        visit(1, 0x5c, 0x34)
    texts(2)
    t.zelda = next(p for p in range(0xd040, 0xe000, 0x100) if m[p] and m[p + 1] == 0xeb and m[p + 2] == 0x3e)
    g.wait_until(lambda: not m[TEXT_ACTIVE], 600)
    walk((3, 4))
    if not check(t.open(), 'le magazine de Zelda'):
        return
    if m[T.LESSON]:                         # (la première fois : son Tuto ; Start le passe)
        shoot('picross_tuto')
        check(t.lesson(), 'le Tuto, du début à la fin')
    for n in range(P.COUNT):
        ok = t.play(n)
        t.solve(n)
        done = g.wait_until(lambda: m[T.MODE] == 3, 120)
        if n in (0, 9, 19):
            g.w(10)
            shoot('picross_%02d' % (n + 1))
        check(ok and done and m[T.DONE] == n + 1, 'picross %d : %s' % (n + 1, P.LEVELS[n][5]))
        g.press('a', 4)
        if n < P.COUNT - 1:
            t.ready(T.ALBUM)
    g.wait_until(lambda: not m[MENU_TYPE], 300)
    check(g.wait_text() and g.text == 0x5c5a, 'les vingt : Zelda félicite Link (%04x)' % g.text)
    texts(6)
    check(g.has(0x12), 'elle lui offre son ocarina')
    check(m[FOLLOW] == 1 and len(follows()) == 1, 'Marine est toujours là')


STAGES = [('oubli', oubli), ('viens', viens)]
STAGES += [(n, with_marine(f)) for n, f in (
    ('creuse', cent.creuse), ('mamono', cent.mamono), ('lynels', cent.lynels), ('coeurs', cent.coeurs), ('briques', cent.briques),
    ('cachettes', cent.cachettes), ('fosse', cent.fosse), ('phare', phare), ('coffre_de_lila', dungeon(2, cent.coffre_de_lila)),
    ('recif', dungeon(3, cent.recif)), ('forge', dungeon(4, cent.forge)), ('cathedrale', dungeon(5, cent.cathedrale)),
    ('spirale', spirale), ('palais', palais), ('terrier', dungeon(11, cent.terrier)), ('tour', tour), ('songe', cent.songe),
    ('pepin', cent.pepin), ('zelda', zelda), ('picross', picross))]
STAGES += [('bague', cent.bague), ('salle', cent.salle), ('generique', cent.generique), ('relire', cent.relire)]


def said():
    """Tout ce qui s'est affiché avec Marine, en clair (pour relire)."""
    words = open(os.path.join(ROOT, 'story', 'textes.yaml'), encoding='utf-8').read()
    out = []
    for n, where in sorted(veille.texts.items()):
        found = re.search(r'TX_%04x\b(.*?)(?=\n\S*\s*-? ?(?:name: )?TX_|\Z)' % n, words, re.S)
        out.append('%04x (%s) %s' % (n, where, re.sub(r'\s+', ' ', found.group(1))[:300] if found else '(texte d\'Ages)'))
    open(os.path.join(cent.OUT, 'dit_avec_marine.txt'), 'w', encoding='utf-8').write('\n'.join(out))


def stage(name, run):
    def go():
        veille.where = name
        before = len(veille.lines)
        try:
            run()
        finally:
            said()
            for line in veille.lines[before:]:
                print('      VEILLE', line)
    return go


def main():
    global g, m, veille

    class Watched(Game):
        def __init__(self, *a, **k):
            global g, m, veille
            super().__init__(*a, **k)
            g, m = self, self.m
            veille = Surveillance(self, os.path.join(cent.OUT, 'veille'))
    cent.Game = Watched
    cent.STAGES[:] = [(n, stage(n, f)) for n, f in STAGES]
    cent.GO_ON = True
    cent.main()


if __name__ == '__main__':
    main()
