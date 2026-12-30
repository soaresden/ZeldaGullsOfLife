"""Test du Bracelet des Âmes (code/ages/balladeTerrier.s, soulPump, soulDrain) et de son tuto (balladeLecon.s, soulLesson).

- l'épée chargée, le bouton toujours enfoncé : un cœur vole de chaque ennemi proche jusqu'à Link, puis un autre toutes
  les deux secondes ; ils le perdent, Link le gagne ; le bouton lâché, trop loin, sans le bracelet, ou d'un simple
  coup d'épée : rien ; lâcher et recharger ne va pas plus vite ;
- jamais les boss, Dark Link, les pièges ni les cocottes ;
- le tuto, la première fois : la salle d'entraînement (3:2e), Bulle, l'épée tenue toute seule, les cœurs des deux
  Lynels, puis à Link ; « Sayonara » ; l'entrée du Terrier ; ses objets et son anneau reviennent ;
- au club : la vitrine au gantelet ; sans le bracelet, Bulle dit qu'elle en a perdu un ; arrêter à tout moment.

Usage : python tools/test_ames.py DOSSIER_CAPTURES [champ|boss|combats|tuto|club ...]   (ROM=chemin)
"""
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import GLOBAL_FLAGS, HEALTH, INV_A, INV_B, MAX_HEALTH, TEXT_ACTIVE, Game, sheet

OUT = sys.argv[1]
PARTS = sys.argv[2:] or ['champ', 'boss', 'combats', 'tuto', 'club']
os.makedirs(OUT, exist_ok=True)
CLUB, ROOM = (3, 0x24), (3, 0x2e)
SOUL_STATE, RING = 0xc6c5, 0xc6cb
DISABLED, MENU_OFF, LOADOUT, SIMULATED = 0xcc8a, 0xcc02, 0xc5ba, 0xcbc3
BANK, FROM = Game.symbol('w5BalladeLecon')[0], Game.symbol('w5BalladeLecon')[1] + 0xfe
BEAT = 120
errors, shots = [], []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        print('     ', g.describe())
        g.shot(os.path.join(OUT, 'rate_%s_%02d.png' % (PARTS[0], len(errors))))


def shoot(label):
    path = os.path.join(OUT, '%s_%02d.png' % (PARTS[0], len(shots)))
    g.shot(path)
    shots.append((path, label))


def flag(n, on):
    a = GLOBAL_FLAGS + n // 8
    g.m[a] = g.m[a] | 1 << n % 8 if on else g.m[a] & ~(1 << n % 8) & 0xff


def objects(subid):
    return [h * 256 + 0x40 for h in range(0xd2, 0xe0) if g.m[1, h * 256 + 0x40] and g.m[1, h * 256 + 0x41] == 0xeb and g.m[1, h * 256 + 0x42] == subid]


def charge(frames=75, button='a'):
    """L'épée tenue : chargée au bout d'une soixantaine d'images (le bouton reste enfoncé)."""
    g.pb.button_press(button)
    g.w(frames)


def release(button='a'):
    g.pb.button_release(button)
    g.w(2)


def put(ident, y, x, health=None, subid=0):
    """Un ennemi immobile (ses coups, ses pas : arrêtés par le test)."""
    for h in range(0xd0, 0xe0):
        if not g.m[1, h * 256 + 0x80]:
            e = h * 256 + 0x80
            g.m[1, e] = 1
            g.m[1, e + 1], g.m[1, e + 2] = ident, subid
            g.m[1, e + 0x0b], g.m[1, e + 0x0d] = y, x
            g.w(3)
            if health:
                g.m[1, e + 0x29] = health
            return e
    return None


g = Game()
g.level(4, 'Ville')
for _ in range(6):
    g.text_through()
    g.w(20)
g.m[INV_A], g.m[INV_B] = 5, 0
g.m[RING] = 0xff
g.m[SOUL_STATE] = 3
start = io.BytesIO()
g.pb.save_state(start)


def fresh():
    start.seek(0)
    g.pb.load_state(start)


def until(what, limit=900, read=True):
    """Attend what() ; lit les textes en chemin (A)"""
    t = 0
    for _ in range(limit):
        if what():
            return True
        g.w(1)
        if read and g.m[TEXT_ACTIVE] == 1:
            t += 1
            if t % 45 == 44:
                g.pb.button('a', 3)
        else:
            t = 0
    return False


