"""Le surveillant : branché sur une partie (Game), il regarde le jeu toutes les deux images et note ce qui cloche, surtout
quand Marine suit Link (wBalladeMarineFollow) :

- FIGÉ : Link n'a pas la main depuis dix secondes, sans texte, ni menu, ni fondu, ni scène ;
- BLOQUÉ : Link a la main, on tient une direction, et il ne bouge plus d'un pixel depuis huit secondes ;
- COINCÉ : un texte, un fondu ou une scène dure depuis une minute et demie ;
- GELÉ : le compteur d'images du jeu n'avance plus depuis cinq secondes ;
- RAME : le jeu saute plus d'une image sur trois pendant trois secondes ;
- DISPARUE, DOUBLE : Marine suit Link, et elle n'est pas dans la salle, ou deux fois ;
- MUR, TROU, EAU : elle y est posée depuis une seconde (dans l'eau : sans nager) ;
- LOIN : à plus de six cases de Link depuis six secondes ;
- PLANCHES : une planche d'images n'a pas eu de place (un personnage brouillé) ;
et la liste de tous les textes affichés pendant qu'elle suit Link (à relire : ont-ils un sens à ce moment-là ?).

Chaque anomalie : une ligne, une capture, et l'état du jeu quelques secondes avant (pour la rejouer).

    veille = Surveillance(g, 'DOSSIER')      # ensuite g.w(), g.press()... comme d'habitude
    veille.bilan()                           # les lignes ; [] : rien à dire
"""
import collections
import io
import os

from debug_menu import Game

CREUSE, SUIT, NAGE = 0xeb, 0x19, 0x3f
OBJECTS = range(0xd000, 0xe000, 0x100)
WATER, HOLES = range(0xfa, 0x100), (0xf3, 0xf4, 0xf5, 0xf6, 0xf7)
# Là où Marine attend dehors (balladeFin.followRoomLoad)
ALONE = {(3, 0x2e)}
CUTSCENE = 0xc2ef          # (wCutsceneIndex ; 1 : le jeu, le reste : une scène)
STEP = 2
NAMES = ('wDisabledObjects', 'wMenuDisabled', 'wScrollMode', 'wPaletteThread_mode', 'wTextIsActive', 'wOpenedMenuType',
         'wFrameCounter', 'wGameKeysPressed', 'wLinkObjectIndex', 'wTilesetFlags', 'wBalladeMarineFollow',
         'wBalladeLoadout', 'wRoomCollisions', 'wRoomLayout', 'wLinkInAir', 'wLinkSwimmingState')


