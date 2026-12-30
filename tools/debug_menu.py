"""Le menu de test caché, piloté depuis PyBoy (à importer dans les tests).

Dans le jeu : à l'écran titre, TENIR HAUT 5 secondes (petit son de secret), puis Start et un
fichier ; la partie commence dans une salle vide (3:9f) avec trois boîtes de choix : la langue (EN, FR, PT, DE, ES),
l'île (1-8), le moment (Plage, Ville, Donjon, Fin ; pour le donjon : Entrée, M-boss, Boss). Code : oracles-disasm,
code/ages/balladeDebug.s.

    from debug_menu import Game
    g = Game()                    # ROM=chemin pour une autre ROM
    g.level(1, 'Boss', 'fr')      # depuis le démarrage jusqu'à l'endroit choisi (en, fr, pt, de, es)
    g.shot('DOSSIER/boss.png')

Le son est toujours émulé (sinon le jeu boucle après le logo Capcom).
"""
import os
import sys

from pyboy import PyBoy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import langue  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEPS = ('Plage', 'Ville', 'Donjon', 'M-boss', 'Boss', 'Fin')
ISLANDS = ('Brume', 'Grelot', 'Lagune', 'Braise', 'Échos', 'Nid', 'Sommeil', 'Œil')

# Les noms et les adresses de la dernière compilation (SYM=chemin : ceux d'une autre, avec ROM=chemin)
SYM = os.environ.get('SYM') or os.path.join(ROOT, 'oracles-disasm', 'ages.sym')
# Adresses (oracles-disasm/ages.sym)
GROUP, ROOM = 0xcc2d, 0xcc30
TEXT_ACTIVE = 0xcba0
SCROLL_MODE = 0xcd00
LINK_Y, LINK_X = 0xd00b, 0xd00d
HEALTH, MAX_HEALTH = 0xc6aa, 0xc6ab
INV_B, INV_A = 0xc688, 0xc689
TREASURES = 0xc69a        # wObtainedTreasureFlags (un bit par trésor)
ESSENCES = 0xc6bf
SMALL_KEYS = 0xc672       # + numéro du donjon
BOSS_KEYS = 0xc682
LANGUAGE = 0xc62a
MENU_TYPE, MENU_ACTIVE_STATE, PALETTE_THREAD = 0xcbcb, 0xcbcd, 0xc4ab   # wOpenedMenuType, wPaletteThread_mode
MENU_VOYAGE, VOYAGE_CURSOR, VOYAGE_KNOWN, VOYAGE_COUNT, VOYAGE_LIST = 0x0c, 0xcbb3, 0xcbb4, 0xcbb7, 0xcbb8   # code/ages/balladeVoyage.s
RUPEES = 0xc6ad           # wNumRupees (BCD)
BOMBS = 0xc6b0            # wNumBombs
GLOBAL_FLAGS = 0xc6d0     # wGlobalFlags (Ages)
ROOM_FLAGS = {0: 0xc700, 1: 0xc800, 2: 0xc700, 3: 0xc800, 4: 0xc900, 5: 0xca00}   # (0 et 2, 1 et 3 partagés)
DEBUG_HOLD = 0xcdfe
OPTION_POSITIONS = (7, 0xd0e0)   # w7TextboxOptionPositions (banque 7 de la WRAM)
SELECTED_POSITION = (7, 0xd0e9)  # w7SelectedTextPosition : non nul quand le curseur est prêt


class Memory:
    """La mémoire du jeu. $d000-$dfff (Link, les objets) : toujours la banque 1. PyBoy lit celle qui
    est ouverte à cet instant : une autre page pendant un texte, ou selon le moment où l'image
    s'arrête (avec la barre d'état en bas, les tests lisaient des positions au hasard)."""

    def __init__(self, memory):
        self.memory = memory

    @staticmethod
    def where(key):
        return (1, key) if isinstance(key, int) and 0xd000 <= key < 0xe000 else key

    def __getitem__(self, key):
        return self.memory[self.where(key)]

    def __setitem__(self, key, value):
        self.memory[self.where(key)] = value


