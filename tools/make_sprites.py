"""Fabrique les sprites du jeu à partir des dessins texte du dossier art/.

Marine en mouette (art/marine_mouette.txt) remplace les 3 images du perroquet
« je-sais-tout » dans une copie de spr_bunny_parrot.png : on garde ainsi la
même disposition de tuiles et on peut réutiliser ses animations.

Couleurs des sprites (fichiers spr_*, couleurs inversées par gfx.py) :
noir = transparent, gris foncé = couleur 1, gris clair = couleur 2, blanc = couleur 3.

Usage : python tools/make_sprites.py   (depuis la racine du dépôt)
"""
import io
import os
import subprocess

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISASM = os.path.join(ROOT, 'oracles-disasm')
GREY = {'.': 0, 'k': 85, 'r': 170, 'w': 255}


def read_frames(path):
    rows = [l.rstrip('\n') for l in open(path, encoding='utf-8')
            if l.strip() and not l.startswith('#')]
    assert len(rows) % 16 == 0 and all(len(r) == 16 for r in rows), path
    return [rows[i:i + 16] for i in range(0, len(rows), 16)]


def read_parts(name):
    """Les dessins d'un fichier de art/ où chacun a son titre (« = titre ») : {titre: rangées}"""
    with open(os.path.join(ROOT, 'art', name + '.txt'), encoding='utf-8') as f:
        blocks = f.read().split('\n= ')[1:]
    return {b.split('\n')[0]: [r for r in b.split('\n')[1:] if r and r[0] != '#'] for b in blocks}


