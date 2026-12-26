"""Le bavard : à chaque moment de l'histoire (les 48 du menu de test, ou les étapes d'une partie de
tools/aventure.py), dans CHAQUE salle, il parle à tout ce qui répond au bouton A (personnages,
panneaux, téléphones, coffres à jeux...) et essaie toutes les réponses. Il note :

- « figé » : le texte est fini et Link n'a pas récupéré la main ;
- « sans fin » : plus de 60 boîtes de suite avec les mêmes réponses ;
- « planté » : le compteur d'images du jeu est arrêté ;
- « muet » : rien ne se passe (Link devant lui, tourné vers lui) ;
et tous les textes vus (DOSSIER/textes.txt : le moment, la salle, l'objet, les réponses, les textes).

Usage : python tools/bavard.py DOSSIER [G:SS...]
  INTERROMPRE=1 : après chaque conversation, quitter la salle et revenir (Link bouge-t-il encore ?)
  ROM=chemin ; ETATS=dossier de tools/aventure.py ; MOMENTS=8:Boss,1:Ville ; LANGUE=fr|en ; PROCS=n
"""
import concurrent.futures as cf
import glob
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_ages
from debug_menu import HEALTH, INV_A, INV_B, MAX_HEALTH, STEPS, TEXT_ACTIVE, Game
from test_ecran import free_cell
from test_sauver import control

LIST, LIST_END = 0xccb3, 0xccd3
TEXT_INDEX, SELECTED = 0xcba2, 0xcba5
FRAMES = 0xcc00
RUPEES = 0xc6ad
SIDES = (('up', 14, 0), ('down', -14, 0), ('left', 0, 14), ('right', 0, -14), ('up', 26, 0))
LANG = os.environ.get('LANGUE', 'fr')
AGAIN = os.environ.get('INTERROMPRE')
# la bouteille à la mer et la boîte en carton : elles se prennent, sans un mot ; les deux appareils à
# sons de la salle secrète (tools/test_sons.py)
SKIP = {'ied.12', 'ieb.04', 'ied.4a', 'ied.4b'}


def moves(g):
    """De combien de pixels Link bouge en hauteur, puis en largeur (99 : il a quitté la salle)."""
    out = []
    for pair in (('down', 'up'), ('left', 'right')):
        best = 0
        for b in pair:
            y, x, room = *g.link(), g.where()
            g.hold(b, 24)
            g.w(4)
            if g.where() != room or g.m[TEXT_ACTIVE]:      # (parti, ou on lui parle à ce moment-là)
                return [99, 99]
            best = max(best, abs(g.link()[0] - y) + abs(g.link()[1] - x))
        out.append(best)
    return out


def ident(m, h, base):
    kind = {0x40: 'i', 0x80: 'e', 0x00: 'o', 0xc0: 'p'}[base]
    at = h << 8 | base
    return '%s%02x.%02x' % (kind, m[at + 1], m[at + 2])


