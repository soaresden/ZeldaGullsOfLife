"""Le robot danseur des tests du boss du Terrier (code/ages/balladeTerrier.s, rex : la danse) : il lit
les flèches du medley dans oracles-disasm/data/ages/balladeDanseCharts.s (écrit par
tools/make_music.py) et appuie sur la croix au bon moment, en lisant l'horloge de la machine.

    from danse_bot import play_song, rex_var
    hits, judged = play_song(g, boss_slot, miss_every=0)   # 0 : parfait ; n : une flèche sur n ratée
"""
import os
import re

from debug_menu import Game

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHARTS = os.path.join(ROOT, 'oracles-disasm', 'data', 'ages', 'balladeDanseCharts.s')
BUTTONS = ('left', 'down', 'up', 'right')
NR51 = 0xff25


def charts():
    """[[(temps, flèche 0-3), ...], ...] : une liste par chanson."""
    out = []
    for part in re.split(r'balladeDanseChart\d+:\n', open(CHARTS, encoding='utf-8').read())[1:]:
        out.append([(int(t, 16), int(lane)) for t, lane in re.findall(r'\t\.dw \$([0-9a-f]{4})\n\t\.db (\d)', part)])
    return out


CHARTS_DATA = charts()
ARROWS = sum(CHARTS_DATA, [])      # toutes les flèches, 3 octets chacune dans la ROM


def ram(g, addr):
    """La RAM des objets ($d000-$dfff) est la banque 1 : pendant un texte, le jeu en affiche une
    autre ; on lit toujours la banque 1."""
    return g.m[1, addr] if addr >= 0xd000 else g.m[addr]


def rex_var(g, slot, var):
    return ram(g, (slot << 8) + 0x40 + var)


def now(g, slot):
    t = rex_var(g, slot, 0x3e) + 256 * rex_var(g, slot, 0x3f)
    return t - 0x10000 if t >= 0x8000 else t


CHART1 = Game.symbol('balladeDanseChart1')[1]


def next_arrow(g, slot):
    """Le rang, dans ARROWS, de la prochaine flèche à juger."""
    return (rex_var(g, slot, 0x35) + 256 * rex_var(g, slot, 0x36) - CHART1) // 3


def play_song(g, slot, miss_every=0, wrong=False, count=None, limit=60 * 60, log=None, shots=None):
    """Joue la chanson en cours, jusqu'à la suivante, jusqu'à ce que la jauge soit vide, ou pendant count
    flèches ; rend (coups justes, flèches jugées). miss_every = n : la n-ième flèche est laissée passer ;
    wrong : la mauvaise direction à chaque fois. shots : {nombre d'images: chemin}. log : liste où noter
    (temps, la jauge, NR51, un texte ouvert) à chaque image de danse."""
    song, pressed = rex_var(g, slot, 0x30), set()
    base = None
    for frame in range(1, limit):
        g.w(1)
        if shots and frame in shots:
            g.shot(shots[frame])
        if g.m[0xc6aa] < 4:
            g.m[0xc6aa] = 12      # (Link reste en vie pendant le test)
        phase = rex_var(g, slot, 0x32)
        if rex_var(g, slot, 0x30) != song or phase == 3 or rex_var(g, slot, 0x04) >= 3:
            break
        if phase != 2:
            continue
        cur = rex_var(g, slot, 0x39), rex_var(g, slot, 0x3a)
        base = base or cur
        if log is not None:
            log.append((now(g, slot), rex_var(g, slot, 0x37), g.m[NR51], g.m[0xcba0]))
        if count and cur[1] - base[1] >= count:
            break
        idx = next_arrow(g, slot)
        if idx >= len(ARROWS) or idx in pressed:
            continue
        t, lane = ARROWS[idx]
        if t - now(g, slot) <= 1:
            pressed.add(idx)
            if miss_every and len(pressed) % miss_every == 0:
                continue
            # (comme un pouce : une seule image se perd quand le jeu en saute une)
            g.pb.button(BUTTONS[(lane + 1) % 4] if wrong else BUTTONS[lane], 4)
    return rex_var(g, slot, 0x39) - base[0], rex_var(g, slot, 0x3a) - base[1]