def main():
    src = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_bunny_parrot.png')
    im = Image.open(src).convert('L')
    frames = read_frames(os.path.join(ROOT, 'art', 'marine_mouette.txt'))
    # Images du perroquet : colonnes 80-127 (tuiles $14-$1f)
    for n, frame in enumerate(frames):
        for y, row in enumerate(frame):
            for x, c in enumerate(row):
                im.putpixel((80 + n * 16 + x, y), GREY[c])
    out = im.convert('P', palette=Image.ADAPTIVE)
    pal = [0, 0, 0, 85, 85, 85, 170, 170, 170, 255, 255, 255]
    out = Image.new('P', im.size)
    out.putpalette(pal + [0] * (768 - len(pal)))
    out.putdata([{0: 0, 85: 1, 170: 2, 255: 3}[v] for v in im.getdata()])
    dst = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_marine_gull.png')
    out.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # (Marine humaine : tools/make_marine_dx.py)
    index = {'.': 0, 'k': 1, 'r': 2, 'w': 3}

    # La Lanterne des Songes (la harpe d'Ages) : à la place de l'icône de l'air des Âges,
    # dans l'image d'origine relue dans git (on peut relancer le script)
    png = subprocess.run(['git', 'show', 'upstream/hack-base:gfx/common/spr_item_icons_3.png'],
                         cwd=DISASM, capture_output=True, check=True).stdout
    icons = Image.open(io.BytesIO(png))
    icons.load()
    # x = 88 : inventaire et coffre (demi-tuiles $ab-$ac) ; x = 104 : la case du bouton B ou A
    # (le jeu y prend la « petite version » de l'icône de la harpe, demi-tuiles $ad-$ae)
    big, small = read_frames(os.path.join(ROOT, 'art', 'lanterne.txt'))
    for left, frame in ((88, big), (104, small)):
        for y, row in enumerate(frame):
            for x, c in enumerate(row):
                icons.putpixel((left + x, y), index[c])
    # L'Ocarina de Zelda (TREASURE_12) à la place de l'air des Échos (x = 24, demi-tuiles $a3-$a4),
    # et le Sablier (TREASURE_14) à la place de l'air des Courants (x = 56, $a7-$a8). Chaque air avait
    # aussi sa « petite version » juste après (x + 16) : c'est elle que la case B ou A affiche
    # (loadItemIconGfx, banque 2 : index + 2 à partir de $a3) ; la même image aux deux places
    # (l'ocarina : la palette 5, dont le noir est la couleur 3)
    for name, left, index in (('ocarina', 24, {'.': 0, 'w': 1, 'r': 2, 'k': 3}), ('sablier', 56, index)):
        for y, row in enumerate(read_frames(os.path.join(ROOT, 'art', name + '.txt'))[0]):
            for x, c in enumerate(row):
                icons.putpixel((left + x, y), index[c])
                icons.putpixel((left + 16 + x, y), index[c])
    # Le vinaigre (TREASURE_10) à la place de la grande épée d'Ages (x = 8, demi-tuiles $a1-$a2)
    vinegar = read_frames(os.path.join(ROOT, 'art', 'vinaigre.txt'))
    for y, row in enumerate(vinegar[0]):
        for x, c in enumerate(row):
            icons.putpixel((8 + x, y), {'.': 0, 'k': 1, 'r': 2, 'w': 3}[c])
    dst = os.path.join(DISASM, 'gfx', 'common', 'spr_item_icons_3.png')
    icons.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # Le symbole qui glisse en haut de l'écran en passant du Réel au Songe : une lune (le Songe) et
    # un soleil (le Réel) à la place des sabliers d'Ages (art/epoque.txt)
    blocks, name = {}, None
    for line in open(os.path.join(ROOT, 'art', 'epoque.txt'), encoding='utf-8').read().split('\n'):
        if line.startswith('@'):
            name = line[1:].strip()
            blocks[name] = []
        elif name and line.strip() and not line.startswith('#'):
            blocks[name].append(line)
    era = Image.new('P', (64, 16), 0)
    era.putpalette(pal + [0] * (768 - len(pal)))
    for left, name in ((0, 'songe'), (32, 'reel')):
        for y, row in enumerate(blocks[name]):
            for x, c in enumerate(row):
                era.putpixel((left + x, y), index[c])
    dst = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_present_past_symbols.png')
    era.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # La fée en bouteille (art/fee_bouteille.txt) à la place de la potion rouge d'Ages : l'icône de
    # la boutique et de l'inventaire (spr_quest_items_5.png, colonnes 0-15)
    png = subprocess.run(['git', 'show', 'upstream/hack-base:gfx_compressible/common/spr_quest_items_5.png'],
                         cwd=DISASM, capture_output=True, check=True).stdout
    items = Image.open(io.BytesIO(png))
    items.load()
    rows = [l.rstrip('\n') for l in open(os.path.join(ROOT, 'art', 'fee_bouteille.txt'), encoding='utf-8')
            if l.strip() and not l.startswith('#')]
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), 'fee_bouteille.txt : 16 x 16'
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            items.putpixel((x, y), {'.': 0, ':': 1, 'o': 2, '#': 3}[c])
    dst = os.path.join(DISASM, 'gfx_compressible', 'common', 'spr_quest_items_5.png')
    items.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # Barre d'état : une petite lune (tuile $03, la flèche des saisons de Seasons, inutile ici)
    # devant les secondes du noctambule ; mêmes couleurs que les chiffres (fond 2, trait 3)
    png = subprocess.run(['git', 'show', 'upstream/hack-base:gfx_compressible/common/gfx_hud.png'],
                         cwd=DISASM, capture_output=True, check=True).stdout
    hud = Image.open(io.BytesIO(png))
    hud.load()
    moon = ['22222222',
            '22233222',
            '22332222',
            '23322222',
            '23322222',
            '22332222',
            '22233222',
            '22222222']
    for y, row in enumerate(moon):
        for x, c in enumerate(row):
            hud.putpixel((24 + x, y), int(c))
    # Un « m » (tuile $1e, inutilisée par Ages) : la profondeur de la Fosse de Bulle, « 3m », à la
    # place du compteur de clés (balladeMarine.drawNoctambuleTimer)
    meter = ['22222222',
             '22222222',
             '33323322',
             '33333332',
             '33232332',
             '33232332',
             '33232332',
             '22222222']
    for y, row in enumerate(meter):
        for x, c in enumerate(row):
            hud.putpixel((112 + x, 8 + y), int(c))
    dst = os.path.join(DISASM, 'gfx_compressible', 'common', 'gfx_hud.png')
    hud.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # Sire Bouchon, le jouet de Lila (objet d'échange 0) : à la place de la pendule
    # (spr_quest_items_1.png, x = 0 ; relue dans git) ; o orange = couleur 1, r rouge = 2, k noir = 3
    png = subprocess.run(['git', 'show', 'upstream/hack-base:gfx_compressible/ages/spr_quest_items_1.png'],
                         cwd=DISASM, capture_output=True, check=True).stdout
    quest = Image.open(io.BytesIO(png))
    quest.load()
    for y, row in enumerate(read_frames(os.path.join(ROOT, 'art', 'sire_bouchon.txt'))[0]):
        for x, c in enumerate(row):
            quest.putpixel((x, y), {'.': 0, 'o': 1, 'r': 2, 'k': 3}[c])
    # Le tableau de la mer de Pinceau (objet d'échange 2) : à la place du sac puant (x = 24)
    for y, row in enumerate(read_frames(os.path.join(ROOT, 'art', 'tableau.txt'))[0]):
        for x, c in enumerate(row):
            quest.putpixel((24 + x, y), {'.': 0, 'o': 1, 'r': 2, 'k': 3}[c])
    dst = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_quest_items_1.png')
    quest.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # Les objets de nos îles (INTERAC_BALLADE_OBJECT, art/objets.txt) : 16 x 16 chacun, côte à
    # côte (l'image n prend les tuiles 4n à 4n+3) ; 8 images au plus par planche
    frames = read_frames(os.path.join(ROOT, 'art', 'objets.txt'))
    assert len(frames) <= 8
    sheet = Image.new('P', (128, 16), 0)
    sheet.putpalette(pal + [0] * (768 - len(pal)))
    for n, frame in enumerate(frames):
        for y, row in enumerate(frame):
            for x, c in enumerate(row):
                sheet.putpixel((n * 16 + x, y), index[c])
    dst = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_ballade_objects.png')
    sheet.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # Les gardes de la Tour (art/gardes.txt) : la boîte en carton, le « ? », le regard
    frames = read_frames(os.path.join(ROOT, 'art', 'gardes.txt'))
    assert len(frames) <= 8
    sheet = Image.new('P', (128, 16), 0)
    sheet.putpalette(pal + [0] * (768 - len(pal)))
    for n, frame in enumerate(frames):
        for y, row in enumerate(frame):
            for x, c in enumerate(row):
                sheet.putpixel((n * 16 + x, y), index[c])
    dst = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_ballade_gardes.png')
    sheet.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # Les moulins à vent du Nid des Vents (art/moulin.txt) : 32 x 32, ailes en + puis en x
    frames = read_frames(os.path.join(ROOT, 'art', 'moulin.txt'))
    assert len(frames) == 8
    sheet = Image.new('P', (128, 16), 0)
    sheet.putpalette(pal + [0] * (768 - len(pal)))
    for n, frame in enumerate(frames):
        for y, row in enumerate(frame):
            for x, c in enumerate(row):
                sheet.putpixel((n * 16 + x, y), index[c])
    dst = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_ballade_moulin.png')
    sheet.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # Les icônes des coffres du forain : la bombe (art/forain.txt), puis le Moblin masqué et le Lynel
    # (leurs vrais sprites, la 1re image : de face)
    frames = read_frames(os.path.join(ROOT, 'art', 'forain.txt'))
    assert len(frames) == 1
    sheet = Image.new('P', (128, 16), 0)
    sheet.putpalette(pal + [0] * (768 - len(pal)))
    for y, row in enumerate(frames[0]):
        for x, c in enumerate(row):
            sheet.putpixel((x, y), index[c])
    for n, src in enumerate(('gfx_compressible/common/spr_moblin_ghini.png', 'gfx_compressible/common/spr_lynel.png'), 1):
        spr = Image.open(os.path.join(DISASM, src))
        for y in range(16):
            for x in range(16):
                # (la moitié gauche et son miroir, comme le jeu les dessine)
                sheet.putpixel((n * 16 + x, y), spr.getpixel((x if x < 8 else 15 - x, y)))
    dst = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_ballade_forain.png')
    sheet.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # Le Terrier des Serpents (art/terrier.txt) : le gantelet, une âme, la jarre, le fantôme
    frames = read_frames(os.path.join(ROOT, 'art', 'terrier.txt'))
    assert len(frames) <= 8
    sheet = Image.new('P', (128, 16), 0)
    sheet.putpalette(pal + [0] * (768 - len(pal)))
    for n, frame in enumerate(frames):
        for y, row in enumerate(frame):
            for x, c in enumerate(row):
                sheet.putpixel((n * 16 + x, y), index[c])
    dst = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_ballade_terrier.png')
    sheet.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # L'île de Marine, après la fin (art/ile_marine.txt) : son épée
    frames = read_frames(os.path.join(ROOT, 'art', 'ile_marine.txt'))
    assert len(frames) <= 8
    sheet = Image.new('P', (128, 16), 0)
    sheet.putpalette(pal + [0] * (768 - len(pal)))
    for n, frame in enumerate(frames):
        for y, row in enumerate(frame):
            for x, c in enumerate(row):
                sheet.putpixel((n * 16 + x, y), index[c])
    dst = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_ballade_ile.png')
    sheet.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # Hameau-Grelot, le Songe (art/grelot.txt) : un jumeau caché, le vieux cerf-volant
    frames = read_frames(os.path.join(ROOT, 'art', 'grelot.txt'))
    assert len(frames) <= 8
    sheet = Image.new('P', (128, 16), 0)
    sheet.putpalette(pal + [0] * (768 - len(pal)))
    for n, frame in enumerate(frames):
        for y, row in enumerate(frame):
            for x, c in enumerate(row):
                sheet.putpixel((n * 16 + x, y), index[c])
    dst = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_ballade_grelot.png')
    sheet.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # Mont-Braise (art/braise.txt) : les trois couleurs de Pinceau (le soufre, la forge, la lave)
    frames = read_frames(os.path.join(ROOT, 'art', 'braise.txt'))
    assert len(frames) <= 8
    sheet = Image.new('P', (128, 16), 0)
    sheet.putpalette(pal + [0] * (768 - len(pal)))
    for n, frame in enumerate(frames):
        for y, row in enumerate(frame):
            for x, c in enumerate(row):
                sheet.putpixel((n * 16 + x, y), index[c])
    dst = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_ballade_braise.png')
    sheet.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # Les projectiles du boss du Terrier (art/rex.txt ; la machine est dans le décor :
    # tools/make_rex.py) : le missile, le rocher, son ombre, l'étincelle
    frames = read_frames(os.path.join(ROOT, 'art', 'rex.txt'))
    assert len(frames) <= 8
    sheet = Image.new('P', (128, 16), 0)
    sheet.putpalette(pal + [0] * (768 - len(pal)))
    for n, frame in enumerate(frames):
        for y, row in enumerate(frame):
            for x, c in enumerate(row):
                sheet.putpixel((n * 16 + x, y), index[c])
    dst = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_ballade_rex.png')
    sheet.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # Le miroir de Marine, la porte tournante de Link's Awakening DX (art/miroir.txt,
    # tools/make_miroir.py)
    frames = read_frames(os.path.join(ROOT, 'art', 'miroir.txt'))
    assert len(frames) <= 8
    sheet = Image.new('P', (128, 16), 0)
    sheet.putpalette(pal + [0] * (768 - len(pal)))
    for n, frame in enumerate(frames):
        for y, row in enumerate(frame):
            for x, c in enumerate(row):
                sheet.putpixel((n * 16 + x, y), index[c])
    dst = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_ballade_miroir.png')
    sheet.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # Le volley de l'île de Marine (art/volley.txt) : le ballon, les chiffres du score, le cœur
    frames = read_frames(os.path.join(ROOT, 'art', 'volley.txt'))
    assert len(frames) <= 8
    sheet = Image.new('P', (128, 16), 0)
    sheet.putpalette(pal + [0] * (768 - len(pal)))
    for n, frame in enumerate(frames):
        for y, row in enumerate(frame):
            for x, c in enumerate(row):
                sheet.putpixel((n * 16 + x, y), index[c])
    dst = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_ballade_volley.png')
    sheet.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # Le vinaigre (art/vinaigre.txt) : la bouteille, versée, l'épée rouillée qu'on frotte ; puis (images 4 et 5) le
    # bouton A du tuto du contre parfait (art/bouton.txt) : levé, enfoncé
    assert len(vinegar) == 4
    sheet = Image.new('P', (128, 16), 0)
    sheet.putpalette(pal + [0] * (768 - len(pal)))
    for n, frame in enumerate(vinegar + read_frames(os.path.join(ROOT, 'art', 'bouton.txt'))):
        for y, row in enumerate(frame):
            for x, c in enumerate(row):
                sheet.putpixel((n * 16 + x, y), {'.': 0, 'k': 1, 'r': 2, 'w': 3}[c])
    dst = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_ballade_vinaigre.png')
    sheet.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # La cage de Marine (art/cage.txt) : 32 x 32, une moitié et son miroir (la disposition BalladeBig : les 8 sprites
    # du haut, puis ceux du bas)
    rows = [r for f in read_frames(os.path.join(ROOT, 'art', 'cage.txt')) for r in f]
    assert len(rows) == 32
    sheet = Image.new('P', (128, 16), 0)
    sheet.putpalette(pal + [0] * (768 - len(pal)))
    for y, row in enumerate(rows):
        for x, c in enumerate(row + row[::-1]):
            sheet.putpixel((x + y // 16 * 32, y % 16), {'.': 0, 'k': 1, 'r': 2, 'w': 3}[c])
    dst = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_ballade_cage.png')
    sheet.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # Le bateau de Zelda (art/voilier.txt), seize colonnes de 8 x 16 : la voile (3), le mât, la poupe, la crinière et la
    # tête (4), le bas de la coque (5), l'œil fermé, la gueule ouverte (2) ; sa disposition : interactionOamDataBalladeBateau
    parts = read_parts('voilier')
    hull = parts['coque']
    assert len(hull) == 32 and all(len(r) == 40 for r in hull) and all(len(r) == 24 for r in parts['voile'])
    assert not any(r[8:16].strip('.') for r in hull[:16])
    zelda, lion = {'.': 0, 'k': 1, 'g': 2, 'w': 3}, {'.': 0, 'g': 1, 'r': 2, 'k': 3}
    cut = lambda rows, x, y: [r[x:x + 8] for r in rows[y:y + 16]]
    cells = [(cut(parts['voile'], x, y), zelda) for x, y in ((0, 0), (8, 0), (16, 0), (4, 16))]
    cells += [(cut(hull, x, y), lion) for x, y in ((0, 1), (16, 0), (24, 0), (32, 0))]
    cells += [(cut(hull, x, 16), lion) for x in range(0, 40, 8)]
    cells += [(cut(parts['clin'], 0, 0), lion), (cut(parts['gueule'], 0, 0), lion), (cut(parts['gueule'], 0, 16), lion)]
    assert len(cells) == 16 and all(len(rows) == 16 and all(len(r) == 8 for r in rows) for rows, _ in cells)
    sheet = Image.new('P', (128, 16), 0)
    sheet.putpalette(pal + [0] * (768 - len(pal)))
    for n, (rows, colors) in enumerate(cells):
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                sheet.putpixel((n * 8 + x, y), colors[c])
    dst = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_ballade_voilier.png')
    sheet.save(dst)
    print('->', os.path.relpath(dst, ROOT))

    # Les bouées de la piscine (art/bouees.txt) : quatre images de 24 x 16, trois colonnes de 8 chacune ; et Zelda dans son
    # hamac (art/hamac.txt) : ses morceaux, l'un après l'autre (16 colonnes)
    floats = read_parts('bouees')
    for name, images in (('bouees', [floats[n] for n in ('link_posee', 'mouette_posee', 'link_portee', 'mouette_portee')]),
                         ('hamac', list(read_parts('hamac').values()))):
        assert sum(len(im[0]) for im in images) <= 128, name
        assert all(len(im) == 16 for im in images), name
        sheet = Image.new('P', (128, 16), 0)
        sheet.putpalette(pal + [0] * (768 - len(pal)))
        for y in range(16):
            row = ''.join(im[y] for im in images)
            for x, c in enumerate(row):
                sheet.putpixel((x, y), {'.': 0, 'k': 1, 'r': 2, 'g': 2, 'R': 2, 'B': 2, 'w': 3}[c])
        dst = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_ballade_%s.png' % name)
        sheet.save(dst)
        print('->', os.path.relpath(dst, ROOT))

    # Le casse-pierres des Gorons (art/briques.txt) : Roulo en boule, la poutre, un rubis, Roulo sonné
    frames = read_frames(os.path.join(ROOT, 'art', 'briques.txt'))
    assert len(frames) == 8
    sheet = Image.new('P', (128, 16), 0)
    sheet.putpalette(pal + [0] * (768 - len(pal)))
    for n, frame in enumerate(frames):
        for y, row in enumerate(frame):
            for x, c in enumerate(row):
                sheet.putpixel((n * 16 + x, y), index[c])
    dst = os.path.join(DISASM, 'gfx_compressible', 'ages', 'spr_ballade_briques.png')
    sheet.save(dst)
    print('->', os.path.relpath(dst, ROOT))


main()
