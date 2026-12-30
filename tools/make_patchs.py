"""Le patch de l'atelier de la page (atelier/atelier.js) : atelier/patchs/gulls.bps, d'Oracle of Ages (USA) au jeu
compilé (out/gulls_of_life.gbc), avec ses cinq langues.

Usage : python tools/make_patchs.py "chemin/ROM Ages (USA).gbc"
"""
import os
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bps  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'atelier', 'patchs')


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    source = open(sys.argv[1], 'rb').read()
    assert zlib.crc32(source) == 0x3800a387, 'il faut Oracle of Ages (USA), CRC32 3800a387'
    target = open(os.path.join(ROOT, 'out', 'gulls_of_life.gbc'), 'rb').read()
    patch = bps.encode(source, target)
    assert bps.decode(source, patch) == target
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, 'gulls.bps'), 'wb').write(patch)
    print('%d octets, %08x' % (len(patch), zlib.crc32(target)))


if __name__ == '__main__':
    main()
