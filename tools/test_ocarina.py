"""Test de l'ocarina de Zelda :
balladeFin.s @gift, balladeObjects.s playOcarina, balladeMusiques.s
roomMusic. (La 20e grille qui le donne, jouée au bouton : tools/test_picross.py.)

- cadeau : une partie qui avait déjà ses 20 grilles le reçoit en parlant à Zelda, une seule fois, avec sa
  vanne ; un coquillage est sous elle : on ne lui parle pas par en dessous (l'objet cacherait sa tête) ;
- partout : son bouton ouvre la liste sur une île, dans une maison, un donjon, sous l'eau, en vue de côté,
  chez un boss ; la chanson joue, l'écran revient tel quel, Link bouge, et elle suit Link de salle en salle ;
  « Comme d'habitude » rend la musique du lieu ; sans l'ocarina, chaque lieu garde la sienne ;
- sauve : sauver, éteindre, rallumer : l'ocarina et la chanson sont là.

Usage : python tools/test_ocarina.py DOSSIER [cadeau|partout|sauve]...   (ROM=chemin pour une autre ROM)
"""
import concurrent.futures as cf
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import (GLOBAL_FLAGS, HEALTH, INV_A, INV_B, MAX_HEALTH, MENU_ACTIVE_STATE, MENU_TYPE, MENU_VOYAGE, PALETTE_THREAD, SCROLL_MODE,  # noqa: E402
                        TEXT_ACTIVE, TREASURES, Game, sheet)
from test_bgb import RESPAWN  # noqa: E402
from test_musiques import CURSOR, DISABLED, MUSIC, PLAYING, VOLUME, Test, sym  # noqa: E402
from test_picross import DONE  # noqa: E402

OCARINA, FLAG, SONG = 0x12, 0x6d, 0xc5be
FLIPPERS, SCALES = 0x2e, 0x4a       # (les Écailles de Sirène : sans elles, pas de plongée)
# (groupe, salle, case, quoi)
PLACES = [(1, 0x9a, 0x55, 'une île'), (3, 0x9e, 0x55, "l'auberge"), (4, 0x5b, 0x97, 'un donjon'),
          (5, 0xd0, 0x26, 'la Fosse, vue de côté'), (4, 0x64, 0x87, 'chez un boss')]


