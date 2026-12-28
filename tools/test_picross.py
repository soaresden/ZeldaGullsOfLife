"""Test des picross de Zelda (code/ages/balladePicross.s) : en visite sur l'île de Marine (1:5b), elle
propose la musique, un picross, le tuto, ou rien.

- la 1re fois, sa leçon (tools/make_lecon.py) : chaque étape, ses phrases, les cases en jaune ; elle refuse
  une autre case ou l'autre bouton, et râle ; un bouton tenu ne déborde pas ; la Triforce devient d'or ;
  Start : on arrête ; ensuite Picross mène droit aux grilles, et Tuto la refait sans toucher à la grille en
  cours ; au retour, la mémoire vidéo est comme avant ;
- la grille à l'écran : les bons chiffres, les bonnes cases ;
- A noircit et efface, B met une croix et l'efface, bouton tenu : on continue ; les chiffres d'une ligne
  juste pâlissent ; Start : l'île revient, la grille est gardée ;
- les 20 grilles, jouées au bouton : le sprite apparaît, avec son nom ; A : la suivante ; la 20e : retour,
  Zelda félicite Link, et lui offre son ocarina (la suite : tools/test_ocarina.py) ; ensuite elles
  recommencent ;
- trois cœurs : noircir une case blanche en coûte un (l'écran tremble, une croix à la place, Zelda surgit,
  puis la grille revient telle quelle) ; au troisième, sa phrase, et on recommence ; pareil dans le tuto ;
- la musique : sa berceuse ; Select : la liste, on choisit, B : retour à la même case ; l'île garde la
  sienne ; la fois suivante, la chanson choisie ; « Comme d'habitude » : la berceuse.

Usage : python tools/test_picross.py DOSSIER [fr|en]...   (ROM=chemin pour une autre ROM)
"""
import concurrent.futures as cf
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_lecon as M  # noqa: E402
import make_picross as P  # noqa: E402
from debug_menu import GLOBAL_FLAGS, Game, MENU_ACTIVE_STATE, MENU_TYPE, MENU_VOYAGE, PALETTE_THREAD, TEXT_ACTIVE, sheet  # noqa: E402
from test_musiques import DISABLED, ILE, MUSIC, VOLUME, Test, sym  # noqa: E402

LEVEL, CURSOR, MODE, DONE = 0xcbb3, 0xcbb4, 0xcbbf, 0xc5bf
LESSON, FACE = 0xcbc1, 0xcbc2
BANK, GRID = Game.symbol('w5BalladePicross')
LESSON_GRID = Game.symbol('w5BalladeLecon')[1]
LESSON_FLAG = 0x6c
LINK = 0xd000
LIVES, SONG = 0xf2, 0xf5
BERCEUSE = 0x08


class Picross(Test):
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
        g, m = self.g, self.g.m
        g.press('start', 10)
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
            clue = P.runs(grid[y])
            if [self.tile(gx - 2 + i, gy + y)[0] for i in range(2)] != [P.BASE + P.BLANK] * (2 - len(clue)) + [P.BASE + P.DIGITS + k for k in clue]:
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
        # le fondu, puis la vraie grille
        ok = g.wait_until(lambda: m[MODE] == 0 and not m[LESSON], 300)
        g.w(30)
        g.wait_until(lambda: not m[PALETTE_THREAD], 200)
        g.w(4)
        return self.check(ok, 'la leçon mène à la vraie grille') and good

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
        lines = [(d['rows'][y], d['left'], y == cy, [int(v == 1) for v in now[y]] == d['grid'][y],
                  [(d['gx'] - d['left'] + i, d['gy'] + y) for i in range(d['left'])]) for y in range(d['h'])]
        lines += [(d['cols'][x], d['top'], x == cx, all(int(now[y][x] == 1) == d['grid'][y][x] for y in range(d['h'])),
                   [(d['gx'] + x, d['gy'] - d['top'] + i) for i in range(d['top'])]) for x in range(d['w'])]
        for clue, size, here, right, places in lines:
            want = [P.BASE + P.BLANK] * (size - len(clue)) + [P.BASE + P.DIGITS + k for k in clue]
            if [self.tile(*p) for p in places] != [(t, 1 + right + 2 * here) for t in want]:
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
        bank, base = sym('picrossNamesFr' if self.lang == 'fr' else 'picrossNamesEn')
        base += n * 640
        return all(self.g.m[1, 0x9300 + i:0x9300 + i + 15] == self.g.m[bank, base + i:base + i + 15] for i in range(0, 640, 16))


