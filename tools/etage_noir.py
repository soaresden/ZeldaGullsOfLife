"""Jouer le 4F de la Tour Sans-Nuit, l'étage dans le noir (code/ages/balladeDark.s) : partagé par
tools/test_noir.py (l'étage seul, en détail) et tools/test_prison.py (la tour entière)."""
W3_TILES, W3_ATTRS = 0xd800, 0xdc00     # w3VramTiles, w3VramAttributes (banque 3)
W3_MAPPINGS = 0xd000                    # w3TileMappingData
LAYOUT = 0xcf00
SHOOTER, HARP, FEATHER, FLUTE = 0x0f, 0x11, 0x17, 0x0e
INV_B, EMBERS = 0xc688, 0xc6b9          # wInventoryB, wNumEmberSeeds
ROWS, COLS = 11, 15


def cell_look(g, row, col):
    """'noir', 'yeux', 'vu' (la case telle qu'elle est) ou 'faux'."""
    base = row * 0x40 + col * 2
    tiles = [g.m[3, W3_TILES + base + o] for o in (0, 1, 0x20, 0x21)]
    attrs = [g.m[3, W3_ATTRS + base + o] for o in (0, 1, 0x20, 0x21)]
    if tiles == [2] * 4 and attrs == [0x85] * 4:
        return 'noir'
    if tiles == [0x39, 0x39, 2, 2] and attrs == [0x8d, 0xad, 0x85, 0x85]:
        return 'yeux'
    m = W3_MAPPINGS + g.m[LAYOUT + row * 16 + col] * 8
    return 'vu' if tiles + attrs == [g.m[3, m + i] for i in range(8)] else 'faux'


def looks(g):
    return {(r, c): cell_look(g, r, c) for r in range(ROWS) for c in range(COLS)}


def disc(row, col):
    return {(row + a, col + b) for a in range(-2, 3) for b in range(-2, 3)
            if abs(a) + abs(b) <= 3 and 0 <= row + a < ROWS and 0 <= col + b < COLS}


def expected(g):
    """Les cases qui doivent se voir : autour de Link et des torches allumées."""
    y, x = g.link()
    out = disc(y // 16, x // 16)
    for r in range(ROWS):
        for c in range(COLS):
            if g.m[LAYOUT + r * 16 + c] == 0x09:
                out |= disc(r, c)
    return out


def picture_ok(g):
    """Le noir est où il faut, aucune case fausse."""
    want, seen = expected(g), looks(g)
    bad = [(k, v) for k, v in seen.items() if v == 'faux' or (v == 'vu') != (k in want)]
    return not bad, bad


def remove_enemies(g):
    for b in g.enemies():
        for k in range(0x40):
            g.m[b + k] = 0


def lantern(g, facing):
    """La flamme de la Lanterne, devant Link."""
    g.m[INV_B] = HARP
    g.face(facing)
    g.press('b', 10)
    g.w(110)


def labyrinth(g, check, shoot=lambda *a: None, detail=False):
    """5:c8, depuis l'arrivée (8,7) : les trois torches, la porte de l'est."""
    remove_enemies(g)
    def picture(what):
        if detail:
            g.w(60)
            ok, bad = picture_ok(g)
            check(ok, 'le noir est juste : %s %s' % (what, bad[:6]))
    picture("l'arrivée")
    # à l'ouest : (1,1), par la petite boucle
    g.route((7, 7), (7, 3), (5, 3), (5, 1), (3, 1), (3, 3), (1, 3), (1, 2))
    lantern(g, 'left')
    check(g.tile(0x11) == 0x09, 'la torche du nord-ouest (1,1)')
    picture('une torche')
    shoot('noir_torche', 'Une torche allumée éclaire son coin')
    # au milieu : (3,7)
    g.route((1, 3), (3, 3), (3, 1), (5, 1), (5, 3), (7, 3), (7, 7), (9, 7), (9, 9), (5, 9), (5, 7), (4, 7))
    lantern(g, 'up')
    check(g.tile(0x37) == 0x09, 'la torche du milieu (3,7)')
    # au sud-est : (9,13), une graine de feu par-dessus les trous
    g.route((5, 7), (5, 9), (9, 9))
    g.m[INV_B] = SHOOTER
    seeds = g.m[EMBERS]
    g.m[0xc6fb] = 0        # (wShooterSelectedSeeds : la graine choisie du Lance-Graines : le feu)
    g.face('right')
    g.press('b', 10)
    g.w(110)
    check(g.tile(0x9d) == 0x09, 'la torche du sud-est (9,13), par-dessus les trous (graines : %d -> %d)' % (seeds, g.m[EMBERS]))
    picture('les trois torches')
    shoot('noir_trois', 'Les trois torches')
    check(bool(g.m[0xcac8] & 0x80), 'les trois torches : retenues')
    check(g.tile(0x5e) == 0xa0, "la porte de l'est s'ouvre (%02x)" % g.tile(0x5e))


def to_door(g, check):
    """De (9,9) à la porte de l'est, par le nord."""
    g.route((9, 7), (7, 7), (7, 5), (1, 5), (1, 13), (3, 13), (3, 11))
    g.hold('up', 12)
    g.press('a', 30)
    g.wait_text(200)
    g.text_through()
    g.w(30)
    check(g.tile(0x2b) == 0xf0, 'le coffre du labyrinthe')
    g.route((3, 13), (5, 13))


def chasm(g, check, jump, shoot=lambda *a: None, detail=False):
    """5:c9 : une graine de feu montre l'autre bord ; le saut ; le garde endormi."""
    remove_enemies(g)
    g.route((5, 3), (2, 3))
    g.stand(2, 4)
    if detail:
        g.w(60)
        check(cell_look(g, 2, 8) == 'noir', "l'autre bord ne se voit pas")
    g.m[INV_B], g.m[0xc6fb] = SHOOTER, 0
    g.face('right')
    g.press('b', 10)
    g.w(120)
    check(g.tile(0x2a) == 0x09, "la graine de feu allume la torche de l'autre bord (2,10)")
    if detail:
        g.w(60)
        ok, bad = picture_ok(g)
        check(ok and cell_look(g, 2, 8) == 'vu', "l'autre bord se voit %s" % bad[:6])
        shoot('noir_gouffre', "L'autre bord")
    jump(2, 4, 'right', double=True, back=6)
    y, x = g.link()
    check(y // 16 == 2 and x // 16 in (8, 9), "le saut : de l'autre côté")
    g.stand(2, 9)
    g.route((5, 9), (5, 11))
    g.m[INV_B] = FLUTE
    g.press('b', 10)
    g.wait_text(400)
    g.text_through()
    g.w(60)
    g.route((5, 13))


def to_sword(g):
    """5:ca : jusque sous le coffre de l'épée (6,12)... par le nord."""
    remove_enemies(g)
    g.route((5, 3), (1, 3), (1, 5), (3, 5), (3, 9), (1, 9), (1, 11), (5, 11))
