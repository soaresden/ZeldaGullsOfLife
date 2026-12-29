"""Les aperçus de l'atelier de la page : la plage, dans chaque langue, les cœurs en haut ou en bas
(atelier/img/<langue>_haut.png, <langue>_bas.png), joués dans PyBoy avec les ROM compilées
(out/gulls_of_life.gbc et out/gulls_of_life_<langue>.gbc).

Usage : python tools/make_apercus.py [langue...]
"""
import io
import os
import sys
from concurrent.futures import ProcessPoolExecutor

from pyboy import PyBoy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGUAGES = ('fr', 'en', 'es', 'de', 'pt')
TEXT_ACTIVE = 0xcba0


def shot(lang, bottom):
    rom = bytearray(open(os.path.join(ROOT, 'out', 'gulls_of_life%s.gbc' % ('' if lang in ('fr', 'en') else '_' + lang)), 'rb').read())
    options = rom.find(b'GULLSOPT', 0, 0x4000)
    rom[options + 0x10], rom[options + 0x11] = bottom, 1 if lang == 'en' else 2
    pb = PyBoy(io.BytesIO(bytes(rom)), window='null', sound_emulated=True)
    pb.set_emulation_speed(0)
    pb.tick(900, True)
    for b, n in (('start', 150), ('start', 60), ('a', 60), ('a', 80), ('a', 14), ('start', 24), ('a', 64), ('a', 64), ('a', 4)):
        pb.button(b, 3)
        pb.tick(n, True)
    for _ in range(400):
        pb.tick(4, True)
        if pb.memory[TEXT_ACTIVE]:
            break
    pb.tick(200, True)
    name = os.path.join(ROOT, 'atelier', 'img', '%s_%s.png' % (lang, 'bas' if bottom else 'haut'))
    pb.screen.image.convert('RGB').quantize(64).save(name, optimize=True)
    pb.stop(save=False)
    return name


if __name__ == '__main__':
    with ProcessPoolExecutor(5) as pool:
        for r in [pool.submit(shot, lang, bottom) for lang in sys.argv[1:] or LANGUAGES for bottom in (0, 1)]:
            print('->', os.path.relpath(r.result(), ROOT))
