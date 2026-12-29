"""Les patchs de l'atelier de la page (atelier/atelier.js), un par langue : atelier/patchs/<langue>.bps, d'Oracle
of Ages (USA) au jeu compilé dans cette langue, à côté de l'anglais (out/gulls_of_life.gbc, le français, et
out/gulls_of_life_<langue>.gbc ; L2=<langue> ./build.sh). La page règle ensuite la langue et la barre d'état :
les octets d'options du jeu (tools/options.py).

Usage : python tools/make_patchs.py "chemin/ROM Ages (USA).gbc" [langue...]
"""
import os
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bps  # noqa: E402
import langue  # noqa: E402

OUT = os.path.join(langue.ROOT, 'atelier', 'patchs')


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    source = open(sys.argv[1], 'rb').read()
    assert zlib.crc32(source) == 0x3800a387, 'il faut Oracle of Ages (USA), CRC32 3800a387'
    os.makedirs(OUT, exist_ok=True)
    for lang in sys.argv[2:] or langue.NAMES:
        name = 'gulls_of_life.gbc' if lang == 'fr' else 'gulls_of_life_%s.gbc' % lang
        target = open(os.path.join(langue.ROOT, 'out', name), 'rb').read()
        patch = bps.encode(source, target)
        assert bps.decode(source, patch) == target
        open(os.path.join(OUT, lang + '.bps'), 'wb').write(patch)
        print('%s : %d octets, %08x' % (lang, len(patch), zlib.crc32(target)))


if __name__ == '__main__':
    main()
