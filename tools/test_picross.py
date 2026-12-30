"""Test des picross de Zelda (code/ages/balladePicross.s) : dans son hamac sur l'île de Marine (1:5c), elle
propose la musique, un picross, le tuto, ou rien.

- la 1re fois, sa leçon (tools/make_lecon.py) : chaque étape, ses phrases, les cases en jaune ; elle refuse
  une autre case ou l'autre bouton, et râle ; un bouton tenu ne déborde pas ; la Triforce devient d'or ;
  Start : on arrête ; à la fin, le carnet ; ensuite Picross mène droit au carnet, et Tuto la refait sans
  toucher à la grille en cours ; au retour, la mémoire vidéo est comme avant ;
- le carnet, tuile par tuile : les sprites des grilles finies, le numéro de la prochaine, « ? » pour les
  autres ; la croix fait le tour ; une carte fermée ne s'ouvre pas ; B ou Start : l'île ;
- plusieurs grilles commencées sont gardées, chacune avec ses cœurs, un crayon sur sa carte ; une grille
  finie se refait : rien ne change (le compte, l'ocarina, les compliments de Zelda) ;
- la grille à l'écran : les bons chiffres, les bonnes cases ;
- A noircit et efface, B met une croix et l'efface, bouton tenu : on continue ; les chiffres d'une ligne
  juste pâlissent, et chaque chiffre dont le bloc est fini, entre deux croix ou le bord ; Start : le carnet, la
  grille est gardée ;
- les 20 grilles, jouées au bouton : le sprite apparaît, avec son nom ; A : le carnet, sur la suivante ; la
  20e : l'île, Zelda félicite Link, et lui offre son ocarina (la suite : tools/test_ocarina.py) ;
- trois cœurs : noircir une case blanche en coûte un (l'écran tremble, une croix à la place, Zelda surgit,
  puis la grille revient telle quelle) ; au troisième, sa phrase, et on recommence ; pareil dans le tuto ;
- la musique : sa berceuse ; Select, dans le carnet ou le tuto : la liste, on choisit, B : retour à la même carte ; l'île
  garde la sienne ; la fois suivante, la chanson choisie ; « Comme d'habitude » : la berceuse ;
- les indices : Select, dans une grille, trois fois : Zelda cligne de l'œil et noircit la case qui aide le plus (d'abord
  une noire marquée d'une croix) ; les trois icônes, la grille gardée, une grille finie par un indice ;
- la flèche : après 20 secondes sans rien poser, sur la première ligne où il y a quelque chose à trouver ; les 20 grilles
  se résolvent en la suivant.

Usage : python tools/test_picross.py DOSSIER [en|fr|pt|de|es] [grilles|coeurs|carnet|indices|fleche]...   (ROM=chemin pour une autre ROM)
"""
import concurrent.futures as cf
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_lecon as M  # noqa: E402
import make_picross as P  # noqa: E402
import langue  # noqa: E402
from debug_menu import GLOBAL_FLAGS, Game, MENU_ACTIVE_STATE, MENU_TYPE, MENU_VOYAGE, PALETTE_THREAD, TEXT_ACTIVE, sheet  # noqa: E402
from test_musiques import DISABLED, ILE, MUSIC, VOLUME, Test, sym  # noqa: E402

LEVEL, CURSOR, MODE, DONE = 0xcbb3, 0xcbb4, 0xcbbf, 0xc5bf
ALBUM = 15              # (le mode du carnet)
LESSON, FACE = 0xcbc1, 0xcbc2
BANK, GRID = Game.symbol('w5BalladePicross')
LESSON_GRID = Game.symbol('w5BalladeLecon')[1]
KEPT = Game.symbol('w5BalladePicrossKept')
LESSON_FLAG = 0x6c
LINK = 0xd000
LIVES, SONG, HINTS = 0xf2, 0xf5, 0xf9
TIMER = LEVEL + 13
BERCEUSE = 0x08


def finished(solution, now):
    """Les blocs d'une ligne qui sont finis et fermés : un vrai ou faux par chiffre."""
    n, out, x = len(solution), [], 0
    while x < n:
        if not solution[x]:
            x += 1
            continue
        end = x
        while end < n and solution[end]:
            end += 1
        out.append(all(v == 1 for v in now[x:end]) and (x == 0 or now[x - 1] == 2) and (end == n or now[end] == 2))
        x = end
    return out