def part_field():
    """Dans une salle, des ennemis à toutes les distances."""
    g.warp(*ROOM, 0x45)
    g.w(30)
    # (la salle vide : le tuto rangé)
    g.pb.button('b', 4)

    def arena():
        fresh()
        g.warp(4, 0xd1, 0x47)
        g.settled()
        g.clear_enemies()
        g.w(20)
        g.m[HEALTH] = 8
        for h in range(0xd0, 0xe0):
            for i in range(0x40):
                g.m[1, h * 256 + 0x80 + i] = 0

    arena()
    ly, lx = g.link()
    near = [put(0x10, ly, lx + 52, 12), put(0x10, ly - 52, lx, 8)]
    far = put(0x10, ly, lx - 66, 12)
    spots = {e: (g.m[1, e + 0x0b], g.m[1, e + 0x0d]) for e in near + [far]}

    def still(frames):
        """Les ennemis à leur place ; note quand leur vie change"""
        out = []
        last = {e: g.m[1, e + 0x29] for e in spots}
        life = g.m[HEALTH]
        for f in range(frames):
            for e, (y, x) in spots.items():
                if g.m[1, e] and g.m[1, e + 0x29]:
                    g.m[1, e + 0x0b], g.m[1, e + 0x0d] = y, x
                    g.m[1, e + 0x24] |= 0x80
            g.w(1)
            for e in spots:
                now = g.m[1, e + 0x29] if g.m[1, e] else 0
                if now != last[e]:
                    out.append((f, e, last[e], now))
                    last[e] = now
            if g.m[HEALTH] != life:
                out.append((f, 'Link', life, g.m[HEALTH]))
                life = g.m[HEALTH]
        return out

    # un coup d'épée : rien
    g.pb.button('a', 3)
    check(not still(60) and not objects(0x40), "un coup d'épée : rien")
    # l'épée tenue
    g.pb.button_press('a')
    log = still(400)
    a, b = ([(f, h, n) for f, e, h, n in log if e == near[i]] for i in (0, 1))
    link = [(f, n) for f, e, _, n in log if e == 'Link']
    check(a and 40 < a[0][0] < 90 and b and b[0][0] == a[0][0], "l'épée chargée : le premier cœur de chacun, ensemble (image %s)" % (a and a[0][0]))
    check([h for _, h, _ in a] == [12, 8, 4] and [n for _, _, n in b] == [4, 0], "l'un perd ses trois cœurs, l'autre ses deux %s %s" % (a, b))
    gaps = [q[0] - p[0] for p, q in zip(a, a[1:])]
    check(all(abs(n - BEAT) <= 3 for n in gaps), 'un toutes les deux secondes : %s images' % gaps)
    check([n for _, n in link] == [min(g.m[MAX_HEALTH], 12 + 4 * i) for i in range(len(link))] and link[-1][1] == g.m[MAX_HEALTH], 'Link gagne chaque cœur (%s)' % link)
    check(g.m[1, far + 0x29] == 12, "celui qui était loin (66 pixels) n'a rien")
    check(not g.m[1, near[0]] and not g.m[1, near[1]], 'ils sont morts')
    release()
    check(not still(160) and not objects(0x40) and not objects(0x41), 'lâché : plus rien ne reste')

    def one(health=24):
        arena()
        e = put(0x10, ly, lx + 52, health)
        spots.clear()
        spots[e] = (ly, lx + 52)
        return e

    # le premier cœur, puis on lâche : plus rien ; recharger aussitôt ne va pas plus vite
    e = one()
    g.pb.button_press('a')
    first = [r for r in still(100) if r[1] == e]
    shoot("l'épée tenue : un cœur vole")
    release()
    check(len(first) == 1 and not [r for r in still(200) if r[1] == e], 'lâché après le premier cœur : il garde les autres')
    e = one()
    hits, t = [], 0
    for _ in range(4):
        g.pb.button_press('a')
        hits += [t + r[0] for r in still(80) if r[1] == e]
        release()
        hits += [t + 82 + r[0] for r in still(28) if r[1] == e]
        t += 110
    check(hits and all(q - p >= BEAT - 3 for p, q in zip(hits, hits[1:])), 'lâcher et recharger : jamais plus d\'un cœur en deux secondes %s' % hits)
    # il s'éloigne, puis revient
    e = one()
    g.pb.button_press('a')
    still(90)
    spots[e] = (0x20, 0x20)
    check(not [r for r in still(200) if r[1] == e], "tenu, mais il s'éloigne : il garde ses cœurs")
    spots[e] = (ly, lx + 52)
    check([r[0] for r in still(20) if r[1] == e], 'il revient : ça reprend aussitôt')
    release()
    # sans le bracelet
    e = one()
    g.m[SOUL_STATE] = 1
    g.pb.button_press('a')
    check(not still(220) and not objects(0x40), 'sans le bracelet : rien')
    release()
    # ce qui n'a pas de cœur, ou n'a rien fait ; Dark Link
    for ident, name in ((0x0e, 'un piège à lames'), (0x36, 'une cocotte'), (0x64, 'Dark Link'), (0x2f, 'un Thwomp'), (0x13, 'une étincelle')):
        arena()
        g.m[SOUL_STATE] = 3
        put(ident, ly - 0x18, lx + 0x18)
        charge(75)
        seen = 0
        for _ in range(40):
            g.w(1)
            seen += len(objects(0x41))
        release()
        check(not seen, "%s : rien" % name)