class Talker:
    def __init__(self, out, name):
        self.out, self.name, self.notes, self.texts = out, name, [], []
        self.g = Game()
        self.m = self.g.m

    def save(self):
        f = io.BytesIO()
        self.g.pb.save_state(f)
        return f

    def load(self, f):
        f.seek(0)
        self.g.pb.load_state(f)

    def note(self, what, room, who, path, text=''):
        name = '%s_%s_%d_%02x_%s_%s' % ((what.replace(' ', '_'), self.name) + room + (who, ''.join(map(str, path))))
        self.g.shot(os.path.join(self.out, name + '.png'))
        self.notes.append((what, '%d:%02x' % room, who, self.name, 'réponses %s' % path, text))

    def objects(self):
        out = []
        for a in range(LIST, LIST_END, 2):
            h, l = self.m[a], self.m[a + 1]
            if h:
                out.append((h, l & 0xc0))
        return out

    def approach(self, y, x):
        """Les places d'où lui parler (la case doit être libre), la plus naturelle d'abord."""
        for face, dy, dx in SIDES:
            ly, lx = y + dy, x + dx
            if 8 <= ly < 0xb0 and 4 <= lx < 0xf0 and self.m[0xce00 + (ly & 0xf0) + (lx >> 4)] == 0:
                yield face, ly, lx

    def talk(self, room, start, k, path, places):
        """Lui parler avec ces réponses ; rend le nombre de choix proposés à chaque question, ou None."""
        g, m = self.g, self.m
        for face, ly, lx in places:
            self.load(start)
            # (il a pu marcher : on vise sa place d'à présent)
            m[0xd00b], m[0xd00d] = ly, lx
            m[0xd00a] = m[0xd00c] = 0
            g.face(face)
            who = self.objects()
            if k >= len(who):
                continue
            g.press('a', 12)
            if m[TEXT_ACTIVE] or m[0xcc8a] & 0x81 or g.where() != room or g.wait_text(40):
                break
        else:
            return None
        h, base = self.objects()[k] if k < len(self.objects()) else (0xd0, 0)
        name = self.who
        seen, asked, frame, quiet, boxes = [], [], m[FRAMES], 0, 0
        for turn in range(900):
            if m[TEXT_ACTIVE]:
                quiet = 0
                t = m[TEXT_INDEX + 1] << 8 | m[TEXT_INDEX]
                if not seen or seen[-1] != t:
                    seen.append(t)
                    boxes += 1
                    if boxes > 60:
                        self.note('sans fin', room, name, path, ' '.join('%04x' % s for s in seen[-6:]))
                        return asked
                n = g.options_shown()
                if n >= 2 and m[0xcba1] == 1:
                    g.w(30)
                    n = g.options_shown()
                    asked.append(n)
                    pick = path[len(asked) - 1] if len(asked) <= len(path) else 0
                    for _ in range(pick):
                        g.press('right', 10)
                    g.press('a', 20)
                    boxes += 1
                    if boxes > 60:
                        self.note('sans fin', room, name, path, ' '.join('%04x' % s for s in seen[-6:]))
                        return asked
                    seen.append(-1)
                    continue
                g.press('a', 10)
                continue
            g.w(8)
            m[HEALTH] = max(m[HEALTH], 8)
            if m[0xcc8a] & 0x81 or m[0xcd00] & 0x0e or not m[0xcd00] & 1:
                quiet = 0
            else:
                quiet += 1
                if quiet > 6:
                    break
        else:
            a = m[FRAMES]
            g.w(3)
            self.note('planté' if m[FRAMES] == a else 'figé', room, name, path,
                      'en %d:%02x, textes %s' % (g.where() + (' '.join('%04x' % s for s in seen[-6:]),)))
        if AGAIN and g.where() == room:
            self.leave(room, name, path)
        self.texts.append('%-10s %d:%02x %-7s %-8s %s%s' % (
            (self.name,) + room + (name, ''.join(map(str, path)) or '-',
                                   ' '.join('?' if s < 0 else '%04x' % s for s in seen),
                                   '' if g.where() == room else ' -> %d:%02x' % g.where())))
        return asked

    def leave(self, room, name, path):
        """Couper court à ce qui vient de commencer (un jeu, une scène) : partir ailleurs comme après une
        mort ou un réveil, revenir ; Link doit pouvoir bouger comme la première fois."""
        g, m = self.g, self.m
        g.w(90)
        if g.where() != room:
            return
        g.warp(1, 0x9a, 0x45)
        control(g)
        g.warp(room[0], room[1], self.pos)
        ok = control(g, 900)
        if g.where() == room and (not ok or any(n < 6 <= f for n, f in zip(moves(g), self.free))):
            self.note('coincé au retour', room, name, path, 'link %s' % (g.link(),))

    def visit(self, room, origin):
        g, m = self.g, self.m
        self.load(origin)
        g.warp(room[0], room[1], 0x44)
        pos = free_cell(m, room[0])
        self.load(origin)
        g.warp(room[0], room[1], pos)
        if not control(g, 900) or g.where() != room:
            return
        start = self.save()
        self.pos = pos
        if AGAIN and self.objects():
            self.free = moves(g)
            self.load(start)
        for k, (h, base) in enumerate(self.objects()):
            at = h << 8 | base
            self.load(start)
            self.who = ident(m, h, base)
            if self.who in SKIP:
                continue
            places = list(self.approach(m[at + 0x0b], m[at + 0x0d]))
            if not places:
                self.texts.append('%-10s %d:%02x %-7s (pas de place devant lui)' % ((self.name,) + room + (self.who,)))
                continue
            todo, done = [[]], 0
            while todo and done < 24:
                path = todo.pop(0)
                asked = self.talk(room, start, k, path, places)
                done += 1
                if asked is None:
                    self.load(start)
                    self.note('muet', room, self.who, path)
                    break
                # les autres réponses à la première question pas encore explorée
                for q in range(len(path), min(len(asked), 3)):
                    todo += [path + [0] * (q - len(path)) + [o] for o in range(1, asked[q])]


def job(args):
    out, name, rooms = args
    t = Talker(out, name.replace(':', ''))
    if name.endswith('.state'):
        t.name = os.path.basename(name)[:-6]
        with open(name, 'rb') as f:
            t.g.pb.load_state(f)
    else:
        island, step = name.split(':')
        t.g.level(int(island), step, LANG)
    t.g.text_through()
    control(t.g)
    t.m[INV_A] = t.m[INV_B] = 0           # rien dans les mains : A parle, B rien
    t.m[RUPEES], t.m[RUPEES + 1] = 0x00, 0x05
    t.m[HEALTH] = t.m[MAX_HEALTH]
    origin = t.save()
    for room in rooms:
        try:
            t.visit(room, origin)
        except Exception as e:             # le robot lui-même
            t.notes.append(('robot', '%d:%02x' % room, '', t.name, repr(e)[:120], ''))
    t.g.stop()
    return t.notes, t.texts


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    rooms = [r for r in sorted(check_ages.our_rooms()) if r != (3, 0x9f)]
    if len(sys.argv) > 2:
        rooms = [r for r in rooms if '%d:%02x' % r in sys.argv[2:]]
    if os.environ.get('ETATS'):
        names = sorted(glob.glob(os.path.join(os.environ['ETATS'], '*.state')))
    elif os.environ.get('MOMENTS'):
        names = os.environ['MOMENTS'].split(',')
    else:
        names = ['%d:%s' % (i, s) for i in range(1, 9) for s in STEPS]
    cut = 1 if len(rooms) < 30 else 4
    notes, texts = [], []
    with cf.ProcessPoolExecutor(int(os.environ.get('PROCS', 8))) as ex:
        for a, b in ex.map(job, [(out, n, rooms[i::cut]) for n in names for i in range(cut)]):
            notes += a
            texts += b
    with open(os.path.join(out, 'textes.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(texts) + '\n')
    groups = {}
    for what, room, who, name, path, text in notes:
        groups.setdefault((what, room, who), []).append((name, path, text))
    for key, l in sorted(groups.items()):
        print('%s %s %s : %dx ; %s %s %s' % (key + (len(l),) + l[0]))
    print('%d conversations, %d à regarder' % (len(texts), len(groups)))


if __name__ == '__main__':
    main()
