"""L'image de l'atelier de la page : le premier écran du jeu, les cinq drapeaux (atelier/img/drapeaux.png), joué dans
PyBoy avec le jeu compilé (out/gulls_of_life.gbc).

Usage : python tools/make_apercus.py
"""
import os

from pyboy import PyBoy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


if __name__ == '__main__':
    pb = PyBoy(os.path.join(ROOT, 'out', 'gulls_of_life.gbc'), window='null', sound_emulated=False, ram_file=None)
    pb.set_emulation_speed(0)
    pb.tick(900, True)
    name = os.path.join(ROOT, 'atelier', 'img', 'drapeaux.png')
    pb.screen.image.convert('RGB').quantize(64).save(name, optimize=True)
    pb.stop(save=False)
    print('->', os.path.relpath(name, ROOT))
