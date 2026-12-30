"""Le grand huit des Lynels (code/ages/balladeChariot.s) : lire la course, et un robot qui y joue comme quelqu'un
(il voit un Lynel, réagit un peu plus tard, se trompe parfois). Pour test_chariot.py et cent.py."""
import random

BASE = 0xda00                       # w5Chariot, banque 5
MODE, POS, ANGLE, DIR, SWING, SPIN, SAFE, RANK, KILLS, RESULT = 0xa0, 0xa2, 0xa8, 0xba, 0xbb, 0xbc, 0xbf, 0xc4, 0xc5, 0xd9
PACK, CHASE, STRIKE, PASS, HIT = range(5)
QUARTERS = [0 if k <= 4 or k >= 28 else 1 if k < 12 else 2 if k <= 20 else 3 for k in range(32)]
SCREEN = ('right', 'up', 'left', 'down')


class Ride:
    def __init__(self, game):
        self.g = game

    def b(self, k):
        return self.g.m[(5, BASE + k)]

    def signed(self, k):
        return (self.b(k) ^ 0x80) - 0x80

    @property
    def mode(self):
        return self.b(MODE)

    @property
    def pos(self):
        return self.b(POS + 1) | self.b(POS + 2) << 8

    def lynels(self):
        """(numéro, rail, place, mode, coups qui restent, minuterie) de ceux qui roulent"""
        return [(i, self.b(i * 16 + 1), self.signed(i * 16 + 3), self.b(i * 16 + 6), self.b(i * 16 + 5), self.b(i * 16 + 7))
                for i in range(9) if self.b(i * 16) == 1]

    def direction(self, way):
        """La flèche qui fait regarder Link devant (0), en haut (1), derrière (2), en bas (3), comme on le voit à l'écran"""
        return SCREEN[(way + QUARTERS[self.b(ANGLE)]) & 3]


def play(game, react=14, pause=6, miss=.08, seed=1, each=None, idle=False, limit=60 * 100):
    """Joue une course, du compte à rebours à la fin ; react : ses réflexes (en images) ; pause : entre deux coups ;
    each(ride, image) : à chaque image. Rend (la place, les Lynels déraillés, les coups reçus)"""
    ride, rnd = Ride(game), random.Random(seed)
    pb, held, plan, wait, seen, hurt, safe = game.pb, None, None, 0, [], 0, 0
    for t in range(limit):
        if ride.mode == 3:
            break
        if each:
            each(ride, t)
        s = ride.b(SAFE)
        hurt += s > safe
        safe = s
        # ce qu'il voyait il y a « react » images
        seen.append([l for l in ride.lynels() if (-11 <= l[2] <= 24 if l[1] != 1 else -23 <= l[2] <= -3)])
        now = seen.pop(0) if len(seen) > react else []
        if not idle and ride.mode == 1:
            if wait:
                wait -= 1
            elif now:
                # d'abord celui qui va frapper, puis celui qui passe devant
                l = max(now, key=lambda l: (l[3] == STRIKE, l[2]))
                way = (0 if l[2] > 11 else {0: 1, 1: 2, 2: 3}[l[1]]) if rnd.random() > miss else rnd.randrange(4)
                want = ride.direction(way)
                if held != want:
                    if held:
                        pb.button_release(held)
                    pb.button_press(want)
                    held = want
                    wait = 3
                elif not ride.b(SWING):
                    pb.button('b', 3)
                    wait = pause
            elif held:
                pb.button_release(held)
                held = None
        pb.tick(1, True)
    if held:
        pb.button_release(held)
    kills = ride.b(KILLS)
    return ride.b(RANK), (kills >> 4) * 10 + (kills & 15), hurt
