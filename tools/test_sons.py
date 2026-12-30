"""Le sound test de la salle secrète (5:ef ; code/ages/balladeSons.s) : ses deux appareils ouvrent le même écran, les
musiques à gauche, les bruitages à droite.

- fr, en, pt, de, es : les deux colonnes de haut en bas ; à chaque ligne, l'écran entier est comparé, pixel par pixel, à
  celui de tools/make_sons.py (les titres, les ▶, les dessins, les noms) ; la liste fait le tour ;
- musiques : chacune joue vraiment (le moteur du son lit ses notes), son ▶ devient ■ ; A de nouveau : elle s'arrête ;
- bruitages : chacun s'entend, son ■ redevient ▶ quand il est fini ; ceux qui ne finissent jamais : A les arrête ;
- salle : B et Start ramènent dans la salle ; la musique choisie continue ; arrêtée, celle de la salle revient ; Link a la main ;
  la barre d'état en bas : le même écran.

Usage : python tools/test_sons.py DOSSIER [fr|en|pt|de|es|musiques|bruitages|salle]...   (ROM=chemin)
"""
import concurrent.futures as cf
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import langue  # noqa: E402
import make_sons as S  # noqa: E402
from debug_menu import MENU_ACTIVE_STATE, MENU_TYPE, MENU_VOYAGE, PALETTE_THREAD, Game, sheet  # noqa: E402
from test_musiques import sym  # noqa: E402
from test_sauver import control  # noqa: E402

COLUMN, CURSOR, SCROLL, PLAYING, DIRTY = 0xcbb3, 0xcbb4, 0xcbb6, 0xcbb8, 0xcbba
MUSIC, FRAMES, VOICES = 0xcc35, 0xcc00, 0xc06d
CHANNEL_PTRS, CHANNEL_BANKS = 0xffe2, 0xffda
HUD_BAS = 0xc593                                       # wBalladeHudBas
ENDLESS = 0xb9, 0x7c, 0xc2                            # en boucle, jusqu'à ce que le jeu les arrête
MACHINES = (0x4b, 0x4a)                                # les musiques, les bruitages


class Test:
    def __init__(self, out, lang='fr', rom=None):
        self.out, self.lang, self.lines, self.shots = out, lang, [], []
        self.g = g = Game(rom) if rom else Game()
        g.level(8, 'Ville', lang)
        g.text_through()
        g.warp(5, 0xef, 0x77)
        control(g)
        self.heads, (self.spr, self.lists) = S.titles(), S.arrows()

    def check(self, ok, what):
        self.lines.append(('ok   ' if ok else 'RATÉ ') + self.lang + ' : ' + what)
        return ok

    def shoot(self, name, label):
        path = os.path.join(self.out, '%s_%s.png' % (self.lang, name))
        self.g.shot(path)
        self.shots.append((path, label))

    def open(self, column):
        """Devant un appareil, A."""
        g, m = self.g, self.g.m
        p = next(p for p in range(0xd040, 0xe000, 0x100) if m[p] and m[p + 1] == 0xed and m[p + 2] == MACHINES[column])
        m[0xd00b], m[0xd00d] = m[p + 0x0b] + 14, m[p + 0x0d]
        g.w(4)
        g.face('up')
        g.press('a', 10)
        ok = g.wait_until(lambda: m[MENU_TYPE] == MENU_VOYAGE and m[MENU_ACTIVE_STATE] == 1 and not m[PALETTE_THREAD], 300)
        g.w(12)
        return ok

    def close(self, button='b'):
        g, m = self.g, self.g.m
        g.press(button, 10)
        ok = g.wait_until(lambda: not m[MENU_TYPE] and not m[PALETTE_THREAD], 300)
        g.w(30)
        return ok

    def state(self):
        m = self.g.m
        return m[COLUMN], (m[SCROLL], m[SCROLL + 1]), (m[CURSOR], m[CURSOR + 1]), tuple(
            None if m[PLAYING + c] == 0xff else m[PLAYING + c] for c in (0, 1))

    def screen_right(self, name=None):
        """L'écran, comparé à celui de l'outil."""
        g, m = self.g, self.g.m
        g.wait_until(lambda: not m[DIRTY], 40)
        g.w(3)
        real = g.pb.screen.image.convert('RGB')
        # (les flèches clignotent)
        want = min((S.screen(self.heads, self.spr, self.lists, self.lang.capitalize(), *self.state(), a) for a in (True, False)),
                   key=lambda im: self.differ(real, im))
        bad = self.differ(real, want)
        if bad and name:
            self.shoot(name, name)
            want.save(os.path.join(self.out, '%s_%s_prevu.png' % (self.lang, name)))
        return not bad

    @staticmethod
    def differ(real, want):
        """Le nombre de pixels faux (cinq bits par couleur ; les menus du jeu montrent tout un peu plus clair : + 2)."""
        r, w = real.tobytes(), want.tobytes()
        wrong = [abs((x >> 3) - min(31, (y >> 3) + 2)) > 1 for x, y in zip(r, w)]
        return sum(any(wrong[k:k + 3]) for k in range(0, len(wrong), 3))

    def notes(self):
        m = self.g.m
        return [(m[CHANNEL_BANKS + c], m[CHANNEL_PTRS + 2 * c] | m[CHANNEL_PTRS + 2 * c + 1] << 8) for c in range(8)]

    def go(self, n):
        """Le curseur sur le son n de cette colonne."""
        g, m = self.g, self.g.m
        c = m[COLUMN]
        for _ in range(200):
            if m[CURSOR + c] == n:
                return
            g.press('down', 5)
        raise AssertionError('le curseur ne va pas au son %d' % n)