class Game:
    def __init__(self, rom=None, lang='fr'):
        """lang : la langue déjà choisie dans la sauvegarde (le menu de test en change)."""
        rom = rom or os.environ.get('ROM') or os.path.join(ROOT, 'out', 'gulls_of_life.gbc')
        self.pb = PyBoy(rom, window='null', sound_emulated=True, ram_file=langue.chosen(lang))
        self.pb.set_emulation_speed(0)
        self.m = Memory(self.pb.memory)
        # Le dernier texte demandé (son numéro). wTextIndex ne dit rien de sûr : pendant qu'un texte
        # s'écrit, il passe par les mots du dictionnaire (groupes 0 à 3)
        self.text = 0
        self.pb.hook_register(0, self.symbol('showText')[1], self.text_shown, None)
        # Les planches : le jeu garde huit planches d'images à la fois. S'il n'y a plus de place, l'objet
        # s'affiche brouillé (Marine humaine, après Ganon). L'échec de findUnusedIndexInLoadedObjectGfx
        # (« ld c,$01 / scf / ret », 16 octets après son début) se note, et s'écrit une fois par salle
        self.no_room = []
        bank, address = self.symbol('findUnusedIndexInLoadedObjectGfx')
        self.pb.hook_register(bank, address + 16, self.gfx_full, None)

    @staticmethod
    def symbol(name):
        """(banque, adresse) d'une étiquette du jeu."""
        for line in open(SYM, encoding='utf-8', errors='replace'):
            if line.rstrip().endswith(name) and line.rstrip()[7:].split('.')[-1].strip() == name:
                return int(line[:2], 16), int(line[3:7], 16)
        raise KeyError(name)

    def gfx_full(self, _):
        what = self.where() + (self.pb.register_file.E,)
        if what not in self.no_room:
            self.no_room.append(what)
            print('PLANCHES PLEINES : salle %d:%02x, la planche $%02x n\'a pas de place' % what, flush=True)

    def text_shown(self, _):
        r = self.pb.register_file
        self.text = r.B << 8 | r.C

    # --- les bases ---
    def w(self, n=1):
        self.pb.tick(n, True)

    def press(self, b, n=6, frames=3):
        self.pb.button(b, frames)
        self.w(n)

    def tap(self, b, n=6):
        """Un appui de deux images (poser une bombe sans la ramasser aussitôt ; une seule image se
        perdait quand le jeu ralentissait)."""
        self.press(b, n, 2)

    def hold(self, b, n):
        self.pb.button_press(b)
        self.w(n)
        self.pb.button_release(b)
        self.w(4)

    def shot(self, path):
        os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
        self.pb.screen.image.save(path)

    def where(self):
        return self.m[GROUP], self.m[ROOM]

    def has(self, treasure):
        return bool(self.m[TREASURES + treasure // 8] & (1 << (treasure % 8)))

    def stop(self):
        self.pb.stop(save=False)

    # --- se déplacer, parler ---
    def link(self):
        return self.m[LINK_Y], self.m[LINK_X]

    def goto(self, y=None, x=None, limit=300):
        """Guider Link jusqu'à une position (en pixels), d'abord en x puis en y."""
        for axis, target, minus, plus in (('x', x, 'left', 'right'), ('y', y, 'up', 'down')):
            if target is None:
                continue
            addr = LINK_X if axis == 'x' else LINK_Y
            for _ in range(limit):
                cur = self.m[addr]
                if abs(cur - target) <= 1:
                    break
                b = minus if cur > target else plus
                self.pb.button_press(b)
                self.w(2)
                self.pb.button_release(b)

    def face(self, direction):
        """Se tourner (un appui très court)."""
        self.pb.button_press(direction)
        self.w(2)
        self.pb.button_release(direction)
        self.w(4)

    def text_through(self, n=40):
        """Faire défiler les textes (A) jusqu'à ce qu'aucune boîte ne reste ouverte."""
        for _ in range(n):
            if not self.m[TEXT_ACTIVE]:
                self.w(20)
                if not self.m[TEXT_ACTIVE]:
                    return
            self.press('a', 20)

    def warp(self, group, room, pos):
        """Téléporter Link (comme une porte) et attendre l'arrivée."""
        for i, v in enumerate((0x80 | group, room, 0x00, pos, 0x03)):
            self.m[0xcc47 + i] = v
        self.w(30)
        self.settled()
        self.w(30)

    def rupees(self):
        bcd = lambda v: (v >> 4) * 10 + (v & 15)
        return bcd(self.m[RUPEES]) + 100 * bcd(self.m[RUPEES + 1])

    def tile(self, pos):
        """La brique d'une case de la salle (wRoomLayout, 16 cases par ligne ; pos = $YX)."""
        return self.m[0xcf00 + pos]

    def global_flag(self, flag):
        return bool(self.m[GLOBAL_FLAGS + flag // 8] & (1 << (flag % 8)))

    def room_flags(self, group, room):
        return self.m[ROOM_FLAGS[group] + room]

    def stand(self, row, col, y_first=False):
        """Amener Link au centre d'une case (d'abord en x, ou d'abord en y)."""
        y, x = row * 16 + 8, col * 16 + 8
        if y_first:
            self.goto(y, None)
            self.goto(None, x)
        else:
            self.goto(None, x)
            self.goto(y, None)

    def route(self, *cells):
        """De case en case (chaque étape : d'abord en x, puis en y)."""
        for row, col in cells:
            self.stand(row, col)

    def go(self, direction, target, limit=40):
        """Marcher vers une porte jusqu'à changer de salle (target = (groupe, salle))."""
        for _ in range(limit):
            self.hold(direction, 20)
            if self.where() == target:
                break
        self.settled()
        self.w(30)
        self.hold(direction, 14)
        return self.where() == target

    def enemies(self, ident=None):
        out = []
        for d in range(0xd0, 0xe0):
            base = (d << 8) + 0x80
            if self.m[base] and (ident is None or self.m[base + 1] == ident):
                out.append(base)
        return out

    def clear_enemies(self, keep=()):
        """La triche des tests : les ennemis n'ont plus de vie (ils meurent comme d'un coup)."""
        for _ in range(3):
            for base in self.enemies():
                if self.m[base + 1] == 0x0e and 0x0e not in keep:
                    for i in range(0x40):       # un piège à lames : rien ne le tue (tout effacer,
                        self.m[base + i] = 0    # sinon l'ennemi suivant hérite de ses restes)
                elif self.m[base + 1] not in keep:
                    self.m[base + 0x29] = 0
            self.w(90)

    def small_keys(self, dungeon):
        return self.m[SMALL_KEYS + dungeon]

    def open_chest(self, row, col):
        """Ouvrir le coffre (row, col) par en dessous ; vrai s'il est ouvert."""
        self.stand(row + 1, col, y_first=True)
        self.hold('up', 12)
        self.press('a', 60)
        self.text_through(10)
        self.w(60)
        return self.tile(row * 16 + col) == 0xf0

    def describe(self):
        g, r = self.where()
        y, x = self.link()
        return 'salle %d:%02x  y %02x x %02x  rubis %d  bombes %d' % (g, r, y, x, self.rupees(), self.m[BOMBS])

    def wait_until(self, cond, limit=600):
        for _ in range(limit):
            if cond():
                return True
            self.w()
        return False

    def wait_text(self, limit=600):
        """Attendre qu'une boîte de texte s'ouvre."""
        return self.wait_until(lambda: self.m[TEXT_ACTIVE], limit)

    def wait_no_text(self, limit=600):
        return self.wait_until(lambda: not self.m[TEXT_ACTIVE], limit)

    def settled(self, limit=600):
        """Attendre la fin d'une arrivée dans une salle (wScrollMode bit 0)."""
        self.w(10)
        return self.wait_until(lambda: self.m[SCROLL_MODE] & 1, limit)

    # --- le menu de voyage (code/ages/balladeVoyage.s) ---
    def travel_menu(self, island=None, shot=None):
        """Le Bateau-Rondin ou l'Arbre-Passage (A vient d'être pressé) : aller sur l'île (1-9 ; 10 la
        Fosse, 11 le Terrier, une fois découverts) et valider ; None : B, on reste. Rend le nombre d'îles proposées."""
        assert self.wait_until(lambda: self.m[MENU_TYPE] == MENU_VOYAGE and self.m[MENU_ACTIVE_STATE] == 1
                               and not self.m[PALETTE_THREAD], 200), 'le menu de voyage ne s\'ouvre pas'
        self.w(5)
        known = self.m[VOYAGE_KNOWN]
        lines = [self.m[VOYAGE_LIST + i] for i in range(self.m[VOYAGE_COUNT])]
        assert island is None or island in lines, 'l\'île %s n\'est pas proposée (%s)' % (island, lines)
        for _ in range(11):
            if island is None or lines[self.m[VOYAGE_CURSOR] - 1] == island:
                break
            self.press('down' if lines.index(island) >= self.m[VOYAGE_CURSOR] else 'up', 8)
        self.w(10)
        if shot:
            self.shot(shot)
        self.press('b' if island is None else 'a', 10)
        self.wait_until(lambda: not self.m[MENU_TYPE], 200)
        return known

    # --- du démarrage au menu ---
    def title(self):
        """Du démarrage à l'écran titre (le film est passé avec Start)."""
        self.w(900)
        self.press('start', 120)

    def secret(self, frames=320):
        """Tenir HAUT à l'écran titre (5 s = 300 images)."""
        self.hold('up', frames)

    def new_game(self):
        """De l'écran titre à la partie : fichier 1, NEW GAME, nom « A », vitesse du texte."""
        for b, n in (('start', 60), ('a', 60), ('a', 80), ('a', 10), ('start', 20), ('a', 60),
                     ('a', 60), ('a', 60)):
            self.press(b, n)
        self.settled()

    def options_shown(self):
        bank, addr = OPTION_POSITIONS
        return sum(1 for i in range(8) if self.m[bank, addr + i])

    def choose(self, option, count=2):
        """Dans une boîte à choix (count choix) : attendre que tous les choix soient écrits, aller
        sur le n-ième, valider."""
        self.wait_text()
        # (les pages avant les choix défilent avec A)
        shown = 0
        for _ in range(40):
            if self.wait_until(lambda: self.options_shown() >= count and self.m[SELECTED_POSITION], 60):
                break
            now = self.options_shown()
            if now == shown:                 # (sinon des choix s'écrivent : A choisirait le premier)
                self.press('a', 4)
            shown = now
        self.w(10)
        for _ in range(option):
            self.press('right', 8)
        self.press('a', 10)
        self.wait_no_text()

    def menu(self, island, step, lang='fr'):
        """Les trois choix du menu (le jeu est dans la salle 3:9f)."""
        assert self.where() == (3, 0x9f), 'pas dans la salle du menu : %d:%02x' % self.where()
        self.choose(langue.CODES.index(lang), len(langue.CODES))
        self.choose(island - 1, 8)
        self.island_step(step)
        self.arrive()

    def island_step(self, step):
        """Le choix du moment, une fois l'île choisie."""
        step = STEPS.index(step) if isinstance(step, str) else step
        # Plage, Ville, Donjon, Fin ; pour le donjon : Entrée, M-boss, Boss
        if step in (2, 3, 4):
            self.choose(2, 4)
            self.choose(step - 2, 3)
        else:
            self.choose({0: 0, 1: 1, 5: 3}[step], 4)

    def arrive(self, limit=600):
        """Attendre d'avoir quitté la salle du menu et d'être arrivé."""
        ok = self.wait_until(lambda: self.where() != (3, 0x9f), limit)
        self.settled()
        self.w(30)
        return ok

    def level(self, island, step, lang='fr'):
        """Du démarrage jusqu'au niveau choisi. ETAT=fichier .state d'une partie de tools/aventure.py (même
        ROM) : on part de cette partie-là, et rien n'est donné par le menu."""
        if os.environ.get('ETAT'):
            with open(os.environ['ETAT'], 'rb') as f:
                self.pb.load_state(f)
            n = langue.CODES.index(lang)
            self.m[LANGUAGE] = self.m[0, 0xbff0] = n
            self.m[0, 0xbff3] = n + 0x4c
            self.settled()
            return
        self.title()
        self.secret()
        self.new_game()
        self.menu(island, step, lang)

    def leave_tuto(self):
        """Au club : si Bulle commence le tuto du contre parfait (on remonte de 3 m ou plus, la première fois), la lire,
        l'arrêter avec B dans la salle (3:2e) et revenir au club. False sinon."""
        if self.wait_text(120) and self.text == 0x5b34:
            self.text_through()
        if not self.wait_until(lambda: self.where() == (3, 0x2e), 120):
            return False
        for _ in range(60):
            if self.where() != (3, 0x2e):
                break
            self.press('b', 20)
        self.settled()
        return self.where() == (3, 0x24)


def sheet(shots, out, cols=4):
    """Planche de captures : shots = [(chemin, légende)] -> out (PNG)."""
    from PIL import Image, ImageDraw, ImageFont
    if not shots:
        return
    rows = (len(shots) + cols - 1) // cols
    W, H = 320, 288 + 18
    img = Image.new('RGB', (W * cols, H * rows), (16, 16, 32))
    d = ImageDraw.Draw(img)
    try:
        f = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 14)
    except OSError:
        f = ImageFont.load_default()
    for k, (path, label) in enumerate(shots):
        x, y = (k % cols) * W, (k // cols) * H
        img.paste(Image.open(path).resize((320, 288), Image.NEAREST), (x, y + 18))
        d.text((x + 4, y + 1), label, font=f, fill='white')
    img.save(out)
    print('->', out)
