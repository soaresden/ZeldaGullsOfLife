"""Test du numéro de version.

Le numéro est dans un seul fichier, VERSION (celui de la prochaine version à publier) : l'écran titre
(tools/make_title.py) et l'appli Android (android/construire.sh) le lisent.

- l'écran titre de la ROM affiche bien ce numéro ;
- il n'est pas déjà pris : dès qu'une version est publiée (étiquette vX.Y.Z) et que le travail reprend, ce
  test échoue jusqu'à ce qu'on écrive le numéro suivant dans VERSION ;
- l'appli Android le prend aussi, et son numéro interne augmente.

Usage : python tools/test_version.py DOSSIER   (ROM=chemin pour une autre ROM)
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_title as T  # noqa: E402
from debug_menu import Game  # noqa: E402

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
errors = 0


def check(ok, what):
    global errors
    errors += not ok
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)


def git(*args):
    return subprocess.run(['git', '-C', T.ROOT, *args], capture_output=True, text=True).stdout.split()


def number(text):
    return tuple(int(n) for n in text.split('.'))


version = open(os.path.join(T.ROOT, 'VERSION'), encoding='utf-8').read().strip()
check(re.fullmatch(r'\d+\.\d+\.\d+', version) and T.VERSION == 'V' + version, 'le fichier VERSION : %s' % version)
tags = [t[1:] for t in git('tag') if re.fullmatch(r'v\d+\.\d+\.\d+', t)]
if tags:
    last = max(tags, key=number)
    # (sur l'étiquette même, rien de changé : c'est la version publiée)
    published = 'v' + version in git('tag', '--points-at', 'HEAD') and not git('status', '--porcelain', '-uno')
    check(number(version) > number(last) or published, 'plus grand que la dernière version publiée (%s)' % last)
script = open(os.path.join(T.ROOT, 'android', 'construire.sh'), encoding='utf-8').read()
check('../VERSION' in script, "l'appli Android lit le même fichier")
g = Game()
g.title()
g.shot(os.path.join(out, 'titre.png'))
screen = g.pb.screen.image.convert('RGB')
pix, _ = T.draw()
y0 = T.H - 15
box = [(x, y) for y in range(y0, y0 + 5) for x in range(T.W - 40, T.W)]
white = max(screen.getpixel(p) for p in box)
check(all((screen.getpixel((x, y)) == white) == (pix[y][x] == 3) for x, y in box), "l'écran titre affiche %s" % T.VERSION)
g.stop()
print('\nTout est bon.' if not errors else '\n%d problème(s)' % errors)
sys.exit(errors > 0)