def lists_job(out, lang):
    t = Test(out, lang)
    g, m = t.g, t.g.m
    for column in (0, 1):
        t.check(t.open(column) and m[COLUMN] == column, "l'appareil %d : l'écran, dans sa colonne" % (column + 1))
        t.check(t.screen_right('ouvert%d' % column), 'le même que celui de tools/make_sons.py')
        t.shoot('%d_ouvert' % column, 'ouvert')
        g.press('up', 5)
        t.check(m[CURSOR + column] == S.COUNTS[column] - 1 and t.screen_right('fin%d' % column), 'haut : le dernier')
        t.shoot('%d_fin' % column, 'la fin')
        bad = []
        for n in range(S.COUNTS[column]):
            g.press('down', 5)
            if m[CURSOR + column] != n or not t.screen_right('%d_%d' % (column, n) if not bad else None):
                bad.append(n)
        t.check(not bad, 'les %d lignes, une à une%s' % (S.COUNTS[column], ' : ' + str(bad) if bad else ''))
        g.press('right' if column == 0 else 'left', 5)
        t.check(m[COLUMN] != column and t.screen_right('autre%d' % column), "l'autre colonne")
        t.check(t.close(), 'fermé')
    g.stop()
    return t.lines, t.shots


def music_job(out, first):
    t = Test(out)
    g, m = t.g, t.g.m
    t.open(0)
    for n in range(first, min(first + 12, S.COUNTS[0])):
        number, names, _ = S.SOUNDS[0][n]
        t.go(n)
        if m[PLAYING] == n:
            g.press('a', 10)
        g.press('a', 40)
        a = t.notes()
        g.w(200)
        # (une fanfare courte peut être déjà finie)
        moved = a != t.notes() or any(m[VOICES + c] for c in (0, 1, 4, 6))
        t.check(m[PLAYING] == n and m[MUSIC] == number and moved, '$%02x %s : elle joue' % (number, names['Fr']))
        if not t.screen_right('musique%d' % n):
            t.check(False, "$%02x : l'écran, pendant" % number)
    g.press('a', 30)
    t.check(m[PLAYING] == 0xff and not any(m[VOICES + c] for c in (0, 1, 4, 6)) and t.screen_right('arret%d' % first), 'A de nouveau : elle se tait')
    g.stop()
    return t.lines, t.shots


def sound_job(out, first):
    t = Test(out)
    g, m = t.g, t.g.m
    t.open(1)
    for n in range(first, min(first + 17, S.COUNTS[1])):
        number, names, _ = S.SOUNDS[1][n]
        t.go(n)
        g.w(4)
        g.press('a', 2)
        voices = lambda: any(m[VOICES + c] for c in (2, 3, 5, 7))
        began = m[PLAYING + 1] == n
        heard = g.wait_until(voices, 30)
        shown = t.screen_right('bruitage%d' % n) or m[PLAYING + 1] != n
        ended = g.wait_until(lambda: m[PLAYING + 1] == 0xff, 900)
        if number in ENDLESS:
            t.check(began and heard and shown and not ended, '$%02x %s : sans fin' % (number, names['Fr']))
            g.press('a', 10)
            t.check(m[PLAYING + 1] == 0xff and not voices(), "A l'arrête")
        else:
            t.check(began and heard and shown and ended, '$%02x %s : lancé %d, entendu %d, montré %d, fini %d' % (
                number, names['Fr'], began, heard, shown, ended))
        frame = m[FRAMES]
        g.w(3)
        if m[FRAMES] == frame:
            t.check(False, '$%02x plante le jeu' % number)
            break
    g.stop()
    return t.lines, t.shots


