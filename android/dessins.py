"""Les dessins de l'appli Android (croix, boutons, logo, mouette, icône), en pixel art.

Tout est dessiné ici ou repris des dessins du jeu (art/). Usage : python android/dessins.py
"""
import math
import os

from PIL import Image

ICI = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(os.path.dirname(ICI), 'art')
IMG = os.path.join(ICI, 'jeu', 'img')

NOIR, PRUNE = (24, 16, 32), (80, 24, 56)
BOIS = [(74, 40, 24), (122, 70, 38), (165, 102, 46), (205, 146, 80), (236, 190, 124)]   # sombre à clair
ROUGE = [(110, 16, 40), (184, 28, 52), (232, 56, 72), (255, 128, 128)]
MER = [(20, 52, 96), (36, 92, 148), (72, 148, 196), (150, 212, 232)]
CREME, OR = (255, 244, 220), (255, 210, 63)

LETTRES = {
    'A': '.###.|#...#|#...#|#####|#...#|#...#|#...#', 'B': '####.|#...#|#...#|####.|#...#|#...#|####.',
    'C': '.###.|#...#|#....|#....|#....|#...#|.###.', 'E': '#####|#....|#....|####.|#....|#....|#####',
    'L': '#....|#....|#....|#....|#....|#....|#####', 'R': '####.|#...#|#...#|####.|#.#..|#..#.|#...#',
    'M': '#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#', 'N': '#...#|##..#|#.#.#|#.#.#|#..##|#...#|#...#',
    'U': '#...#|#...#|#...#|#...#|#...#|#...#|.###.', 'S': '.####|#....|#....|.###.|....#|....#|####.', 'T': '#####|..#..|..#..|..#..|..#..|..#..|..#..',
}


def image(w, h):
    return Image.new('RGBA', (w, h), (0, 0, 0, 0))


