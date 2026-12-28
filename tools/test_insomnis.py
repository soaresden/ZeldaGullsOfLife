"""Test du combat contre l'Insomnis, en haut de la Tour Sans-Nuit (5:cc), joué pour de vrai, depuis le menu
de test caché (8. Boss) ; tools/test_rythme.py joue le même combat dans la salle de test.

- l'épée en main (A ou B) ne bouge pas ; rangée, elle vient sur A et l'objet qui y était prend sa place :
  aucun objet perdu, quel que soit le rangement ;
- une vieille partie où un objet manque le retrouve en entrant, boss battu ou non ;
- sans jouer, le combat attend (ce que voit le joueur : tools/test_regard.py) ; les cinq niveaux joués juste, le coup de grâce, la porte de Ganon.

Usage : python tools/test_insomnis.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import io
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import TEXT_ACTIVE, TREASURES, Game

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLOCK, STAGE, MUSIC, INVENTORY, CC_FLAGS = 0xcde9, 0xcdec, 0xcc35, 0xc688, 0xca00 + 0xcc
SWORD, SABLIER, FEATHER, FLUTE, LANTERN = 0x05, 0x14, 0x17, 0x0e, 0x11
with open(os.path.join(ROOT, 'oracles-disasm', 'data', 'ages', 'balladeRhythmNotes.s'), encoding='utf-8') as f:
    NOTES = [int(a, 16) for a in re.findall(r'\.dw \$(\w+)\n\t\.db', f.read()) if a != 'ffff']
errors = []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
    return ok


g = Game()
m = g.m


def bag():
    return [m[INVENTORY + i] for i in range(18)]


def missing():
    """Les objets obtenus qui ne sont nulle part ($02, le poing, ne se range pas)."""
    return ['%02x' % i for i in range(1, 0x1a) if i != 2 and m[TREASURES + (i >> 3)] >> (i & 7) & 1 and i not in bag()]


def boss():
    for p in range(0xd000, 0xe000, 0x100):
        if m[p + 0x40] and m[p + 0x41] == 0xea and m[p + 0x42] == 0:     # (1, 2 : les notes)
            return p


def until(cond, limit, act=None):
    for _ in range(limit):
        if cond():
            return True
        if act:
            act()
        g.w(1)
    return cond()


def enter(slots, beaten=False):
    """Entrer dans la salle avec ces objets sur B et A, le reste dans la réserve."""
    start.seek(0)
    g.pb.load_state(start)
    g.warp(5, 0xc4, 0x67)
    g.w(60)
    g.text_through()
    everything = sorted(set(bag()) - {0} | {SWORD, SABLIER, FEATHER, FLUTE, LANTERN})
    rest = [i for i in everything if i not in slots]
    for i, v in enumerate(slots + rest + [0] * (18 - len(slots) - len(rest))):
        m[INVENTORY + i] = v
    for i in everything:
        m[TREASURES + (i >> 3)] = m[TREASURES + (i >> 3)] | 1 << (i & 7)
    m[CC_FLAGS] = m[CC_FLAGS] | 0x80 if beaten else m[CC_FLAGS] & 0x7f
    m[STAGE] = 0
    return everything


g.level(8, 'Boss')
start = io.BytesIO()
g.pb.save_state(start)

# --- Les objets : rien ne se perd
for what, slots in (("l'épée déjà sur A", [SABLIER, SWORD]), ("l'épée sur B, le Sablier sur A", [SWORD, SABLIER]),
                    ("l'épée rangée, le Sablier sur A", [FEATHER, SABLIER]), ("rien sur A", [SWORD, 0]),
                    ("rien en main", [0, 0])):
    everything = enter(slots)
    g.warp(5, 0xcc, 0x77)
    until(lambda: m[TEXT_ACTIVE], 400)
    g.w(10)
    after = [i for i in bag() if i]
    check(sorted(after) == everything and (bag()[:2] == slots if SWORD in slots else bag()[1] == SWORD),
          "%s : l'épée en main, chaque objet une fois (%s)" % (what, ' '.join('%02x' % i for i in bag())))
    if slots == [SWORD, SABLIER]:
        g.shot(os.path.join(OUT, 'i1_objets.png'))
for beaten in (False, True):
    everything = enter([FLUTE, SWORD], beaten)
    for i in range(18):
        if bag()[i] in (SABLIER, FEATHER, LANTERN):
            m[INVENTORY + i] = 0
    was = missing()
    g.warp(5, 0xcc, 0x77)
    g.w(60)
    check(was == ['11', '14', '17'] and not missing() and sorted(i for i in bag() if i) == everything,
          'une vieille partie (boss %s) : les objets perdus %s reviennent (%s)' % (
              'battu' if beaten else 'pas battu', was, ' '.join('%02x' % i for i in bag())))

# --- Le combat
everything = enter([SWORD, SABLIER])
g.warp(5, 0xcc, 0x77)
check(until(lambda: m[STAGE] == 1 and boss(), 120), 'le combat commence en entrant')
check(until(lambda: m[TEXT_ACTIVE], 200), 'Marine : « Allez, donne-moi le La ! »')
check(until(lambda: boss() and m[boss() + 0x77], 900) and m[MUSIC] == 0x47, 'le morceau commence tout seul')
check(g.tile(0x50) == 0xb3, 'la porte de Ganon est murée')
g.w(900)
check(m[STAGE] == 1 and not m[0xcc8a], 'sans jouer : le combat attend, Link est libre')
last, levels, reading = [None], [], [0]


def play():
    """Un coup d'épée sur chaque note (var30 : la note, var31-32 : le début du tour)."""
    if m[TEXT_ACTIVE]:                  # (le premier tour est raté : la leçon de Marine attend A)
        reading[0] += 1
        if reading[0] % 60 == 59:
            g.pb.button('a', 2)
        return
    p = boss()
    if not p or not m[p + 0x77] or m[p + 0x44] != 1:
        return
    note, base = m[p + 0x70], m[p + 0x71] | m[p + 0x72] << 8
    late = (m[CLOCK] | m[CLOCK + 1] << 8) - base + (0x10000 if base & 0x8000 else 0) - NOTES[min(note, len(NOTES) - 1)]
    if 0 <= late < 8 and last[0] != (base, note):
        last[0] = base, note
        g.pb.button('a', 2)
    if m[p + 0x7a] not in levels:
        levels.append(m[p + 0x7a])


check(until(lambda: m[STAGE] == 2, 9000, play) and levels == [0, 1, 2, 3, 4], 'les cinq niveaux, joués juste %s' % levels)
g.w(200)
g.shot(os.path.join(OUT, 'i2_marine.png'))
check(until(lambda: m[STAGE] == 3, 3000), 'Marine : le coup de grâce')
g.w(60)
check(g.tile(0x50) == 0xa0 and m[CC_FLAGS] & 0x80, "la porte de Ganon s'ouvre")
for _ in range(8):
    g.text_through()
    g.w(20)
check(not missing() and sorted(i for i in bag() if i) == everything, 'tous les objets sont là')
g.route((5, 7), (5, 1))
check(g.go('left', (5, 0xc7)), 'on entre chez Ganon (5:c7)')

print('\nTout est bon.' if not errors else '\n%d raté(s) : %s' % (len(errors), ' ; '.join(errors)))
sys.stdout.flush()
os._exit(1 if errors else 0)
