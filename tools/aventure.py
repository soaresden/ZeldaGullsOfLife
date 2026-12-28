"""L'aventure d'une traite : les tests des donjons et des îles à la suite, DANS UNE SEULE PARTIE.

Seuls, ces tests partent du menu de test caché, qui donne les objets et les drapeaux de l'histoire.
Ici, la partie commence à l'écran titre et rien n'est donné : Game.level() ne fait que téléporter Link
à l'endroit voulu, et compare la partie à ce que le menu aurait donné. Un objet ou un drapeau que la
vraie histoire ne donne pas se voit donc (« manque »), et le reste du jeu est joué sans lui.

Usage : python tools/aventure.py DOSSIER [ETAPE] [--tout] [--sauver]   (ROM=chemin ; LANGUE=en : toute
la partie en anglais ; il s'arrête au
premier raté, sauf avec --tout ; ETAPE : reprendre là, avec l'état
sauvegardé dans DOSSIER par un essai d'avant ; --sauver : après chaque étape,
Sauvegarder et Quitter, recharger, puis mourir : rien ne doit être perdu)
"""
import concurrent.futures as cf
import hashlib
import io
import os
import pickle
import re
import runpy
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pyboy
import debug_menu
from debug_menu import GLOBAL_FLAGS, HEALTH, ISLANDS, MAX_HEALTH, STEPS, TREASURES, Game

ROOT = os.path.dirname(HERE)
DISASM = os.path.join(ROOT, 'oracles-disasm')
# (étape, l'île et le moment comparés)
STORY = [('temple', None), ('cap', None), ('grelot', (2, 0)), ('songe_grelot', (2, 1)), ('coffre', (2, 2)), ('lila', None),
         ('lagune', (3, 0)), ('recif', (3, 2)), ('fosse', (3, 5)), ('braise', (4, 0)), ('forge', (4, 2)), ('echos', (5, 0)),
         ('cathedrale', (5, 2)), ('terrier', (5, 1)), ('nid', (6, 0)), ('spirale', (6, 2)), ('sommeil', (7, 0)),
         ('palais', (7, 2)), ('oeil', (8, 1)), ('prison', (8, 0)), ('epilogue', (8, 4))]

# Une branche à part : la Fosse finit avec sept couplets (écrits par son test) ; ensuite, la partie
# reprend comme avant elle
ASIDE = ('fosse',)


def names(path, prefix):
    """Les noms d'une liste .enum du désassemblage : numéro -> nom."""
    out, n = {}, 0
    for line in open(os.path.join(DISASM, path), encoding='utf-8', errors='replace'):
        m = re.match(r'\s*(%s\w+)\s+(?:db|dsb\s+\S+)?.*?;\s*\$?(?:0x)?([0-9a-f]{2})\b' % prefix, line)
        if m:
            out.setdefault(int(m.group(2), 16), m.group(1))
    return out


