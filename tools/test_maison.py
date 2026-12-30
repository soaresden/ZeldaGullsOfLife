"""La maison à deux portes de l'île de Marine (1:5b ; story/salles/ile_marine.txt) : chez elle (3:2a) et chez Tarkin (3:2b).

- portes : celle de gauche mène chez Marine, celle de droite chez Tarkin ; chaque sortie ramène devant sa porte ; le
  passage d'une pièce à l'autre, dans les deux sens ;
- miroir : ses couleurs restent les siennes pendant tout le passage (celles de Tarkin sont à l'écran avec lui), sans bague,
  avec la bague Easter Egg (la silhouette de la porte), avec l'Anneau Caméléon ; et la tunique choisie aussi ;
- meubles : la commode, la caisse, la table, la jarre ont leur clin d'œil ; la borne d'arcade s'ouvre, Tarkin parle ;
- marine : Marine, qui suit Link, reste chez elle ; par la porte de Tarkin, elle vient, puis reste chez elle en passant.

Usage : python tools/test_maison.py DOSSIER [portes|miroir|meubles|marine]...   (ROM=, SYM= : une autre ROM)
"""
import concurrent.futures as cf
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import GLOBAL_FLAGS, TEXT_ACTIVE, Game, sheet  # noqa: E402

FIN, FOLLOW, DISABLED = 0x5d, 0xc4bf, 0xcc8a
RINGS, BOX, ACTIVE = 0xc616, 0xc6c6, 0xc6cb
EASTER, CAMELEON, ROOM_EF = 0x33, 0x38, 0xca00 + 0xef
ILE, MARINE, TARKIN = (1, 0x5b), (3, 0x2a), (3, 0x2b)
TUNIQUE = (31, 4, 31)