def part_boss():
    """Tous les numéros d'ennemis : les boss, et ce qui n'a pas de cœur, ne perdent rien (le temps arrêté, un seul ennemi
    à côté de Link, son numéro et sa vie changés)."""
    g.warp(4, 0xd1, 0x47)
    g.settled()
    g.clear_enemies()
    g.w(20)
    for h in range(0xd0, 0xe0):
        for i in range(0x40):
            g.m[1, h * 256 + 0x80 + i] = 0
    ly, lx = g.link()
    e = put(0x10, ly, lx + 52, 12)
    g.w(5)
    near = io.BytesIO()
    g.pb.save_state(near)

    def held(ident, health):
        near.seek(0)
        g.pb.load_state(near)
        g.pb.button_press('a')
        g.m[SOUL_STATE] = 1
        for _ in range(75):
            g.m[1, e + 0x0b], g.m[1, e + 0x0d] = ly, lx + 52
            g.w(1)
        g.m[DISABLED] = 0x0c
        g.w(1)
        g.m[1, e + 1], g.m[1, e + 0x29], g.m[1, e + 0x24] = ident, health, g.m[1, e + 0x24] | 0x80
        g.m[1, e + 0x0b], g.m[1, e + 0x0d] = ly, lx + 52
        g.m[SOUL_STATE] = 3
        got = False
        for _ in range(12):
            g.w(1)
            got = got or bool(objects(0x41))
        g.pb.button_release('a')
        return got

    check(held(0x10, 12) and held(0x0d, 24) and not held(0x10, 25), 'un ennemi ordinaire : oui ; plus de 24 de vie : non')
    got = [i for i in range(1, 0x80) if held(i, 10)]
    check(not [i for i in got if i < 8 or i >= 0x70], 'aucun boss (%d ennemis sur 127 perdent leurs cœurs)' % len(got))
    never = {0x64: 'Dark Link', 0x0e: 'piège', 0x2f: 'Thwomp', 0x13: 'étincelle', 0x36: 'cocotte'}
    check(not [n for i, n in never.items() if i in got], 'ni %s' % ', '.join(never.values()))
    print('     ' + ' '.join('%02x' % i for i in got))


