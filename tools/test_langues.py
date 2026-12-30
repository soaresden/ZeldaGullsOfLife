"""Test du choix de la langue, au tout début du jeu, dans PyBoy : l'écran des drapeaux (oracles-disasm/code/ages/
balladeLangue.s), dans les cinq langues.

- une cartouche neuve : l'écran vient après les logos, placé sur l'anglais (Start pendant les logos ne le saute pas) ;
  la langue choisie est celle des menus, de la partie, du retour au titre et de la console rallumée, sans le redemander ;
- une sauvegarde d'une version d'avant (la langue en $bff0, sans la marque en $bff3) : l'écran vient une fois, placé sur
  sa langue, et la partie est intacte ;
- Select tenu pendant les logos le rappelle, et le fichier prend la nouvelle langue ;
- une mémoire pleine de n'importe quoi ;
- la langue réglée dans la ROM (tools/options.py) : jamais d'écran, toujours celle-là.

Usage : python tools/test_langues.py DOSSIER_CAPTURES [ROM]
"""
import io
import os
import sys
from concurrent.futures import ProcessPoolExecutor

from pyboy import PyBoy

import langue

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else ''
ROM = sys.argv[2] if len(sys.argv) > 2 else os.environ.get('ROM') or os.path.join(ROOT, 'out', 'gulls_of_life.gbc')
LANGUAGE, TEXT_ACTIVE, STAGE = 0xc62a, 0xcba0, 0xc2e6
ASK, STATE, CHOICE = 0xcd3d, 0xcbc0, 0xcbc1           # LANGUE_ASK, LANGUE_STATE, LANGUE_CHOICE
WATCH = (0xc6aa, 0xc6ab, 0xc6ad, 0xc688, 0xc689)      # la vie, les rubis, les objets de A et B


class Console:
    def __init__(self, sram=None, option=0):
        rom = bytearray(open(ROM, 'rb').read())
        rom[rom.find(b'GULLSOPT', 0, 0x4000) + 0x11] = option
        self.pb = PyBoy(io.BytesIO(bytes(rom)), window='null', sound_emulated=True, ram_file=io.BytesIO(sram or bytes(0x2000)))
        self.pb.set_emulation_speed(0)
        self.m = self.pb.memory

    def w(self, n):
        self.pb.tick(n, True)

    def press(self, b, n=4):
        self.pb.button(b, 3)
        self.w(n)

    def shot(self, name):
        self.pb.screen.image.save(os.path.join(OUT, name + '.png'))

    def flags(self, during=None):
        """Les logos passés : la langue visée par l'écran des drapeaux, ou None s'il ne vient pas."""
        for n in range(700):
            if during:
                during(n)
            self.w(1)
            if self.m[ASK] & 0x80 and self.m[STAGE] >= 2 and self.m[STATE] == 1:
                self.w(60)
                return self.m[CHOICE]
            if self.m[STAGE] == 2 and not self.m[ASK] & 0x80:
                return None
        return 'rien'

    def choose(self, n, button='a'):
        while self.m[CHOICE] != n:
            self.press('right' if n > self.m[CHOICE] else 'left', 20)
        self.press(button, 120)

    def files(self):
        """Du film au choix du fichier."""
        self.press('start', 150)
        self.press('start', 90)
        return self.m[LANGUAGE]

    def new_game(self):
        for b, n in (('a', 60), ('a', 80), ('a', 14), ('start', 24), ('a', 64), ('a', 64), ('a', 4)):
            self.press(b, n)
        for _ in range(300):
            self.w(4)
            if self.m[TEXT_ACTIVE]:
                break
        self.w(160)

    def control(self):
        quiet = 0
        for _ in range(400):
            self.press('a', 10) if self.m[TEXT_ACTIVE] else self.w(10)
            quiet = 0 if self.m[TEXT_ACTIVE] or self.m[0xcc8a] else quiet + 1
            if quiet > 12:
                return True
        return False

    def save_and_quit(self):
        self.pb.button_press('start')
        self.pb.button_press('select')
        self.w(6)
        self.pb.button_release('start')
        self.pb.button_release('select')
        self.w(120)
        self.press('down', 20)
        self.press('down', 20)
        self.press('a', 60)

    def load(self):
        """Du choix du fichier à la partie."""
        for _ in range(3):
            self.press('a', 80)
        self.w(200)
        return self.m[LANGUAGE]

    def off(self):
        out = io.BytesIO()
        self.pb.stop(save=True, ram_file=out)
        return out.getvalue()


class Report:
    def __init__(self, code):
        self.name, self.lines = langue.NAMES[code], []

    def __call__(self, ok, what, got=''):
        self.lines.append('%s %s : %s %s' % ('ok  ' if ok else 'RATÉ', self.name, what, '' if ok else got))