class Maison:
    def __init__(self, out, name):
        self.out, self.name, self.lines, self.shots = out, name, [], []
        self.g = g = Game()
        self.m = m = g.m
        g.level(1, 'Ville', 'fr')
        g.text_through()
        m[GLOBAL_FLAGS + FIN // 8] |= 1 << FIN % 8

    def check(self, ok, what):
        self.lines.append(('ok   ' if ok else 'RATÉ ') + self.name + ' : ' + what)
        if not ok:
            self.shoot('RATÉ')
        return ok

    def shoot(self, label):
        path = os.path.join(self.out, '%s_%02d.png' % (self.name.replace(' ', '_'), len(self.shots)))
        self.g.shot(path)
        self.shots.append((path, '%s : %s' % (self.name, label)))

    def arrive(self, room, pos):
        self.g.warp(*room, pos)
        self.g.w(60)
        self.g.text_through()

    def ring(self, ring):
        m = self.m
        m[RINGS + ring // 8] |= 1 << ring % 8
        m[BOX] = m[ACTIVE] = ring

    def mirror(self):
        """L'objet du miroir, dans la salle où il est."""
        m = self.m
        return next((p for p in range(0xd040, 0xe000, 0x100) if m[p] and m[p + 1] == 0xed and m[p + 2] == 0x48), None)

    def push(self, way, limit=120):
        """Pousser jusqu'à changer de salle, puis attendre."""
        g, here = self.g, self.g.where()
        g.pb.button_press(way)
        g.wait_until(lambda: g.where() != here, limit)
        g.pb.button_release(way)
        g.settled()
        g.w(40)
        g.text_through()
        return g.where()

    def end(self):
        self.g.stop()
        return self.lines, self.shots


def doors(out):
    t = Maison(out, 'portes')
    g = t.g
    for door, home, exit_x in ((4, MARINE, 0x48), (7, TARKIN, 0x78)):
        t.arrive(ILE, 0x40 + door)
        t.shoot('la maison')
        t.check(t.push('up') == home, 'la porte de la colonne %d : %d:%02x' % ((door,) + g.where()))
        t.shoot('dedans')
        t.check(t.push('down') == ILE and abs(g.link()[1] - exit_x) <= 2 and 0x40 <= g.link()[0] < 0x60,
                'la sortie : devant sa porte (%d:%02x, y %02x x %02x)' % (g.where() + g.link()))
        t.shoot('ressorti')
    t.arrive(MARINE, 0x57)
    t.check(t.push('right') == TARKIN, "le passage : chez Tarkin (%d:%02x)" % g.where())
    t.shoot('le passage')
    x = g.link()[1]
    g.hold('right', 16)
    t.check(g.link()[1] > x, 'Link y marche')
    t.check(t.push('left') == MARINE, "et retour chez Marine (%d:%02x)" % g.where())
    return t.end()


def mirror(out, what):
    t = Maison(out, 'miroir ' + what)
    g, m = t.g, t.m
    if what == 'bague':
        t.ring(EASTER)
        m[ROOM_EF] |= 0x10          # (la salle secrète déjà vue : la porte tout de suite)
    if what == 'caméléon':
        t.ring(CAMELEON)
        for i, v in enumerate(TUNIQUE):
            m[Game.symbol('wBalladeTunicRGB')[1] + i] = v
    t.arrive(MARINE, 0x57)
    g.w(100)
    oam, pal = Game.symbol('wOam')[1], Game.symbol('w2TilesetSprPalettes')
    door = m[t.mirror() + 0x33]
    t.check(door == (what == 'bague'), 'une porte' if door else 'un miroir')
    t.shoot('au repos')
    want = bytes(m[pal[0] or 2, pal[1] + 7 * 8 + i] for i in range(8))
    for way, x in (('right', 0x90), ('left', 0x10)):
        g.goto(0x58, x)
        here, bad, both = g.where(), [], 0
        g.pb.button_press(way)
        for k in range(75):
            g.w(1)
            # les palettes des sprites visibles : le miroir (ses tuiles), Tarkin, Link
            slot = t.mirror()
            used = {m[oam + 4 * i + 3] & 7 for i in range(40) if 0 < m[oam + 4 * i] < 0x9f}
            now = bytes(m[pal[0] or 2, pal[1] + 7 * 8 + i] for i in range(8))
            if slot and m[slot + 4] and (m[slot + 0x1b] & 7 != 7 or now != want):
                bad.append((k, m[slot + 0x1b], now.hex()))
            both += 6 in used and 7 in used
            if k % 12 == 6:
                t.shoot('%s %d' % (way, k))
        g.pb.button_release(way)
        g.settled()
        g.w(60)
        g.text_through()
        t.check(g.where() != here and not bad, 'vers %s : le miroir garde ses couleurs (%d images avec Tarkin) %s' % (
            'la droite' if way == 'right' else 'la gauche', both, bad[:2]))
        if what == 'caméléon':
            tunic = m[Game.symbol('wBalladeTunic')[1]] & 15
            slot = t.mirror()
            t.check(tunic not in (0, 6 if g.where() == TARKIN else 7) and tunic < 8, 'la tunique a sa palette à elle (%d)' % tunic)
    t.check(t.mirror() and m[t.mirror() + 0x33] == (what == 'bague'), 'de retour : %s' % ('la porte' if what == 'bague' else 'le miroir'))
    t.shoot('de retour')
    return t.end()


def furniture(out):
    t = Maison(out, 'meubles')
    g, m = t.g, t.m

    def look(route, way, want, what):
        g.route(*route)
        g.hold(way, 10)
        g.press('a', 6)
        ok = g.wait_text(60)
        t.check(ok and g.text in want, '%s (%04x, y %02x x %02x)' % ((what, g.text) + g.link()))
        g.w(60)
        t.shoot(what)
        if g.text == 0x5cd0:
            g.choose(1, 2)              # (« Jouer ? » : non)
        g.text_through()
        g.w(20)
        t.check(not m[DISABLED] and not m[TEXT_ACTIVE], 'Link a la main')

    t.arrive(MARINE, 0x55)
    look(((3, 6), (3, 7), (2, 7)), 'up', (0x5be7,), 'la commode')
    look(((3, 7), (3, 8), (2, 8)), 'up', (0x5be9,), 'la caisse')
    look(((4, 6), (4, 2)), 'down', (0x5bea,), 'la table')
    t.arrive(TARKIN, 0x55)
    look(((5, 1),), 'down', (0x5be8,), 'la jarre')
    look(((5, 6),), 'up', tuple(range(0x5c0f, 0x5c14)) + (0x5cd3,), 'Tarkin')
    look(((5, 5), (2, 5), (2, 6)), 'up', (0x5cd0,), "la borne d'arcade")
    return t.end()


def marine(out):
    t = Maison(out, 'marine')
    g, m = t.g, t.m
    follower = lambda: [p for p in range(0xd040, 0xe000, 0x100) if m[p] and m[p + 1] == 0xeb and m[p + 2] == 0x19]
    walls = Game.symbol('wRoomCollisions')[1]
    for room, pos, what in ((MARINE, 0x55, 'par sa porte'), (TARKIN, 0x54, 'par chez Tarkin')):
        t.arrive(ILE, 0x44)
        m[FOLLOW] = 1
        g.warp(*room, pos)
        g.w(60)
        if room == TARKIN:
            g.text_through()
            t.check(m[FOLLOW] == 1 and len(follower()) == 1, '%s : elle entre chez Tarkin avec Link' % what)
            t.shoot(what)
            g.goto(0x58, 0x0c)
            g.pb.button_press('left')
            for k in range(70):
                g.w(1)
                if k in (24, 34, 44, 54):
                    t.shoot('%s %d' % (what, k))
            g.pb.button_release('left')
        g.settled()
        t.check(g.wait_text(200) and g.text == 0x5b25 and g.where() == MARINE, '%s : « Je reste un peu ici » (%04x)' % (what, g.text))
        g.w(50)
        t.shoot(what)
        g.text_through()
        g.w(60)
        her = follower()
        y, x = (m[her[0] + 0x0b], m[her[0] + 0x0d]) if her else (0, 0)
        t.check(m[FOLLOW] == 0 and len(her) == 1, '%s : elle reste chez elle' % what)
        t.check(her and 0x10 < y < 0x78 and 8 < x < 0x98 and m[walls + (y & 0xf0) + (x >> 4)] != 0x0f,
                '%s : pas dans un mur (y %02x x %02x)' % (what, y, x))
        t.check(abs(g.link()[0] - y) + abs(g.link()[1] - x) >= 0x0c, '%s : pas sur Link' % what)
        t.shoot('%s, après' % what)
        g.hold('down', 10)
        t.check(not m[DISABLED], '%s : Link a la main' % what)
    t.arrive((1, 0x5c), 0x55)
    t.check(any(m[p] and m[p + 1] == 0xeb and m[p + 2] == 0x14 for p in range(0xd040, 0xe000, 0x100)), 'elle est de nouveau sur sa plage')
    return t.end()


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    what = sys.argv[2:] or ['portes', 'miroir', 'meubles', 'marine']
    jobs = [(doors, out)] * ('portes' in what) + [(furniture, out)] * ('meubles' in what) + [(marine, out)] * ('marine' in what)
    jobs += [(mirror, out, k) for k in ('sans bague', 'bague', 'caméléon') if 'miroir' in what]
    bad, shots = 0, []
    with cf.ProcessPoolExecutor(6) as pool:
        for f in [pool.submit(*j) for j in jobs]:
            lines, s = f.result()
            shots += s
            bad += sum(x.startswith('RATÉ') for x in lines)
            print('\n'.join(lines), flush=True)
    sheet(shots, os.path.join(out, 'planche.png'), cols=8)
    print('\nTout est bon.' if not bad else '\n%d problème(s)' % bad)
    sys.exit(bad > 0)


if __name__ == '__main__':
    main()
