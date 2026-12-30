"""Test de la liste des musiques (code/ages/balladeMusiques.s) : Zelda, en visite sur l'île de Marine
(1:5b), demande si on veut écouter de la musique.

- Non : une de ses répliques, ou la salle cachée ; Oui : la liste, en plein écran ;
- Haut, Bas (la liste fait le tour), Gauche et Droite (cinq d'un coup) : l'air choisi est à l'écran, et
  chaque nom affiché est le bon (la mémoire vidéo est comparée à la ROM) ;
- A : l'air choisi joue vraiment (le moteur du son lit ses notes), les 33 ; le premier choix, « Comme
  d'habitude » : la musique du lieu ;
- B : l'île revient, l'air choisi continue, sur
  la plage et chez Marine, jusqu'à ce qu'on choisisse la Ballade ou qu'on quitte l'île ; ses dessins, Link bouge ; Zelda parle de la salle cachée tant que Link
  n'y est pas allé, plus après.

Usage : python tools/test_musiques.py DOSSIER [en|fr|pt|de|es|airs]...   (ROM=chemin pour une autre ROM)
"""
import concurrent.futures as cf
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import langue  # noqa: E402
from debug_menu import GLOBAL_FLAGS, MENU_ACTIVE_STATE, MENU_TYPE, MENU_VOYAGE, PALETTE_THREAD, TEXT_ACTIVE, Game, sheet  # noqa: E402

CURSOR, SCROLL, PLAYING = 0xcbb3, 0xcbb4, 0xcbb5
MUSIC, DISABLED, VOLUME, ROOM_EF = 0xcc35, 0xcc8a, 0xc022, 0xca00 + 0xef
CHANNEL_PTRS, CHANNEL_BANKS = 0xffe2, 0xffda
GLOBALFLAG_FIN, GLOBALFLAG_ZELDA = 0x5d, 0x66
ILE, COUNT = 0x44, 34          # (la musique des salles de l'île de Marine : la Ballade)
SYM = {}
for line in open(os.environ.get('SYM') or os.path.join(ROOT, 'oracles-disasm', 'ages.sym'), encoding='utf-8'):
    p = line.split()
    if len(p) == 2 and ':' in p[0]:
        SYM[p[1]] = tuple(int(x, 16) for x in p[0].split(':'))


def sym(name):
    return next(v for k, v in SYM.items() if k == name or k.endswith('.' + name))


