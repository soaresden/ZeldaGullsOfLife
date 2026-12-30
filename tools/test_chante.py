"""Test de la chanson de Marine au Palais Givré (code/ages/balladeChante.s) :

- la première visite, en mouette ou humaine : au refrain, elle chante toute seule, trois bulles suivent les notes et se
  ferment seules, puis elle s'excuse ; plus rien au refrain suivant, la musique continue ;
- la partie reprise avant la fin du palais : ni question, ni chanson ;
- la visite suivante, le palais fini : sa question à l'entrée ; « Oui » : le refrain tout de suite, et toute la mélodie de la chanson
  jusqu'au refrain suivant, sans excuses ; « Non » : rien ;
- après la fin : humaine, elle a sa vraie voix ; si elle ne suit pas Link, rien ; quand Link ne fait rien, elle chante la
  mélodie sans couper la musique, jusqu'à la fin du refrain ; dans un autre donjon, elle se tait ;
- sa bouche s'ouvre quand il y a une note et se ferme quand la mélodie se tait ; elle ne saute qu'au refrain ;
- Select : l'indice, tant qu'on n'a pas entendu la chanson.

Le calage est mesuré à l'image près : la première case de la bulle et la première note du chant sur celle de la mélodie, la
deuxième ligne sur la deuxième phrase.

Usage : python tools/test_chante.py DOSSIER   (ROM=, SYM= ; L=0|1 : la langue du jeu, 1 = la deuxième)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import Game, sheet

OUT = sys.argv[1]
LANG = int(os.environ.get('L', '1'))
os.makedirs(OUT, exist_ok=True)
sym = lambda name: Game.symbol(name)[1]
CHANTE, FIN, FLAGS = 0x6e, 0x5d, 0xc6d0
GULL, GULL2, HUMAN = 0x94, 0xcf, None                # ses deux bruitages ; humaine, c'est la mélodie qui prend sa voix
TRACK = 0xd5                                   # la musique, chantée par la mouette
BALLAD = 0x01
VOICE = (0x32, 0x0a)                           # sa voix humaine : le vibrato, le volume
TEXT_ON = 0xcba0
errors, shots = [], []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)


class Visit:
    """Link entre dans le Palais Givré (4:55), le nom du donjon est lu."""

    def __init__(self, name, sung=False, end=False, follow=False, speed=None, done=None):
        self.name = name
        self.texts = []

        class Heard(Game):                     # (Game note le dernier texte ; ici, tous)
            def text_shown(game, context):
                super().text_shown(context)
                self.texts.append(game.text & 0xff)

        g = self.g = Heard()
        self.m = m = g.pb.memory
        g.level(7, 'Donjon')
        g.w(60)
        for _ in range(4):
            g.text_through()
            g.w(20)
        m[sym('wActiveLanguage')] = LANG
        if speed is not None:
            m[sym('wTextSpeed')] = speed
        self.flag(CHANTE, sung)
        self.flag(FIN, end)
        done = sung if done is None else done  # (le palais fini : la 7e essence)
        m[sym('wEssencesObtained')] = m[sym('wEssencesObtained')] & 0xbf | 0x40 * done
        m[sym('wBalladeMarineFollow')] = int(follow)
        g.warp(4, 0x55, 0x97)
        g.wait_until(lambda: m[TEXT_ON], 300)
        g.w(30)
        while m[TEXT_ON]:
            g.press('a', 10)
        m[sym('wBalladeChante')] = m[sym('wBalladeChanteWait')] = 0
        self.tiles, self.sounds = [], []
        g.pb.hook_register(*g.symbol('displayNextTextCharacter'), lambda _: self.tiles.append(g.pb.frame_count), None)
        g.pb.hook_register(*g.symbol('playSound'),
                           lambda _: self.sounds.append((g.pb.frame_count, g.pb.register_file.A)), None)

    def flag(self, n, value=None):
        a = FLAGS + n // 8
        if value is not None:
            self.m[a] = self.m[a] | 1 << n % 8 if value else self.m[a] & ~(1 << n % 8) & 0xff
        return self.m[a] >> n % 8 & 1

    def shoot(self, label):
        path = os.path.join(OUT, '%s_%02d.png' % (self.name, len(shots)))
        self.g.shot(path)
        shots.append((path, '%s : %s' % (self.name, label)))

    def marine(self):
        return next((b for b in range(0xd000, 0xe000, 0x100) if self.m[b + 0x40] and self.m[b + 0x41] == 0xeb and self.m[b + 0x42] == 0x19), None)

    def moves(self, frames, action=None):
        """Ce qu'elle fait, image par image : (une note ?, la bouche ouverte ?, sa hauteur, son image, les notes qui volent)"""
        out, b = [], self.marine()
        for k in range(frames):
            if action:
                action(k)
            self.g.w(1)
            p = self.pointer(1) - 2
            byte = self.m[self.m[0xffdb], p] if 0x4000 <= p < 0x8000 else 0x60
            flying = sum(1 for a in range(0xd000, 0xe000, 0x100) if self.m[a + 0x40] and self.m[a + 0x41] == 0xa0)
            z = self.m[b + 0x4f] if b else self.m[0xd00f]
            out.append((byte != 0x60, bool(self.m[sym('wBalladeChanteMood')] & 1), (z ^ 0x80) - 0x80, self.m[b + 0x7e] // 4 if b else 0, flying))
        return out

    def pointer(self, chan):
        return self.m[0xffe2 + 2 * chan] | self.m[0xffe3 + 2 * chan] << 8

    def melody(self):
        """Le vibrato et le volume du canal de la mélodie"""
        return self.m[sym('wChannelVibratos') + 1], self.m[sym('wChannelVolumes') + 1]

    def song(self, frames, voice, whole=False):
        """Attendre qu'elle chante, puis mesurer. Rend le nombre d'images attendues, None si elle ne chante pas."""
        g, m, start = self.g, self.m, self.g.pb.frame_count
        self.sounds.clear()
        self.texts.clear()
        if not g.wait_until(lambda: 0xd4 in self.texts, frames):
            return None
        t0 = g.pb.frame_count
        self.tiles.clear()
        heard = [s for _, s in self.sounds if s in (GULL, GULL2)]
        if not whole and voice == GULL:
            check(heard == [voice], '%s : sa voix ($%02x)' % (self.name, voice))
        elif voice == GULL:
            check(not heard and self.pointer(1) == sym('musBalladePalaisMouetteRepereChant'), '%s : la musique chante' % self.name)
        else:
            check(not heard and self.melody() == VOICE, '%s : la mélodie prend sa voix' % self.name)
        first = sym('musBalladePalais%sRepereChant' % ('Mouette' if whole and voice == GULL else ''))
        notes, sung, last, last3 = [], [], None, self.pointer(3)
        text = True
        for k in range(330):
            p = self.pointer(1)
            if p != last:
                last = p
                if p > first:
                    notes.append(k)
            if self.pointer(3) != last3:
                last3 = self.pointer(3)
                sung.append(k)
            if k in (40, 100, 200, 260):
                self.shoot('image %d' % k)
            if 2 < k < 250:
                text = text and m[TEXT_ON]
                if k > 5 and k % 9 == 0:       # (Link donne des coups d'épée : ni la bulle ni le chant ne se pressent)
                    g.pb.button('b', 2)
            g.w(1)
        cases = [t - t0 for t in self.tiles]
        # (la mélodie : trois notes, la tenue, puis la deuxième phrase, 8 croches de 13 images plus loin)
        phrase = min(notes, key=lambda n: abs(n - notes[0] - 104))
        check(phrase == notes[0] + 104, '%s : la mélodie est la même' % self.name)
        line = next((b for a, b in zip(cases, cases[1:]) if b - a > 15 and b > 60), 0)
        print('      mélodie %d et %d, chant %s, bulle %s et %s' % (notes[0], phrase, sung[1:2], cases[:1], line))
        check(cases and abs(cases[0] - notes[0]) <= 3, '%s : la première lettre sur la première note' % self.name)
        check(abs(line - phrase) <= 6, '%s : la deuxième ligne sur la deuxième phrase' % self.name)
        check(text, '%s : la bulle reste pendant tout le chant' % self.name)
        check(g.wait_until(lambda: not m[TEXT_ON], 200), '%s : la bulle se ferme toute seule' % self.name)
        check(self.flag(CHANTE) == 1, '%s : la chanson compte comme entendue' % self.name)
        return t0 - start

    def question(self, yes):
        g, m = self.g, self.m
        check(g.wait_until(lambda: m[sym('wBalladeChante')] == 3, 400), '%s : à l\'entrée, elle pose sa question' % self.name)
        g.w(100)
        self.shoot('la question')
        for _ in range(9):                     # jusqu'au choix (la dernière page)
            if sum(1 for i in range(8) if self.options(i)) >= 2:
                break
            g.press('a', 4)
            g.w(200)
        g.w(200)
        if not yes:
            g.press('right', 10)
        self.shoot('Oui' if yes else 'Non')
        g.press('a', 6)

    def options(self, i):
        return self.m[7, sym('w7TextboxOptionPositions') + i]

    def silent(self, frames, what):
        self.sounds.clear()
        self.g.w(frames)
        check(not any(s in (GULL, GULL2) for _, s in self.sounds) and not self.m[TEXT_ON], '%s : %s' % (self.name, what))


def bubble(v, text, mark, target, what):
    """La bulle suivante s'ouvre au repère [repere mark] ; une lettre tombe sur la note `target`"""
    g, m = v.g, v.m
    check(g.wait_until(lambda: m[TEXT_ON] and text in v.texts, 700), '%s : %s' % (v.name, what))
    t0 = g.pb.frame_count
    v.tiles.clear()
    notes, last, first = [], v.pointer(1), sym('musBalladePalaisRepere' + mark)
    while m[TEXT_ON] and g.pb.frame_count - t0 < 400:
        g.w(1)
        if v.pointer(1) != last:
            last = v.pointer(1)
            if last > first and m[m[0xffdb], last - 2] != 0x60:
                notes.append(g.pb.frame_count - t0)
        if g.pb.frame_count - t0 in (60, 130):
            v.shoot(what)
    cases = [t - t0 for t in v.tiles]
    print('      %s : notes %s, lettres %s, fermée à %d' % (what, notes[:9], cases, g.pb.frame_count - t0))
    check(cases and abs(cases[0] - notes[0]) <= 4, '%s : %s, la première lettre sur la première note' % (v.name, what))
    check(any(abs(c - notes[target]) <= 7 for c in cases[1:]), '%s : %s, calée sur la mélodie' % (v.name, what))


def first(name='premiere', voice=GULL, **options):
    v = Visit(name, **options)
    g, m = v.g, v.m
    waited = v.song(5000, voice)
    check(waited is not None, name + ' : au refrain, elle chante toute seule')
    v.sounds.clear()
    bubble(v, 0xd9, 'Decide', 6, 'elle s\'en va')
    check([s for _, s in v.sounds if s in (GULL, GULL2)] == ([GULL2] if voice == GULL else []), name + ' : la même voix')
    bubble(v, 0xda, 'Voila', 4, 'la voilà')
    check(g.wait_until(lambda: m[TEXT_ON] and 0xd5 in v.texts, 700), name + ' : le refrain fini, elle s\'excuse')
    check(v.melody() != VOICE and not m[sym('wBalladeChanteVoice')], name + ' : l\'instrument a repris sa place')
    g.w(80)
    v.shoot('ses excuses')
    check(g.wait_until(lambda: not m[TEXT_ON], 300), name + ' : ses excuses se ferment toutes seules')
    y, x = g.link()
    g.hold('up', 24)
    check(g.link() != (y, x), name + ' : Link a la main')
    check(m[0xd00f] == 0, name + ' : Link a les pieds par terre')
    if voice == GULL:
        v.silent(4300, 'rien au refrain suivant')
    check(m[sym('wActiveMusic')] == 0x16, name + ' : la musique du palais continue')


def first_human():
    first('premhum', HUMAN, end=True, follow=True)


def yes():
    v = Visit('oui', sung=True, speed=0)
    v.question(True)
    waited = v.song(400, GULL, whole=True)
    check(waited is not None and waited < 200, 'oui : le refrain tout de suite (%s images)' % waited)
    v.silent(2400, 'pas d\'excuses')
    check(sym('musBalladePalaisMouetteRepereChant') < v.pointer(1), 'oui : elle chante encore 45 secondes plus tard')
    check(v.g.wait_until(lambda: v.pointer(1) < sym('musBalladePalaisRefrainStart'), 2400), 'oui : au refrain suivant, les instruments reviennent')
    v.g.w(30)
    check(v.pointer(1) > sym('musBalladePalaisChannel1Depart') and v.melody() == (0x42, 7), 'oui : la musique reprend où elle en est')
    v.g.warp(1, 0xb2, 0x35)
    v.g.settled()
    v.g.w(30)
    check(v.m[sym('wBalladeChante')] == 0, 'oui : dehors, prête pour la prochaine visite')


def resumed():
    v = Visit('reprise', sung=True, done=False)
    v.silent(3400, 'le palais pas fini : ni question ni chanson')
    check(v.m[sym('wActiveMusic')] == 0x16, 'reprise : la musique du palais')


def no():
    v = Visit('non', sung=True, speed=4)
    v.question(False)
    v.g.w(30)
    check(v.m[TEXT_ON] and v.texts[-1] == 0xd7, 'non : elle se retient')
    v.g.w(120)
    v.shoot('sa réponse')
    v.g.text_through()
    v.silent(3400, 'elle ne chante pas')


def human():
    v = Visit('humaine', sung=True, end=True, follow=True)
    v.question(True)
    check(v.song(400, HUMAN, whole=True) is not None, 'humaine : elle chante avec sa vraie voix')
    g, m, voice = v.g, v.m, sym('wBalladeChanteVoice')
    walk = v.moves(60, lambda k: g.pb.button_press('up') if k == 0 else g.pb.button_release('up') if k == 25 else None)
    check(m[voice] & 3 == 1 and v.melody() == VOICE, 'humaine : Link marche, elle chante toujours')
    check(all(f[4] for f in walk), 'humaine : Link marche, ses notes volent toujours')
    lips = v.moves(700)
    wrong = sum(1 for a, b, c in zip(lips, lips[1:], lips[2:]) if a[0] == b[0] == c[0] == False and b[1])
    check(not wrong, 'humaine : la bouche fermée pendant les silences (%d images de trop)' % wrong)
    sung = [f for f in lips if f[0]]
    check(sum(f[1] for f in sung) > .75 * len(sung), 'humaine : la bouche ouverte sur les notes (%d %%)' % (100 * sum(f[1] for f in sung) / len(sung)))
    check(min(f[2] for f in lips) == -6 and {1, 2, 4, 5} <= {f[3] for f in lips}, 'humaine : au refrain, elle saute, se penche et tourne')
    check(g.wait_until(lambda: m[voice] & 3 == 2, 3000) and v.melody() == VOICE, 'humaine : puis le couplet')
    verse = v.moves(900)
    check(all(f[2] == 0 for f in verse), 'humaine : au couplet, elle ne saute pas')
    gaps = [k for k in range(20, 900) if not any(f[0] for f in verse[k - 20:k + 1])]
    check(gaps and all(verse[k][3] == 0 and not verse[k][1] for k in gaps), 'humaine : quand la mélodie se tait, elle s\'arrête (%d images)' % len(gaps))
    g.hold('up', 8)
    check(g.wait_until(lambda: not m[voice] & 3, 3000), 'humaine : elle a fini au refrain suivant')
    g.hold('up', 8)
    g.w(4)
    check(m[voice] == 0 and v.melody() == (0x42, 7), 'humaine : l\'instrument a repris sa place (%02x, %d)' % v.melody())


def idle():
    v = Visit('repos', sung=True, end=True, follow=True)
    g, m, voice = v.g, v.m, sym('wBalladeChanteVoice')
    m[sym('wBalladeChante')] = 2
    g.hold('up', 30)
    v.sounds.clear()
    check(not g.wait_until(lambda: m[voice], 560) and g.wait_until(lambda: m[voice] == 0x80, 120), 'repos : dix secondes sans bouger, elle chante')
    g.w(100)
    check(v.melody() == VOICE, 'repos : la mélodie du palais, avec sa voix')
    v.shoot('elle chante')
    g.hold('left', 8)
    g.w(4)
    check(m[voice] and v.melody() == VOICE, 'repos : Link bouge, elle continue')
    end = sym('musBalladePalaisRepereExcuse')
    check(g.wait_until(lambda: m[voice] & 0x40, 5000) and g.wait_until(lambda: m[voice] == 0, 1700) and abs(v.pointer(1) - end) < 20, 'repos : elle finit avec le refrain')
    g.hold('right', 8)
    g.w(4)
    check(v.melody() != VOICE, 'repos : l\'instrument a repris sa place')
    check(BALLAD not in [s for _, s in v.sounds] and m[sym('wActiveMusic')] == 0x16, 'repos : la musique n\'est jamais coupée')
    g.w(700)
    check(m[voice], 'repos : dix secondes plus tard, elle recommence')
    m[voice], m[sym('wBalladeChante')] = 0, 5
    g.w(700)
    check(m[voice] == 0, 'repos : si on lui a dit non, rien')
    g.warp(4, 0x24, 0x77)
    g.settled()
    g.text_through()
    v.sounds.clear()
    g.w(800)
    check(BALLAD not in [s for _, s in v.sounds], 'repos : dans un autre donjon, elle ne coupe pas la musique')


def away():
    v = Visit('absente', end=True)
    v.silent(3400, 'elle n\'est pas là : rien')


def hint():
    v = Visit('indice', end=True, follow=True)
    g, m = v.g, v.m
    for sung in (0, 1):
        v.flag(CHANTE, sung)
        m[sym('wBalladeChante')] = 2
        v.texts.clear()
        g.hold('select', 40)                   # (gardé enfoncé : Marine parle)
        g.wait_until(lambda: m[TEXT_ON], 120)
        for _ in range(12):
            if not m[TEXT_ON]:
                break
            g.w(100)
            v.shoot('Select')
            g.press('a', 4)
        seen = v.texts
        check(len(seen) == 2 and seen[1] == (0xfd if sung else 0xd8),
              'indice : %s (%s)' % ('chanson entendue, plus d\'indice' if sung else 'elle parle du refrain', ' '.join('%02x' % s for s in seen)))


PARTS = {'premiere': first, 'premhum': first_human, 'oui': yes, 'reprise': resumed, 'non': no, 'humaine': human, 'repos': idle, 'absente': away, 'indice': hint}
for part in sys.argv[2:] or PARTS:
    PARTS[part]()
sheet(shots, os.path.join(OUT, 'planche%s.png' % ('_' + sys.argv[2] if sys.argv[2:] else '')))
print()
print('Tout est bon.' if not errors else '%d problème(s) : %s' % (len(errors), '; '.join(errors)))
sys.exit(1 if errors else 0)