class Ocarina(Test):
    def give(self):
        m = self.g.m
        for item in (OCARINA, FLIPPERS, SCALES):
            m[TREASURES + item // 8] |= 1 << item % 8
        m[GLOBAL_FLAGS + FLAG // 8] |= 1 << FLAG % 8
        m[INV_A], m[INV_B] = OCARINA, 0x05
        m[MAX_HEALTH] = m[HEALTH] = 64

    def play(self):
        """Son bouton : la liste."""
        g, m = self.g, self.g.m
        m[HEALTH] = m[MAX_HEALTH]           # (la Fosse : les cœurs sont le souffle)
        g.press('b' if m[INV_B] == OCARINA else 'a', 4)
        ok = g.wait_until(lambda: m[MENU_TYPE] == MENU_VOYAGE and m[MENU_ACTIVE_STATE] == 1 and not m[PALETTE_THREAD], 300)
        g.w(12)
        return ok and self.names_right()

    def leave(self):
        g, m = self.g, self.g.m
        g.press('b', 4)
        g.w(20)
        ok = g.wait_until(lambda: not m[MENU_TYPE] and not m[PALETTE_THREAD], 300)
        g.w(10)
        return ok and not m[TEXT_ACTIVE]

    def pick(self, song):
        """Aller sur le n-ième air, A ; rend son numéro."""
        g, m = self.g, self.g.m
        for _ in range(34):
            if m[CURSOR] == song:
                break
            g.press('down' if song > m[CURSOR] else 'up', 5)
        g.press('a', 10)
        bank, base = sym('musicNumbers')
        return m[bank, base + song]

    def drawn(self):
        """La mémoire vidéo (les deux banques, la carte comprise)."""
        m = self.g.m
        return bytes(m[0, 0x8000:0x9fff]) + bytes(m[1, 0x8000:0x9fff])


def gift(out, lang):
    t = Ocarina(out, lang)
    g, m = t.g, t.g.m
    m[DONE] = 20
    m[INV_A] = 0
    y, x = m[t.zelda + 0x0b], m[t.zelda + 0x0d]
    m[0xd00b], m[0xd00d] = y + 0x20, x
    g.w(4)
    g.hold('up', 30)
    g.press('a', 20)
    t.check(m[0xd00b] > y + 0x14 and not m[TEXT_ACTIVE], 'sous Zelda : le coquillage, on ne passe pas')
    t.check(t.talk() == 0x5c99, "20 grilles déjà faites : son cadeau (%04x)" % g.text)
    pages = 0
    while not g.has(OCARINA) and pages < 10:
        g.w(70)
        t.shoot('1_cadeau%d' % pages, 'son cadeau')
        g.press('a', 30)
        pages += 1
    t.check(g.has(OCARINA) and g.global_flag(FLAG) and g.wait_text(200) and g.text == 0x72, "l'ocarina (%d pages ; %04x)" % (pages, g.text))
    g.w(60)
    t.shoot('2_recu', 'reçu')
    g.text_through()
    t.check(not m[DISABLED] and OCARINA in (m[INV_A], m[INV_B]), 'il est sur un bouton, Link a la main')
    again = t.talk()
    t.check(again == 0x5c5f or 0x5c00 <= again < 0x5c99, 'elle ne le redonne pas (%04x)' % again)
    g.choose(3, 4)
    g.text_through()
    g.goto(None, x - 40)
    g.face('left')
    t.check(t.play() and m[PLAYING] == 0, 'son bouton : la liste')
    t.shoot('3_liste', 'la liste')
    t.leave()
    g.stop()
    return t.lines, t.shots


def everywhere(out, lang):
    t = Ocarina(out, lang)
    g, m = t.g, t.g.m
    usual = []
    for group, room, pos, what in PLACES[:-1]:      # (le boss : on ne sort pas de force de sa présentation)
        g.warp(group, room, pos)
        g.w(60)
        g.text_through()
        usual.append(m[MUSIC])
    usual.append(0)
    t.check(len(set(usual)) > 3, "sans l'ocarina, chacun sa musique : " + ' '.join('%02x' % v for v in usual))
    t.give()
    song = 0
    for k, (group, room, pos, what) in enumerate(PLACES[:-1]):
        g.warp(group, room, pos)
        g.w(60)
        g.text_through()
        t.check(m[MUSIC] == (song or usual[k]), "%s : %s ($%02x)" % (what, "l'air choisi avant suit Link" if song else 'sa musique', m[MUSIC]))
        g.face('down')
        g.w(20)
        t.shoot('4_%d_avant' % k, what)
        before = t.drawn()
        ok = t.check(t.play(), '%s : la liste' % what)
        if k == 0:
            t.shoot('4_liste', 'la liste')
        song = t.pick(5 + 3 * k)
        t.check(m[MUSIC] == song and m[SONG] == song, "%s : l'air joue ($%02x)" % (what, m[MUSIC]))
        ok = t.leave()
        after = t.drawn()
        diff = sum(a != b for a, b in zip(before, after))
        t.shoot('4_%d_apres' % k, '%s, après (%d octets)' % (what, diff))
        t.check(ok and diff < 1300 and g.where() == (group, room), "%s : l'écran revient (%d octets de dessin changés)" % (what, diff))
        x = m[0xd00d]
        g.hold('left', 16)
        g.hold('right', 24)
        t.check(m[0xd00d] != x and not m[DISABLED] and m[MUSIC] == song and m[VOLUME] == 3, '%s : Link bouge, la chanson continue' % what)
    # une vraie porte, et une salle voisine
    g.warp(1, 0x5b, 0x45)
    g.text_through()
    t.check(m[MUSIC] == song, "l'île de Marine : l'air choisi aussi")
    g.stand(4, 4)
    for _ in range(6):
        g.hold('up', 8)
        if g.where()[0] == 3:
            break
    g.settled()
    g.w(40)
    t.check(g.where() == (3, 0x2a) and m[MUSIC] == song, 'par une porte : pareil')
    g.warp(1, 0x9a, 0x55)
    g.text_through()
    g.face('down')
    t.play()
    t.check(m[PLAYING] == 5 + 3 * (len(PLACES) - 2), "la liste montre l'air choisi")
    t.pick(0)
    t.check(m[SONG] == 0 and m[MUSIC] == usual[0], "« Comme d'habitude » : la musique du lieu ($%02x)" % m[MUSIC])
    t.leave()
    for (group, room, pos, what), want in list(zip(PLACES, usual))[1:3]:
        g.warp(group, room, pos)
        g.w(60)
        t.check(m[MUSIC] == want, '%s : sa musique ($%02x)' % (what, m[MUSIC]))
    # chez un boss : dès que Link a la main
    group, room, pos, what = PLACES[-1]
    g.warp(group, room, pos)
    g.w(60)
    for _ in range(20):
        g.text_through()
        if not m[DISABLED] and not m[0xcc02]:
            break
        g.w(30)
    m[HEALTH] = m[MAX_HEALTH]
    t.shoot('6_boss', what)
    t.check(t.play(), '%s : la liste' % what)
    song = t.pick(12)
    t.check(t.leave() and m[MUSIC] == song and g.where() == (group, room), "%s : l'air joue, le combat reprend ($%02x)" % (what, m[MUSIC]))
    g.w(60)
    t.shoot('6_boss2', '%s, après' % what)
    g.stop()
    return t.lines, t.shots


def saved(out, lang):
    t = Ocarina(out, lang)
    g, m = t.g, t.g.m
    t.give()
    g.warp(1, 0x9a, 0x55)
    g.text_through()
    g.face('down')
    t.play()
    song = t.pick(9)
    t.leave()
    # (où la partie reprendra : ici, pas dans la salle du menu de test)
    y, x = g.link()
    for k, v in ((RESPAWN, 1), (RESPAWN + 1, 0x9a), (RESPAWN + 3, 0), (RESPAWN + 4, y), (RESPAWN + 5, x)):
        m[k] = v
    for b in ('start', 'select'):
        g.pb.button_press(b)
    g.w(6)
    for b in ('start', 'select'):
        g.pb.button_release(b)
    g.w(90)
    g.press('down', 20)
    g.press('a', 90)
    sav = bytes(g.pb.memory[0, 0xa000 + i] for i in range(0x2000))
    g.stop()
    # la console rallumée
    t.g = g = Game()
    m = g.m
    for i, v in enumerate(sav):
        g.pb.memory[0, 0xa000 + i] = v
    g.title()
    for b, n in (('start', 60), ('a', 60), ('a', 120)):
        g.press(b, n)
    g.wait_until(lambda: g.where() == (1, 0x9a) and m[SCROLL_MODE] & 1 and not m[PALETTE_THREAD], 900)
    g.w(90)
    g.text_through()
    t.shoot('5_rallumee', 'la partie reprise')
    t.check(g.has(OCARINA) and g.global_flag(FLAG) and m[INV_A] == OCARINA, "l'ocarina est toujours là (salle %d:%02x)" % g.where())
    t.check(g.where() == (1, 0x9a) and m[SONG] == song and m[MUSIC] == song, "et la chanson choisie joue ($%02x, voulu $%02x)" % (m[MUSIC], song))
    g.face('down')
    t.check(t.play() and m[PLAYING] == 9, "la liste montre l'air choisi")
    t.leave()
    g.stop()
    return t.lines, t.shots


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    what = sys.argv[2:] or ['cadeau', 'partout', 'sauve']
    jobs = [(gift, 'fr'), (gift, 'en')] * ('cadeau' in what) + [(everywhere, 'fr')] * ('partout' in what) + [(saved, 'fr')] * ('sauve' in what)
    errors, shots = 0, []
    with cf.ProcessPoolExecutor(4) as pool:
        for f in [pool.submit(job, out, lang) for job, lang in jobs]:
            lines, s = f.result()
            shots += s
            errors += sum(x.startswith('RATÉ') for x in lines)
            print('\n'.join(lines), flush=True)
    sheet(shots, os.path.join(out, 'planche.png'), cols=6)
    print('\nTout est bon.' if not errors else '\n%d problème(s)' % errors)
    sys.exit(errors > 0)


if __name__ == '__main__':
    main()
