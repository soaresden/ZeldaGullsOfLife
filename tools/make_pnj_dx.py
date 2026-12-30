"""Les habitants de nos îles avec des dessins de PNJ de Link's Awakening DX
(à la place des villageois d'Ages mal choisis : le meunier qui était
l'ado, le roi, le père...). Des gens de Mabe qui marchent dans les quatre directions, pris dans le
désassemblage de DX (LADX-Disassembly-main/src/gfx/characters ; une bande = 8 sprites de 8 x 16,
deux voisins font un 16 x 16 ; pixels 0 transparent, 85/170/255 = couleurs 1/2/3 : noir, la couleur
de l'habit, la peau, comme les palettes 0-3 des sprites d'Ages).

Chaque feuille (oracles-disasm/gfx_compressible/ages/spr_ballade_pnj_N.png, 128 x 16) porte deux
habitants rangés comme les villageois d'Ages (tuiles $00 et $10) : de face, de dos, de profil vers
la gauche, de profil en marchant. Les animations des habitants (interactione8Animations) retournent
ces images pour l'autre pas et l'autre côté. Aperçu : art/pnj_dx.png. Sans le désassemblage de DX,
les feuilles déjà dans le dépôt servent.

Le peuple des plumes (le Rito, Zéphyr, Mère Plume) est dessiné à la main dans art/ritos.txt : de face,
spr_ballade_pnj_5.png, quatre tuiles chacun ($00, $04, $08).

Usage : python tools/make_pnj_dx.py
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DX = os.path.join(ROOT, 'LADX-Disassembly-main', 'src', 'gfx', 'characters')
OUT = os.path.join(ROOT, 'oracles-disasm', 'gfx_compressible', 'ages', 'spr_ballade_pnj_%d.png')
PREVIEW = os.path.join(ROOT, 'art', 'pnj_dx.png')
WALK = ((0, 1), (2, 3), (4, 5), (6, 7))       # face, dos, profil, profil un pas
NO_BACK = ((0, 1), (0, 1), (4, 5), (6, 7))    # pas de dos dans DX : de face
FACE_BACK = ((0, 1), (2, 3), (0, 1), (0, 1))  # de face et de dos seulement
STILL = ((0, 1), (0, 1), (0, 1), (0, 1))      # une seule pose
# (nom, fichier, bande, poses) ; deux par feuille, la feuille n est le header $eb + n. Seulement des
# humains : chaque bande vérifiée dans les salles de DX qui la chargent (pas de monstres en
# villageois ! la bande 3 de oam_npc_1 était un Moblin, la 6 un Goriya, la 19 de oam_npc_3 le coq)
SHEETS = [
    [('un enfant de Mabe', 'oam_npc_3.cgb.png', 39, WALK),             # KID_70-72 (Mabe)
     ('un autre enfant de Mabe', 'oam_npc_3.cgb.png', 28, FACE_BACK)], # KID_73 (Mabe)
    [('le marchand', 'oam_npc_1.cgb.png', 8, WALK),                     # SHOP_OWNER
     ('Papahl', 'oam_npc_2.cgb.png', 45, STILL)],                       # PAPAHL
    [('Madame Miaou-Miaou', 'oam_npc_2.cgb.png', 7, WALK),              # MADAM_MEOWMEOW
     ("l'homme du Jeu Branché", 'oam_npc_1.cgb.png', 4, WALK)],         # TRENDY_GAME_OWNER, RAFT_OWNER, FISHERMAN
    [('Grand-mère Ulrira', 'oam_npc_2.cgb.png', 3, ((2, 3), (2, 3), (6, 7), (6, 7))),  # GRANDMA_ULRIRA
     ('Richard', 'oam_npc_2.cgb.png', 27, NO_BACK)],                    # RICHARD
]
# Les palettes 0-3 des sprites d'Ages (standardSpritePaletteData), pour l'aperçu
PREVIEW_PALS = [[(255, 255, 255), (0, 0, 0), main, (248, 208, 136)]
                for main in ((16, 168, 64), (24, 128, 248), (248, 8, 40), (248, 120, 8))]


RITOS = os.path.join(ROOT, 'art', 'ritos.txt')


def ritos():
    people, name = {}, None
    for line in open(RITOS, encoding='utf-8'):
        line = line.rstrip('\n')
        if line.startswith('[') and line.endswith(']'):
            name = line[1:-1]
            people[name] = []
        elif name and line and not line.startswith('# '):
            people[name].append(line)
    out = Image.new('P', (128, 16), 0)
    out.putpalette([0, 0, 0, 85, 85, 85, 170, 170, 170, 255, 255, 255] + [0] * 756)
    for n, (name, rows) in enumerate(people.items()):
        assert len(rows) == 16 and all(len(r) == 16 for r in rows), name + ' : 16 x 16'
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                out.putpixel((n * 16 + x, y), '.#o-'.index(c))
    out.save(OUT % 5)
    print('peuple des plumes : %s -> %s' % (', '.join(people), os.path.relpath(OUT % 5, ROOT)))


def main():
    ritos()
    if not os.path.isdir(DX):
        print('pnj DX : pas de désassemblage de DX, les feuilles spr_ballade_pnj_* restent telles quelles')
        return
    files = {}
    prev = Image.new('RGB', (128, 16 * len(SHEETS)), (255, 255, 255))
    for s, people in enumerate(SHEETS):
        out = Image.new('P', (128, 16), 0)
        out.putpalette([0, 0, 0, 85, 85, 85, 170, 170, 170, 255, 255, 255] + [0] * 756)
        for p, (name, fname, band, poses) in enumerate(people):
            im = files.setdefault(fname, Image.open(os.path.join(DX, fname)).convert('L'))
            for n, pair in enumerate(poses):
                for half, sprite in enumerate(pair):
                    for x in range(8):
                        for y in range(16):
                            v = im.getpixel((sprite * 8 + x, band * 16 + y))
                            out.putpixel((p * 64 + n * 16 + half * 8 + x, y), {0: 0, 85: 1, 170: 2, 255: 3}[v])
        out.save(OUT % (s + 1))
        for x in range(128):
            for y in range(16):
                prev.putpixel((x, s * 16 + y), PREVIEW_PALS[(s * 2 + x // 64) % 4][out.getpixel((x, y))])
        print('pnj DX : %s -> %s' % (', '.join(p[0] for p in people), os.path.relpath(OUT % (s + 1), ROOT)))
    prev.resize((512, 64 * len(SHEETS)), Image.NEAREST).save(PREVIEW)


if __name__ == '__main__':
    main()