def part_fights():
    """De vrais combats : l'épée chargée, contre trois boss."""
    for island, step, way in ((1, 'Boss', 'up'), (2, 'M-boss', 'left'), (7, 'M-boss', 'left')):
        game = Game()
        globals()['g'] = game
        g.level(island, step)
        for _ in range(4):
            g.text_through()
            g.w(10)
        here = g.where()
        g.pb.button_press(way)
        g.wait_until(lambda: g.where() != here, 200)
        g.pb.button_release(way)
        for _ in range(6):
            g.text_through()
            g.w(40)
        g.m[SOUL_STATE] |= 2
        g.m[INV_A], g.m[INV_B] = 5, 0
        foes = [e for e in g.enemies() if g.m[1, e + 1] >= 0x70]
        took = 0
        for n in range(6):
            foes = [e for e in g.enemies() if g.m[1, e + 1] >= 0x70]
            if not foes:
                break
            e = foes[n % len(foes)]
            g.pb.button_press('a')
            for _ in range(75):
                g.m[HEALTH] = g.m[MAX_HEALTH]
                g.w(1)
            g.m[0xd00b], g.m[0xd00d] = max(0x20, min(0x80, g.m[1, e + 0x0b] + 0x18)), max(0x20, min(0xd0, g.m[1, e + 0x0d]))
            for _ in range(40):
                g.m[HEALTH] = g.m[MAX_HEALTH]
                g.w(1)
                took += sum(abs(g.m[1, o + 0x0b] - g.m[1, e + 0x0b]) < 6 and abs(g.m[1, o + 0x0d] - g.m[1, e + 0x0d]) < 6 for o in objects(0x41))
            g.pb.button_release('a')
            g.w(20)
        check(foes and not took, 'île %d, %s (%s) : le boss garde ses cœurs' % (island, step, sorted({hex(g.m[1, e + 1]) for e in foes})))
        g.stop()


def master():
    """L'objet de la salle : (à toi, étape, d'où l'on vient), ou None"""
    o = objects(0x3a)
    return (g.m[1, o[0] + 0x30], g.m[1, o[0] + 4], g.m[1, o[0] + 0x39]) if o else None


def lynels():
    return [e for e in g.enemies() if g.m[1, e + 1] == 0x0d]


def free():
    return not (g.m[DISABLED] or g.m[MENU_OFF] or g.m[LOADOUT] or g.m[SIMULATED])


def lesson(first):
    """Dans la salle, jusqu'au bout."""
    until(lambda: g.m[TEXT_ACTIVE])
    g.w(60)
    check(g.text == (0x5c44 if first else 0x5c45), 'Bulle : %s (%04x)' % ('« Coucou, disciple ! »' if first else '« Garde A enfoncé »', g.text))
    check(g.m[INV_A] == 5 and not g.m[INV_B] and g.link() == (0x40, 0x50) and len(lynels()) == 2, "l'épée sur A, un Lynel de chaque côté")
    shoot('Bulle')
    if first:
        for _ in range(4):
            g.press('a', 60)
            if not g.m[TEXT_ACTIVE]:
                break
            g.w(30)
            shoot('Bulle, la suite')
    g.m[HEALTH] = 4
    until(lambda: master() and master()[1] == 3)
    g.w(50)
    shoot('la démonstration : A tenu')
    check(until(lambda: objects(0x41), 200), 'elle brille : les cœurs volent')
    g.w(8)
    shoot('les cœurs')
    held, n = True, None
    for f in range(400):
        g.w(1)
        if not lynels():
            n = f
            break
        held = held and g.m[SIMULATED] and g.m[1, 0xd600] and g.m[1, 0xd604] == 3
    check(n is not None and 210 < n < 270, 'deux secondes par cœur : les Lynels sont vidés (%s images)' % n)
    check(held, "l'épée est restée levée tout du long")
    until(lambda: g.m[TEXT_ACTIVE], 200)
    check(g.text == 0x5c46 and g.m[HEALTH] == min(g.m[MAX_HEALTH], 4 + 24), 'Bulle : « Tu vois ? » ; Link a gagné leurs six cœurs (%d)' % g.m[HEALTH])
    for _ in range(6):
        g.w(70)
        if not g.m[TEXT_ACTIVE]:
            break
        shoot('« Tu vois ? »')
        g.press('a', 4)
    # à toi : rien pendant dix secondes
    check(until(lambda: master()[:2] == (1, 3)), 'à toi')
    check(until(lambda: g.m[TEXT_ACTIVE], 800) and g.text == 0x5c45, 'rien fait : Bulle répète le geste')
    until(lambda: not g.m[TEXT_ACTIVE])
    g.w(20)
    g.press('a', 30)
    check(master()[:2] == (1, 3) and not objects(0x40), "un simple coup d'épée : rien")
    # le premier cœur, puis on lâche : ce n'est pas fini
    charge(80)
    release()
    g.w(30)
    check(len(lynels()) == 2 and master()[:2] == (1, 3), 'lâché trop tôt : les Lynels sont toujours là')
    g.pb.button_press('a')
    ok = until(lambda: not lynels(), 600, read=False)
    release()
    check(ok, "tenu jusqu'au bout : plus de Lynels")
    check(until(lambda: g.m[TEXT_ACTIVE], 500) and g.text == 0x5c47, 'Bulle : « Bravo ! »')
    for _ in range(6):
        g.w(70)
        if not g.m[TEXT_ACTIVE]:
            break
        shoot('« Bravo ! »')
        g.press('a', 4)