class Picross(Test):
    def ready(self, mode):
        """Attendre un écran (son numéro de mode), et la fin du fondu."""
        g, m = self.g, self.g.m
        ok = g.wait_until(lambda: m[MODE] == mode, 300)
        g.w(30)             # (l'écran s'éteint pendant qu'on charge : le fondu ne repart qu'après)
        ok &= g.wait_until(lambda: not m[PALETTE_THREAD], 300)
        g.w(4)
        return ok and m[MODE] == mode

    def pick(self, n):
        """Dans le carnet : aller sur une carte."""
        g, m = self.g, self.g.m
        for _ in range(20):
            if m[LEVEL] == n:
                break
            there, here = divmod(n, 5), divmod(m[LEVEL], 5)
            g.press('down' if there[0] > here[0] else 'up' if there[0] < here[0] else 'right' if there[1] > here[1] else 'left', 2)
            g.w(4)
        return m[LEVEL] == n

    def play(self, n):
        """Dans le carnet : jouer une grille."""
        ok = self.pick(n)
        self.g.press('a', 3)
        return ok and self.ready(0)

    def open_grid(self, n=None):
        """Zelda, Picross, le carnet, la grille n (ou celle qui est choisie : la prochaine)."""
        return self.open() and self.g.m[MODE] == ALBUM and self.play(self.g.m[LEVEL] if n is None else n)

    def to_album(self):
        """Start : de la grille au carnet."""
        self.g.press('start', 3)
        return self.ready(ALBUM)

    def pixels(self, at, bank):
        data = [self.g.m[bank, at + i] for i in range(16)]
        return [(data[i // 8 * 2] >> (7 - i % 8) & 1) + 2 * (data[i // 8 * 2 + 1] >> (7 - i % 8) & 1) for i in range(64)]

    def album_drawn(self, count, started=()):
        """Le carnet, tuile par tuile : les cartes et leurs palettes, les lignes, le cadre, les crayons."""
        m = self.g.m
        pictures, numbers, mark, sides = self.cards
        for n in range(P.COUNT):
            state = 0 if n < count else 1 if n == count else 2
            pal = (P.CARDS[n], P.NEXT, P.LOCKED)[state]
            middle, side = (pictures[n], numbers[n], mark)[state], sides[state]
            for y in range(3):
                for x in range(4):
                    t, attr = self.tile(n % 5 * 4 + x, 2 + n // 5 * 3 + y)
                    if attr != (8 | pal | (0x20 if x == 3 else 0)):
                        return False
                    if self.pixels(0x8000 + t * 16 if t >= 0x80 else 0x9000 + t * 16, 1) != list(side[y] if x in (0, 3) else middle[y * 2 + x - 1]):
                        return False
        here = m[LEVEL]
        for row, line, (_, bank, pal) in zip((0, 14, 16), (22, here if here < count else 20 if here == count else 21, 23), P.LINES.values()):
            for i in range(40):
                t, attr = self.tile(i % 20, row + i // 20)
                if attr != bank << 3 | pal or self.pixels(0x8000 + t * 16 if t >= 0x80 else 0x9000 + t * 16, bank) != list(self.words[line][i]):
                    return False
        sprites = [tuple(m[0xfe00 + i:0xfe04 + i]) for i in range(0, 160, 4) if 0 < m[0xfe00 + i] < 160]
        place = lambda n: (16 + 16 + n // 5 * 24, 8 + n % 5 * 32)
        pencils = {(y - P.PENCIL[1], x - P.PENCIL[0]) for y, x, t, _ in sprites if t == P.PENCIL_TILE}
        corner = [(y, x) for y, x, t, a in sprites if t == P.CORNER_TILE and a == 0]
        return pencils == {place(n) for n in started} and len(corner) == 1 and max(
            abs(a - b) for a, b in zip(corner[0], place(here))) <= 1

    def open(self, choice=1):
        g, m = self.g, self.g.m
        self.talk()
        g.choose(choice, 4)
        ok = g.wait_until(lambda: m[MENU_TYPE] == MENU_VOYAGE, 100)
        g.w(16)             # (l'écran s'éteint, le fondu repart)
        ok &= g.wait_until(lambda: m[MENU_ACTIVE_STATE] == 1 and not m[PALETTE_THREAD], 300)
        g.w(4)
        return ok

    def close(self):
        """Retour sur l'île ; d'une grille, en passant par le carnet."""
        g, m = self.g, self.g.m
        if m[MODE] != ALBUM and not m[LESSON]:
            self.to_album()
        g.press('b' if m[MODE] == ALBUM else 'start', 10)
        g.wait_until(lambda: not m[MENU_TYPE], 300)
        g.w(40)
        g.text_through()

    def lives(self):
        return self.g.m[BANK, (LESSON_GRID if self.g.m[LESSON] else GRID) + LIVES]

    def zelda_drawn(self):
        """La grande Zelda, à droite, tuile par tuile (son visage du moment)."""
        m = self.g.m
        tiles, _, maps, _, _, _ = self.zelda_art
        for y in range(M.FH):
            for x in range(M.FW):
                n, attr = maps[m[FACE]][y][x]
                t, a = self.tile(M.AT + x, y)
                at = 0x8000 + t * 16 if t >= 0x80 else 0x9000 + t * 16
                data = [m[1, at + i] for i in range(16)]
                now = [(data[i // 8 * 2] >> (7 - i % 8) & 1) + 2 * (data[i // 8 * 2 + 1] >> (7 - i % 8) & 1) for i in range(64)]
                if a != attr or now != list(tiles[n]):
                    return False
        return True

    def lesson_cell(self, x, y):
        return self.g.m[BANK, LESSON_GRID + y * 16 + x]

    def lesson_drawn(self, step):
        """La petite grille, tuile par tuile : les cases, le jaune, les chiffres ; et Zelda."""
        m, h, w = self.g.m, len(M.GRID), len(M.GRID[0])
        put, cells, shown = M.STEPS[step - 1][2:]
        gx, gy = M.AT - w, 2 + (M.FH - 2 - h) // 2
        grid = [[int(c == 'x') for c in r] for r in M.GRID]
        for y in range(h):
            for x in range(w):
                v = self.lesson_cell(x, y)
                want = P.BASE + P.CELLS + 4 * v + (x % 5 == 4) + 2 * (y % 5 == 4), 4 if (x, y) in cells and shown and v != put else 5
                if self.tile(gx + x, gy + y) != want:
                    return False
        now = [[self.lesson_cell(x, y) for x in range(w)] for y in range(h)]
        lines = [(grid[y], now[y], y == m[CURSOR] >> 4, [(gx - 2 + i, gy + y) for i in range(2)]) for y in range(h)]
        lines += [([r[x] for r in grid], [r[x] for r in now], x == m[CURSOR] & 15, [(gx + x, gy - 2 + i) for i in range(2)]) for x in range(w)]
        if not all(self.clues_drawn(*line) for line in lines):
            return False
        return self.zelda_drawn()

    def hear(self, text):
        """Elle dit ce texte ; on l'écoute jusqu'au bout. Sa bouche a bougé."""
        g, m = self.g, self.g.m
        ok = g.wait_until(lambda: m[TEXT_ACTIVE] and g.text == 0x5c00 + text, 300)
        faces, lines = set(), 0
        while m[TEXT_ACTIVE] and g.text == 0x5c00 + text and lines < 60:
            for _ in range(20):
                g.w(2)
                faces.add(m[FACE])
            g.press('a', 3)
            lines += 1
        g.w(4)
        return ok and len(faces) > 1

    def lesson(self, shots=False):
        """La leçon, du début à la fin ; vrai si tout va bien."""
        g, m, good = self.g, self.g.m, True
        for n, (text, wrong, put, cells, shown) in enumerate(M.STEPS, 1):
            ok = g.wait_until(lambda: m[MODE] == 6 and m[LESSON] == n, 300)
            g.w(90)
            if shots:
                self.shoot('l%d_texte' % n, 'la leçon, %d' % n)
            ok &= self.hear(text)
            if not cells:
                good &= self.check(ok, 'la leçon, étape %d : elle parle' % n)
                continue
            ok &= m[MODE] == 7 and self.lesson_drawn(n) and (not shown or (m[CURSOR] & 15, m[CURSOR] >> 4) == cells[0])
            # l'autre bouton, puis une case qu'elle ne demande pas : refusés, elle râle ; noircir une blanche
            # (seulement quand elle veut des croix : deux fois en tout) coûte un cœur
            left = [(x, y) for y in range(4) for x in range(7) if (x, y) not in cells and not self.lesson_cell(x, y)
                    and (put == 2 or M.GRID[y][x] == 'x')]
            for button, cell in [('b' if put == 1 else 'a', cells[0])] + [('a' if put == 1 else 'b', c) for c in left[:1]]:
                before, lives = bytes(m[BANK, LESSON_GRID:LESSON_GRID + 64]), self.lives()
                self.go(*cell)
                g.press(button, 3)
                g.w(3)
                if button == 'a' and put == 2:
                    ok &= m[MODE] == 11 and self.lives() == lives - 1
                    ok &= g.wait_until(lambda: m[MODE] == 9, 60)
                else:
                    ok &= self.lives() == lives
                ok &= m[MODE] == 9 and M.FACES[m[FACE]] in ('rale', 'gronde') and g.text == 0x5c00 + wrong
                g.w(60)
                if shots and n in (2, 3):
                    self.shoot('l%d_rate' % n, 'raté')
                g.text_through()
                g.w(4)
                ok &= m[MODE] == 7 and bytes(m[BANK, LESSON_GRID:LESSON_GRID + 64]) == before and self.lesson_drawn(n)
            good &= self.check(ok, 'la leçon, étape %d : elle explique, et refuse le reste' % n)
            # le bouton tenu : d'une case à l'autre, sans déborder
            button, ok = 'a' if put == 1 else 'b', True
            self.go(*cells[0])
            g.pb.button_press(button)
            g.w(3)
            for a, b in zip(cells, cells[1:]):
                if abs(a[0] - b[0]) + abs(a[1] - b[1]) > 2:
                    g.pb.button_release(button)
                    g.w(3)
                self.go(*b)
                if self.lesson_cell(*b) != put:
                    g.pb.button_press(button)
                    g.w(3)
            g.pb.button_release(button)
            g.w(6)
            black = {c for s in M.STEPS[:n] if s[2] == 1 for c in s[3]}
            crosses = {c for s in M.STEPS[:n] if s[2] == 2 for c in s[3]}
            now = {(x, y): self.lesson_cell(x, y) for y in range(4) for x in range(7)}
            ok &= {c for c, v in now.items() if v == 1} == black and {c for c, v in now.items() if v == 2} == crosses
            ok &= m[MODE] == 8 and m[FACE] == M.FACES.index('clin') and self.lesson_drawn(n)
            if shots:
                self.shoot('l%d_bien' % n, 'bien')
            good &= self.check(ok, 'la leçon, étape %d : posé' % n)
        # le fondu, puis le carnet
        ok = self.ready(ALBUM) and not m[LESSON]
        return self.check(ok, 'la leçon mène au carnet') and good

    def clues_drawn(self, solution, now, here, places):
        """Les chiffres d'une ligne, et leurs palettes : pâles si la ligne est juste, ou leur bloc fini."""
        clue = P.runs(solution)
        blank = len(places) - len(clue)
        right = [int(v == 1) for v in now] == list(solution)
        pale = [right] * len(clue) if right else finished(solution, now)
        self.pale += sum(pale) if not right else 0
        return all(self.tile(*p) == (P.BASE + P.DIGITS + k, 1 + ok + 2 * here) for p, k, ok in zip(places[blank:], clue, pale, strict=True)) and all(
            self.tile(*p)[0] == P.BASE + P.BLANK and self.tile(*p)[1] in (1 + 2 * here, 2 + 2 * here) for p in places[:blank])

    def cell(self, x, y):
        return self.g.m[BANK, GRID + y * 16 + x]

    def tile(self, tx, ty):
        at = 0x9800 + ty * 32 + tx
        return self.g.m[0, at], self.g.m[1, at]

    def drawn(self, n):
        """L'écran, tuile par tuile : les chiffres et leurs couleurs, les cases."""
        d, m = P.level(n), self.g.m
        cx, cy = m[CURSOR] & 15, m[CURSOR] >> 4
        now = [[self.cell(x, y) for x in range(d['w'])] for y in range(d['h'])]
        for y in range(d['h']):
            for x in range(d['w']):
                want = P.BASE + P.CELLS + 4 * now[y][x] + (x % 5 == 4) + 2 * (y % 5 == 4)
                if self.tile(d['gx'] + x, d['gy'] + y) != (want, 5):
                    return False
        lines = [(d['grid'][y], now[y], y == cy, [(d['gx'] - d['left'] + i, d['gy'] + y) for i in range(d['left'])]) for y in range(d['h'])]
        lines += [([r[x] for r in d['grid']], [r[x] for r in now], x == cx, [(d['gx'] + x, d['gy'] - d['top'] + i) for i in range(d['top'])])
                  for x in range(d['w'])]
        self.pale = 0
        if not all(self.clues_drawn(*line) for line in lines):
            return False
        return [self.tile(i, 0)[0] for i in range(3)] == [P.BASE + P.DIGITS + n + 1, P.BASE + P.SLASH, P.BASE + P.DIGITS + 20]

    def go(self, x, y):
        g, m = self.g, self.g.m
        for _ in range(40):
            cx, cy = m[CURSOR] & 15, m[CURSOR] >> 4
            if (cx, cy) == (x, y):
                return
            g.press('right' if cx < x else 'left' if cx > x else 'down' if cy < y else 'up', 2)
            g.w(2)

    def solve(self, n, leave=0):
        """Noircir la solution, une suite à la fois, le bouton tenu ; leave : s'arrêter avant la fin."""
        g, m, d = self.g, self.g.m, P.level(n)
        todo = [(y, x) for y, r in enumerate(d['grid']) for x, v in enumerate(r) if v]
        for y, x in todo[:len(todo) - leave]:
            if self.cell(x, y) == 1:
                continue
            self.go(x, y)
            g.pb.button_press('a')
            g.w(3)
            while x + 1 < d['w'] and d['grid'][y][x + 1] and (y, x + 1) in todo[:len(todo) - leave]:
                x += 1
                g.press('right', 2)
                g.w(2)
            g.pb.button_release('a')
            g.w(3)

    def picture(self, n):
        d = P.level(n)
        for y in range(18):
            for x in range(20):
                if y > 15:
                    want = ((P.BASE + M.HINT + (y - 16) * 20 + x) & 255, 0x0e)
                else:
                    want = (P.BASE + P.SOLID + (d['picture'][y][x - 2] if 2 <= x < 18 else 0), 7)
                if self.tile(x, y) != want:
                    return False
        bank, base = sym('picrossNames' + self.lang.capitalize())
        base += n * 640
        return all(self.g.m[1, 0x9300 + i:0x9300 + i + 15] == self.g.m[bank, base + i:base + i + 15] for i in range(0, 640, 16))


def new(out, lang):
    t = Picross(out, lang)
    t.zelda_art, t.pale = M.portrait(), 0
    t.cards = P.cards([P.level(n) for n in range(P.COUNT)])
    t.words = P.names(lang.capitalize())
    return t


def play(out, lang):
    t = new(out, lang)
    g, m = t.g, t.g.m
    seen = lambda: m[GLOBAL_FLAGS + (LESSON_FLAG >> 3)] >> (LESSON_FLAG & 7) & 1
    t.check(not any(m[BANK, GRID:GRID + 256]), 'la place de la grille est vide')
    t.check(t.talk() == 0x5c5f, 'Zelda présente son carnet (%04x)' % g.text)
    g.w(100)
    t.shoot('0_carnet', 'son carnet')
    for _ in range(12):
        if not g.wait_until(lambda: g.options_shown() >= 4, 90):
            g.press('a', 4)
    g.w(60)
    t.shoot('1_question', 'Zelda propose')
    g.choose(3, 4)
    g.wait_text()
    g.text_through()
    t.check(not seen(), 'pas encore de leçon')
    g.w(60)
    video = [bytes(m[b, 0x8000:0x9800]) for b in (0, 1)]
    t.check(t.open() and m[LESSON] == 1 and seen(), 'Picross, la 1re fois : la leçon')
    t.lesson(shots=True)
    t.check(m[LEVEL] == 0 and t.album_drawn(0), 'le carnet : une grille à faire, les autres fermées')
    t.shoot('l9_carnet', 'le carnet, tout neuf')
    t.check(t.play(0) and m[LEVEL] == 0 and t.drawn(0), "la 1re grille est à l'écran")
    t.close()
    # (sauf les lettres des textes, et l'eau, animée)
    now = [bytes(m[b, 0x8000:0x9800]) for b in (0, 1)]
    changed = [(b, 0x8000 + i) for b in (0, 1) for i in range(0, 0x1800, 16) if video[b][i:i + 16] != now[b][i:i + 16]
               and not (0x1200 <= i if b == 0 else 0x840 <= i < 0x940)]
    # (et ceux que rien ne montre à l'écran)
    shown = {(m[0xfe00 + i + 3] >> 3 & 1, 0x8000 + (m[0xfe00 + i + 2] & 0xfe) * 16 + k) for i in range(0, 160, 4) for k in (0, 16)}
    shown |= {(m[1, 0x9800 + i] >> 3 & 1, 0x8000 + m[0, 0x9800 + i] * 16 + 0x1000 * (m[0, 0x9800 + i] < 0x80)) for i in range(0x800)}
    changed = [c for c in changed if c in shown]
    t.check(not changed, "l'île : tous ses dessins sont revenus (%d)" % len(changed))
    t.shoot('l8_retour', "l'île, après la leçon")
    t.check(t.open() and not m[LESSON] and m[MODE] == ALBUM and m[LEVEL] == 0 and t.album_drawn(0), 'Picross, ensuite : droit au carnet')
    t.check(t.play(0) and t.drawn(0), 'A : la grille')
    t.shoot('2_grille', 'la 1re grille')
    x, y = next((x, y) for y, r in enumerate(P.level(0)['grid']) for x, v in enumerate(r) if v)
    t.go(x, y)
    for button, want in (('a', 1), ('a', 0), ('b', 2), ('b', 0), ('b', 2), ('a', 1), ('b', 2), ('b', 0)):
        g.press(button, 3)
        g.w(4)
        t.check(t.cell(x, y) == want and t.drawn(0), '%s : %d' % (button.upper(), t.cell(x, y)))
    t.go(0, 0)
    for button, want in (('left', 0x07), ('up', 0x87), ('right', 0x80), ('down', 0x00)):
        g.press(button, 3)
        g.w(4)
        t.check(m[CURSOR] == want and t.drawn(0), '%s : la case %02x' % (button, m[CURSOR]))
    g.pb.button_press('b')
    g.w(3)
    for _ in range(9):
        g.press('right', 3)
        g.w(3)
    g.pb.button_release('b')
    g.w(4)
    t.check([t.cell(x, 0) for x in range(9)] == [2] * 8 + [0] and m[CURSOR] == 7 and t.drawn(0),
            "B tenu : des croix jusqu'au bord, pas plus loin")
    t.solve(0, leave=1)
    t.check(m[MODE] == 0 and t.drawn(0), 'une case manque : rien encore ; les lignes justes pâlissent')
    t.shoot('3_presque', 'presque')
    before = bytes(m[BANK, GRID:GRID + 0xf3])
    t.close()
    t.check(t.open(2) and m[LESSON] == 1, 'Tuto : elle la refait')
    t.hear(M.STEPS[0][0])
    t.hear(M.STEPS[1][0])
    g.press('a', 3)
    g.w(4)
    t.check(t.lesson_cell(0, 3) == 1, 'une case de la leçon')
    t.close()
    t.check(g.where() == (1, 0x5c) and not m[DISABLED], "Start : la leçon s'arrête, l'île")
    t.open(2)
    t.check(not any(m[BANK, LESSON_GRID:LESSON_GRID + 64]), 'elle recommence du début')
    t.lesson()
    t.check(t.album_drawn(0, [0]), 'le carnet : un crayon sur la grille commencée')
    t.check(t.play(0) and bytes(m[BANK, GRID:GRID + 0xf3]) == before and t.drawn(0), 'la grille en cours, comme on l\'avait laissée')
    t.close()
    t.check(g.where() == (1, 0x5c) and not m[DISABLED], "Start, puis B : retour sur l'île")
    x = m[LINK + 0x0d]
    g.hold('left', 20)
    t.check(m[LINK + 0x0d] != x, 'Link marche')
    t.shoot('4_retour', "l'île")
    g.warp(5, 0xc7, 0x55)       # la Prison : son plan (7 étages) s'écrit en WRAM 2, $dc00-$ddff
    g.settled()
    g.text_through()
    t.check(g.where() == (5, 0xc7), 'un tour en Prison')
    g.warp(1, 0x5b, 0x45)
    g.settled()
    g.warp(1, 0x5c, 0x34)
    g.settled()
    g.w(60)
    g.text_through()
    t.zelda = next(p for p in range(0xd040, 0xe000, 0x100) if m[p] and m[p + 1] == 0xeb and m[p + 2] == 0x3e)
    t.check(t.open_grid() and bytes(m[BANK, GRID:GRID + 0xf3]) == before and t.drawn(0), 'la grille est gardée, même après un donjon')
    for n in range(P.COUNT):
        ok = m[LEVEL] == n and t.drawn(n)
        if n in (5, 14, 19):
            t.solve(n, leave=30)
            ok &= t.drawn(n)
            t.shoot('5_%02d' % (n + 1), 'la grille %d' % (n + 1))
        t.solve(n)
        done = g.wait_until(lambda: m[MODE] == 3, 120)
        g.w(4)
        t.check(ok and done and m[DONE] == n + 1 and t.picture(n), 'grille %d : %s' % (n + 1, P.LEVELS[n][5]))
        if n in (5, 14, 19):
            t.shoot('6_%02d' % (n + 1), P.LEVELS[n][5])
        g.press('a', 4)
        if n < P.COUNT - 1:
            t.check(t.ready(ALBUM) and m[LEVEL] == n + 1 and t.album_drawn(n + 1), 'le carnet : %d finies, sur la suivante' % (n + 1))
            if n in (6, 18):
                t.shoot('6_carnet%02d' % (n + 1), '%d finies' % (n + 1))
            t.play(n + 1)
    g.wait_until(lambda: not m[MENU_TYPE], 300)
    g.wait_text()
    t.check(g.text == 0x5c5a, 'les 20 : Zelda félicite Link (%04x)' % g.text)
    g.w(110)
    t.shoot('7_bravo', 'les vingt')
    # (l'ocarina : tools/test_ocarina.py)
    for _ in range(20):
        g.press('a', 3)
        g.w(20)
        if g.has(0x12):
            break
    t.check(g.has(0x12) and g.global_flag(0x6d), "et lui offre son ocarina")
    g.text_through()
    g.w(30)
    t.check(t.open() and not m[LESSON] and t.album_drawn(20), 'le carnet est plein')
    t.shoot('7_plein', 'le carnet plein')
    ok = t.play(19) and t.drawn(19)
    t.solve(19)
    ok &= g.wait_until(lambda: m[MODE] == 3, 120)
    g.w(4)
    t.check(ok and t.picture(19) and m[DONE] == 20, 'la 20e, refaite : le compte ne bouge pas (%d)' % m[DONE])
    g.press('a', 3)
    t.check(t.ready(ALBUM) and m[LEVEL] == 19 and t.album_drawn(20), 'retour au carnet, sur la même')
    g.press('b', 10)
    g.wait_until(lambda: not m[MENU_TYPE], 300)
    g.w(30)
    t.check(g.text != 0x5c5a or not m[0xcba0], 'rien à fêter cette fois')
    g.text_through()
    g.stop()
    return t.lines, t.shots


def hearts(out, lang):
    """Les trois cœurs, dans une grille puis dans le tuto ; la musique, et Select."""
    t = new(out, lang)
    g, m = t.g, t.g.m
    m[GLOBAL_FLAGS + (LESSON_FLAG >> 3)] |= 1 << (LESSON_FLAG & 7)
    island = m[MUSIC]
    for level in (0, 19):
        m[DONE] = level
        t.check(t.open_grid() and t.lives() == 3 and t.drawn(level), 'la grille %d : trois cœurs' % (level + 1))
        t.check(m[MUSIC] == BERCEUSE and m[VOLUME] == 3, 'la berceuse, à plein volume')
        d = P.level(level)
        white = [(x, y) for y in range(d['h']) for x in range(d['w']) if not d['grid'][y][x]]
        black = [(x, y) for y in range(d['h']) for x in range(d['w']) if d['grid'][y][x]]
        t.go(*black[0])
        g.press('a', 3)
        g.w(4)
        # une croix sur une case noire : rien (seul noircir compte)
        t.go(*black[-1])
        g.press('b', 3)
        g.w(4)
        t.check(t.lives() == 3 and t.cell(*black[0]) == 1 and t.cell(*black[-1]) == 2, 'une bonne case, une croix : aucun cœur perdu')
        for n, cell in enumerate((white[0], white[len(white) // 2], white[-1])):
            t.go(*cell)
            before = bytearray(m[BANK, GRID:GRID + 240])
            g.press('a', 1)
            ok, shake, red, met = True, set(), set(), False
            fade = Game.symbol('w2FadingBgPalettes')
            for f in range(70):
                g.w(1)
                if m[MODE] != 11:
                    break
                shake.add(m[0xff43])
                red.add(m[fade[0], fade[1] + 48] | m[fade[0], fade[1] + 49] << 8)
                if f == 12 and level == 0 and n == 0:
                    t.shoot('8_coup', 'une faute')
                if f == 50:
                    met = t.zelda_drawn() and M.FACES[m[FACE]] in ('rale', 'gronde')
                    if level == 0 and n == 0:
                        t.shoot('8_zelda', 'elle surgit')
            before[cell[1] * 16 + cell[0]] = 2
            ok &= bytes(m[BANK, GRID:GRID + 240]) == bytes(before) and t.lives() == 2 - n
            ok &= shake == {0, 3, 253} and len(red) == 2 and met and m[0xff43] == 0
            g.w(3)
            if n < 2:
                t.check(ok and m[MODE] == 0 and t.drawn(level), "faute %d : une croix, un cœur en moins, l'écran tremble, "
                        'Zelda surgit, puis la grille revient' % (n + 1))
        t.check(ok and m[MODE] == 12 and g.text == 0x5c98 and t.zelda_drawn(), 'la 3e : perdu, elle le dit (%04x)' % g.text)
        g.w(100)
        t.shoot('8_perdu%d' % level, 'perdu')
        g.press('a', 3)
        g.w(90)
        t.shoot('8_perdu%d_2' % level, '... pas la réflexion')
        g.press('a', 3)
        g.wait_until(lambda: m[MODE] == 0, 300)
        g.w(10)         # (le fondu commence)
        g.wait_until(lambda: not m[PALETTE_THREAD], 300)
        g.w(4)
        t.check(t.lives() == 3 and not any(m[BANK, GRID:GRID + 240]) and t.drawn(level) and m[LEVEL] == level,
                'on recommence la même, vide, avec trois cœurs')
        # deux cœurs, on part, on revient : toujours deux
        t.go(*white[0])
        g.press('a', 3)
        g.w(80)
        t.close()
        t.check(m[MUSIC] == island, "Start : l'île a sa musique")
        t.check(t.open_grid() and t.lives() == 2 and t.drawn(level), 'les cœurs perdus restent perdus (%d)' % t.lives())
        t.close()
    m[DONE] = 0
    # le bouton tenu passe sur une case blanche
    t.open_grid()
    lives = t.lives()
    d = P.level(0)
    x, y = next((x, y) for y in range(d['h']) for x in range(d['w'] - 1) if d['grid'][y][x] and not d['grid'][y][x + 1])
    t.go(x, y)
    g.pb.button_press('a')
    g.w(3)
    g.press('right', 3)
    g.w(3)
    g.pb.button_release('a')
    t.check(t.cell(x, y) == 1 and t.cell(x + 1, y) == 2 and t.lives() == lives - 1, 'bouton tenu : pareil')
    g.w(80)
    # Select, dans le carnet : la liste, et retour
    def select(song):
        g.press('select', 4)
        ok = g.wait_until(lambda: m[MENU_ACTIVE_STATE] == 1 and m[0xcbc2] == 0 and g.m[0xcbb3 + 12] == 8, 300)
        g.wait_until(lambda: not m[PALETTE_THREAD], 300)
        g.w(8)
        if song == 2:
            t.shoot('9_select', 'Select')
        for _ in range(song):
            g.press('down', 5)
        g.press('a', 10)
        g.press('b', 4)
        g.w(30)
        g.wait_until(lambda: m[MENU_ACTIVE_STATE] == 1 and not m[PALETTE_THREAD], 300)
        g.w(4)
        return ok
    t.check(t.to_album() and t.pick(7), 'le carnet')
    before = bytes(m[KEPT[0], KEPT[1]:0xdfff])
    bank, base = sym('musicNumbers')
    songs = m[bank, base:base + 34]
    select(2)
    t.check(m[MODE] == ALBUM and m[LEVEL] == 7 and t.album_drawn(0, [0, 19]) and bytes(m[KEPT[0], KEPT[1]:0xdfff]) == before,
            'Select, puis B : la même carte du carnet')
    t.check(m[MUSIC] == songs[2] and m[VOLUME] == 3, 'avec la chanson choisie ($%02x)' % m[MUSIC])
    t.shoot('9_retour', 'retour au carnet')
    t.close()
    t.check(m[MUSIC] == island and not m[0xc5be], "sur l'île : la sienne")
    t.open()
    t.check(m[MUSIC] == songs[2], 'la fois suivante : la chanson choisie')
    select(0)
    t.check(m[MUSIC] == BERCEUSE and t.album_drawn(0, [0, 19]), "« Comme d'habitude » : la berceuse")
    t.close()
    # le tuto : Select au milieu d'une étape ; puis trois fautes
    t.open(2)
    t.hear(M.STEPS[0][0])
    t.hear(M.STEPS[1][0])
    t.go(1, 3)
    g.press('a', 3)
    g.w(4)
    select(3)
    t.check(m[MODE] == 7 and m[LESSON] == 2 and m[CURSOR] == 0x31 and t.lesson_cell(1, 3) == 1 and t.lesson_drawn(2),
            'le tuto : Select, B, et on reprend au même endroit')
    for n in range(3):
        t.go(0, n)
        g.press('a', 3)
        g.w(3)
        ok = m[MODE] == 11 and t.lives() == 2 - n
        g.wait_until(lambda: m[MODE] != 11, 60)
        g.w(30)
        if n == 2:
            t.check(ok and m[MODE] == 12 and g.text == 0x5c98 and t.zelda_drawn(), 'le tuto : trois fautes, perdu')
            t.shoot('9_tuto', 'perdu, dans le tuto')
        else:
            t.check(ok and m[MODE] == 9 and g.text == 0x5c00 + M.STEPS[1][1], 'le tuto, faute %d : un cœur, et elle râle' % (n + 1))
        if n < 2:
            g.text_through()
            g.w(4)
    for _ in range(12):
        if m[MODE] == 12:
            g.press('a', 3)
            g.w(30)
    g.wait_until(lambda: m[MODE] == 6, 300)
    t.check(m[LESSON] == 1 and t.lives() == 3 and not any(m[BANK, LESSON_GRID:LESSON_GRID + 64]), 'le tuto recommence')
    t.hear(M.STEPS[0][0])
    t.hear(M.STEPS[1][0])
    t.close()
    t.check(g.where() == (1, 0x5c) and not m[DISABLED] and m[MUSIC] == island, "Start : l'île")
    g.stop()
    return t.lines, t.shots


def album(out, lang):
    """Le carnet : la croix, les cartes fermées, les grilles commencées, les grilles refaites, les chiffres."""
    t = new(out, lang)
    g, m = t.g, t.g.m
    m[GLOBAL_FLAGS + (LESSON_FLAG >> 3)] |= 1 << (LESSON_FLAG & 7)
    m[DONE] = 7
    t.check(t.open() and m[MODE] == ALBUM and m[LEVEL] == 7 and t.album_drawn(7), 'sept finies : le carnet, sur la 8e')
    t.shoot('a_carnet', 'le carnet')
    for button, want in (('left', 6), ('right', 7), ('right', 8), ('right', 9), ('right', 10), ('up', 5), ('left', 4), ('up', 19), ('right', 0),
                         ('left', 19), ('down', 4), ('down', 9), ('down', 14), ('down', 19), ('up', 14)):
        g.press(button, 3)
        g.w(4)
        t.check(m[LEVEL] == want and t.album_drawn(7), '%s : la carte %d' % (button, m[LEVEL] + 1))
    t.shoot('a_fermee', 'une grille fermée')
    g.press('a', 3)
    g.w(60)
    t.check(m[MODE] == ALBUM and not m[PALETTE_THREAD] and t.album_drawn(7), 'A sur une carte fermée : rien')
    g.press('start', 10)
    g.wait_until(lambda: not m[MENU_TYPE], 300)
    g.w(40)
    g.text_through()
    t.check(g.where() == (1, 0x5c) and not m[DISABLED], "Start : l'île")

    # les chiffres, un par un : une rangée de la 8e à plusieurs chiffres
    n = 7
    t.check(t.open_grid(n) and t.drawn(n), 'la grille %d' % (n + 1))
    d = P.level(n)
    y = next(y for y in range(d['h']) if len(d['rows'][y]) > 1 and not d['grid'][y][0])
    row = d['grid'][y]
    start = row.index(1)
    end = start + row[start:].index(0)
    for x in range(start, end):
        t.go(x, y)
        g.press('a', 3)
        g.w(4)
    ok = t.drawn(n) and t.pale == 0
    t.shoot('a_bloc0', 'le bloc, sans croix')
    t.go(start - 1, y)
    g.press('b', 3)
    g.w(4)
    ok &= t.drawn(n) and t.pale == 0
    t.go(end, y)
    g.press('b', 3)
    g.w(4)
    t.check(ok and t.drawn(n) and t.pale == 1, 'rangée %d, %s : le premier bloc entre deux croix, son chiffre pâlit seul' % (y + 1, d['rows'][y]))
    t.shoot('a_bloc1', 'entre deux croix')
    t.go(0, d['h'] - 1)
    g.w(4)
    t.check(t.drawn(n) and t.pale == 1, 'pareil sans le curseur')
    t.shoot('a_bloc2', 'le chiffre pâle')
    t.go(end, y)
    g.press('b', 3)
    g.w(4)
    t.check(t.drawn(n) and t.pale == 0, 'la croix enlevée : il revient')
    # la même chose partout : des croix autour de tout, puis chaque suite
    seen = 0
    todo = [(x, y) for y in range(d['h']) for x in range(d['w']) if not d['grid'][y][x] and t.cell(x, y) != 2]
    for x, y in todo:
        t.go(x, y)
        g.press('b', 3)
        g.w(3)
    ok = t.drawn(n)
    black = [(x, y) for y in range(d['h']) for x in range(d['w']) if d['grid'][y][x] and t.cell(x, y) != 1]
    for x, y in black[:-1]:
        t.go(x, y)
        g.press('a', 3)
        g.w(3)
        ok &= t.drawn(n)
        seen = max(seen, t.pale)
    t.check(ok and seen > 5, "toute la grille : chaque chiffre pâlit quand son bloc est fini (jusqu'à %d à la fois)" % seen)
    t.shoot('a_bloc3', 'presque finie')
    eighth = bytes(m[BANK, GRID:GRID + 0xf3])

    # une grille finie, refaite à moitié ; une faute ; une autre encore ; chacune est gardée
    t.check(t.to_album() and m[LEVEL] == n and t.album_drawn(7, [7]), 'Start : le carnet, la 8e a son crayon')
    kept = {7: eighth}
    for k, lose in ((2, True), (4, False), (0, True)):
        ok = t.play(k) and t.drawn(k) and t.lives() == 3 and not any(m[BANK, GRID:GRID + 240])
        t.solve(k, leave=9)
        if lose:
            e = P.level(k)
            t.go(*next((x, y) for y in range(e['h']) for x in range(e['w']) if not e['grid'][y][x]))
            g.press('a', 3)
            g.wait_until(lambda: m[MODE] == 0, 120)
            g.w(4)
        kept[k] = bytes(m[BANK, GRID:GRID + 0xf3])
        t.check(ok and kept[k][0xf2] == 3 - lose and t.to_album() and t.album_drawn(7, kept), 'la grille %d, commencée aussi' % (k + 1))
    t.shoot('a_crayons', 'quatre commencées')
    t.play(6)
    t.check(t.to_album() and t.album_drawn(7, kept), 'ouverte sans rien y faire : pas de crayon')
    g.press('b', 10)
    g.wait_until(lambda: not m[MENU_TYPE], 300)
    g.w(40)
    g.text_through()
    g.warp(5, 0xc7, 0x55)
    g.settled()
    g.text_through()
    g.warp(1, 0x5c, 0x34)
    g.settled()
    g.w(60)
    g.text_through()
    t.zelda = next(p for p in range(0xd040, 0xe000, 0x100) if m[p] and m[p + 1] == 0xeb and m[p + 2] == 0x3e)
    t.check(t.open() and t.album_drawn(7, kept), "un tour en Prison, et sur l'île : les crayons sont là")
    for k in sorted(kept):
        ok = t.play(k) and bytes(m[BANK, GRID:GRID + 0xf3]) == kept[k] and t.drawn(k)
        t.check(ok and t.to_album() and t.album_drawn(7, kept), 'la grille %d, comme on l\'avait laissée' % (k + 1))
    # finir une grille refaite, puis la 8e
    for k, done, after in ((2, 7, 2), (7, 8, 8)):
        ok = t.play(k)
        t.solve(k)
        ok &= g.wait_until(lambda: m[MODE] == 3, 120)
        g.w(4)
        ok &= t.picture(k) and m[DONE] == done
        g.press('b', 3)
        kept.pop(k)
        t.check(ok and t.ready(ALBUM) and m[LEVEL] == after and t.album_drawn(done, kept), 'la grille %d finie : %d au compte' % (k + 1, m[DONE]))
    ok = t.play(7)
    t.check(ok and t.lives() == 3 and not any(m[BANK, GRID:GRID + 240]) and t.drawn(7), 'refaite : vide, trois cœurs')
    t.close()
    # une vieille partie, qui comptait aussi les grilles refaites
    m[DONE] = 33
    t.check(t.open() and m[LEVEL] == 0 and t.album_drawn(20, kept), 'une vieille partie (33) : le carnet plein')
    t.play(13)
    t.solve(13)
    g.wait_until(lambda: m[MODE] == 3, 120)
    g.press('a', 3)
    t.check(t.ready(ALBUM) and m[DONE] == 33 and m[LEVEL] == 13, 'son compte ne bouge plus')
    t.close()
    t.check(g.where() == (1, 0x5c) and not m[DISABLED], "l'île")
    g.stop()
    return t.lines, t.shots


def hints(out, lang):
    """Select, dans une grille : Zelda, ses astuces au hasard, ou un joker (trois par grille)."""
    t = new(out, lang)
    g, m = t.g, t.g.m
    m[GLOBAL_FLAGS + (LESSON_FLAG >> 3)] |= 1 << (LESSON_FLAG & 7)
    m[DONE] = 20

    def sprites():
        return [tuple(m[0xfe00 + i:0xfe04 + i]) for i in range(0, 160, 4) if 0 < m[0xfe00 + i] < 160]

    def icons(lives, left):
        H = P.HEART_TILE
        got = {(y, x, n) for y, x, n, _ in sprites() if x < 33 and y < 40 and n < H + 10}
        return got == {(24, 9 + 8 * i, H if i < lives else H + 2) for i in range(3)} | {(33, 9 + 8 * i, H + 6 if i < left else H + 8) for i in range(3)}

    def best(d):
        """La case qui aide le plus, comme @hintCell."""
        miss = [(y, x) for y in reversed(range(d['h'])) for x in reversed(range(d['w'])) if d['grid'][y][x] and t.cell(x, y) != 1]
        crossed = [c for c in miss if t.cell(c[1], c[0]) == 2]
        if crossed:
            return crossed[0]
        # (la première étape où il reste une noire : la ligne de la flèche)
        for line, mask in P.steps(d):
            cells = [(line, i) for i in range(d['w'])] if line < 16 else [(i, line - 16) for i in range(d['h'])]
            cells = [c for i, c in enumerate(cells) if mask >> i & 1 and c in miss]
            if cells:
                return min(cells, key=lambda c: sum(y == c[0] for y, _ in miss) + sum(x == c[1] for _, x in miss))

    def menu(answer, label=None):
        """Select : Zelda demande ; la réponse."""
        g.press('select', 2)
        ok = m[MODE] == 20 and g.wait_until(lambda: g.options_shown() == 3, 200)
        g.w(4)
        ok &= g.text == 0x5300 and t.zelda_drawn()
        if label:
            t.shoot('10_choix', label)
        g.choose(answer, 3)
        return ok

    def tip():
        """Une astuce : son numéro, une fois lue."""
        ok = menu(0)
        g.wait_until(lambda: m[TEXT_ACTIVE], 60)
        n = g.text - 0x5301
        g.text_through()
        g.w(8)
        return n if ok and m[MODE] == 0 else None

    def ask(d, shots=False):
        want = best(d)
        ok = menu(1)
        g.w(2)
        ok &= m[MODE] == 19
        for f in range(100):
            if m[MODE] != 19:
                break
            g.w(1)
            if f == 4:
                ok &= t.zelda_drawn() and M.FACES[m[FACE]] == 'clin'
                if shots:
                    t.shoot('10_zelda', 'un indice')
            if f == 34 and shots:
                t.shoot('10_case', 'sa case')
        g.w(3)
        return ok and (m[CURSOR] >> 4, m[CURSOR] & 15) == want and t.cell(want[1], want[0]) == 1

    for n in (0, 7, 19):
        d = P.level(n)
        ok = (t.open_grid(n) if n == 0 else t.play(n)) and icons(3, 3)
        t.check(ok, 'la grille %d : trois cœurs, trois jokers' % (n + 1))
        for k in range(3):
            ok = ask(d, n == 7 and k == 0) and t.drawn(n) and icons(3, 2 - k) and m[MODE] == 0
            t.check(ok, "l'indice %d : Zelda, puis une case noire dans la ligne la plus facile, le curseur dessus" % (k + 1))
            seen = any(g.w(1) or any(s[2] in (P.HEART_TILE + 10, P.HEART_TILE + 12) for s in sprites()) for _ in range(40))
            t.check(seen, 'et la flèche, tout de suite')
            if n == 7 and k == 0:
                t.shoot('10_fleche', 'un joker : sa case, et la flèche')
        before = bytes(m[BANK, GRID:GRID + 240])
        ok = menu(1)
        g.w(6)
        t.check(ok and m[MODE] == 0 and bytes(m[BANK, GRID:GRID + 240]) == before and t.drawn(n), 'plus de joker : rien')
        ok = menu(2)
        g.w(6)
        t.check(ok and m[MODE] == 0 and bytes(m[BANK, GRID:GRID + 240]) == before and t.drawn(n), 'Non : on reprend')
        if n == 7:
            got = [tip() for _ in range(24)]
            t.check(set(got) == set(range(6)) and all(a != b for a, b in zip(got, got[1:])), 'les six astuces, au hasard, jamais deux fois de suite : %s' % got)
            t.check(bytes(m[BANK, GRID:GRID + 240]) == before and icons(3, 0) and t.drawn(n), "l'astuce ne change rien à la grille")
        ok = t.to_album() and t.play(n) and bytes(m[BANK, GRID:GRID + 240]) == before and icons(3, 0) and t.drawn(n)
        t.check(ok, 'le carnet, et retour : les indices restent pris')
        t.to_album()
    # une noire marquée d'une croix d'abord ; un seul indice pris, rien d'autre : la grille est commencée
    d = P.level(4)
    t.play(4)
    x, y = next((x, y) for y in range(d['h']) for x in range(d['w']) if d['grid'][y][x])
    t.go(x, y)
    g.press('b', 2)
    g.w(4)
    ok = t.cell(x, y) == 2 and best(d) == (y, x) and ask(d) and t.cell(x, y) == 1
    t.check(ok, "la croix sur une case noire : c'est elle que Zelda corrige")
    # trois fautes : une grille neuve, trois indices
    white = [(x, y) for y in range(d['h']) for x in range(d['w']) if not d['grid'][y][x]][:3]
    for x, y in white:
        t.go(x, y)
        g.press('a', 2)
        g.w(80)
    g.w(100)
    g.press('a', 3)
    g.w(90)
    g.press('a', 3)
    g.wait_until(lambda: m[MODE] == 0, 300)
    g.w(10)
    g.wait_until(lambda: not m[PALETTE_THREAD], 300)
    g.w(4)
    t.check(icons(3, 3) and not any(m[BANK, GRID:GRID + 240]), 'perdue, puis recommencée : trois indices')
    # une faute et deux indices : gardés ensemble
    t.go(*white[0])
    g.press('a', 2)
    g.w(80)
    ok = ask(d) and ask(d) and icons(2, 1)
    t.check(ok and t.to_album() and t.play(4) and icons(2, 1) and t.drawn(4), 'une faute, deux indices : gardés')
    # la dernière case, par un indice
    todo = [(x, y) for y in range(d['h']) for x in range(d['w']) if d['grid'][y][x] and t.cell(x, y) != 1]
    for x, y in todo[:-1]:
        m[BANK, GRID + y * 16 + x] = 1
    ok = ask(d)
    t.check(ok and m[MODE] in (1, 2), 'la dernière case, par un indice : la grille est finie')
    g.wait_until(lambda: m[MODE] == 3, 200)
    g.w(4)
    t.shoot('10_fini', 'finie par un indice')
    t.check(t.picture(4), 'son dessin')
    g.press('a', 3)
    t.ready(ALBUM)
    t.close()
    g.stop()
    return t.lines, t.shots


def arrow(out, lang, levels=range(P.COUNT)):
    """La flèche : pas avant 20 secondes, puis à chaque étape, sur chaque grille."""
    t = new(out, lang)
    g, m = t.g, t.g.m
    m[GLOBAL_FLAGS + (LESSON_FLAG >> 3)] |= 1 << (LESSON_FLAG & 7)
    m[DONE] = 20
    H = P.HEART_TILE

    def sprites():
        return [tuple(m[0xfe00 + i:0xfe04 + i]) for i in range(0, 160, 4) if 0 < m[0xfe00 + i] < 160]

    looks = {0: (H + 10, 0x03, 16), 1: (H + 10, 0x23, 16), 2: (H + 12, 0x03, 16), 3: (H + 12, 0x43, 8)}

    def arrows():
        seen = set()
        for _ in range(34):
            g.w(1)
            seen |= {(y, x, n, a & 0xe7) for y, x, n, a in sprites() if n in (H + 10, H + 12)}
        return seen

    t.open_grid(0)
    m[TIMER] = 0
    late = next((f for f in range(1500) if g.w(1) or any(n in (H + 10, H + 12) for _, _, n, _ in sprites())), None)
    t.check(late is not None and 1150 < late < 1260, 'la flèche apparaît après 20 secondes (%s images)' % late)
    t.shoot('11_fleche', 'la flèche')
    x, y = next((x, y) for y, r in enumerate(P.level(0)['grid']) for x, v in enumerate(r) if v)
    t.go(x, y)
    t.check(len(arrows()) == 1, 'on bouge : elle reste')
    g.press('a', 2)
    t.check(not arrows(), 'une case posée : elle disparaît')
    t.to_album()
    for n in levels:
        d, order = P.level(n), P.steps(P.level(n))
        w, h, grid = d['w'], d['h'], d['grid']
        t.play(n)
        m[BANK, GRID:GRID + 240] = [0] * 240
        good = seen = 0

        def right(line):
            return all((t.cell(x, y) == 1) == bool(grid[y][x]) for y, x in line)

        def known(y, x):
            if grid[y][x]:
                return t.cell(x, y) == 1
            return t.cell(x, y) != 0 or right([(y, i) for i in range(w)]) or right([(i, x) for i in range(h)])

        for k, (line, mask) in enumerate(order):
            cells = [(line, i) for i in range(w)] if line < 16 else [(i, line - 16) for i in range(h)]
            cells = [c for i, c in enumerate(cells) if mask >> i & 1]
            # (des blanches seulement, dans des lignes déjà justes : rien à montrer)
            if all(known(*c) for c in cells):
                continue
            m[TIMER] = 148
            g.wait_until(lambda: m[TIMER] >= 150, 40)
            y, x = P.arrow(d, line)
            tile, attr, top = looks[x & 3]
            got = arrows()
            seen += 1
            good += got == {(y + top, (x & 0xf8) + 8, tile, attr)}
            if got != {(y + top, (x & 0xf8) + 8, tile, attr)} and seen - good == 1:
                print('     grille %d, étape %d : %s au lieu de %s' % (n + 1, k, got, (y + top, (x & 0xf8) + 8, tile, attr)))
            if n in (7, 9, 18) and k in (0, len(order) // 2):
                # (rouverte : les cases posées par le test se redessinent)
                t.to_album()
                t.play(n)
                m[TIMER] = 148
                g.wait_until(lambda: m[TIMER] >= 150, 40)
                g.wait_until(arrows, 5)
                t.shoot('11_fleche_%d_%d' % (n + 1, k), 'grille %d, étape %d' % (n + 1, k + 1))
            for cy, cx in cells:
                m[BANK, GRID + cy * 16 + cx] = 1 if grid[cy][cx] else 2
        full = all(t.cell(x, y) == 1 for y in range(h) for x in range(w) if grid[y][x])
        t.check(good == seen and full, 'grille %d : la flèche juste %d fois sur %d, et tout est noirci' % (n + 1, good, seen))
        m[BANK, GRID:GRID + 240] = [0] * 240
        t.to_album()
    t.close()
    g.stop()
    return t.lines, t.shots


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    errors, shots = 0, []
    jobs = {'grilles': play, 'coeurs': hearts, 'carnet': album, 'indices': hints, 'fleche': arrow}
    langs = [a for a in sys.argv[2:] if a not in jobs] or langue.CODES
    what = [a for a in sys.argv[2:] if a in jobs] or list(jobs)
    with cf.ProcessPoolExecutor(6) as pool:
        for f in [pool.submit(jobs[job], out, lang) for job in what for lang in langs]:
            lines, got = f.result()
            print('\n'.join(lines))
            errors += sum(line.startswith('RAT') for line in lines)
            shots += got
    sheet(shots, os.path.join(out, 'planche.png'), 6)
    print('%d échec(s)' % errors)
    sys.exit(errors > 0)


if __name__ == '__main__':
    main()