def whole(n):
    """Une cartouche neuve, dans la langue n : de l'écran des drapeaux à la console rallumée."""
    code = langue.CODES[n]
    check, c = Report(code), Console()
    at = c.flags(lambda k: k % 40 == 20 and c.pb.button('start', 3))
    check(at == 0, "les drapeaux viennent après les logos, sur l'anglais", at)
    c.choose(n, 'start' if n % 2 else 'a')
    check(c.m[ASK] == 0 and c.m[0, 0xbff0] == n and c.m[LANGUAGE] == n, 'la langue est retenue')
    check(c.files() == n, 'le choix du fichier', c.m[LANGUAGE])
    c.shot('2_fichiers_' + code)
    c.new_game()
    c.shot('3_plage_' + code)
    check(c.m[LANGUAGE] == n and c.m[TEXT_ACTIVE], 'la plage, sans question')
    check(c.control(), 'Link se relève et peut marcher')
    before = [c.m[a] for a in WATCH]
    c.save_and_quit()
    check(c.flags() is None, 'sauver et quitter : les drapeaux ne reviennent pas')
    c.w(400)
    check(c.files() == n and c.load() == n and [c.m[a] for a in WATCH] == before, 'la partie reprise')
    sram = c.off()
    c = Console(sram)
    check(c.flags() is None, 'console rallumée : les drapeaux ne reviennent pas')
    c.w(400)
    check(c.files() == n and c.load() == n and [c.m[a] for a in WATCH] == before, 'la partie reprise, console rallumée')
    c.shot('4_reprise_' + code)
    c.off()
    return check.lines, sram


def later(n, sram):
    """La sauvegarde faite dans la langue n, dans d'autres cas."""
    code = langue.CODES[n]
    check = Report(code)
    # D'une version d'avant : pas de marque
    old = bytearray(sram)
    old[0x1ff3] = 0
    c = Console(bytes(old))
    at = c.flags()
    check(at == n, "une sauvegarde d'avant : les drapeaux, sur sa langue", at)
    c.shot('5_avant_' + code)
    c.press('a', 120)
    check(c.files() == n and c.load() == n, 'sa partie')
    again = c.off()
    check(bytes(again[:0x1ff0]) == bytes(sram[:0x1ff0]), 'ses fichiers sont intacts')
    c = Console(again)
    check(c.flags() is None, 'une seule fois')
    c.off()
    # Select, dès l'allumage : la langue d'après
    c, new = Console(sram), (n + 1) % len(langue.CODES)
    c.pb.button_press('select')
    at = c.flags()
    c.pb.button_release('select')
    check(at == n, 'Select tenu rappelle les drapeaux, sur sa langue', at)
    c.w(10)
    c.choose(new)
    check(c.files() == new and c.load() == new, "le même fichier, dans la langue d'après")
    c.control()
    c.save_and_quit()
    c.flags()
    c.w(400)
    check(c.files() == new and c.load() == new, '... sauvé et repris')
    c.off()
    # Une ROM d'une seule langue
    c = Console(sram, option=1 + new)
    c.pb.button_press('select')
    at = c.flags()
    c.pb.button_release('select')
    c.w(400)
    check(at is None and c.files() == new and c.load() == new, 'langue=%s dans la ROM : jamais de drapeaux, même avec Select' % langue.CODES[new], at)
    c.off()
    return check.lines


def odd():
    """Une mémoire pleine de n'importe quoi."""
    lines = []
    for name, sram in (('de $ff', b'\xff' * 0x2000), ('au hasard', bytes((k * 73 + (k >> 5)) & 255 for k in range(0x2000)))):
        c = Console(sram)
        at = c.flags()
        c.choose(4)
        ok = at == 0 and c.files() == 4
        c.new_game()
        ok = ok and c.m[LANGUAGE] == 4 and c.m[TEXT_ACTIVE]
        lines.append("%s une mémoire pleine %s : les drapeaux, sur l'anglais, puis une partie" % ('ok  ' if ok else 'RATÉ', name))
        c.off()
    return lines


def main():
    os.makedirs(OUT, exist_ok=True)
    lines = []
    with ProcessPoolExecutor(6) as pool:
        strange = pool.submit(odd)
        runs = [r.result() for r in [pool.submit(whole, n) for n in range(len(langue.CODES))]]
        for found, _ in runs:
            lines += found
        for r in [pool.submit(later, n, sram) for n, (_, sram) in enumerate(runs)]:
            lines += r.result()
        lines += strange.result()
    print('\n'.join(lines))
    bad = sum(line.startswith('RATÉ') for line in lines)
    print('%d raté(s)' % bad if bad else 'tout est bon')
    sys.exit(bool(bad))


if __name__ == '__main__':
    main()