def play(out, lang):
    t = Picross(out, lang)
    t.zelda_art = M.portrait()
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
    t.check(m[LEVEL] == 0 and t.drawn(0), "la 1re grille est à l'écran")
    t.close()
    # (sauf les lettres des textes, et l'eau, animée)
    now = [bytes(m[b, 0x8000:0x9800]) for b in (0, 1)]
    changed = [(b, 0x8000 + i) for b in (0, 1) for i in range(0, 0x1800, 16) if video[b][i:i + 16] != now[b][i:i + 16]
               and not (0x1200 <= i if b == 0 else 0x840 <= i < 0x940)]
    t.check(not changed, "l'île : tous ses dessins sont revenus (%d)" % len(changed))
    t.shoot('l8_retour', "l'île, après la leçon")
    t.check(t.open() and not m[LESSON] and m[LEVEL] == 0 and t.drawn(0), 'Picross, ensuite : droit à la grille')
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
    before = bytes(m[BANK, GRID:GRID + 256])
    t.close()
    t.check(t.open(2) and m[LESSON] == 1, 'Tuto : elle la refait')
    t.hear(M.STEPS[0][0])
    t.hear(M.STEPS[1][0])
    g.press('a', 3)
    g.w(4)
    t.check(t.lesson_cell(0, 3) == 1, 'une case de la leçon')
    t.close()
    t.check(g.where() == (1, 0x5b) and not m[DISABLED], "Start : la leçon s'arrête, l'île")
    t.open(2)
    t.check(not any(m[BANK, LESSON_GRID:LESSON_GRID + 64]), 'elle recommence du début')
    t.lesson()
    t.check(m[LEVEL] == 0 and bytes(m[BANK, GRID:GRID + 256]) == before and t.drawn(0), 'la grille en cours, comme on l\'avait laissée')
    g.press('start', 10)
    g.wait_until(lambda: not m[MENU_TYPE], 300)
    g.w(40)
    g.text_through()
    t.check(g.where() == (1, 0x5b) and not m[DISABLED], "Start : retour sur l'île")
    x = m[LINK + 0x0d]
    g.hold('left', 20)
    t.check(m[LINK + 0x0d] != x, 'Link marche')
    t.shoot('4_retour', "l'île")
    g.warp(5, 0xc7, 0x55)       # la Prison : son plan (7 étages) s'écrit en WRAM 2, $dc00-$ddff
    g.settled()
    g.text_through()
    t.check(g.where() == (5, 0xc7), 'un tour en Prison')
    g.warp(1, 0x5c, 0x45)
    g.settled()
    g.warp(1, 0x5b, 0x45)
    g.settled()
    g.w(60)
    g.text_through()
    t.zelda = next(p for p in range(0xd040, 0xe000, 0x100) if m[p] and m[p + 1] == 0xeb and m[p + 2] == 0x24)
    t.check(t.open() and bytes(m[BANK, GRID:GRID + 256]) == before and t.drawn(0), 'la grille est gardée, même après un donjon')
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
            # (l'écran s'éteint pendant qu'on charge : le fondu ne repart qu'après)
            g.wait_until(lambda: m[MODE] == 0, 200)
            g.w(30)
            g.wait_until(lambda: not m[PALETTE_THREAD], 200)
            g.w(4)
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
    t.check(t.open() and not m[LESSON] and m[LEVEL] == 0 and t.drawn(0), 'elles recommencent, sans la leçon')
    g.press('start', 10)
    g.wait_until(lambda: not m[MENU_TYPE], 300)
    g.w(30)
    t.check(g.text != 0x5c5a or not m[0xcba0], 'rien à fêter cette fois')
    g.text_through()
    m[DONE] = 39
    t.open()
    t.check(m[LEVEL] == 19, 'la 20e, refaite')
    t.solve(19)
    g.wait_until(lambda: m[MODE] == 3, 120)
    t.check(m[DONE] == 20, 'le compte revient à 20 (%d)' % m[DONE])
    g.stop()
    return t.lines, t.shots