class Test:
    def __init__(self, out, lang):
        self.lines, self.shots, self.out, self.lang = [], [], out, lang
        self.g = g = Game()
        g.level(1, 'Ville', lang)
        g.text_through()
        for f in (GLOBALFLAG_FIN, GLOBALFLAG_ZELDA):
            g.m[GLOBAL_FLAGS + (f >> 3)] |= 1 << (f & 7)
        g.warp(1, 0x5b, 0x45)
        g.settled()
        g.w(60)
        g.text_through()
        self.zelda = next(p for p in range(0xd040, 0xe000, 0x100)
                          if g.m[p] and g.m[p + 1] == 0xeb and g.m[p + 2] == 0x24)

    def check(self, ok, what):
        self.lines.append(('ok   ' if ok else 'RATÉ ') + self.lang + ' : ' + what)
        return ok

    def shoot(self, name, label):
        path = os.path.join(self.out, '%s_%s.png' % (self.lang, name))
        self.g.shot(path)
        self.shots.append((path, label))

    def talk(self):
        """Devant Zelda, A : sa question."""
        g, m = self.g, self.g.m
        # (à sa gauche : un gros coquillage est sous elle)
        m[0xd00b], m[0xd00d] = m[self.zelda + 0x0b], m[self.zelda + 0x0d] - 16
        g.w(4)
        g.face('right')
        g.press('a', 10)
        g.wait_text()
        return g.text

    def open(self):
        self.talk()
        g, m = self.g, self.g.m
        g.choose(0, 4)
        ok = g.wait_until(lambda: m[MENU_TYPE] == MENU_VOYAGE and m[MENU_ACTIVE_STATE] == 1 and not m[PALETTE_THREAD], 300)
        g.w(12)
        return ok

    def names_right(self):
        """Chaque ligne : ses 32 tuiles, comparées au nom de l'air dans la ROM."""
        m = self.g.m
        for row in range(8):
            song = m[SCROLL] + row
            bank, base = sym('musicNames' + self.lang.capitalize() + ('2' if song >= 32 else ''))
            for i in range(32):
                cell = 0x9800 + (2 + row * 2 + i // 16) * 32 + 4 + i % 16
                tile, attr = m[0, cell], m[1, cell]
                pal = 2 if song == m[CURSOR] else 3 if song == m[PLAYING] else 1
                if attr != (8 | pal):
                    return False
                at = 0x8000 + tile * 16 if tile >= 0x80 else 0x9000 + tile * 16
                rom = base + song % 32 * 512 + i * 16
                if m[1, at:at + 15] != m[bank, rom:rom + 15]:       # (15 : la banque est pleine, PyBoy refuse sa fin)
                    return False
        return True

    def heard(self, song_id):
        """Un canal de la musique lit bien les notes de ce morceau."""
        m = self.g.m
        bank, ptr = sym('soundPointers')
        entry = ptr + song_id * 3
        return m[bank, entry:entry + 3], [(m[CHANNEL_BANKS + c], m[CHANNEL_PTRS + 2 * c] | m[CHANNEL_PTRS + 2 * c + 1] << 8) for c in range(8)]


def visit(out, lang):
    t = Test(out, lang)
    g, m = t.g, t.g.m
    before = bytes(m[0, 0x8000:0x9800]), bytes(m[1, 0x8000:0x9800])
    t.check(m[MUSIC] == ILE, "la musique de l'île (%02x)" % m[MUSIC])
    t.check(t.talk() == 0x5c5f, 'Zelda présente son carnet de picross, et la musique (%04x)' % g.text)
    for _ in range(12):
        if not g.wait_until(lambda: g.options_shown() >= 4, 90):
            g.press('a', 4)
    g.w(20)
    t.shoot('1_question', 'Zelda propose')
    g.choose(3, 4)
    g.wait_text()
    t.check(g.text in (0x5c0b, 0x5c0c, 0x5c0d, 0x5c0e, 0x5c4d), 'non : une de ses répliques (%04x)' % g.text)
    g.text_through()
    t.check(t.open(), 'oui : la liste')
    t.check(m[CURSOR] == 0 and m[PLAYING] == 0 and t.names_right(), "la liste, « Comme d'habitude » marqué")
    t.check(m[VOLUME] == 3, 'la musique à plein volume (%d)' % m[VOLUME])
    t.shoot('2_liste', 'la liste')
    ok = True
    for button, times, cursor, scroll in (('up', 1, 33, 26), ('down', 1, 0, 0), ('down', 9, 9, 2), ('right', 1, 14, 7),
                                          ('up', 9, 5, 5), ('right', 5, 30, 23), ('right', 1, 33, 26), ('left', 1, 28, 26), ('left', 6, 0, 0),
                                          ('right', 1, 5, 0), ('down', 3, 8, 1)):
        for _ in range(times):
            g.press(button, 5)
        g.w(12)
        ok &= t.check((m[CURSOR], m[SCROLL]) == (cursor, scroll) and t.names_right(),
                      '%s x%d : air %d, la liste depuis %d' % (button, times, m[CURSOR], m[SCROLL]))
    bank, base = sym('musicNumbers')
    song = m[bank, base + 8]
    g.press('a', 20)
    t.check(m[PLAYING] == 8 and m[MUSIC] == song, "A : l'air 9 joue")
    g.press('down', 5)
    g.press('down', 20)
    t.shoot('3_ecoute', "un air qu'on écoute")
    for n in range(5):
        g.press('right', 5)
    g.w(16)
    t.shoot('4_fin', 'la fin de la liste')
    g.press('b', 10)
    g.wait_until(lambda: not m[MENU_TYPE], 300)
    g.wait_text()
    t.check(g.text == 0x5c4d, 'B : Zelda parle de la salle cachée (%04x)' % g.text)
    g.w(110)
    t.shoot('5_cachee', 'la salle cachée')
    g.text_through()
    after = bytes(m[0, 0x8000:0x9800]), bytes(m[1, 0x8000:0x9800])
    diff = sum(a != b for x, y in zip(before, after) for a, b in zip(x, y))
    def plays(want):
        """C'est lui que le jeu croit jouer, et les notes défilent."""
        a = t.heard(want)[1]
        g.w(200)
        return m[MUSIC] == want and a != t.heard(want)[1]

    t.check(plays(song) and m[VOLUME] == 3, "l'air choisi continue sur l'île ($%02x)" % m[MUSIC])
    t.check(g.where() == (1, 0x5b) and not m[DISABLED], 'Link a la main')
    x = m[0xd00d]
    g.hold('left', 20)
    t.check(m[0xd00d] != x, 'il marche')
    t.shoot('6_retour', "l'île, après (%d octets de dessin changés)" % diff)
    for room, pos, what in ((0x5c, 0x45, 'le terrain de volley'), (0x32a, 0x55, 'chez Marine'), (0x5b, 0x45, 'la plage')):
        g.warp(room >> 8 or 1, room & 255, pos)
        g.settled()
        g.w(60)
        g.text_through()
        t.check(plays(song), "%s : toujours l'air choisi ($%02x)" % (what, m[MUSIC]))
    # « Comme d'habitude » : la Ballade revient ; puis de nouveau l'air choisi
    t.zelda = next(p for p in range(0xd040, 0xe000, 0x100) if m[p] and m[p + 1] == 0xeb and m[p + 2] == 0x24)
    t.open()
    t.check(m[PLAYING] == 8, "la liste se souvient de l'air choisi")
    g.press('a', 10)
    t.check(m[MUSIC] == ILE and m[0xc5be] == 0 and m[PLAYING] == 0, "« Comme d'habitude » : la Ballade revient")
    for _ in range(8):
        g.press('down', 5)
    g.press('a', 10)
    g.press('b', 10)
    g.wait_until(lambda: not m[MENU_TYPE], 300)
    g.w(40)
    g.text_through()
    t.check(m[MUSIC] == song, "et de nouveau l'air choisi")
    # quitter l'île : c'est fini ; et y revenir : sa musique
    g.warp(1, 0x9a, 0x55)
    g.settled()
    g.w(60)
    t.check(m[MUSIC] not in (song, ILE), "ailleurs : la musique de l'endroit ($%02x)" % m[MUSIC])
    g.warp(1, 0x5b, 0x45)
    g.settled()
    g.w(60)
    g.text_through()
    t.check(m[MUSIC] == ILE, "de retour sur l'île : la Ballade ($%02x)" % m[MUSIC])
    t.zelda = next(p for p in range(0xd040, 0xe000, 0x100)
                   if m[p] and m[p + 1] == 0xeb and m[p + 2] == 0x24)
    m[ROOM_EF] |= 0x10
    t.open()
    g.press('start', 10)
    g.wait_until(lambda: not m[MENU_TYPE], 300)
    g.w(40)
    t.check(not m[TEXT_ACTIVE] and not m[DISABLED], 'la salle trouvée : elle ne dit plus rien en partant')
    seen = set()
    for n in range(14):
        t.talk()
        g.choose(3, 4)
        g.wait_text()
        seen.add(g.text)
        g.text_through()
        g.w(7 * n % 11)
    t.check(0x5c4d not in seen and len(seen) > 2, 'ses répliques : ' + ' '.join('%04x' % s for s in sorted(seen)))
    g.stop()
    return t.lines, t.shots


def songs(out, first):
    t = Test(out, 'fr')
    g, m = t.g, t.g.m
    t.open()
    bank, base = sym('musicNumbers')
    numbers = list(m[bank, base:base + COUNT])
    for _ in range(first):
        g.press('down', 5)
    for song in range(first, min(first + 8, COUNT)):
        g.press('a', 30)
        a = t.heard(numbers[song] or ILE)
        g.w(200)
        b = t.heard(numbers[song] or ILE)
        moved = sum(x != y for x, y in zip(a[1], b[1]))
        t.check(m[PLAYING] == song and moved >= 1, 'air %2d ($%02x) %s : %s' % (
            song + 1, numbers[song], bytes(a[0]).hex(), ' '.join('%02x:%04x' % c for c in b[1])))
        g.press('down', 5)
    g.stop()
    return t.lines, []


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    what = sys.argv[2:] or langue.CODES + ['airs']
    jobs = [(visit, out, w) for w in what if w != 'airs'] + [(songs, out, n) for n in range(0, COUNT, 8) if 'airs' in what]
    errors, shots = 0, []
    with cf.ProcessPoolExecutor(6) as pool:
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