class Surveillance:
    def __init__(self, g, out, name='veille'):
        os.makedirs(out, exist_ok=True)
        self.g, self.m, self.out, self.name = g, g.m, out, name
        self.real, g.pb = g.pb, self
        self.at = {n: Game.symbol(n)[1] for n in NAMES}
        self.lines, self.texts, self.known, self.quiet = [], {}, set(), 0
        self.frames, self.states, self.where = 0, [], ''
        self.steps = collections.deque(maxlen=240)      # (les dernières images : Link, Marine)
        self.rooms, self.seen, self.album, self.photo = collections.Counter(), 0, {}, None
        self.reset()

    # --- à la place de PyBoy ---
    def __getattr__(self, name):
        return getattr(self.real, name)

    def tick(self, count=1, render=True, *a):
        for done in range(0, count, STEP):
            n = min(STEP, count - done)
            self.real.tick(n, render, *a)
            self.look(n)
        return True

    def load_state(self, f):
        self.real.load_state(f)
        self.reset()

    # --- les compteurs ---
    def reset(self):
        self.count, self.last, self.beat, self.lag, self.busy = {}, None, self.m[self.at['wFrameCounter']], [0, 0], 0
        self.text = self.g.text

    def __call__(self, name):
        return self.m[self.at[name]]

    def long(self, what, true, n, limit, detail=''):
        """Vrai quand « true » dure depuis limit images."""
        c = self.count[what] = self.count.get(what, 0) + n if true else 0
        if c >= limit:
            self.count[what] = 0
            self.report(what, detail() if callable(detail) else detail)

    def report(self, what, detail=''):
        room = '%d:%02x' % self.g.where()
        if (what, room) in self.known:           # (une fois par salle)
            return
        self.known.add((what, room))
        k = len(self.lines) + 1
        line = '%s %s %s %s' % (what, room, self.where, detail)
        self.lines.append(line)
        print('VEILLE %02d %s | %s' % (k, line, self.g.describe()), flush=True)
        base = os.path.join(self.out, '%s_%02d_%s_%s' % (self.name, k, what, room.replace(':', '')))
        self.g.shot(base + '.png')
        if self.states:
            open(base + '.state', 'wb').write(self.states[0])
        open(base + '.txt', 'w', encoding='utf-8').write('\n'.join(self.steps))

    def marine(self):
        return [o for o in OBJECTS if self.m[o + 0x40] and self.m[o + 0x41] == CREUSE and self.m[o + 0x42] in (SUIT, NAGE)]

    def look(self, n):
        m, g = self.m, self.g
        before, self.frames = self.frames, self.frames + n
        if self.frames // 300 != before // 300:         # (un état toutes les cinq secondes ; on garde les deux derniers)
            f = io.BytesIO()
            self.real.save_state(f)
            self.states = (self.states + [f.getvalue()])[-2:]
        # Les textes
        if g.text != self.text:
            self.text = g.text
            if self('wBalladeMarineFollow') and g.text not in self.texts:
                self.texts[g.text] = '%d:%02x' % g.where() + ' ' + self.where
                self.photo = (g.text, self.frames + 40)
        if self.photo and self.frames >= self.photo[1]:     # (une photo de chaque texte, une fois écrit)
            self.album[self.photo[0]], self.photo = self.real.screen.image.convert('RGB'), None
        if g.no_room and len(g.no_room) > self.quiet:
            self.quiet = len(g.no_room)
            self.report('PLANCHES', 'la planche $%02x' % g.no_room[-1][2])
        beat = self('wFrameCounter')
        moved = (beat - self.beat) & 0xff
        self.long('GELÉ', not moved, n, 300)
        self.beat = beat
        busy = (self('wTextIsActive') or self('wOpenedMenuType') or self('wPaletteThread_mode') or not self('wScrollMode') & 1
                or self.m[CUTSCENE] != 1)
        self.busy = self.busy + n if busy else 0
        if self.busy >= 5400 and self('wOpenedMenuType') == 0:
            self.busy = 0
            self.report('COINCÉ', 'texte %04x, fondu %02x, défilement %02x, scène %02x' % (
                g.text, self('wPaletteThread_mode'), self('wScrollMode'), self.m[CUTSCENE]))
        group, room = g.where()
        if self.last is None or self.last[0] != (group, room):
            self.last = ((group, room), g.link())
            self.count = {'GELÉ': self.count.get('GELÉ', 0)}
            self.lag = [0, 0]
            return
        if busy:
            self.count = {k: v for k, v in self.count.items() if k == 'GELÉ'}
            self.lag = [0, 0]
            return
        # Le jeu rame : les images où son compteur n'avance pas
        self.lag[0] += n
        self.lag[1] += min(moved, n)
        if self.lag[0] >= 180:
            if self.lag[1] < 120:
                self.report('RAME', '%d images sur 180' % self.lag[1])
            self.lag = [0, 0]
        hands = not self('wDisabledObjects') & 1 and m[0xd004] == 1
        self.long('FIGÉ', not hands, n, 600, 'état %02x, bloqués %02x, menu %02x' % (m[0xd004], self('wDisabledObjects'), self('wMenuDisabled')))
        here = g.link()
        # (il pousse, dans un sens ou dans l'autre, et ne bouge plus d'un pixel)
        if here != self.last[1] or not hands:
            self.count['BLOQUÉ'] = 0
        elif self('wGameKeysPressed') & 0xf0:
            self.long('BLOQUÉ', True, n, 480, 'Link y %02x x %02x' % here)
        self.last = ((group, room), here)
        if not self('wBalladeMarineFollow') or (group, room) in ALONE:
            return
        # Marine
        found = self.marine()
        self.rooms[(group, room)] += n
        self.seen += n if found else 0
        self.long('DISPARUE', not found, n, 150)
        self.long('DOUBLE', len(found) > 1, n, 30)
        if not found:
            return
        o = found[0]
        self.steps.append('%d %s | %02x st%d y%02x x%02x z%02x air%02x %02x var3c %02x visible %02x' % (
            self.frames, g.describe(), m[o + 0x42], m[o + 0x44], m[o + 0x4b], m[o + 0x4d], m[o + 0x4f], m[o + 0x58], m[o + 0x59],
            m[o + 0x7c], m[o + 0x5a]))
        y, x, z, swims = m[o + 0x4b], m[o + 0x4d], m[o + 0x4f], m[o + 0x42] == NAGE
        cell = ((y + 4) & 0xf0) | x >> 4
        tile, wall = m[self.at['wRoomLayout'] + cell], m[self.at['wRoomCollisions'] + cell]
        spot = lambda: 'Marine y %02x x %02x, brique %02x' % (y, x, tile)
        side = self('wTilesetFlags') & 0x20         # (en vue de côté : l'eau et le vide sont le décor)
        self.long('MUR', not z and wall == 0x0f, n, 60, spot)
        # (les deux pieds : au bord, un pixel au-dessus du vide, elle tient)
        feet = [m[self.at['wRoomLayout'] + (((y + 4) & 0xf0) | (x + dx & 0xff) >> 4)] for dx in (-3, 3)]
        self.long('TROU', not z and not side and all(t in HOLES for t in feet), n, 60, spot)
        self.long('EAU', not z and not side and not swims and tile in WATER, n, 60, spot)
        dy, dx = abs(y - here[0]), abs(x - here[1])
        self.long('LOIN', max(dy, dx) > 96, n, 360, spot)

    def bilan(self):
        return self.lines

    def sheets(self, path, cols=6, rows=4):
        """L'album : une photo par texte dit avec Marine."""
        from PIL import Image, ImageDraw
        todo = sorted(self.album.items())
        for k in range(0, len(todo), cols * rows):
            page = Image.new('RGB', (cols * 164, rows * 158))
            draw = ImageDraw.Draw(page)
            for i, (n, im) in enumerate(todo[k:k + cols * rows]):
                x, y = i % cols * 164, i // cols * 158
                page.paste(im, (x, y))
                draw.text((x + 2, y + 145), '%04x %s' % (n, self.texts[n][:20]), fill='white')
            page.save('%s_%d.png' % (path, k // (cols * rows) + 1))
