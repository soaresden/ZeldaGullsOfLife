"""Test dans BGB, un émulateur fidèle au temps de copie vers l'écran (PyBoy ne montre pas ces défauts) :
des copies trop tardives vers l'écran brouilleraient l'inventaire avec la barre d'état en bas.

La même partie, les mêmes touches, avec la barre en haut puis en bas : l'inventaire (équiper trois
objets), la carte et le nom d'un lieu, le menu de voyage, la liste des musiques, la leçon de picross. Et le
réglage de la tunique (l'Anneau Caméléon) : ensuite, la page retrouve toutes ses couleurs. Les
deux doivent donner la même image, au décalage de 16 lignes près quand la barre est là. Les deux écrans de
Zelda doivent vraiment s'ouvrir (le nombre de touches dépend de la longueur de ses phrases : TALK).

BGB n'est pas dans le dépôt : https://bgb.bircd.org ; son chemin dans la variable BGB (sinon le test est
sauté).

Usage : BGB=chemin/bgb64.exe python tools/test_bgb.py DOSSIER   (ROM=chemin pour une autre ROM)
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
ROM = os.path.abspath(os.environ.get('ROM') or os.path.join(ROOT, 'out', 'gulls_of_life.gbc'))
BGB = os.environ.get('BGB')
BIT = {'right': 0x10, 'left': 0x20, 'up': 0x40, 'down': 0x80, 'a': 1, 'b': 2, 'select': 4, 'start': 8}
FLAGS, RESPAWN = 0xc6d0, 0xc62b     # wGlobalFlags, wDeathRespawnBuffer (groupe, salle, ., direction, y, x)
LIMIT = 250     # (le dessin qui saute, les flèches qui clignotent ; un écran brouillé : des milliers)
TALK = 7        # les A pour que Zelda arrive à sa question (TX_5c5f)
# Du démarrage à la partie sauvée (les textes de l'arrivée passés)
BOOT = [900, ('start', 150), ('start', 60), ('a', 60), ('a', 200), ('down', 40), ('a', 80), ('a', 80),
        ('down', 40), ('a', 80), ('a', 400)]
ARRIVAL = [('a', 90)] * 8


def save(out, name='partie', room=0xd9, pos=0x32, link=None):
    """Une sauvegarde : sous l'Arbre-Passage de l'île 8 (ou dans une autre salle du groupe 1), toutes les
    îles repérées (après la fin), Zelda invitée, trois objets. Rend son chemin."""
    from debug_menu import Game
    g = Game(ROM)
    m = g.m
    g.level(8, 'Plage', 'fr')
    g.text_through()
    m[0xc6af], m[0xc68a] = 2, 1             # le bouclier de fer, dans le sac
    m[0xc69a] |= 2
    m[0xc69a + 0x4a // 8] |= 1 << 0x4a % 8  # les Écailles de Sirène, une icône bleue de la 2e page
    m[0xc616 + 0x38 // 8] |= 1 << 0x38 % 8  # l'Anneau Caméléon, le premier de la boîte
    m[0xc6c6] = 0x38
    m[FLAGS + 0x5d // 8] |= 1 << 0x5d % 8   # GLOBALFLAG_BALLADE_FIN : la 9e île
    m[FLAGS + 0x66 // 8] |= 1 << 0x66 % 8   # GLOBALFLAG_BALLADE_ZELDA : en visite chez Marine
    g.warp(1, room, pos)
    g.w(60)
    g.text_through()
    if link:
        m[0xd00b], m[0xd00d] = link
        m[0xc689] = 0                       # (rien sur A : il ne sert qu'à parler)
        g.face('up')
    # Où la partie reprendra : ici, tourné vers l'arbre (ou vers Zelda, dans son hamac)
    y, x = g.link()
    for k, v in ((RESPAWN, 1), (RESPAWN + 1, room), (RESPAWN + 3, 0), (RESPAWN + 4, y), (RESPAWN + 5, x)):
        m[k] = v
    for b in ('start', 'select'):
        g.pb.button_press(b)
    g.w(6)
    for b in ('start', 'select'):
        g.pb.button_release(b)
    g.w(90)
    g.press('down', 20)
    g.press('a', 90)
    path = os.path.join(out, name + '.sav')
    open(path, 'wb').write(bytes(g.pb.memory[0, 0xa000 + i] for i in range(0x2000)))
    g.pb.stop(save=False)
    return path


def demo(steps):
    """Les touches, une par image : 4 images appuyées, puis n relâchées."""
    out = bytearray()
    for s in steps:
        if isinstance(s, int):
            out += bytes(s)
        else:
            out += bytes([sum(BIT[k] for k in s[0].split('+'))]) * 4 + bytes(s[1])
    return bytes(out)


def play(rom, sav, out, steps):
    win = lambda p: os.path.abspath(p).replace('/', '\\')
    open(out + '.dem', 'wb').write(demo(steps))
    subprocess.run([BGB, '-headless', '-runfast', '-nowriteini', '-rom', win(rom), '-loadbatt', win(sav), '-nobattsave',
                    '-set', 'SystemMode=1', '-demoplay', win(out + '.dem'), '-screenonexit', win(out + '.bmp')],
                   timeout=100, cwd=os.path.dirname(BGB))
    return out + '.bmp'


def main():
    from PIL import Image, ImageChops
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    if not BGB or not os.path.exists(BGB):
        print('BGB absent (variable BGB) : test sauté')
        return
    roms = []
    for hud in ('haut', 'bas'):
        roms.append(os.path.join(out, hud + '.gbc'))
        subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'options.py'), ROM, 'hud=' + hud, roms[-1]],
                       check=True, stdout=subprocess.DEVNULL)
    sav, island = save(out), save(out, 'ile', 0x5c, 0x34, (0x2c, 0x40))       # (sous le hamac de Zelda ; le jeu reprend 8 points plus bas)
    bag = [('start', 60), ('a', 30), ('a', 31), ('a', 33), ('b', 30), ('start', 80)]
    travel = [('up', 20), ('a', 90), ('down', 20), ('up', 20), ('up', 20), ('b', 120)]
    steps = [('la partie', [])]
    steps += [('inventaire %d' % n, bag[:n]) for n in range(1, len(bag) + 1)]
    steps += [('la carte', [('select', 90)]), ('un nom sur la carte', [('select', 90), ('a', 60)])]
    steps += [('voyage %d' % (n - 1), travel[:n]) for n in range(2, len(travel) + 1)]
    ring = [('start', 60), ('select', 80)] + [('down', 10)] * 3
    dye = ring + [('a', 40)] + [('right', 4)] * 32 + [('down', 8)] + [('left', 4)] * 24     # (tout à fond)
    steps += [('tunique 1', ring), ('tunique 2', dye), ('tunique 3', dye + [('a', 60)])]
    first = len(steps)          # (la suite : sous le hamac de Zelda, sur l'île de Marine)
    talk = [('up', 4)] * 3 + [('a', 90)] * TALK
    music = [('a', 150), ('down', 20), ('right', 20), ('right', 20), ('up', 20), ('a', 60), ('left', 30), ('b', 150), ('a', 90)]
    steps += [('sa question', talk)] + [('musique %d' % n, talk + music[:n]) for n in range(1, len(music) + 1)]
    # Le tuto : ses phrases, une faute (le coup, Zelda râle), la rangée du bas, l'étape d'après ; Select,
    # la liste, on revient ; Start
    said = [('right', 20), ('a', 200)] + [('a', 90)] * 8
    hit = said + [('up', 10), ('a', 8)]
    scold = hit + [90]
    row = scold + [('a', 60), ('down', 10), ('a', 10)]
    for k in (1, 1, 2, 1, 1):
        row = row + [('right', 10)] * k + [('a', 10)]
    songs = scold + [('a', 60), ('select', 150)]
    lessons = [said[:2], said, hit, scold, row, row + [120], songs, songs + [('down', 20), ('a', 30), ('b', 150)], row + [120, ('start', 150)]]
    steps += [('leçon %d' % n, talk + keys) for n, keys in enumerate(lessons, 1)]
    jobs = [(r, k) for k in range(len(steps)) for r in (0, 1)]
    with ThreadPoolExecutor(6) as ex:
        files = list(ex.map(lambda j: play(roms[j[0]], sav if j[1] < first else island, os.path.join(out, 'b%d_%02d' % j), BOOT + (ARRIVAL if j[1] < first else []) + steps[j[1]][1]), jobs))
    bad, sheet = [], Image.new('RGB', (163 * len(steps), 146 * 2), 'white')

    def opened(name):
        return name in ['musique %d' % n for n in range(1, 8)] + ['leçon %d' % n for n in range(1, 9)]

    def count(a, b):
        return sum(1 for p in ImageChops.difference(a, b).convert('L').tobytes() if p)
    for k, (name, _) in enumerate(steps):
        top, low = (Image.open(files[2 * k + r]).convert('RGB').resize((160, 144), 0) for r in (0, 1))
        sheet.paste(top, (163 * k, 0))
        sheet.paste(low, (163 * k, 146))
        full = count(top, low)
        shifted = count(top.crop((0, 16, 160, 144)), low.crop((0, 0, 160, 128))) + count(
            top.crop((0, 0, 160, 16)), low.crop((0, 128, 160, 144)))
        n = min(full, shifted)
        # (la carte : ce qui reste à trouver clignote, pas au même instant dans les deux)
        limit = 4 * LIMIT if name in ('la carte', 'un nom sur la carte') else LIMIT
        # (les écrans de Zelda : ni la mer ni le sable de l'île en haut à gauche)
        if opened(name) and top.crop((0, 24, 8, 64)).tobytes() == beach.crop((0, 24, 8, 64)).tobytes():
            print("RATÉ %s : l'écran ne s'est pas ouvert" % name)
            bad.append(name)
        if name == 'sa question':
            beach = top
        print('%s %s : %d points différents (barre en haut / en bas)' % ('ok  ' if n < limit else 'RATÉ', name, n))
        if n >= limit:
            bad.append(name)
    # La tunique : les icônes de la page, pareilles avant et après le réglage (la zone blanche, avec la barre en bas)
    before, after = (Image.open(files[2 * [s[0] for s in steps].index('tunique %d' % n) + 1]).convert('RGB').resize((160, 144), 0).crop((8, 8, 152, 80)) for n in (1, 3))
    # (la fin d'un fondu laisse les couleurs un rien plus claires : on ne compte que les vraies différences)
    n = sum(1 for p in ImageChops.difference(before, after).convert('L').tobytes() if p > 40)
    print('%s la tunique réglée : %d points d\'une autre couleur sur la page' % ('ok  ' if n < 20 and len(before.getcolors()) > 2 else 'RATÉ', n))
    if n >= 20 or len(before.getcolors()) <= 2:
        bad.append('tunique')
    sheet.save(os.path.join(out, 'planche.png'))
    print('\nTout est bon.' if not bad else '\n%d problème(s)' % len(bad))


if __name__ == '__main__':
    main()
    sys.stdout.flush()
    os._exit(0)
