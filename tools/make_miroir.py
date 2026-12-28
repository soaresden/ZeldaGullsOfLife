"""Le miroir de Marine (l'Easter Egg) devient la porte tournante de Link's Awakening DX.
La bague au doigt, le miroir
disparaît, et la porte est là, avec sa silhouette ;
Link la pousse : elle tourne avec lui et il passe de l'autre côté
(balladeObjects.easterMirror ; balladeFoule.door, dans la salle secrète).

La porte : les objets $b1 $b2 de DX (RevolvingDoorObjectIds, src/code/bank0.asm), les tuiles 0 à 3 du
décor d'intérieur 02. Les poses où elle tourne : celles de Link, LINK_ANIMATION_STATE_REVOLVING_DOOR_1-5
(tuiles $ea-$fa d'oam_link_2.cgb.png ; bank20.asm), posées sur la porte comme dans DX. PIÈGE : dans une
planche de sprites, le gris 0 est TRANSPARENT (on voit la porte dessous), 85 est le noir, 170 le panneau,
255 sa tranche claire ; dans celle du décor, 0 est le noir.

Trois couleurs (la palette 6 des sprites, PALH_TERRIER) : k noir, r gris acier, w clair (la vitre). La
face du miroir et le feu de camp de la plage (image 7, une autre palette) sont dessinés à la main.

Écrit art/miroir.txt (si le désassemblage de DX est là ; sinon le fichier déjà dans le dépôt sert).

Usage : python tools/make_miroir.py [dossier LADX-Disassembly-main]
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LADX = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'LADX-Disassembly-main')
DX = os.path.join(LADX, 'src', 'gfx', 'characters', 'oam_link_2.cgb.png')
DOOR = os.path.join(LADX, 'src', 'gfx', 'indoor', 'tilesets', '02.cgb.png')

OUT = os.path.join(ROOT, 'art', 'miroir.txt')

# La face, à la main : le cadre d'acier, la vitre cyan, un reflet en biais
FACE = """\
kkkkkkkkkkkkkkkk
krrrrrrrrrrrrrrk
krkkkkkkkkkkkkrk
krkwwwwwwwwwwkrk
krkwrwwwwwwwwkrk
krkwwrwwwwwwwkrk
krkwwwrwwwwwwkrk
krkwwwwwwwwrwkrk
krkwwwwwwwrwwkrk
krkwwwwwwrwwwkrk
krkwwwwwwwwwwkrk
krkwwwwwwwwwwkrk
krkkkkkkkkkkkkrk
krrrrrrrrrrrrrrk
kkkkkkkkkkkkkkkk
.kkkkkkkkkkkkkk.""".split('\n')

# Le feu de camp (la plage de la salle secrète) : k noir, r la flamme, w le coeur ; il se retourne
FIRE = """\
.......r........
......rr....r...
......rrr..rr...
..r..rrrr..r....
..rr.rrrrr......
...rrrrrrrr.r...
...rrrwrrrrrr...
..rrrwwrrwrrr...
..rrrwwwrwwrrr..
..rrwwwwwwwrrr..
..rrwwwwwwwwrr..
...rrwwwwwwrr...
....rrwwwwrr....
................
................
................""".split('\n')

# Les poses de DX : (tuile gauche, tuile droite, la droite en miroir)
POSES = [
    ('Link pousse le panneau', 0xea, 0xec, False),
    ('Link aplati, le panneau tourne avec lui', 0xee, 0xf0, False),
    ('le panneau de biais', 0xf2, 0xf4, False),
    ("le panneau de biais, de l'autre côté", 0xf8, 0xfa, False),
    ('le dos du panneau', 0xf6, 0xf6, True),
]


def dx_door():
    """La porte et sa silhouette."""
    from PIL import Image
    f = Image.open(DOOR).convert('L').crop((0, 0, 16, 16))
    m = {0: 'k', 85: 'k', 170: 'r', 255: 'w'}
    return [''.join(m[f.getpixel((x, y))] for x in range(16)) for y in range(16)]


def dx_frames(door):
    from PIL import Image
    im = Image.open(DX).convert('L')

    def tile(t):
        r, c = divmod(t // 2, 8)
        return im.crop((c * 8, r * 16, c * 8 + 8, r * 16 + 16))

    out = []
    for label, a, b, flip in POSES:
        f = Image.new('L', (16, 16))
        f.paste(tile(a), (0, 0))
        f.paste(tile(b).transpose(Image.FLIP_LEFT_RIGHT) if flip else tile(b), (8, 0))
        m = {85: 'k', 170: 'r', 255: 'w'}
        # (la porte dessous ne se voit qu'en haut : le linteau clair ; plus bas, elle a tourné : du noir)
        out.append((label, [''.join(m.get(f.getpixel((x, y)), door[y][x] if y < 3 else 'k') for x in range(16))
                            for y in range(16)]))
    return out


def main():
    if not os.path.exists(DX):
        print('miroir : pas de désassemblage de DX, art/miroir.txt reste tel quel')
        return
    door = dx_door()
    frames = ([('la face du miroir (sans la bague)', FACE)] + dx_frames(door)
              + [('la porte tournante de DX et sa silhouette (la bague au doigt)', door), ('le feu de camp', FIRE)])
    lines = ['# Le miroir de Marine, la porte tournante de Link\'s Awakening DX (tools/make_miroir.py : la porte',
             '# et ses poses, de DX ; la face et le feu, à la main). Une image 16 x 16 par pose ; l\'image n prend',
             '# les tuiles 4n à 4n+3 (spr_ballade_miroir.png). Palette 6 des sprites (PALH_TERRIER) :',
             '# . transparent  k noir  r gris acier  w clair, la vitre ; le feu : la palette 3 (orange, crème).']
    for n, (label, rows) in enumerate(frames):
        lines += ['#', '# %d. %s' % (n, label)] + rows
    open(OUT, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
    print('miroir : %d images -> art/miroir.txt' % len(frames))


if __name__ == '__main__':
    main()
