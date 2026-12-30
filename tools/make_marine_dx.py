"""Marine humaine avec ses vrais sprites de Link's Awakening DX.
Les poses de Marin dans le désassemblage
de DX (LADX-Disassembly-main/src/gfx/characters ; une bande = 8 sprites de 8 x 16, deux voisins font
un 16 x 16 ; pixels 0 transparent, 85/170/255 = couleurs 1/2/3, comme nos feuilles) :
- oam_npc_1.cgb.png, bande 15 : de face, de dos, de profil, de profil en marchant (MarinIndoor) ;
- oam_npc_3.cgb.png, bande 38 : elle chante (les mains jointes, les yeux fermés) et, au milieu de
  son balancement, de face (le sprite 2 et son reflet : MarinCreditsSpriteVariants 8-10,
  src/code/entities/05_marin.asm ; elle se balance 8, 8, 8, 9, 10, 10, 10, 9, 10 = 8 à l'envers).

Deux images de plus, retouchées à partir de celles-là (EPEE) : elle tend son épée (code/ages/balladeEpee.s) ; et sa bouche
ouverte (BOUCHE), posée sur les images 4 et 5 quand elle chante (code/ages/balladeChante.s).

Quand elle nage (code/ages/balladeNage.s), une autre feuille prend la place de la première : les mêmes images aux mêmes
numéros, la tête et les épaules hors de l'eau, l'écume autour (NAGE) ; 6 et 7, la seconde image de face et de dos.

Écrit oracles-disasm/gfx_compressible/ages/spr_marine_human.png (8 images de 16 x 16 ; l'image n
prend les tuiles 4n à 4n+3), dans l'ordre des villageois d'Ages (face, dos, profil, profil un pas :
les animations des habitants retournent les images pour l'autre côté), et l'aperçu
art/marine_dx.png. Le jeu retourne lui-même les images vers la droite (balladeFin.humanShow). Sans
le désassemblage de DX, la feuille déjà dans le dépôt sert.

Écrit aussi spr_marine_nage.png, à partir de spr_marine_human.png.

Usage : python tools/make_marine_dx.py   (après tools/make_sprites.py)
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DX = os.path.join(ROOT, 'LADX-Disassembly-main', 'src', 'gfx', 'characters')
OUT = os.path.join(ROOT, 'oracles-disasm', 'gfx_compressible', 'ages', 'spr_marine_human.png')
OUT_NAGE = os.path.join(os.path.dirname(OUT), 'spr_marine_nage.png')
PREVIEW = os.path.join(ROOT, 'art', 'marine_dx.png')
# (fichier, bande, sprite de gauche, sprite de droite, le droit retourné)
POSES = [
    ('oam_npc_1.cgb.png', 15, 0, 1, False),  # 0. de face
    ('oam_npc_1.cgb.png', 15, 2, 3, False),  # 1. de dos
    ('oam_npc_1.cgb.png', 15, 4, 5, False),  # 2. de profil (vers la gauche)
    ('oam_npc_1.cgb.png', 15, 6, 7, False),  # 3. de profil, un pas
    ('oam_npc_3.cgb.png', 38, 0, 1, False),  # 4. elle chante (penchée)
    ('oam_npc_3.cgb.png', 38, 2, 2, True),   # 5. elle chante (droite, au milieu du balancement)
]
# Le bras tendu : (image de destination, sa colonne de gauche, image de départ, ses colonnes, {rangée: les pixels qui changent})
# . transparent, k r w = couleurs 1 2 3, espace = comme l'image de départ
EPEE = [
    (6, 0, 0, (8, 16), {11: '  kwwk..', 12: '  kwwk..', 13: '  kwwk..', 14: '  kwwk..', 15: 'kkkwwk..'}),  # de face : la droite
    (6, 8, 1, (0, 8), {0: '.kwwk...', 1: '.kwwkk..', 2: '.kwwk   ', 3: '.kwwk   ', 4: '.kkkk   '}),  # de dos : la gauche
    (7, 0, 2, (0, 16), {10: 'kkkkkkkkkk      ', 11: 'wwwwwwwwkk      ', 12: 'wwwwwwwwkr      ', 13: 'kkkkkkkkk       '}),  # de profil
]
# Sa bouche ouverte (2 x 2 points noirs), à la place de la moitié droite de l'image 5, qui est le reflet de la gauche
# (code/ages/balladeChante.s showPose)
BOUCHE = (5 * 16 + 8, 7, 2, 2)
# Elle nage : (image, celle de départ, de combien elle descend, sa dernière rangée, {rangée: les pixels qui changent})
NAGE = [
    (0, 0, 3, 11, {14: 'wwkwkwrrrwkwwkww', 15: '.wwwwwwwwwwwwww.'}),                              # de face, basse
    (6, 0, 2, 11, {13: ' kkwkwrrrwkwwk  ', 14: '.wwkkkkkkkkkkww.', 15: '...wwwwwwwwww...'}),      # de face, haute
    (1, 1, 3, 11, {14: 'wwkkrrrrrrrkwkww', 15: '.wwwwwwwwwwwwww.'}),                              # de dos
    (7, 1, 2, 11, {14: '.wwkkkkkkkkkkww.', 15: '...wwwwwwwwww...'}),
    (2, 2, 4, 9, {12: 'kkkk            ', 13: 'kwwwkwwrrkrrrk..', 14: 'wkkwwkkkkkrrrkww', 15: '.wwwwwwwwwwwwww.'}),  # de profil, le bras devant
    (3, 2, 3, 9, {13: '   kkkkkkkrrrk..', 14: '.wwwwwwwwkkkkww.', 15: '...wwwwwwwwww...'}),      # de profil, le bras sous l'eau
    (4, 4, 3, 10, {14: 'wwkwwkwwkrkrrkww', 15: '.wwwwwwwwwwwwww.'}),                              # elle chante, penchée
    (5, 5, 3, 10, {14: 'wwkkkwwk', 15: '.wwwwwww'}),                                              # ... droite (la moitié ; l'autre : la bouche)
]
# PAL1 de DX (noir, orange, peau), pour l'aperçu
PREVIEW_PAL = [(255, 255, 255), (0, 0, 0), (248, 120, 8), (248, 184, 136)]


def swim(human):
    """La feuille de Marine qui nage"""
    out = Image.new('P', (128, 16), 0)
    out.putpalette([0, 0, 0, 85, 85, 85, 170, 170, 170, 255, 255, 255] + [0] * 756)
    for n, source, down, last, rows in NAGE:
        for y in range(16):
            text = rows.get(y, '').ljust(16)
            for x in range(16):
                half = source == 5 and x >= 8           # (la bouche : elle descend avec le visage)
                inside = 0 <= y - down <= (15 if half else last)
                v = human.getpixel((source * 16 + x, y - down)) if inside else 0
                out.putpixel((n * 16 + x, y), v if text[x] == ' ' else '.krw'.index(text[x]))
    out.save(OUT_NAGE)
    return out


def main():
    if not os.path.isdir(DX):
        print('marine DX : pas de désassemblage de DX, spr_marine_human.png reste tel quel')
        swim(Image.open(OUT))
        return
    sheets = {}
    out = Image.new('P', (128, 16), 0)
    out.putpalette([0, 0, 0, 85, 85, 85, 170, 170, 170, 255, 255, 255] + [0] * 756)
    for n, (name, band, left, right, flip) in enumerate(POSES):
        im = sheets.setdefault(name, Image.open(os.path.join(DX, name)).convert('L'))
        for half, sprite in enumerate((left, right)):
            for x in range(8):
                sx = 7 - x if (half and flip) else x
                for y in range(16):
                    v = im.getpixel((sprite * 8 + sx, band * 16 + y))
                    out.putpixel((n * 16 + half * 8 + x, y), {0: 0, 85: 1, 170: 2, 255: 3}[v])
    for n, left, source, (x0, x1), rows in EPEE:
        for y in range(16):
            for x in range(x0, x1):
                c = rows.get(y, ' ' * (x1 - x0))[x - x0]
                v = out.getpixel((source * 16 + x, y)) if c == ' ' else '.krw'.index(c)
                out.putpixel((n * 16 + left + x - x0, y), v)
    x0, y0, w, h = BOUCHE
    for y in range(16):
        for x in range(8):
            out.putpixel((x0 + x, y), int(x < w and y0 <= y < y0 + h))
    out.save(OUT)
    prev = Image.new('RGB', (128, 32))
    for top, im in ((0, out), (16, swim(out))):
        for x in range(128):
            for y in range(16):
                prev.putpixel((x, top + y), PREVIEW_PAL[im.getpixel((x, y))])
    prev.resize((512, 128), Image.NEAREST).save(PREVIEW)
    print('marine DX : %d poses, le bras tendu, et elle nage -> %s' % (len(POSES), os.path.relpath(OUT, ROOT)))


if __name__ == '__main__':
    main()