def part_tuto():
    """La première fois : on sort de l'arène du Terrier."""
    g.m[INV_B], g.m[INV_A] = 0x11, 0x16
    g.m[RING] = 0x2a
    g.w(4)
    before = g.m[INV_B], g.m[INV_A], g.m[RING]
    g.m[BANK, FROM] = 0xa6
    g.warp(*ROOM, 0x32)
    lesson(True)
    check(until(lambda: g.where() == (4, 0xd0)), "puis l'entrée du Terrier")
    g.settled()
    g.w(60)
    shoot("à l'entrée du Terrier")
    until(lambda: not g.m[TEXT_ACTIVE] and free(), 400)
    check(free() and (g.m[INV_B], g.m[INV_A], g.m[RING]) == before, 'Link est libre, ses objets et son anneau reviennent')
    # arrêter, à chaque moment
    for button, when in (('b', (0, 3)), ('start', (0, 4)), ('select', (1, 3))):
        fresh()
        g.m[BANK, FROM] = 0xa6
        g.warp(*ROOM, 0x32)
        ok = until(lambda: master() and master()[:2] == when, 2500)
        g.w(10)
        g.pb.button(button, 4)
        g.w(4)
        ok &= until(lambda: g.where() == (4, 0xd0))
        g.settled()
        g.w(60)
        until(lambda: not g.m[TEXT_ACTIVE], 400)
        check(ok and free() and not g.m[0xcbcb], '%s : on arrête (%s)' % (button, when))


def part_club():
    """La vitrine au gantelet"""
    for n, on in ((0x61, 1), (0x62, 1), (0x5a, 1)):
        flag(n, on)
    g.m[0xc6bf] |= 0x04
    g.m[SOUL_STATE] = 1
    g.warp(*CLUB, 0x53)
    g.w(60)
    shoot('les deux vitrines')

    def touch(want=None):
        g.stand(4, 1)
        g.face('up')
        g.press('a', 30)
        if want is None:
            return
        g.wait_until(lambda: g.options_shown() == 2, 200)
        g.w(60)
        check(g.text == 0x5cff and g.options_shown() == 2, "la vitrine au gantelet : « On s'entraîne ? » (%04x)" % g.text)
        shoot("« On s'entraîne ? »")
        g.choose(want, 2)
        g.w(30)
    touch()
    check(g.m[TEXT_ACTIVE] and g.text == 0x5bfe, "sans le bracelet : « J'en ai perdu un dans les montagnes » (%04x)" % g.text)
    for _ in range(6):
        g.w(70)
        if not g.m[TEXT_ACTIVE]:
            break
        shoot('sans le bracelet')
        g.press('a', 4)
    g.w(30)
    check(g.where() == CLUB and free(), 'Link reste au club')
    g.m[SOUL_STATE] = 3
    touch(1)
    check(g.where() == CLUB and free() and not g.m[TEXT_ACTIVE], 'Non : rien')
    touch(0)
    check(until(lambda: g.where() == ROOM), 'Oui : la salle')
    lesson(False)
    check(until(lambda: g.where() == CLUB), 'retour au club')
    g.settled()
    g.w(120)
    check(free() and not g.m[TEXT_ACTIVE], 'Link est libre, Bulle ne dit rien de plus')
    touch(0)
    check(until(lambda: g.where() == ROOM), 'encore une fois : la salle')
    until(lambda: master() and master()[1] == 3)
    g.pb.button('b', 4)
    check(until(lambda: g.where() == CLUB), 'arrêté : retour au club')


for part in PARTS:
    print('---', part, flush=True)
    fresh()
    {'champ': part_field, 'boss': part_boss, 'combats': part_fights, 'tuto': part_tuto, 'club': part_club}[part]()
if shots:
    sheet(shots, os.path.join(OUT, 'planche_%s.png' % PARTS[0]), 5)
print('\nTout est bon.' if not errors else '\n%d problème(s)' % len(errors))
g.stop()