def room_job(out, _):
    t = Test(out)
    g, m = t.g, t.g.m
    room = m[MUSIC]
    before = bytes(m[0, 0x8000:0x9800]), bytes(m[1, 0x8000:0x9800])
    g.shot(os.path.join(out, 'salle_avant.png'))
    x0 = m[0xd00d]
    t.open(0)
    g.press('b', 1)
    g.wait_until(lambda: not m[MENU_TYPE] and not m[PALETTE_THREAD], 300)
    t.check(control(g, 300) and m[MUSIC] == room, 'B : la salle, Link a la main, sa musique ($%02x)' % m[MUSIC])
    after = bytes(m[0, 0x8000:0x9800]), bytes(m[1, 0x8000:0x9800])
    t.check(True, '(%d octets de dessin changés)' % sum(a != b for x, y in zip(before, after) for a, b in zip(x, y)))
    t.shoot('apres', 'la salle, après')
    # une musique choisie : elle continue dans la salle, et ■ est encore là quand on revient
    t.open(0)
    t.go(3)
    g.press('a', 20)
    number = S.SOUNDS[0][3][0]
    t.close('start')
    a = t.notes()
    g.w(200)
    t.check(m[MUSIC] == number and a != t.notes(), 'Start : la musique choisie continue ($%02x)' % m[MUSIC])
    t.open(1)
    t.check(m[PLAYING] == 3 and t.screen_right('retour'), 'rouvert : elle est toujours marquée')
    # un bruitage sans fin, et la musique arrêtée : en partant, le silence, puis la musique de la salle
    t.go(next(n for n, s in enumerate(S.SOUNDS[1]) if s[0] == ENDLESS[0]))
    g.press('a', 40)
    g.press('left', 5)
    t.go(3)
    g.press('a', 20)
    t.check(m[PLAYING] == 0xff and m[PLAYING + 1] != 0xff and t.screen_right('deux'), 'la musique arrêtée, le bruitage sans fin continue')
    t.close()
    t.check(not any(m[VOICES + c] for c in (2, 3, 5, 7)), 'il se tait en partant')
    a = t.notes()
    g.w(200)
    t.check(m[MUSIC] == room and a != t.notes(), 'la musique de la salle revient ($%02x)' % m[MUSIC])
    x = m[0xd00d]
    g.hold('left', 12)
    g.hold('right', 12)
    t.check(control(g, 300), 'Link a la main (%02x, %02x)' % (x0, x))
    # ailleurs : la musique de l'endroit
    t.open(0)
    t.go(5)
    g.press('a', 20)
    t.close()
    g.warp(1, 0x5c, 0x34)
    g.settled()
    g.w(60)
    t.check(m[MUSIC] != S.SOUNDS[0][5][0] or m[MUSIC] == 0x44, "ailleurs : la musique de l'endroit ($%02x)" % m[MUSIC])
    g.stop()
    return t.lines, t.shots


def bar_job(out, _):
    """La barre d'état en bas : le même écran."""
    rom = os.path.join(out, 'bas.gbc')
    subprocess.check_call([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'options.py'),
                           os.environ.get('ROM') or os.path.join('out', 'gulls_of_life.gbc'), 'hud=bas', rom], stdout=subprocess.DEVNULL)
    t = Test(out, rom=rom)
    g, m = t.g, t.g.m
    t.check(m[HUD_BAS] == 1, 'la barre est en bas')
    for column in (0, 1):
        t.open(column)
        t.go(12)
        g.press('a', 10)
        t.check(t.screen_right('barre%d' % column), 'le même écran, colonne %d' % (column + 1))
        t.check(t.close(), 'fermé')
    t.shoot('barre', 'barre en bas')
    g.stop()
    return t.lines, t.shots


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    what = sys.argv[2:] or langue.CODES + ['musiques', 'bruitages', 'salle']
    jobs = [(lists_job, out, w) for w in what if w in langue.CODES]
    jobs += [(music_job, out, n) for n in range(0, S.COUNTS[0], 12) if 'musiques' in what]
    jobs += [(sound_job, out, n) for n in range(0, S.COUNTS[1], 17) if 'bruitages' in what]
    jobs += [(room_job, out, 0), (bar_job, out, 0)] if 'salle' in what else []
    errors, shots = 0, []
    with cf.ProcessPoolExecutor(8) as pool:
        for f in [pool.submit(*j) for j in jobs]:
            lines, s = f.result()
            shots += s
            errors += sum(x.startswith('RATÉ') for x in lines)
            print('\n'.join(lines), flush=True)
    if shots:
        sheet(shots, os.path.join(out, 'planche.png'), cols=6)
    print('\nTout est bon.' if not errors else '\n%d problème(s)' % errors)
    sys.exit(errors > 0)


if __name__ == '__main__':
    main()
