"""Test de la piscine de Marine (1:6c) et du hamac de Zelda (1:5c) : code/ages/balladePiscine.s, tools/make_piscine.py.

- la nage : plus de monstres ; Link entre dans l'eau par la margelle, à chaque colonne, va dans les quatre coins et
  ressort tout seul ; les bords l'arrêtent ; les passages vers les autres écrans ; sans rêve cassé dans le Songe (0:6c) ;
- le menu de Marine (1:5c), dans les cinq langues : « Piscine » ; fondu ; Link et Marine sur leurs bouées, une seule Marine ;
  sa vie se remplit ; les phrases, une à la fois, toutes différentes ; A ou B : on sort, au bord, Link a la main ;
  Marine est de nouveau au volley ; « Rien », « Viens! », « Volley », « Parler » font comme avant ;
- quand Marine suit Link : A devant les bouées ; Non : rien ; Oui : pareil, et elle le suit encore après ;
- jamais plus de dix sprites sur une ligne pendant la baignade ;
- Zelda : pas de hamac tant qu'elle n'est pas venue ; dans son hamac, solide, elle se balance et remplit son carnet de
  picross ; quand on lui parle, le hamac s'arrête, elle le pose, salue et cligne des yeux ; après chaque
  texte et chaque écran (musiques, picross, leçon, ocarina), elle reprend sa lecture ; jamais plus de dix sprites
  sur une ligne, même quand Marine suit Link à côté d'elle ;
  « Rien », la liste des musiques, le carnet de picross : on revient devant elle ; ses répliques ; le téléphone dit où
  elle est ; pendant le volley, elle est arbitre ; après, de nouveau au hamac.

Usage : python tools/test_piscine.py DOSSIER_CAPTURES [nage|scene|langues|suivre|hamac]...   (ROM=chemin pour une autre ROM)
"""
import concurrent.futures as cf
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import langue  # noqa: E402
from debug_menu import GLOBAL_FLAGS, HEALTH, MAX_HEALTH, MENU_ACTIVE_STATE, MENU_TYPE, MENU_VOYAGE, PALETTE_THREAD, SELECTED_POSITION, TEXT_ACTIVE, TREASURES, Game  # noqa: E402

PARTS = ('nage', 'scene', 'langues', 'suivre', 'hamac')
STATE, FOLLOW, MUSIC, SELECTED = 0xc5ac, 0xc4bf, 0xcc35, 0xcba5
DISABLED, MENU_OFF = 0xcc8a, 0xcc02
NOCTAMBULE = 0xcde6                         # wBalladeNoctambule : ce qui reste avant le réveil
FIN, ZELDA, LESSON = 0x5d, 0x66, 0x6c
FLIPPERS = 0x2e
ISLAND = 0x44                               # la musique de l'île
ARRIVED, ISLAND_MARINE, SHELL, UMPIRE, FOLLOWER = 0x24, 0x14, 0x15, 0x2d, 0x19
RINGS, IN_POOL, RING, HAMMOCK = 0x3b, 0x3c, 0x3d, 0x3e
CHATS = range(0x5c17, 0x5c1f)
OCARINA = 0x12
# Zelda dans son hamac : on lui parle, où elle en est (0 : elle lit, 7 et 8 : elle écoute), sa lecture, son image
SPOKEN, GREETING, STORY, IMAGE = 0x3a, 0x3b, 0x3d, 0x1e