def entries():
    """Les arrivées du menu de test : (île, moment) -> (étape, groupe, salle, position)."""
    src = open(os.path.join(DISASM, 'code/ages/balladeDebug.s'), encoding='utf-8').read()
    rows = re.findall(r'\.db \$(\w\w), \$(\w\w), \$(\w\w), \$(\w\w) ;', src[src.index('debugEntries:'):])
    return {(k // 6 + 1, k % 6): tuple(int(v, 16) for v in row) for k, row in enumerate(rows)}


def snapshot(m):
    return (bytes(m[TREASURES + i] for i in range(16)), bytes(m[GLOBAL_FLAGS + i] for i in range(16)),
            m[MAX_HEALTH], m[0xc6bf])


def expected(level):
    g = Game()
    g.level(level[0], STEPS[level[1]])
    s = snapshot(g.m)
    g.stop()
    return level, s


def bits(b):
    return {i * 8 + k for i, v in enumerate(b) for k in range(8) if v >> k & 1}


def main():
    everything, saving = '--tout' in sys.argv, '--sauver' in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out, start = args[0], args[1] if len(args) > 1 else None
    os.makedirs(out, exist_ok=True)
    rom = os.environ.get('ROM') or os.path.join(ROOT, 'out', 'gulls_of_life.gbc')
    # Ce que donne le menu de test à chaque moment (gardé dans DOSSIER pour cette ROM)
    cache = os.path.join(out, 'menu.pickle')
    key = hashlib.sha1(open(rom, 'rb').read()).hexdigest()
    saved = pickle.load(open(cache, 'rb')) if os.path.exists(cache) else (None, None)
    if saved[0] == key:
        want = saved[1]
    else:
        with cf.ProcessPoolExecutor(8) as ex:
            want = dict(ex.map(expected, [lv for _, lv in STORY if lv]))
        pickle.dump((key, want), open(cache, 'wb'))
    where = entries()
    treasures = names('constants/common/treasure.s', 'TREASURE_')
    flags = names('constants/common/globalFlags.s', 'GLOBALFLAG_')
    real = pyboy.PyBoy
    pb = real(rom, window='null', sound_emulated=True)
    pb.set_emulation_speed(0)

    class Tee:
        """Compter les lignes « RATÉ » (certains tests ne rendent pas de code d'erreur)."""
        def __init__(self, to):
            self.to, self.bad = to, 0

        def write(self, text):
            self.bad += text.count('RATÉ ')
            return self.to.write(text)

        def flush(self):
            self.to.flush()
    tee = sys.stdout = Tee(sys.stdout)

    now, english = [''], os.environ.get('LANGUE') == 'en'

    class Shared:
        """La même partie pour tous les tests."""
        def __getattr__(self, name):
            return getattr(pb, name)

        def tick(self, count=1, render=True, *a):
            # Seule triche ajoutée : les coups ne font rien (les ennemis placés au hasard bousculaient
            # le robot) ; w1Link.invincibilityCounter négatif : sans clignoter
            for done in range(0, count, 8):
                if now[0] not in ('forge', 'prison'):      # (la Suie, Ganon : de vrais combats)
                    pb.memory[1, 0xd02b] = 0xe0
                if english and pb.memory[debug_menu.LANGUAGE] == 1:
                    pb.memory[debug_menu.LANGUAGE] = 0
                pb.tick(min(8, count - done), render, *a)
            return True

        def hook_register(self, bank, address, callback, context):
            # Chaque étape a son Game : le crochet passe de l'ancien au nouveau
            try:
                pb.hook_deregister(bank, address)
            except ValueError:
                pass
            pb.hook_register(bank, address, callback, context)

        def stop(self, *a, **k):
            pass
    pyboy.PyBoy = debug_menu.PyBoy = lambda *a, **k: Shared()

    def level(self, island, step, lang='fr'):
        lv = (island, STEPS.index(step))
        have, menu = snapshot(self.m), want.get(lv)
        if menu:
            for what, i, table in (('objets', 0, treasures), ('drapeaux', 1, flags)):
                a, b = bits(have[i]), bits(menu[i])
                for word, s in (('manque', b - a), ('en plus', a - b)):
                    if s:
                        print('  [%s] %s : %s' % (what, word, ', '.join(table.get(k, '$%02x' % k) for k in sorted(s))))
            if have[2:] != menu[2:]:
                print('  [vie, couplets] la partie %d %02x, le menu %d %02x' % (have[2:] + menu[2:]))
        _, group, room, pos = where[lv]
        self.text_through()
        self.warp(group, room, pos)
        self.m[HEALTH] = self.m[MAX_HEALTH]
    Game.level = level

    # Équiper un objet : l'échanger avec celui du bouton, comme dans le menu (les tests écrivent
    # par-dessus : au bout de sept îles, des objets auraient disparu)
    write = debug_menu.Memory.__setitem__

    def equip(self, key, value):
        if key in (debug_menu.INV_A, debug_menu.INV_B) and value != self[key]:
            slots = list(range(debug_menu.INV_B, debug_menu.INV_B + 18))
            old = self[key]
            if value:
                other = [i for i in slots if self[i] == value]
                if not other:
                    print("  (l'objet %02x n'est pas dans l'inventaire)" % value)
            else:
                other = [i for i in slots if not self[i] and i not in (debug_menu.INV_A, debug_menu.INV_B)]
            if other:
                write(self, other[0], old)
        write(self, key, value)
    debug_menu.Memory.__setitem__ = equip

    def cap():
        """La fin du chapitre 1 : l'essence prise, Marine au cap, le tour du village."""
        g = Game()
        # (le test du Phare laisse le réceptacle de cœur de Jack : on y retourne)
        g.go('down', (4, 0x13))
        g.w(60)
        hearts = [d << 8 for d in range(0xd0, 0xe0) if g.m[(d << 8) + 0x40] and g.m[(d << 8) + 0x41] == 0x60]
        for b in hearts:
            y, x = g.m[b + 0x4b], g.m[b + 0x4d]
            print('  un trésor en %d,%d ; Link en %s' % (y, x, g.link()))
            g.goto(y, None)
            g.goto(None, x)
            g.w(60)
            g.text_through()
        print(('ok  ' if g.m[MAX_HEALTH] == 16 else 'RATÉ'), 'le réceptacle de cœur de Jack (%d quarts)' % g.m[MAX_HEALTH])
        g.shot(os.path.join(out, 'cap', 'jack.png'))
        g.goto(0x28, None)
        g.goto(None, 0x78)
        g.go('up', (4, 0x11))
        g.goto(None, 0x78)
        g.hold('up', 200)
        for _ in range(80):
            g.press('a', 30)
            if g.where()[0] != 4 and not g.m[0xcc8a] and not g.m[0xcba0]:
                break
        print(('ok  ' if g.m[0xc6bf] & 1 else 'RATÉ'), 'le premier couplet ;', g.describe())
        quiet, seen = 0, []
        for _ in range(900):
            g.w(10)
            if not seen or seen[-1] != g.where():
                seen.append(g.where())
            if g.m[0xcba0]:
                g.press('a', 10)
            quiet = 0 if g.m[0xcba0] or g.m[0xcc8a] or g.m[0xcdf4] else quiet + 1
            if quiet > 60:
                break
        print('  salles :', ' '.join('%d:%02x' % r for r in seen))
        done = quiet > 60 and g.global_flag(0x51)
        g.shot(os.path.join(out, 'cap', 'fin.png'))
        print('ok   le chapitre 1 fini :' if done else 'RATÉ la fin du chapitre 1 :', g.describe())
        sys.exit(0 if done and g.m[MAX_HEALTH] == 16 and g.m[0xc6bf] & 1 else 1)

    def lila():
        """La fin du chapitre 2 : chez Lila, puis dehors, jusqu'à ce que Marine lise le vent."""
        g = Game()
        for k in range(300):
            g.w(10)
            if g.m[0xcba0]:
                g.press('a', 10)
            elif g.global_flag(0x52):
                break
            elif k > 30 and not g.m[0xcc8a] and g.where() == (3, 0x21):
                g.stand(6, 4)
                g.go('down', (1, 0x10), limit=4)
                print('  dehors :', g.describe())
        g.text_through()
        g.shot(os.path.join(out, 'lila', 'fin.png'))
        ok = g.global_flag(0x52)
        print('ok   la Lagune est repérée :' if ok else 'RATÉ la fin du chapitre 2 :', g.describe())
        sys.exit(0 if ok else 1)

    def ending_after_reload():
        """Ganon vaincu : recharger la partie rejoue la fin, jusqu'à la plage du réveil (TX_5b06)."""
        import test_sauver as ts
        g, before = Game(), io.BytesIO()
        pb.save_state(before)
        ts.control(g, 3000)
        ts.quit_game(g, 2)
        ts.boot(g)
        for _ in range(900):
            if g.where() == (1, 0xaa) and g.text == 0x5b06:
                break
            g.press('a', 10) if g.m[debug_menu.TEXT_ACTIVE] else g.w(10)
        ok = g.where() == (1, 0xaa) and g.text == 0x5b06
        print(('ok  ' if ok else 'RATÉ'), 'Ganon vaincu, quitté, rechargé : la fin se rejoue ->', g.describe())
        before.seek(0)                  # (l'épilogue part de la partie d'avant)
        pb.load_state(before)
        return int(not ok)

    def save_and_die():
        """Sauvegarder et Quitter, recharger, mourir : la partie doit revenir pareille."""
        import test_sauver as ts
        g = Game()
        # (les mains vides : le robot appuie sur A ; et toute la vie après la mort)
        a, b, life = g.m[debug_menu.INV_A], g.m[debug_menu.INV_B], g.m[MAX_HEALTH]
        if not ts.control(g, 3000):
            print('  (pas la main à la fin de cette étape : on ne sauvegarde pas ici)', g.describe())
            return 0
        state = lambda: {k: g.m[k] for k in ts.SAVED if k not in ts.FREE and k not in (HEALTH, 0xc6ab - 1)}
        write(g.m, debug_menu.INV_A, 0)
        write(g.m, debug_menu.INV_B, 0)
        rate, before, place, spot = 0, state(), g.where(), g.link()
        for word in ('quitté', 'mort'):
            respawn = tuple(g.m[ts.RESPAWN + i] for i in range(6))
            if word == 'quitté':
                ts.quit_game(g, 2)
                back = ts.boot(g)
            else:
                now[0] = 'forge'
                g.m[HEALTH] = 0
                g.w(500)
                g.press('a', 180)
                back = ts.control(g)
            free = ts.moves(g)
            after = state()
            lost = ['%04x:%02x>%02x' % (k, v, after[k]) for k, v in before.items() if after[k] != v]
            ok = back and free >= 8
            rate += not ok
            print('%s %s : retour %d:%02x -> %s, bouge de %d ; changé : %s' % (('ok  ' if ok else 'RATÉ', word) + respawn[:2] + (g.describe(), free, ' '.join(lost[:10]) or 'rien')))
            if not ok:
                g.shot(os.path.join(out, 'sauver_%s_%s.png' % (now[0], word)))
            ts.control(g)
        write(g.m, debug_menu.INV_A, a)
        write(g.m, debug_menu.INV_B, b)
        g.m[HEALTH] = life
        # (l'étape suivante part d'où finit celle-ci : y revenir)
        if g.where() != place:
            g.warp(place[0], place[1], spot[0] & 0xf0 | spot[1] >> 4)
            ts.control(g)
        return rate

    todo = [n for n, _ in STORY]
    if start:
        k = todo.index(start)
        with open(os.path.join(out, '%02d_%s.state' % (k - 1, todo[k - 1])), 'rb') as f:
            pb.load_state(f)
        todo = todo[k:]
    result = []
    for name in todo:
        k = [n for n, _ in STORY].index(name)
        print('\n=== %s' % name, flush=True)
        now[0] = name
        t, rc, tee.bad = time.time(), 0, 0
        folder = os.path.join(out, name)
        os.makedirs(folder, exist_ok=True)
        sys.argv = ['test_%s.py' % name, folder]
        try:
            if name in ('cap', 'lila'):
                {'cap': cap, 'lila': lila}[name]()
            else:
                runpy.run_path(os.path.join(HERE, 'test_%s.py' % name), run_name='__main__')
        except SystemExit as e:
            rc = e.code or 0
        except Exception as e:             # (un test arrêté net : on le dit et on continue)
            rc = '%s: %s' % (type(e).__name__, e)
        rc = rc or (tee.bad and '%d raté(s)' % tee.bad)
        # Aucun objet obtenu ne doit disparaître de l'inventaire (le combat de l'Insomnis en effaçait un)
        have = {pb.memory[debug_menu.INV_B + i] for i in range(18)}
        lost = [treasures.get(i, '$%02x' % i) for i in range(1, 0x1a)
                if i != 2 and pb.memory[TREASURES + (i >> 3)] >> (i & 7) & 1 and i not in have]
        if lost:
            print('RATÉ objets perdus :', ', '.join(lost))
        rc = rc or (lost and 'objets perdus : %s' % ', '.join(lost))
        for b in ('up', 'down', 'left', 'right', 'a', 'b'):
            pb.button_release(b)
        pb.tick(2, True)
        if saving and not rc and name != 'epilogue':
            n = ending_after_reload() if name == 'prison' else save_and_die()
            rc = rc or (n and 'sauver/mourir : %d raté(s)' % n)
        if name in ASIDE:
            with open(os.path.join(out, '%02d_%s.state' % (k - 1, STORY[k - 1][0])), 'rb') as f:
                pb.load_state(f)
        with open(os.path.join(out, '%02d_%s.state' % (k, name)), 'wb') as f:
            pb.save_state(f)
        result.append((name, rc))
        stop = rc and not everything
        print('=== %s : %s (%d s)' % (name, 'bon' if not rc else 'RC %s' % rc, time.time() - t), flush=True)
        if stop:
            break
    print('\nBILAN', ', '.join('%s %s' % (n, 'bon' if not rc else 'raté (%s)' % rc) for n, rc in result), flush=True)
    os._exit(1 if any(rc for _, rc in result) else 0)


if __name__ == '__main__':
    main()