def contour(im, couleur=NOIR):
    """Un trait d'un pixel autour du dessin."""
    w, h = im.size
    src, out = im.load(), im.copy()
    dst = out.load()
    for y in range(h):
        for x in range(w):
            if not src[x, y][3] and any(0 <= x + a < w and 0 <= y + b < h and src[x + a, y + b][3]
                                        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                dst[x, y] = couleur + (255,)
    return out


def mot(im, texte, x, y, couleur, ombre=None):
    for lettre in texte:
        for j, ligne in enumerate(LETTRES[lettre].split('|')):
            for i, c in enumerate(ligne):
                if c == '#':
                    if ombre:
                        im.putpixel((x + i + 1, y + j + 1), ombre + (255,))
        for j, ligne in enumerate(LETTRES[lettre].split('|')):
            for i, c in enumerate(ligne):
                if c == '#':
                    im.putpixel((x + i, y + j), couleur + (255,))
        x += 6


def veine(x, y, sens):
    """Le bois flotté : une nuance selon la veine."""
    a, b = (x, y) if sens else (y, x)
    v = math.sin(a * 0.23 + math.sin(b * 0.9) * 1.3) + 0.8 * math.sin(b * 1.7 + a * 0.05)
    return 2 if v > -0.7 else 1


def croix():
    """La croix : deux planches de bois flotté clouées."""
    n, l = 62, 20
    im = image(n, n)
    a, b = (n - l) // 2, (n + l) // 2
    for sens in (1, 0):
        for p in range(1, n - 1):
            for q in range(a, b):
                bout = min(p - 1, n - 2 - p)
                if bout < 2 and (q < a + 2 - bout or q >= b - 2 + bout):
                    continue                                    # bouts arrondis
                x, y = (p, q) if sens else (q, p)
                k = veine(x, y, sens)
                if q == a or (not sens and p == 1) or (sens and q == a):
                    k = 4
                elif q == a + 1:
                    k = 3
                elif q >= b - 2:
                    k = 0 if q == b - 1 else 1
                im.putpixel((x, y), BOIS[k] + (255,))
    # le creux du milieu, et un clou
    for y in range(n):
        for x in range(n):
            d = math.hypot(x - (n - 1) / 2, y - (n - 1) / 2)
            if d < 7:
                im.putpixel((x, y), BOIS[1 if d > 5.5 or y > n / 2 + 2 else 2] + (255,))
            if d < 2:
                im.putpixel((x, y), (OR if y < n / 2 else (200, 140, 30)) + (255,))
    for tour in range(4):
        fleche(im, tour, BOIS[0])
    return contour(im)


def fleche(im, tour, couleur):
    """0 haut, 1 droite, 2 bas, 3 gauche."""
    n = im.size[0]
    for j in range(6):
        for i in range(-j, j + 1):
            x, y = (n - 1) // 2 + i, 7 + j
            for _ in range(tour):
                x, y = n - 1 - y, x
            im.putpixel((x, y), couleur + (255,))
            if n % 2 == 0:                                     # largeur paire : deux colonnes au milieu
                x, y = (n - 1) // 2 + i + 1, 7 + j
                for _ in range(tour):
                    x, y = n - 1 - y, x
                im.putpixel((x, y), couleur + (255,))


def fleche_seule():
    im = image(62, 62)
    fleche(im, 0, OR)
    return contour(im, PRUNE)


def bouton_a():
    """A : la fleur d'hibiscus de Marine."""
    n = 40
    im = image(n, n)
    c = (n - 1) / 2
    for y in range(n):
        for x in range(n):
            dx, dy = x - c, y - c
            d, t = math.hypot(dx, dy), math.atan2(dy, dx) + math.pi / 2
            f = abs(((t / (2 * math.pi / 5) + 0.5) % 1) - 0.5) * 2      # 0 au milieu du pétale, 1 au bord
            bord = 18.4 * (1 - 0.26 * f ** 2.2)
            if d > bord:
                continue
            k = 2
            if d > bord - 2.2:
                k = 3 if dy < -2 else 1
            elif f > 0.86 and d > 6:
                k = 0
            elif f > 0.66 and d > 8:
                k = 1
            elif f < 0.12 and 9 < d < 15:
                k = 3
            im.putpixel((x, y), ROUGE[k] + (255,))
    coeur(im, 'A', ROUGE[0])
    return contour(im)


def bouton_b():
    """B : un coquillage de la plage."""
    n = 40
    im = image(n, n)
    c = (n - 1) / 2
    for y in range(n):
        for x in range(n):
            dx, dy = x - c, y - (n - 6)
            d, t = math.hypot(dx, dy * 0.98), math.atan2(-dy, dx)
            if y > n - 9 and abs(dx) < 7.5 - max(0, y - (n - 6)) * 1.2 and y < n - 2:
                im.putpixel((x, y), MER[1 if y > n - 5 else 2] + (255,))    # la charnière
            if not 0.2 < t < math.pi - 0.2:
                continue
            cote = (t - 0.2) / (math.pi - 0.4) * 7
            f = abs(cote % 1 - 0.5) * 2                                     # 1 dans le creux entre deux côtes
            large = 0.55 + 0.45 * math.sin(t) ** 0.6
            bord = 26 * large * (1 - 0.07 * f ** 3)
            if d > bord:
                continue
            k = 2
            if d > bord - 2:
                k = 3
            elif f > 0.72:
                k = 0
            elif f > 0.45:
                k = 1
            elif f < 0.16:
                k = 3
            im.putpixel((x, y), MER[k] + (255,))
    coeur(im, 'B', MER[0])
    return contour(im)


def coeur(im, lettre, ombre):
    """Le rond clair du milieu, avec la lettre."""
    n = im.size[0]
    c = (n - 1) / 2
    for y in range(n):
        for x in range(n):
            d = math.hypot(x - c, y - c)
            if d < 9:
                im.putpixel((x, y), (ombre if d > 7.9 else CREME if y < c + 4 else (240, 214, 170)) + (255,))
    gros = LETTRES[lettre].split('|')
    for j, ligne in enumerate(gros):                                        # lettre grasse
        for i, p in enumerate(ligne):
            if p == '#':
                for e in (0, 1):
                    im.putpixel((n // 2 - 3 + i + e, n // 2 - 4 + j), ombre + (255,))


def planche(texte):
    """Start, Select : une petite planche."""
    w, h = len(texte) * 6 + 13, 17
    im = image(w, h)
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if (x in (1, w - 2)) and (y in (1, h - 2)):
                continue
            k = veine(x, y, 1)
            k = 4 if y == 1 else 3 if y == 2 else 0 if y == h - 2 else 1 if y == h - 3 else k
            im.putpixel((x, y), BOIS[k] + (255,))
    for x in (3, w - 4):
        im.putpixel((x, h // 2), BOIS[0] + (255,))
    mot(im, texte, 7, 5, CREME, BOIS[0])
    return contour(im)


def blocs(nom):
    """Les dessins 16 x 16 d'un fichier art/ (« @nom » ou « # commentaire » avant chacun)."""
    out, lignes = [], []
    for ligne in open(os.path.join(ART, nom), encoding='utf-8').read().split('\n') + ['@']:
        if ligne[:1] in '@#' or not ligne:
            if lignes:
                out.append(lignes)
            lignes = []
        else:
            lignes.append(ligne)
    return out


def mouettes():
    """Marine en mouette : posée, elle respire, ailes levées, ailes baissées (4 images de 16 x 16)."""
    im = image(64, 16)
    dessins = blocs('marine_mouette.txt')[:3] + blocs('titre_mouette.txt')[:1]
    couleurs = {'k': NOIR, 'r': ROUGE[2], 'w': CREME}
    for n, d in enumerate(dessins):
        assert len(d) == 16, (n, len(d))
        for y, ligne in enumerate(d):
            for x, c in enumerate(ligne):
                if c in couleurs:
                    im.putpixel((n * 16 + x, y), couleurs[c] + (255,))
    return im


def logo():
    """Le logo de l'écran titre, en rose corail."""
    mots = []
    for ligne in open(os.path.join(ART, 'titre_logo.txt'), encoding='utf-8').read().split('\n'):
        if ligne.startswith('@'):
            mots.append([])
        elif mots and ligne:
            mots[-1].append(ligne)
    haut, bas = mots[0], mots[1]
    # serrer : « Gulls », puis « of Life » dessous à droite, comme sur l'écran titre
    w = max(len(l.rstrip('.')) for l in haut) + 4
    im = image(w, len(haut) + len(bas))
    for rangs, ox, oy in ((haut, 2, 1), (bas, w - max(len(l.rstrip('.')) for l in bas) - 2, len(haut) - 1)):
        h = len(rangs)
        for y, ligne in enumerate(rangs):
            for x, c in enumerate(ligne):
                if c == '#':
                    a = y / h
                    im.putpixel((ox + x, oy + y), ((255, 220, 236) if a < 0.42 else (250, 160, 190) if a < 0.5 and (x + y) % 2 else (240, 104, 144)) + (255,))
    im = contour(im, PRUNE)
    return im.crop(im.getbbox())


def icone():
    """L'icône : la mouette au-dessus du soleil levant (fond et premier plan séparés, 108 x 108 dp)."""
    n = 108
    fond = image(n, n)
    for y in range(n):
        for x in range(n):
            d = math.hypot(x - 53.5, y - 66)
            if y < 66:
                c = (67, 108, 137) if y < 44 or (y < 48 and (x + y) % 2) else (223, 156, 148)
                if d < 30:
                    c = (255, 236, 180) if d < 25 else (247, 165, 90)
            else:
                c = (66, 136, 166) if y < 78 or (y < 81 and (x + y) % 2) else (35, 78, 110)
                if (y * 7 + x // 5 * 13) % 29 == 0 or (abs(x - 53) < 16 - (y - 66) * 0.6 and y % 3 == 0):
                    c = (223, 236, 240) if y % 2 == 0 else (120, 180, 200)
            fond.putpixel((x, y), c + (255,))
    avant = image(n, n)
    vol = mouettes().crop((32, 0, 48, 16)).resize((48, 48), Image.NEAREST)
    avant.alpha_composite(vol, (30, 36))
    return fond, avant


def main():
    for nom, im in (('croix', croix()), ('fleche', fleche_seule()), ('a', bouton_a()), ('b', bouton_b()),
                    ('start', planche('START')), ('select', planche('SELECT')), ('menu', planche('MENU')), ('mouette', mouettes()), ('logo', logo())):
        im.save(os.path.join(IMG, nom + '.png'), optimize=True)
        print(nom, im.size)
    fond, avant = icone()
    for nom, im in (('icone_fond', fond), ('icone_avant', avant)):
        im.resize((432, 432), Image.NEAREST).save(os.path.join(ICI, 'res', 'drawable-nodpi', nom + '.png'), optimize=True)


if __name__ == '__main__':
    main()