class Pool:
    def __init__(self, out, part, lang='fr'):
        self.out, self.part, self.lang, self.bad = out, part, lang, 0
        self.g = g = Game(lang=lang)
        g.level(1, 'Ville', lang)
        g.text_through()
        self.flag(FIN, True)
        self.flag(ZELDA, True)
        g.m[TREASURES + FLIPPERS // 8] |= 1 << FLIPPERS % 8

    def check(self, ok, what):
        print('%s %s : %s' % ('ok   ' if ok else 'RATÉ ', self.lang, what), flush=True)
        if not ok:
            self.bad += 1
            self.shot('rate_%02d' % self.bad)
            print('      ', self.g.describe(), flush=True)
        return ok

    def shot(self, name):
        self.g.shot(os.path.join(self.out, '%s_%s_%s.png' % (self.part, self.lang, name)))

    def shot_choices(self, name):
        """Les choix, écrits jusqu'au dernier (les pages d'avant défilent avec A)."""
        g = self.g
        for _ in range(12):
            if g.wait_until(lambda: g.options_shown() and g.m[SELECTED_POSITION], 60):
                break
            g.press('a', 4)
        g.w(120)
        self.shot(name)

    def flag(self, n, on):
        m, a = self.g.m, GLOBAL_FLAGS + n // 8
        m[a] = m[a] | 1 << n % 8 if on else m[a] & ~(1 << n % 8) & 255

    def objects(self, subid):
        m = self.g.m
        return [p for p in range(0xd040, 0xe000, 0x100) if m[p] and m[p + 1] == 0xeb and m[p + 2] == subid]

    def warp(self, room, pos, group=1):
        g = self.g
        g.warp(group, room, pos)
        g.settled()
        g.w(40)
        g.text_through()

    def talk(self, p, dy=14):
        """Sous un personnage, A : son texte."""
        g, m = self.g, self.g.m
        m[0xd00b], m[0xd00d] = m[p + 0x0b] + dy, m[p + 0x0d]
        g.w(4)
        g.face('up')
        g.press('a', 10)
        g.wait_text(60)
        return g.text

    def free(self):
        """Link a la main : il marche."""
        g, m = self.g, self.g.m
        x = m[0xd00d]
        g.hold('left', 14)
        return m[0xd00d] < x and not m[DISABLED] and not m[MENU_OFF]

    def crowded(self):
        """Le plus grand nombre de sprites sur une ligne de l'écran."""
        m = self.g.m
        ys = [m[0xfe00 + 4 * k] - 16 for k in range(40) if 0 < m[0xfe00 + 4 * k] < 160]
        return max(sum(y <= line < y + 16 for y in ys) for line in range(144))

    # --- la baignade, commencée (le fondu) ---
    def bathe(self, follow, phrases=3, button='b'):
        g, m = self.g, self.g.m
        m[HEALTH] = 4
        ok = g.wait_until(lambda: g.where() == (1, 0x6c) and self.objects(IN_POOL) and not m[PALETTE_THREAD], 400)
        self.check(ok and m[STATE] == (0x21 if follow else 0x20), 'on est dans la piscine (état $%02x)' % m[STATE])
        rings = self.objects(RING)
        her = self.objects(IN_POOL)
        self.check(len(her) == 1 and len(rings) == 2 and not self.objects(FOLLOWER) and not self.objects(ISLAND_MARINE),
                   'une seule Marine, deux bouées')
        g.w(50)
        self.check(m[0xd004] == 8 and m[MENU_OFF] and m[DISABLED], 'Link ne fait que flotter')
        self.shot('dans_l_eau')
        self.check(m[HEALTH] == m[MAX_HEALTH], 'sa vie se remplit (%d)' % m[HEALTH])
        seen, crowd, places = [], 0, set()
        for n in range(phrases + 1):
            for _ in range(900):
                g.w(1)
                crowd = max(crowd, self.crowded())
                places.add((m[0xd00b], m[0xd00d]))
                if m[TEXT_ACTIVE]:
                    break
            seen.append(g.text)
            g.w(70)
            self.shot('phrase_%d' % n)
            for _ in range(40):
                if not m[TEXT_ACTIVE]:
                    break
                g.press('a', 12)
        self.check(seen[0] == 0x5c16 and all(t in CHATS for t in seen[1:]) and len(set(seen)) == len(seen),
                   'Marine parle : ' + ' '.join('%04x' % t for t in seen))
        self.check(crowd <= 10, 'au plus %d sprites sur une ligne' % crowd)
        self.check(len(places) == 8, 'il flotte (%d places)' % len(places))
        self.check(m[STATE] in (0x20, 0x21) and m[MUSIC] == ISLAND, "la musique de l'île ($%02x)" % m[MUSIC])
        for key in ('up', 'start', 'select', 'right'):
            g.press(key, 12)
        self.check(m[STATE] in (0x20, 0x21) and not m[TEXT_ACTIVE] and not m[MENU_TYPE], 'les autres boutons ne font rien')
        g.press(button, 20)
        self.check(g.wait_text(60) and g.text == (0x5c20 if follow else 0x5c1f), '%s : on sort (%04x)' % (button.upper(), g.text))
        g.w(60)
        self.shot('on_sort')
        while m[TEXT_ACTIVE]:
            g.press('a', 12)
        g.wait_until(lambda: m[STATE] == 0, 400)
        g.settled()
        g.w(60)
        self.shot('au_bord')
        self.check(g.where() == (1, 0x6c) and m[STATE] == 0 and g.link() == (0x48, 0x48), 'au bord de la piscine (%d, %d)' % g.link())
        self.check(len(self.objects(RINGS)) == 1 and not self.objects(RING) and not self.objects(IN_POOL), 'les bouées sont de nouveau sur le sable')
        self.check(len(self.objects(FOLLOWER)) == m[FOLLOW] == follow, 'Marine %s' % ('suit encore Link' if follow else 'est rentrée'))
        self.check(m[MUSIC] == ISLAND and self.free(), 'Link a la main')


def nage(t):
    g, m = t.g, t.g.m
    t.warp(0x6c, 0x34)
    t.shot('plage')
    t.check(not g.enemies(), 'plus de monstres')
    t.check(len(t.objects(RINGS)) == 1, 'les deux bouées sur le sable')
    swim = lambda: m[0xd00b] >= 0x50
    for col in range(3, 8):
        g.stand(4, 4)
        g.goto(None, col * 16 + 8)
        g.hold('down', 90)
        deep = g.link()
        t.shot('colonne_%d' % col)
        g.hold('up', 110)
        t.check(0x60 < deep[0] < 0x70 and m[0xd00b] < 0x4c and m[HEALTH], 'colonne %d : il nage (%d, %d), il ressort (%d, %d)' % (col, *deep, *g.link()))
    g.stand(4, 4)
    g.hold('down', 30)
    corners = []
    for key in ('left', 'down', 'right', 'up', 'left'):
        g.hold(key, 160)
        corners.append(g.link())
        t.shot('bord_' + key)
        if not swim():
            g.hold('down', 40)
    t.check(all(0x28 < x < 0x88 and y < 0x70 for y, x in corners), 'les bords : ' + ' '.join('%d,%d' % c for c in corners))
    g.hold('up', 120)
    t.check(not swim(), "sorti de l'eau")
    # du bord de la salle, tout le tour, et les passages
    g.route((4, 4), (3, 4), (0, 4))
    t.check(g.go('up', (1, 0x5c)), 'au nord : le terrain de volley')
    g.w(20)
    t.check(g.go('down', (1, 0x6c)), 'et retour')
    g.route((3, 4), (4, 4), (4, 1), (3, 1), (3, 0))
    t.check(g.go('left', (1, 0x6b)), "à l'ouest : le ponton")
    g.w(20)
    t.check(g.go('right', (1, 0x6c)), 'et retour')
    # le Songe
    for room, pos in ((0x5c, 0x34), (0x6c, 0x34)):
        t.warp(room, pos, 0)
        t.check(g.where() == (0, room), 'dans le Songe (0:%02x)' % room)
        t.shot('songe_%02x' % room)
    m[NOCTAMBULE], m[NOCTAMBULE + 1] = 0x58, 2     # (le temps de nager)
    g.stand(4, 4)
    g.hold('down', 90)
    t.shot('songe_nage')
    deep = g.link()
    g.hold('up', 110)
    t.check(deep[0] > 0x60 and not swim(), 'dans le Songe, on nage et on ressort aussi')


def ask(t, option, name=None):
    g, m = t.g, t.g.m
    ok = t.talk(t.objects(ISLAND_MARINE)[0]) == 0x5b10
    if name:
        t.shot_choices(name)
    g.choose(option, 5)
    return ok


def scene(t):
    g, m = t.g, t.g.m
    t.warp(0x5c, 0x37)
    ask(t, 4)
    g.w(40)
    t.check(m[STATE] == 0 and m[FOLLOW] == 0 and not m[TEXT_ACTIVE] and t.free(), '« Rien » : rien')
    ask(t, 1)
    t.check(g.wait_text(60) and (g.text == 0x5c4f or 0x5b19 <= g.text <= 0x5b1c), '« Parler » (%04x)' % g.text)
    g.text_through()
    ask(t, 3, 'menu')
    t.bathe(0, 8)
    t.warp(0x5c, 0x37)
    t.check(len(t.objects(ISLAND_MARINE)) == 1 and t.objects(HAMMOCK), 'Marine est de nouveau au volley')
    ask(t, 3)
    t.bathe(0, 1, 'a')
    t.warp(0x5c, 0x37)
    ask(t, 0)
    t.check(g.wait_text(60) and g.text == 0x5b11, '« Volley » : les règles (%04x)' % g.text)


def langues(t):
    g = t.g
    t.warp(0x5c, 0x37)
    ask(t, 3, 'menu')
    t.bathe(0, 8)
    p = t.objects(RINGS)[0]
    t.check(t.talk(p) == 0x5c15, 'les bouées (%04x)' % g.text)
    t.shot_choices('question')


def suivre(t):
    g, m = t.g, t.g.m
    t.warp(0x5c, 0x37)
    ask(t, 2)
    g.w(30)
    g.text_through()
    g.w(30)
    t.check(m[FOLLOW] == 1 and len(t.objects(FOLLOWER)) == 1, '« Viens! » : elle suit Link')
    t.warp(0x6c, 0x34)
    p = t.objects(RINGS)[0]
    t.check(t.talk(p) == 0x5c15, 'les bouées (%04x)' % g.text)
    t.shot_choices('question')
    g.choose(1, 2)
    g.w(40)
    t.check(m[STATE] == 0 and len(t.objects(FOLLOWER)) == 1 and t.free(), 'Non : rien')
    t.talk(p)
    g.choose(0, 2)
    t.bathe(1)
    t.warp(0x5c, 0x37)
    t.check(len(t.objects(FOLLOWER)) == 1 and not t.objects(ISLAND_MARINE), 'au volley, elle suit toujours')
    # la salle, dans tous les sens : on ne passe pas à travers les bouées, on en fait le tour
    t.warp(0x6c, 0x34)
    g.hold('right', 60)
    t.check(m[0xd00d] < 0x54, 'les bouées sont solides (x = %d)' % m[0xd00d])


def hamac(t):
    g, m = t.g, t.g.m
    t.flag(ZELDA, False)
    t.warp(0x5c, 0x34)
    t.shot('sans_zelda')
    t.check(not t.objects(HAMMOCK), "pas encore venue : les deux palmiers, pas de hamac")
    t.warp(0x5b, 0x45)
    t.check(not t.objects(0x39) and not t.objects(ARRIVED), 'devant la maison : ni bateau, ni Zelda')
    t.flag(ZELDA, True)
    t.warp(0x5b, 0x45)
    t.check(len(t.objects(0x39)) == 1 and not t.objects(ARRIVED), 'venue : son bateau est là')
    t.shot('maison')
    p = t.objects(SHELL)[0]
    m[0xd00b], m[0xd00d] = m[p + 0x0b] - 14, m[p + 0x0d]
    g.w(4)
    g.face('down')
    g.press('a', 10)
    g.choose(0, 2)
    g.wait_until(lambda: g.text == 0x5c14, 300)
    g.w(60)
    t.shot('telephone')
    t.check(g.text == 0x5c14, 'le téléphone : « dans le hamac » (%04x)' % g.text)
    g.text_through()
    t.check(t.free(), 'Link a la main')
    t.warp(0x5c, 0x34)
    zelda, = t.objects(HAMMOCK)
    look = lambda: m[zelda + SPOKEN]
    m[0xd00b], m[0xd00d] = 0x48, 0x40
    g.hold('up', 60)
    t.check(m[0xd00b] == m[zelda + 0x0b] + 14 and not look(), 'son hamac est solide, elle lit')
    t.shot('hamac')
    xs, images, steps, crowd = set(), {}, set(), 0
    for _ in range(700):
        g.w(1)
        xs.add(m[zelda + 0x0d])
        steps.add(m[zelda + STORY])
        crowd = max(crowd, t.crowded())
        image = m[zelda + IMAGE] | m[zelda + IMAGE + 1] << 8
        if image not in images:
            images[image] = len(images)
            g.w(1)                              # (l'image d'après : ses sprites sont à l'écran)
            t.shot('seule_%02d' % images[image])
    t.check(xs == {0x3f, 0x40, 0x41}, 'il se balance (%s)' % ' '.join('%02x' % x for x in sorted(xs)))
    t.check(len(images) == 9 and steps == set(range(max(steps) + 1)) and max(steps) >= 20, 'elle lit, tourne la page, écrit, réfléchit, trouve (%d images)' % len(images))
    t.check(crowd <= 10, 'au plus %d sprites sur une ligne' % crowd)

    def rests(what, limit=40):
        """Elle reprend sa lecture, le hamac repart."""
        ok = g.wait_until(lambda: not m[zelda + GREETING] and not look(), limit)
        at, xs = m[zelda + STORY], set()
        for _ in range(90):
            g.w(1)
            xs.add(m[zelda + 0x0d])
        t.check(ok and len(xs) > 1 and m[zelda + STORY] != at and not m[zelda] & 0x80, what + ' : elle reprend sa lecture, le hamac repart')

    # on lui parle, à chaque moment de sa lecture : tout de suite, son texte ; elle pose son carnet, et reste vivante
    for n in range(4):
        g.wait_until(lambda: m[zelda + STORY] == (4, 10, 18, 27)[n], 800)
        t.check(t.talk(zelda) == 0x5c5f and look(), 'on lui parle : son texte, tout de suite (%04x)' % g.text)
        seen, xs = {}, set()
        for _ in range(230):
            g.w(1)
            if m[zelda + GREETING] not in seen:
                seen[m[zelda + GREETING]] = 1
                g.w(1)
                t.shot('parle_%d_%d' % (n, m[zelda + GREETING]))
            xs.add(m[zelda + 0x0d])
        t.check({2, 3, 4, 7, 8} <= set(seen) and xs == {0x40} and m[TEXT_ACTIVE], 'elle pose son carnet, salue, cligne des yeux ; le hamac est arrêté')
        g.choose(3, 4)
        g.wait_text(60)
        g.w(40)
        t.check(m[zelda + GREETING] in (7, 8) and look(), 'sa réplique : toujours tournée vers Link')
        g.text_through()
        if n == 1:
            # tout de suite après, une autre fois : elle n'a pas fini de reprendre son carnet
            g.press('a', 4)
            t.check(g.wait_text(60) and look(), 'on lui reparle aussitôt (%04x)' % g.text)
            g.choose(3, 4)
            g.text_through()
        rests('après')
        t.check(t.free(), 'Link a la main')
    seen = set()
    said = lambda: len(seen & set(range(0x5c21, 0x5c25))) >= 2 and len(seen) > 4
    for n in range(48):
        if n >= 16 and said():
            break
        t.talk(zelda)
        up = look()
        g.choose(3, 4)
        g.wait_text(60)
        seen.add(g.text)
        if n < 2:
            g.w(50)
            t.shot('replique_%d' % n)
        up &= look()
        g.text_through()
        g.w(3 + 7 * n % 11)
        if not up or not g.wait_until(lambda: not look(), 4):
            t.check(False, 'elle ne lit pas quand on lui parle (%d), et reprend après (%d)' % (up, look()))
    t.check(said(), 'ses répliques : ' + ' '.join('%04x' % s for s in sorted(seen)))
    # la liste des musiques, puis le carnet de picross (après la leçon) : on revient devant elle
    t.flag(LESSON, True)
    here = g.link()
    for choice, name in ((0, 'musiques'), (1, 'picross'), (2, 'lecon')):
        t.talk(zelda)
        g.choose(choice, 4)
        ok = g.wait_until(lambda: m[MENU_TYPE] == MENU_VOYAGE and m[MENU_ACTIVE_STATE] == 1 and not m[PALETTE_THREAD], 300)
        g.w(30)
        t.shot(name)
        for _ in range(12):
            if name == 'lecon':
                g.press('a', 60)                # (sa phrase ; puis Start arrête la leçon)
            g.press('start' if name == 'lecon' else 'b', 10)
            if g.wait_until(lambda: not m[MENU_TYPE], 120):
                break
        ok &= not m[MENU_TYPE]
        g.w(60)
        t.shot(name + '_retour')
        g.text_through()
        g.w(10)
        t.check(ok and g.where() == (1, 0x5c) and t.objects(HAMMOCK) == [zelda] and not look(), name + ' : et retour devant elle')
        rests(name)
    t.check(t.free(), 'Link a la main (il était en %d, %d)' % here)
    # ses vingt grilles : son ocarina
    m[Game.symbol('wBalladePicross')] = 20
    t.talk(zelda)
    t.check(g.text == 0x5c99 and look(), 'ses vingt grilles : elle offre son ocarina (%04x)' % g.text)
    for _ in range(12):
        if g.has(OCARINA):
            break
        g.w(60)
        g.press('a', 20)
    g.wait_text(200)
    g.w(40)
    t.shot('ocarina')
    g.text_through()
    t.check(g.has(OCARINA), "l'ocarina")
    rests("l'ocarina", 60)
    t.check(t.free(), 'Link a la main')
    # Marine suit Link, tout à côté : tout le monde est dessiné
    ask(t, 2)
    g.w(30)
    g.text_through()
    g.w(30)
    zelda, = t.objects(HAMMOCK)
    crowd = total = 0
    for y in (0x18, 0x20, 0x28, 0x30, 0x38):
        m[0xd00b], m[0xd00d] = y, 0x68
        g.hold('right', 24)
        for _ in range(150):
            g.w(1)
            if t.crowded() > crowd:
                crowd = t.crowded()
                t.shot('marine_suit')
            total = max(total, sum(0 < m[0xfe00 + 4 * k] < 160 for k in range(40)))
    t.check(len(t.objects(FOLLOWER)) == 1 and crowd <= 10 and total < 40, 'Marine suit Link à côté : au plus %d sprites sur une ligne, %d en tout' % (crowd, total))
    t.talk(zelda)
    g.w(60)
    t.shot('marine_parle')
    t.check(m[TEXT_ACTIVE] and look(), 'elle leur parle (%04x)' % g.text)
    g.choose(3, 4)
    g.text_through()
    rests('avec Marine')
    m[FOLLOW] = 0
    t.warp(0x5c, 0x37)
    # le volley : elle est arbitre, pas dans son hamac ; après, elle y est de nouveau
    ask(t, 0)
    g.text_through()
    g.wait_until(lambda: m[STATE] == 4, 500)
    t.check(g.where() == (3, 0x2c) and len(t.objects(UMPIRE)) == 1 and not t.objects(HAMMOCK), "pendant le match : l'arbitre")
    m[0xc5ad + 1] = 4
    g.wait_until(lambda: g.where() == (1, 0x5c) or g.press('a', 4), 900)
    g.settled()
    g.w(60)
    t.check(g.where() == (1, 0x5c) and len(t.objects(HAMMOCK)) == 1 and m[STATE] == 0, 'après : de nouveau au hamac')
    t.shot('apres_volley')


def run(out, part, lang):
    t = Pool(out, part, lang)
    globals()[part](t)
    t.check(not t.g.no_room, 'toutes les planches ont de la place')
    t.g.stop()
    return t.bad


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    if len(sys.argv) == 4 and sys.argv[3] in langue.CODES:
        sys.exit(run(out, sys.argv[2], sys.argv[3]))
    parts = sys.argv[2:] or PARTS
    jobs = [(p, l) for p in parts for l in (langue.CODES if p == 'langues' else ('fr',))]

    def one(job):
        return subprocess.run([sys.executable, '-W', 'ignore', os.path.abspath(__file__), out, *job], capture_output=True, text=True, encoding='utf-8',
                              env=dict(os.environ, PYTHONUTF8='1'))

    bad = 0
    with cf.ThreadPoolExecutor(6) as pool:
        for job, done in zip(jobs, pool.map(one, jobs)):
            print('--- %s, %s' % job)
            print(done.stdout.rstrip())
            if done.returncode:
                bad += 1
                print(done.stderr[-1500:])
    print('\nTout est bon.' if not bad else '\n%d partie(s) à revoir' % bad)
    sys.exit(bool(bad))


if __name__ == '__main__':
    main()
