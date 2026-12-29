"""Test de la langue réglée dans la ROM (BALLADE_OPT_LANGUE, tools/options.py), dans PyBoy : demandée sur la
plage (0), toujours l'anglais (1), toujours l'autre langue (2). Les menus du tout premier démarrage, la question
(posée ou non), la langue de la partie ; et une sauvegarde faite dans une langue, reprise dans une ROM de l'autre.

Usage : python tools/test_langues.py DOSSIER [ROM]
"""
import io
import os
import sys
from concurrent.futures import ProcessPoolExecutor

from pyboy import PyBoy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = sys.argv[2] if len(sys.argv) > 2 else os.environ.get('ROM') or os.path.join(ROOT, 'out', 'gulls_of_life.gbc')
LANGUAGE, TEXT_ACTIVE, TEXT_INDEX = 0xc62a, 0xcba0, 0xcba2
QUESTION = 0x17


def rom_with(option):
    rom = bytearray(open(ROM, 'rb').read())
    rom[rom.find(b'GULLSOPT', 0, 0x4000) + 0x11] = option
    return io.BytesIO(bytes(rom))


def play(option, folder, save=None):
    """Rend (la langue des premiers menus, la question posée, la langue sur la plage, la sauvegarde)."""
    pb = PyBoy(rom_with(option), window='null', sound_emulated=True, ram_file=io.BytesIO(save) if save else None)
    pb.set_emulation_speed(0)

    def press(b, n):
        pb.button(b, 3)
        pb.tick(n, True)
    pb.tick(900, True)
    press('start', 150)
    press('start', 60)
    menus = pb.memory[LANGUAGE]
    pb.screen.image.save(os.path.join(folder, 'menus_%d%s.png' % (option, '_reprise' if save else '')))
    if save:
        for _ in range(3):          # le fichier, puis la partie
            press('a', 80)
        pb.tick(200, True)
        return menus, False, pb.memory[LANGUAGE], None
    for b, n in (('a', 60), ('a', 80), ('a', 14), ('start', 24), ('a', 64), ('a', 64), ('a', 4)):
        press(b, n)
    for _ in range(300):
        pb.tick(4, True)
        if pb.memory[TEXT_ACTIVE]:
            break
    asked = pb.memory[TEXT_INDEX] == QUESTION
    if asked:
        pb.tick(120, True)
        press('a', 60)              # la première : l'autre langue
    pb.tick(200, True)
    pb.screen.image.save(os.path.join(folder, 'plage_%d.png' % option))
    lang = pb.memory[LANGUAGE]
    out = io.BytesIO()
    # Sauver : Start + Select, « sauver et continuer »
    for _ in range(60):
        if pb.memory[0xcc8a] == 0 and not pb.memory[TEXT_ACTIVE]:
            break
        press('a', 30)
    pb.stop(save=True, ram_file=out)
    return menus, asked, lang, out.getvalue()


def main():
    folder = sys.argv[1]
    os.makedirs(folder, exist_ok=True)
    ok = True

    def check(what, got, want):
        nonlocal ok
        ok &= got == want
        print('%s : %s%s' % ('ok  ' if got == want else 'RATÉ', what, '' if got == want else ' : %s au lieu de %s' % (got, want)))
    with ProcessPoolExecutor(3) as pool:
        runs = [pool.submit(play, option, folder) for option in range(3)]
        (m0, q0, l0, s0), (m1, q1, l1, s1), (m2, q2, l2, s2) = [r.result() for r in runs]
        check('sans réglage, les premiers menus en anglais', m0, 0)
        check('sans réglage, la question est posée', q0, True)
        check('sans réglage, la langue choisie', l0, 1)
        check('anglais : menus, pas de question, la partie', (m1, q1, l1), (0, False, 0))
        check('autre langue : menus, pas de question, la partie', (m2, q2, l2), (1, False, 1))
        a, b = pool.submit(play, 1, folder, s0), pool.submit(play, 2, folder, s1)
        check("une partie de l'autre langue, dans la ROM anglaise", a.result()[::2], (0, 0))
        check("une partie en anglais, dans la ROM de l'autre langue", b.result()[::2], (1, 1))
    print('tout est bon' if ok else 'RATÉ')
    sys.exit(not ok)


if __name__ == '__main__':
    main()