def hearts(out, lang):
    """Les trois cœurs, dans une grille puis dans le tuto ; la musique, et Select."""
    t = Picross(out, lang)
    t.zelda_art = M.portrait()
    g, m = t.g, t.g.m
    m[GLOBAL_FLAGS + (LESSON_FLAG >> 3)] |= 1 << (LESSON_FLAG & 7)
    island = m[MUSIC]
    for level in (0, 19):
        m[DONE] = level
        t.check(t.open() and t.lives() == 3 and t.drawn(level), 'la grille %d : trois cœurs' % (level + 1))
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
        t.check(t.open() and t.lives() == 2 and t.drawn(level), 'les cœurs perdus restent perdus (%d)' % t.lives())
        t.close()
    m[DONE] = 0
    # le bouton tenu passe sur une case blanche
    t.open()
    d = P.level(0)
    x, y = next((x, y) for y in range(d['h']) for x in range(d['w'] - 1) if d['grid'][y][x] and not d['grid'][y][x + 1])
    t.go(x, y)
    g.pb.button_press('a')
    g.w(3)
    g.press('right', 3)
    g.w(3)
    g.pb.button_release('a')
    t.check(t.cell(x, y) == 1 and t.cell(x + 1, y) == 2 and t.lives() == 2, 'bouton tenu : pareil')
    g.w(80)
    # Select : la liste, et retour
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
    before, cursor = bytes(m[BANK, GRID:GRID + 256]), m[CURSOR]
    bank, base = sym('musicNumbers')
    songs = m[bank, base:base + 34]
    select(2)
    now = bytes(m[BANK, GRID:GRID + 256])
    t.check(now[:0xf3] == before[:0xf3] and m[CURSOR] == cursor and m[MODE] == 0 and t.drawn(0), 'Select, puis B : la même case de la même grille')
    t.check(m[MUSIC] == songs[2] and m[VOLUME] == 3, 'avec la chanson choisie ($%02x)' % m[MUSIC])
    t.shoot('9_retour', 'retour au picross')
    t.close()
    t.check(m[MUSIC] == island and not m[0xc5be], "sur l'île : la sienne")
    t.open()
    t.check(m[MUSIC] == songs[2], 'la fois suivante : la chanson choisie')
    select(0)
    t.check(m[MUSIC] == BERCEUSE and t.drawn(0), "« Comme d'habitude » : la berceuse")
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
    t.check(g.where() == (1, 0x5b) and not m[DISABLED] and m[MUSIC] == island, "Start : l'île")
    g.stop()
    return t.lines, t.shots


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    errors, shots = 0, []
    langs = sys.argv[2:] or ['fr', 'en']
    with cf.ProcessPoolExecutor(4) as pool:
        for f in [pool.submit(job, out, lang) for job in (play, hearts) for lang in langs]:
            lines, got = f.result()
            print('\n'.join(lines))
            errors += sum(line.startswith('RAT') for line in lines)
            shots += got
    sheet(shots, os.path.join(out, 'planche.png'), 6)
    print('%d échec(s)' % errors)
    sys.exit(errors > 0)


if __name__ == '__main__':
    main()
